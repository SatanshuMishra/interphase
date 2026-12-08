import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HOOK_ROOT = pathlib.Path(__file__).resolve().parents[1]
HOOK_SCRIPT = HOOK_ROOT / "scripts" / "metrics_hook.py"
HOOK_PHASES = HOOK_ROOT / "core" / "phases.md"
HOOK_RUN = "feat-a.20261020T100000Z"
HOOK_READ_BACK_TEXT = "Approve the read-back?"
HOOK_PHASE_SEVEN = "## Phase 7: Read back"
HOOK_LABEL_PATTERN = re.compile(r'with the options "([^"]+)" and "([^"]+)"')
HOOK_INHERITED_OUT = (
    "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_PLUGIN_ROOT",
    "INTERPHASE_PLUGIN_ROOT",
    "PLUGIN_METRICS_DIR",
    "PLUGIN_METRICS_PARENT",
)


class HookSandbox:
    def __init__(self, test):
        base = pathlib.Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, str(base), True)
        self.home = base / "home"
        self.home.mkdir()
        self.store = base / "store"
        self.repo = base / "Sample"
        (self.repo / "docs" / "specs").mkdir(parents=True)
        subprocess.run(
            ["git", "init", "-q", str(self.repo)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=self.environment(),
            check=True,
            timeout=30,
        )
        self.folder = self.store / "plugin=interphase" / "kind=event" / "repo=Sample"
        self.folder.mkdir(parents=True)
        self.run_file = self.folder / (HOOK_RUN + ".jsonl")
        self.run_file.write_text(
            "".join(json.dumps(line) + "\n" for line in (
                self.line("run.start", {"slug": "feat-a", "amends": None, "amending": False}),
                self.line("round.recorded", {"exit": 0, "errors": 0, "warnings": 0}),
            )),
            encoding="utf-8",
        )

    def line(self, event, fields):
        return dict(
            v=1,
            ts="2026-10-20T10:00:00Z",
            plugin="interphase",
            plugin_version="0.12.0",
            kind="event",
            event=event,
            run=HOOK_RUN,
            parent=None,
            session="s-1",
            repo="Sample",
            **fields
        )

    def append(self, event, fields):
        with open(self.run_file, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(self.line(event, fields)) + "\n")

    def environment(self):
        inherited = {
            key: value
            for key, value in os.environ.items()
            if key not in HOOK_INHERITED_OUT and not key.startswith("GIT_")
        }
        return dict(inherited, HOME=str(self.home), PLUGIN_METRICS_DIR=str(self.store), CLAUDE_CODE_SESSION_ID="s-1")

    def payload(self, tool, tool_input, hook_event="PostToolUse", **rest):
        return dict(
            hook_event_name=hook_event,
            session_id="s-1",
            cwd=str(self.repo),
            tool_use_id="toolu_1",
            tool_name=tool,
            tool_input=tool_input,
            **rest
        )

    def run(self, payload):
        return subprocess.run(
            [sys.executable, str(HOOK_SCRIPT)],
            input=json.dumps(payload),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            cwd=str(self.repo),
            env=self.environment(),
            timeout=30,
        )

    def lines(self):
        return [json.loads(text) for text in self.run_file.read_text(encoding="utf-8").splitlines()]


def hook_read_back_questions(question=HOOK_READ_BACK_TEXT, labels=("Approve", "Change something")):
    descriptions = ("Write the spec", "Settle a change first")
    return [{
        "question": question,
        "header": "Read-back",
        "options": [{"label": label, "description": text} for label, text in zip(labels, descriptions)],
        "multiSelect": False,
    }]


def hook_read_back(sandbox, answers, questions=None):
    asked = questions if questions is not None else hook_read_back_questions()
    return sandbox.payload("AskUserQuestion", {"questions": asked}, tool_response={"questions": asked, "answers": answers})


class BashIgnoredTest(unittest.TestCase):
    def test_bash_payloads_write_nothing(self):
        sandbox = HookSandbox(self)
        before = sandbox.run_file.read_bytes()
        payloads = (
            sandbox.payload(
                "Bash",
                {"command": "python3 {}/scripts/tree_guard.py snapshot --repo . --owned docs/specs/feat-b. --out docs/specs/feat-b.guard.json".format(HOOK_ROOT)},
                tool_response={"stdout": "", "stderr": ""},
            ),
            sandbox.payload(
                "Bash",
                {"command": "python3 {}/scripts/check_spec.py --template t.md docs/specs/feat-a.md".format(HOOK_ROOT)},
                hook_event="PostToolUseFailure",
                error="Exit code 1\nerror: x",
            ),
        )
        for payload in payloads:
            with self.subTest(event=payload["hook_event_name"]):
                result = sandbox.run(payload)
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([path.name for path in sandbox.folder.iterdir() if path.name.startswith("feat-b")], [])
        self.assertEqual(sandbox.run_file.read_bytes(), before)
        self.assertEqual(len(sandbox.lines()), 2)


class ReadBackTest(unittest.TestCase):
    def test_approved_read_back(self):
        sandbox = HookSandbox(self)
        result = sandbox.run(hook_read_back(sandbox, {HOOK_READ_BACK_TEXT: "Approve"}))
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = sandbox.lines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[-1]["event"], "readback.asked")
        self.assertIs(lines[-1]["approved"], True)
        self.assertEqual(lines[-1]["matched"], "session")
        self.assertEqual(lines[-1]["session"], "s-1")

    def test_changed_and_typed_answers_are_not_approval(self):
        sandbox = HookSandbox(self)
        for answer in ("Change something", "Drop Step 3 first"):
            with self.subTest(answer=answer):
                result = sandbox.run(hook_read_back(sandbox, {HOOK_READ_BACK_TEXT: answer}))
                self.assertEqual(result.returncode, 0, result.stderr)
        added = sandbox.lines()[2:]
        self.assertEqual([line["event"] for line in added], ["readback.asked", "readback.asked"])
        self.assertEqual([line["approved"] for line in added], [False, False])
        self.assertEqual([line["matched"] for line in added], ["session", "session"])

    def test_read_back_without_an_answer_is_null(self):
        sandbox = HookSandbox(self)
        result = sandbox.run(hook_read_back(sandbox, {}))
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = sandbox.lines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[-1]["event"], "readback.asked")
        self.assertIn("approved", lines[-1])
        self.assertIsNone(lines[-1]["approved"])
        self.assertEqual(lines[-1]["matched"], "session")


class OutsideInterviewTest(unittest.TestCase):
    def test_other_questions_are_not_recorded(self):
        sandbox = HookSandbox(self)
        before = sandbox.run_file.read_bytes()
        questions = [{
            "question": "Merge now?",
            "header": "Merge",
            "options": [{"label": "Yes", "description": "a"}, {"label": "No", "description": "b"}],
            "multiSelect": False,
        }]
        payload = sandbox.payload("AskUserQuestion", {"questions": questions}, tool_response={"answers": {"Merge now?": "Yes"}})
        result = sandbox.run(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sandbox.run_file.read_bytes(), before)
        self.assertEqual(len(sandbox.lines()), 2)

    def test_read_back_after_the_render_is_not_recorded(self):
        sandbox = HookSandbox(self)
        sandbox.append("spec.rendered", {"exit": 0, "amendment": None})
        before = sandbox.run_file.read_bytes()
        result = sandbox.run(hook_read_back(sandbox, {HOOK_READ_BACK_TEXT: "Approve"}))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sandbox.run_file.read_bytes(), before)
        self.assertEqual(len(sandbox.lines()), 3)


class AgentDispatchTest(unittest.TestCase):
    def test_background_reviewer_launch_is_recorded(self):
        sandbox = HookSandbox(self)
        payload = sandbox.payload(
            "Agent",
            {"subagent_type": "interphase:spec-reviewer", "description": "Review", "prompt": "review", "run_in_background": True},
            tool_response={
                "isAsync": True,
                "status": "async_launched",
                "agentId": "a1b2c3",
                "description": "Review",
                "prompt": "review",
                "outputFile": "/tmp/out",
                "canReadOutputFile": True,
            },
        )
        result = sandbox.run(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = sandbox.lines()
        self.assertEqual(lines[-1]["event"], "agent.dispatched")
        self.assertEqual(lines[-1]["agent"], "interphase:spec-reviewer")
        self.assertEqual(lines[-1]["agent_id"], "a1b2c3")
        self.assertEqual(lines[-1]["matched"], "session")
        self.assertNotIn("review.done", [line["event"] for line in lines])

    def test_foreground_reviewer_reply_is_a_dispatch_not_a_review(self):
        sandbox = HookSandbox(self)
        payload = sandbox.payload(
            "Agent",
            {"subagent_type": "interphase:spec-reviewer", "prompt": "review"},
            tool_response={"status": "completed", "agentId": "d4e5", "content": [{"type": "text", "text": "Status: Approved\n"}]},
        )
        result = sandbox.run(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = sandbox.lines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[-1]["event"], "agent.dispatched")
        self.assertEqual(lines[-1]["agent_id"], "d4e5")
        self.assertNotIn("review.done", [line["event"] for line in lines])

    def test_scout_dispatch_is_recorded(self):
        sandbox = HookSandbox(self)
        payload = sandbox.payload(
            "Task",
            {"subagent_type": "interphase:scout", "prompt": "find x"},
            tool_response={"status": "completed", "agentId": "f6", "content": [{"type": "text", "text": "x is in y"}]},
        )
        result = sandbox.run(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        newest = sandbox.lines()[-1]
        self.assertEqual(newest["event"], "agent.dispatched")
        self.assertEqual(newest["agent"], "interphase:scout")
        self.assertEqual(newest["agent_id"], "f6")
        self.assertEqual(newest["matched"], "session")


def hook_phase_seven_section():
    text = HOOK_PHASES.read_text(encoding="utf-8")
    start = text.index(HOOK_PHASE_SEVEN)
    following = text.find("\n## ", start + len(HOOK_PHASE_SEVEN))
    return text[start:] if following < 0 else text[start:following]


class ReadBackLabelsCrossingTest(unittest.TestCase):
    def test_phase_seven_labels_are_recognised(self):
        matches = HOOK_LABEL_PATTERN.findall(hook_phase_seven_section())
        self.assertEqual(len(matches), 1)
        labels = matches[0]
        sandbox = HookSandbox(self)
        questions = hook_read_back_questions(question="Approve?", labels=labels)
        result = sandbox.run(hook_read_back(sandbox, {"Approve?": labels[0]}, questions))
        self.assertEqual(result.returncode, 0, result.stderr)
        newest = sandbox.lines()[-1]
        self.assertEqual(newest["event"], "readback.asked")
        self.assertIs(newest["approved"], True)

    def test_brief_lane_labels_are_recognised(self):
        brief = (HOOK_ROOT / "core" / "brief.md").read_text(encoding="utf-8")
        [line] = [text for text in brief.splitlines() if text.startswith("- Phase 7:")]
        matches = HOOK_LABEL_PATTERN.findall(line)
        self.assertEqual(len(matches), 1)
        labels = matches[0]
        self.assertEqual([labels], HOOK_LABEL_PATTERN.findall(hook_phase_seven_section()))
        sandbox = HookSandbox(self)
        questions = hook_read_back_questions(question="Approve?", labels=labels)
        result = sandbox.run(hook_read_back(sandbox, {"Approve?": labels[0]}, questions))
        self.assertEqual(result.returncode, 0, result.stderr)
        newest = sandbox.lines()[-1]
        self.assertEqual(newest["event"], "readback.asked")
        self.assertIs(newest["approved"], True)


if __name__ == "__main__":
    unittest.main()
