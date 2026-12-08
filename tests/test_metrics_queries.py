import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "scripts" / "metrics_summary.py"
CATALOGUE = ROOT / "metrics" / "catalogue.json"
SKILL = ROOT / "skills" / "metrics" / "SKILL.md"
INHERITED_OUT = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT", "PLUGIN_METRICS_DIR", "PLUGIN_METRICS_PARENT", "AI_AGENT", "INTERPHASE_PLUGIN_ROOT")
SQL_BLOCK = re.compile(r"```sql\n(.*?)\n```", re.DOTALL)
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
QUERY_NAMES = ["runs_overview", "phase_time", "interview", "assumptions_by_intent", "checks_and_review", "spend_by_model", "amendments"]
EXPECTED_COLUMNS = {
    "runs_overview": ("run", "status", "lead_seconds", "usd"),
    "phase_time": ("phase", "seconds"),
    "interview": ("run", "rounds", "questions", "changed"),
    "assumptions_by_intent": ("intent", "count"),
    "checks_and_review": ("run", "review_issues", "check"),
    "spend_by_model": ("model", "usd"),
    "amendments": ("slug", "amendments"),
}
FIRST_RUN = "feat-a.20261020T100000Z"
SECOND_RUN = "feat-a.20261020T120000Z"
FIRST_START = datetime.datetime(2026, 10, 20, 10, 0, 0, tzinfo=datetime.timezone.utc)
SECOND_START = datetime.datetime(2026, 10, 20, 12, 0, 0, tzinfo=datetime.timezone.utc)
CHECKED = {"exit": 0, "errors": 0, "warnings": 0}
SPEC = "\n".join((
    "# A feature",
    "",
    "Pathway: feature.",
    "",
    "## 4. Decisions",
    "",
    "### Assumptions",
    "",
    "- The cache is local (relies on I1).",
    "- The owner reads it weekly (relies on I1, I2).",
    "",
    "## 5. Test seams",
    "",
))
DECISIONS = "## Intent\n\n- I1 Goal: a cache\n- I2 Why: the report is slow\n\n## Decisions\n\n- one\n- two\n"


def duckdb_command():
    chosen = os.environ.get("PLUGIN_METRICS_DUCKDB") or shutil.which("duckdb")
    if not chosen:
        raise AssertionError("DuckDB is not installed; install it with brew install duckdb")
    return chosen


def environment(base, session="s-1"):
    inherited = {key: value for key, value in os.environ.items() if key not in INHERITED_OUT}
    return dict(inherited, HOME=str(base / "home"), PLUGIN_METRICS_DIR=str(base / "store"), CLAUDE_CODE_SESSION_ID=session)


def event_folder(base):
    return base / "store" / "plugin=interphase" / "kind=event" / "repo=Sample"


def write_run(base, run, started, events):
    folder = event_folder(base)
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        dict(
            v=1,
            ts=(started + datetime.timedelta(seconds=seconds)).strftime(TIMESTAMP_FORMAT),
            plugin="interphase",
            plugin_version="0.20.0",
            kind="event",
            event=name,
            run=run,
            parent=None,
            session="s-1",
            repo="Sample",
            **fields
        )
        for seconds, name, fields in events
    ]
    (folder / (run + ".jsonl")).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


def assistant(message_id, moment, text="ok"):
    return {
        "type": "assistant",
        "uuid": "u-" + message_id,
        "timestamp": moment.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "message": {
            "id": message_id,
            "model": "claude-opus-5-5",
            "role": "assistant",
            "content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": 1000, "output_tokens": 2000, "cache_read_input_tokens": 0},
        },
    }


def write_transcript(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")


def write_transcripts(base):
    folder = base / "home" / ".claude" / "projects" / "-tmp-Sample"
    write_transcript(folder / "s-1.jsonl", [
        assistant("msg-first", FIRST_START + datetime.timedelta(seconds=30)),
        assistant("msg-second", SECOND_START + datetime.timedelta(seconds=30)),
    ])
    write_transcript(folder / "s-1" / "subagents" / "agent-r1.jsonl", [
        assistant("msg-review", FIRST_START + datetime.timedelta(seconds=700), '- Section 4: a\n{"approved": false, "issues": 1}'),
    ])


def git_init(base, repo):
    subprocess.run(
        ["git", "init", "-q"],
        cwd=str(repo),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        env=dict(environment(base), GIT_CONFIG_NOSYSTEM="1"),
        check=True,
        timeout=60,
    )


def build_store(test):
    base = pathlib.Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, str(base), True)
    repo = base / "Sample"
    specs = repo / "docs" / "specs"
    specs.mkdir(parents=True)
    (base / "home").mkdir()
    git_init(base, repo)
    record = {
        "status": "handed-off",
        "seams": [{"name": "a"}],
        "criteria": [{"number": "5.1", "tests": [{"name": "t"}]}],
        "steps": [{"name": "s", "msp": "a", "assumptions": ["x (relies on I1)"]}, {"name": "fix", "amendment": 1}],
        "rounds": [{"kind": "intent", "questions": 4, "changed": 1}, {"kind": "frontier", "questions": 3, "changed": 0}],
    }
    (specs / "feat-a.record.json").write_text(json.dumps(record), encoding="utf-8")
    (specs / "feat-a.md").write_text(SPEC, encoding="utf-8")
    (specs / "feat-a.decisions.md").write_text(DECISIONS, encoding="utf-8")
    write_run(base, FIRST_RUN, FIRST_START, [
        (0, "run.start", {"slug": "feat-a", "amends": None, "amending": False}),
        (60, "round.recorded", dict(CHECKED, errors=0, warnings=1, seams=1, criteria=1, steps=1, rounds=2)),
        (120, "steps.checked", CHECKED),
        (300, "readback.asked", {"approved": True, "matched": "session"}),
        (360, "spec.rendered", {"exit": 0, "amendment": None}),
        (420, "spec.checked", CHECKED),
        (480, "items.checked", dict(CHECKED, amendment=False)),
        (540, "agent.dispatched", {"agent": "interphase:spec-reviewer", "agent_id": "r1", "matched": "session"}),
        (900, "run.handoff", {"exit": 0, "errors": 0, "clean": True}),
    ])
    write_run(base, SECOND_RUN, SECOND_START, [
        (0, "run.start", {"slug": "feat-a", "amends": FIRST_RUN, "amending": True}),
        (60, "spec.rendered", {"exit": 0, "amendment": 1}),
        (120, "items.checked", dict(CHECKED, amendment=True)),
        (180, "run.handoff", {"exit": 0, "errors": 0, "clean": True}),
    ])
    write_transcripts(base)
    for run in (FIRST_RUN, SECOND_RUN):
        result = subprocess.run(
            [sys.executable, str(SUMMARY), "--repo", str(repo), "--slug", "feat-a", "--run", run],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            env=environment(base),
            timeout=60,
        )
        test.assertEqual(result.returncode, 0, result.stderr)
    return base / "store"


def views(store):
    block = SQL_BLOCK.search(SKILL.read_text(encoding="utf-8")).group(1)
    return block.replace("<store>", str(store))


def run_query(test, duckdb, store, sql):
    result = subprocess.run(
        [duckdb, "-json"],
        input=views(store) + "\n" + sql.rstrip().rstrip(";") + ";\n",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env={key: value for key, value in os.environ.items() if key not in INHERITED_OUT},
        timeout=60,
    )
    test.assertEqual(result.returncode, 0, result.stderr)
    return json.loads(result.stdout) if result.stdout.strip() else []


class MetricsQueriesTest(unittest.TestCase):
    def test_named_queries_run(self):
        duckdb = duckdb_command()
        store = build_store(self)
        with open(CATALOGUE, encoding="utf-8") as handle:
            queries = json.load(handle)["queries"]
        for query in queries:
            with self.subTest(query=query["name"]):
                rows = run_query(self, duckdb, store, query["sql"])
                self.assertGreaterEqual(len(rows), 1)
                for column in EXPECTED_COLUMNS[query["name"]]:
                    self.assertIn(column, rows[0])
        amendments = run_query(self, duckdb, store, [query for query in queries if query["name"] == "amendments"][0]["sql"])
        self.assertEqual([(row["slug"], row["amendments"]) for row in amendments], [("feat-a", 1)])

    def test_query_names(self):
        with open(CATALOGUE, encoding="utf-8") as handle:
            queries = json.load(handle)["queries"]
        self.assertEqual([query["name"] for query in queries], QUERY_NAMES)


if __name__ == "__main__":
    unittest.main()
