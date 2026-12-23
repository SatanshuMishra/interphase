import collections
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "scripts" / "metrics_summary.py"
CATALOGUE = ROOT / "metrics" / "catalogue.json"
INHERITED_OUT = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT", "INTERPHASE_PLUGIN_ROOT", "PLUGIN_METRICS_DIR", "PLUGIN_METRICS_PARENT")
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
RUN = "feat-a.20261020T100000Z"
MODEL = "claude-opus-5-5"
SCOUT = "interphase:scout"

Sandbox = collections.namedtuple("Sandbox", ("repo", "home", "store"))


def moment(hour, minute):
    return datetime.datetime(2026, 10, 20, hour, minute, 0, tzinfo=datetime.timezone.utc)


def quiet_environment(home):
    inherited = {key: value for key, value in os.environ.items() if key not in INHERITED_OUT}
    return dict(inherited, HOME=str(home), GIT_CONFIG_NOSYSTEM="1")


def git(folder, home, *arguments):
    subprocess.run(
        ("git",) + arguments,
        cwd=str(folder),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        env=quiet_environment(home),
        check=True,
        timeout=60,
    )


def make_base(test):
    base = pathlib.Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, str(base), True)
    home = base / "home"
    home.mkdir()
    return base, home


def make_sandbox(test):
    base, home = make_base(test)
    repo = base / "Sample"
    (repo / "docs" / "specs").mkdir(parents=True)
    git(repo, home, "init", "-q")
    return Sandbox(repo, home, base / "store")


def event_line(at, name, fields, session="s-1"):
    return dict(
        v=1,
        ts=at.strftime(TIMESTAMP_FORMAT),
        plugin="interphase",
        plugin_version="0.20.0",
        kind="event",
        event=name,
        run=RUN,
        parent=None,
        session=session,
        repo="Sample",
        **fields
    )


def write_events(store, extra):
    folder = store / "plugin=interphase" / "kind=event" / "repo=Sample"
    folder.mkdir(parents=True, exist_ok=True)
    lines = sorted(
        [
            event_line(moment(10, 0), "run.start", {"slug": "feat-a", "amends": None, "amending": False}),
            event_line(moment(11, 0), "run.handoff", {"exit": 0, "errors": 0, "clean": True}),
        ] + [event_line(at, name, fields) for at, name, fields in extra],
        key=lambda line: line["ts"],
    )
    (folder / (RUN + ".jsonl")).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


def transcript_stamp(at):
    return at.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def assistant(at, message_id, text="ok"):
    return {
        "type": "assistant",
        "uuid": "u-" + message_id,
        "timestamp": transcript_stamp(at),
        "message": {
            "id": message_id,
            "model": MODEL,
            "role": "assistant",
            "content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": 100, "output_tokens": 200, "cache_read_input_tokens": 0},
        },
    }


def write_transcript(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")


def project_folder(sandbox):
    return sandbox.home / ".claude" / "projects" / "-tmp-Sample"


def agent_path(sandbox, agent_id):
    return project_folder(sandbox) / "s-1" / "subagents" / ("agent-" + agent_id + ".jsonl")


def dispatched(at, agent, agent_id):
    return at, "agent.dispatched", {"agent": agent, "agent_id": agent_id, "matched": "session"}


def run_summary(repo, home, store):
    environment = dict(quiet_environment(home), PLUGIN_METRICS_DIR=str(store), CLAUDE_CODE_SESSION_ID="s-1")
    return subprocess.run(
        [sys.executable, str(SUMMARY), "--repo", str(repo), "--slug", "feat-a", "--run", RUN],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=environment,
        timeout=120,
    )


def summary_file(store):
    return store / "plugin=interphase" / "kind=summary" / "repo=Sample" / (RUN + ".json")


def summarised(test, sandbox, extra):
    write_events(sandbox.store, extra)
    write_transcript(project_folder(sandbox) / "s-1.jsonl", [assistant(moment(10, 30), "msg-main")])
    target = summary_file(sandbox.store)
    if target.exists():
        target.unlink()
    result = run_summary(sandbox.repo, sandbox.home, sandbox.store)
    test.assertEqual(result.returncode, 0, result.stderr)
    return json.loads(target.read_text(encoding="utf-8").splitlines()[0])


class SpendTest(unittest.TestCase):
    def test_dispatched_agent_is_counted_whole(self):
        sandbox = make_sandbox(self)
        write_transcript(agent_path(sandbox, "a1"), [
            assistant(moment(10, 41), "msg-a1-1"),
            assistant(moment(12, 0), "msg-a1-2"),
        ])
        line = summarised(self, sandbox, [dispatched(moment(10, 40), SCOUT, "a1")])
        rows = [row for row in line["models"] if row["agent"] == SCOUT]
        self.assertEqual([row["messages"] for row in rows], [2])
        self.assertIsInstance(line["usd"], (int, float))
        self.assertNotIsInstance(line["usd"], bool)

    def test_agent_the_run_did_not_dispatch_is_not_counted(self):
        sandbox = make_sandbox(self)
        path = agent_path(sandbox, "b2")
        write_transcript(path, [assistant(moment(10, 45), "msg-b2")])
        path.with_name("agent-b2.meta.json").write_text(json.dumps({"agentType": "interphase:scout"}), encoding="utf-8")
        line = summarised(self, sandbox, [])
        self.assertEqual([row for row in line["models"] if row["agent"] == "interphase:scout"], [])

    def test_missing_agent_transcript_makes_usd_null(self):
        sandbox = make_sandbox(self)
        line = summarised(self, sandbox, [dispatched(moment(10, 40), "interphase:scout", "c3")])
        self.assertIsNone(line["usd"])


class NoReviewFiguresTest(unittest.TestCase):
    def test_a_run_summary_holds_no_review_field(self):
        sandbox = make_sandbox(self)
        write_transcript(agent_path(sandbox, "a1"), [
            assistant(moment(10, 41), "msg-a1", 'Findings\n{"approved": true, "issues": 0}'),
        ])
        line = summarised(self, sandbox, [dispatched(moment(10, 40), SCOUT, "a1")])
        catalogue = CATALOGUE.read_text(encoding="utf-8")
        for field in ("review_approved", "review_issues"):
            with self.subTest(field=field):
                self.assertNotIn(field, line)
                self.assertNotIn(field, catalogue)


class ReadBackFiguresTest(unittest.TestCase):
    def test_changed_read_back_followed_by_a_render_is_not_approval(self):
        sandbox = make_sandbox(self)
        line = summarised(self, sandbox, [
            (moment(10, 20), "readback.asked", {"approved": False, "matched": "session"}),
            (moment(10, 25), "spec.rendered", {"exit": 0}),
        ])
        self.assertEqual(line["readbacks"], 1)
        self.assertIs(line["approved"], False)

    def test_last_read_back_answer_wins(self):
        sandbox = make_sandbox(self)
        line = summarised(self, sandbox, [
            (moment(10, 20), "readback.asked", {"approved": False, "matched": "session"}),
            (moment(10, 22), "readback.asked", {"approved": True, "matched": "session"}),
        ])
        self.assertEqual(line["readbacks"], 2)
        self.assertIs(line["approved"], True)


class SummaryRepositoryTest(unittest.TestCase):
    def test_worktree_summary_is_filed_under_the_main_checkout(self):
        base, home = make_base(self)
        repo = base / "Sample"
        repo.mkdir()
        git(repo, home, "init", "-q")
        (repo / "README").write_text("sample\n", encoding="utf-8")
        git(repo, home, "add", "README")
        git(repo, home, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "first")
        worktree = base / "Sample-wt"
        git(repo, home, "worktree", "add", "-q", str(worktree))
        (worktree / "docs" / "specs").mkdir(parents=True)
        (worktree / "docs" / "specs" / "feat-a.md").write_text("Pathway: feature.\n", encoding="utf-8")
        store = base / "store"
        folder = store / "plugin=interphase" / "kind=event" / "repo=Sample"
        folder.mkdir(parents=True)
        start = event_line(moment(10, 0), "run.start", {"slug": "feat-a", "amends": None, "amending": False})
        (folder / (RUN + ".jsonl")).write_text(json.dumps(start) + "\n", encoding="utf-8")
        result = run_summary(worktree, home, store)
        self.assertEqual(result.returncode, 0, result.stderr)
        line = json.loads(summary_file(store).read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(line["pathway"], "feature")
        self.assertEqual(sorted(path.name for path in (store / "plugin=interphase" / "kind=summary").iterdir()), ["repo=Sample"])
        self.assertEqual([path for path in store.rglob("repo=Sample-wt")], [])


if __name__ == "__main__":
    unittest.main()
