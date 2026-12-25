import collections
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOOK = ROOT / "scripts" / "metrics_hook.py"
CATALOGUE = ROOT / "metrics" / "catalogue.json"
INHERITED_OUT = (
    "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_PLUGIN_ROOT",
    "INTERPHASE_PLUGIN_ROOT",
    "PLUGIN_METRICS_DIR",
    "PLUGIN_METRICS_PARENT",
)
ENVELOPE = ("v", "ts", "plugin", "plugin_version", "kind", "event", "run", "parent", "session", "repo")
RUN = "feat-a.20261001T100000Z"
READ_BACK = "Approve the read-back?"
START_FIELDS = {"slug": "feat-a", "amends": None, "amending": False}

Sandbox = collections.namedtuple("Sandbox", ("base", "repo", "home", "store"))


def make_sandbox(test):
    base = pathlib.Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, str(base), True)
    home = base / "home"
    home.mkdir()
    repo = base / "Sample"
    (repo / "docs" / "specs").mkdir(parents=True)
    sandbox = Sandbox(base, repo, home, base / "store")
    subprocess.run(
        ["git", "init", "-q", str(repo)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=environment(sandbox),
        check=True,
        timeout=30,
    )
    return sandbox


def environment(sandbox, session="s-1", extra=None):
    inherited = {
        key: value
        for key, value in os.environ.items()
        if key not in INHERITED_OUT and not key.startswith("GIT_")
    }
    chosen = dict(
        inherited,
        HOME=str(sandbox.home),
        PLUGIN_METRICS_DIR=str(sandbox.store),
        CLAUDE_CODE_SESSION_ID=session,
    )
    return dict(chosen, **(extra or {}))


def run_hook(sandbox, payload, session="s-1", extra=None):
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        cwd=str(sandbox.base),
        env=environment(sandbox, session, extra),
        timeout=30,
    )


def base_payload(sandbox, tool, tool_input, session="s-1", cwd=None):
    return {
        "hook_event_name": "PostToolUse",
        "session_id": session,
        "cwd": str(cwd or sandbox.repo),
        "tool_name": tool,
        "tool_input": tool_input,
        "tool_use_id": "toolu_1",
    }


def read_back(sandbox, answer="Approve", session="s-1", cwd=None):
    questions = [{
        "question": READ_BACK,
        "header": "Read-back",
        "options": [
            {"label": "Approve", "description": "Write the spec"},
            {"label": "Change something", "description": "Settle a change first"},
        ],
        "multiSelect": False,
    }]
    return dict(
        base_payload(sandbox, "AskUserQuestion", {"questions": questions}, session, cwd),
        tool_response={"questions": questions, "answers": {READ_BACK: answer}},
    )


def agent(sandbox, subagent_type, response, session="s-1"):
    return dict(
        base_payload(sandbox, "Agent", {"subagent_type": subagent_type, "prompt": "review"}, session),
        tool_response=response,
    )


def scout(sandbox, session="s-1"):
    return agent(sandbox, "interphase:scout", {"status": "completed", "agentId": "d4e5", "content": []}, session)


def event_folder(sandbox):
    return sandbox.store / "plugin=interphase" / "kind=event" / "repo=Sample"


def event_files(sandbox):
    folder = event_folder(sandbox)
    return sorted(folder.glob("*.jsonl")) if folder.is_dir() else []


def read_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def event_state(sandbox):
    return {path.name: path.read_bytes() for path in event_files(sandbox)}


def store_files(sandbox):
    return sorted(path for path in sandbox.store.rglob("*") if path.is_file()) if sandbox.store.exists() else []


def seed_run(sandbox, events, session="s-1"):
    folder = event_folder(sandbox)
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        dict(
            v=1,
            ts="2026-10-01T10:00:00Z",
            plugin="interphase",
            plugin_version="0.12.0",
            kind="event",
            event=name,
            run=RUN,
            parent=None,
            session=session,
            repo="Sample",
            **fields
        )
        for name, fields in events
    ]
    path = folder / (RUN + ".jsonl")
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path


def open_run(sandbox, session="s-1"):
    return seed_run(sandbox, [("run.start", START_FIELDS)], session)


def plain(line):
    return {key: value for key, value in line.items() if key not in ENVELOPE}


def type_matches(entry, value):
    if value is None:
        return True
    kind = entry["type"]
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "string":
        return isinstance(value, str)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "enum":
        return value in entry.get("values", [])
    if kind == "object":
        return isinstance(value, dict)
    return kind == "array" and isinstance(value, list)


class RecordedEventTest(unittest.TestCase):
    def test_parent_and_session_from_environment(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        result = run_hook(sandbox, read_back(sandbox), extra={"PLUGIN_METRICS_PARENT": "harness/feat-a.20261001T100000Z"})
        self.assertEqual(result.returncode, 0, result.stderr)
        line = read_lines(run)[-1]
        self.assertEqual(line["parent"], "harness/feat-a.20261001T100000Z")
        self.assertEqual(line["session"], "s-1")
        self.assertEqual(line["repo"], "Sample")

    def test_catalogue_copied_on_event(self):
        sandbox = make_sandbox(self)
        open_run(sandbox)
        result = run_hook(sandbox, read_back(sandbox))
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(sandbox.store / "plugin=interphase" / "catalogue.json", encoding="utf-8") as handle:
            stored = json.load(handle)
        with open(CATALOGUE, encoding="utf-8") as handle:
            shipped = json.load(handle)
        self.assertEqual(stored, shipped)

    def test_dispatch_without_an_agent_id_records_null(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        result = run_hook(sandbox, agent(sandbox, "interphase:scout", {"status": "completed", "agentId": 7}))
        self.assertEqual(result.returncode, 0, result.stderr)
        line = read_lines(run)[-1]
        self.assertEqual(line["event"], "agent.dispatched")
        self.assertIn("agent_id", line)
        self.assertIsNone(line["agent_id"])

    def test_read_back_from_a_subfolder_files_under_the_repository(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        result = run_hook(sandbox, read_back(sandbox, cwd=sandbox.repo / "docs" / "specs"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(read_lines(run)[-1]["event"], "readback.asked")


class NothingWrittenTest(unittest.TestCase):
    def test_bad_stdin_exits_zero(self):
        for stdin in ("not json", "", "[1]"):
            with self.subTest(stdin=stdin):
                sandbox = make_sandbox(self)
                result = run_hook(sandbox, stdin)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(store_files(sandbox), [])

    def test_other_tools_write_nothing(self):
        sandbox = make_sandbox(self)
        open_run(sandbox)
        before = event_state(sandbox)
        read_payload = dict(
            base_payload(sandbox, "Read", {"file_path": str(sandbox.repo / "docs" / "specs" / "feat-a.md")}),
            tool_response={"type": "text", "file": {"content": "x"}},
        )
        failed_question = dict(read_back(sandbox), hook_event_name="PostToolUseFailure")
        for payload in (read_payload, failed_question):
            with self.subTest(tool=payload["tool_name"], event=payload["hook_event_name"]):
                result = run_hook(sandbox, payload)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(event_state(sandbox), before)

    def test_payload_outside_a_work_tree_writes_nothing(self):
        sandbox = make_sandbox(self)
        open_run(sandbox)
        before = event_state(sandbox)
        outside = sandbox.base / "outside"
        outside.mkdir()
        for cwd in (outside, sandbox.base / "missing"):
            with self.subTest(cwd=cwd.name):
                result = run_hook(sandbox, read_back(sandbox, cwd=cwd))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                self.assertEqual(event_state(sandbox), before)

    def test_calls_without_an_open_run_write_nothing(self):
        cases = (
            ("handed off", [("run.start", START_FIELDS), ("run.handoff", {"exit": 0, "errors": 0, "clean": True})], "s-1"),
            ("another session", [("run.start", START_FIELDS)], "s-2"),
        )
        for label, events, owner in cases:
            sandbox = make_sandbox(self)
            seed_run(sandbox, events, owner)
            before = event_state(sandbox)
            for payload in (read_back(sandbox), scout(sandbox)):
                with self.subTest(case=label, tool=payload["tool_name"]):
                    result = run_hook(sandbox, payload)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual(event_state(sandbox), before)

    def test_session_without_any_run_writes_nothing(self):
        sandbox = make_sandbox(self)
        result = run_hook(sandbox, scout(sandbox))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(store_files(sandbox), [])

    def test_a_checker_dispatch_is_recorded_as_the_catalogue_names_it(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        reply = {"status": "completed", "agentId": "c1", "content": []}
        self.assertEqual(run_hook(sandbox, agent(sandbox, "interphase:checker", reply)).returncode, 0)
        newest = read_lines(run)[-1]
        self.assertEqual((newest["event"], newest.get("agent")), ("agent.dispatched", "interphase:checker"))
        with open(CATALOGUE, encoding="utf-8") as handle:
            named = json.load(handle)["events"]["agent.dispatched"]["fields"]["agent"]["values"]
        self.assertIn(newest["agent"], named)

    def test_other_agents_write_nothing(self):
        sandbox = make_sandbox(self)
        open_run(sandbox)
        before = event_state(sandbox)
        for subagent_type in ("general-purpose", "interphase:other", "interphase:spec-reviewer", None):
            with self.subTest(agent=subagent_type):
                result = run_hook(sandbox, agent(sandbox, subagent_type, {"status": "completed", "agentId": "x1"}))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(event_state(sandbox), before)


class UnwritableStoreTest(unittest.TestCase):
    def test_unwritable_run_file_warns_on_stderr(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        before = run.read_bytes()
        os.chmod(str(run), stat.S_IRUSR)
        self.addCleanup(os.chmod, str(run), stat.S_IRUSR | stat.S_IWUSR)
        result = run_hook(sandbox, scout(sandbox))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("metrics not written: "), result.stderr)
        self.assertEqual(run.read_bytes(), before)


class DescribedFieldsTest(unittest.TestCase):
    def test_every_event_field_is_described(self):
        sandbox = make_sandbox(self)
        run = open_run(sandbox)
        payloads = (
            read_back(sandbox, "Approve"),
            scout(sandbox),
            agent(sandbox, "interphase:scout", {"status": "completed"}),
        )
        for payload in payloads:
            self.assertEqual(run_hook(sandbox, payload).returncode, 0)
        with open(CATALOGUE, encoding="utf-8") as handle:
            events = json.load(handle)["events"]
        lines = read_lines(run)[1:]
        self.assertEqual([line["event"] for line in lines], ["readback.asked", "agent.dispatched", "agent.dispatched"])
        for line in lines:
            described = events[line["event"]]["fields"]
            self.assertEqual(set(plain(line)), set(described))
            for key, value in plain(line).items():
                with self.subTest(event=line["event"], field=key):
                    self.assertTrue(type_matches(described[key], value), value)


if __name__ == "__main__":
    unittest.main()
