import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

CHECKOUT = pathlib.Path(os.path.realpath(pathlib.Path(__file__).resolve().parents[1]))
SCRIPTS = CHECKOUT / "scripts"
TEMPLATE = CHECKOUT / "core" / "templates" / "spec-feature.md"
REMOVED_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "PLUGIN_METRICS_PARENT", "INTERPHASE_PLUGIN_ROOT")
GIT_LOCATION_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_CEILING_DIRECTORIES")
ROOT_VARIABLE = "INTERPHASE_PLUGIN_ROOT"
SESSION = "s-1"
SNAPSHOT = ("snapshot", "--repo", ".", "--owned", "docs/specs/feat-a.", "--out", "docs/specs/feat-a.guard.json")
SPEC_CHECK = ("--template", str(TEMPLATE), "docs/specs/feat-a.md")
FEATURE_TEXT = "Pathway: feature."
PROCESS_LIMIT = 120
SUMMARY_LIMIT = 30
POLL_INTERVAL = 0.05


def wait_until(condition, limit):
    deadline = time.monotonic() + limit
    while not condition():
        if time.monotonic() >= deadline:
            return False
        time.sleep(POLL_INTERVAL)
    return True


def lines_starting(text, prefix):
    return sum(1 for line in text.splitlines() if line.startswith(prefix))


def without(environ, names):
    return {name: value for name, value in environ.items() if name not in names}


class ScriptSandbox(unittest.TestCase):
    def setUp(self):
        self.base = pathlib.Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, str(self.base), True)
        self.addCleanup(self.wait_for_summaries)
        home = self.base / "home"
        home.mkdir()
        self.store = self.base / "store"
        self.sample = self.base / "Sample"
        self.sample.mkdir()
        made = without(os.environ, REMOVED_VARIABLES + GIT_LOCATION_VARIABLES)
        self.environ = dict(
            made,
            HOME=str(home),
            PLUGIN_METRICS_DIR=str(self.store),
            CLAUDE_CODE_SESSION_ID=SESSION,
            INTERPHASE_PLUGIN_ROOT=str(CHECKOUT),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
        )
        self.git("init", "-q")
        self.git("config", "user.name", "Tester")
        self.git("config", "user.email", "tester@example.com")
        self.git("commit", "-q", "--allow-empty", "-m", "start")
        (self.sample / "docs" / "specs").mkdir(parents=True)
        self.events = self.store / "plugin=interphase" / "kind=event" / "repo=Sample"
        self.summaries = self.store / "plugin=interphase" / "kind=summary" / "repo=Sample"

    def git(self, *arguments, folder=None):
        subprocess.run(
            ("git",) + arguments,
            cwd=str(folder or self.sample),
            env=self.environ,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=True,
            timeout=PROCESS_LIMIT,
        )

    def run_script(self, name, *arguments, folder=None, environ=None):
        return subprocess.run(
            (sys.executable, str(SCRIPTS / (name + ".py"))) + arguments,
            cwd=str(folder or self.sample),
            env=self.environ if environ is None else environ,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=PROCESS_LIMIT,
        )

    def write_spec_file(self, name, text, folder=None):
        path = (folder or self.sample) / "docs" / "specs" / name
        path.write_text(text, encoding="utf-8")
        return path

    def snapshot(self, folder=None, environ=None):
        finished = self.run_script("tree_guard", *SNAPSHOT, folder=folder, environ=environ)
        self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
        return finished

    def run_files(self, slug="feat-a"):
        if not self.events.is_dir():
            return ()
        return tuple(sorted(path for path in self.events.iterdir() if path.name.startswith(slug + ".")))

    def only_run_file(self):
        files = self.run_files()
        self.assertEqual(len(files), 1, files)
        return files[0]

    def run_lines(self, path):
        return tuple(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())

    def later_events(self):
        lines = self.run_lines(self.only_run_file())
        self.assertEqual(lines[0]["event"], "run.start")
        return lines[1:]

    def summaries_written(self):
        runs = tuple(path.name[:-len(".jsonl")] for path in self.run_files(""))
        return all((self.summaries / (run + ".json")).exists() for run in runs)

    def wait_for_summaries(self):
        wait_until(self.summaries_written, SUMMARY_LIMIT)


class SnapshotTest(ScriptSandbox):
    def test_snapshot_starts_a_run(self):
        self.snapshot()

        files = tuple(self.events.iterdir())
        self.assertEqual(len(files), 1, files)
        self.assertRegex(files[0].name, r"^feat-a\.[0-9]{8}T[0-9]{6}Z\.jsonl$")
        lines = self.run_lines(files[0])
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["event"], "run.start")
        self.assertEqual(lines[0]["session"], SESSION)
        self.assertEqual(lines[0]["repo"], "Sample")
        self.assertEqual(lines[0]["slug"], "feat-a")
        self.assertIs(lines[0]["amending"], False)
        self.assertIsNone(lines[0]["amends"])
        run = files[0].name[:-len(".jsonl")]
        self.assertTrue(
            wait_until(lambda: (self.summaries / (run + ".json")).exists(), SUMMARY_LIMIT),
            "no summary for " + run,
        )

    def test_snapshot_of_a_handed_off_spec_amends_the_earlier_run(self):
        self.snapshot()
        older = self.only_run_file()
        self.write_spec_file(
            "feat-a.record.json",
            json.dumps({"seams": [], "criteria": [], "steps": [], "status": "handed-off"}),
        )
        next_second = int(time.time()) + 1
        self.assertTrue(wait_until(lambda: time.time() >= next_second, 2))

        self.snapshot()

        files = self.run_files()
        self.assertEqual(len(files), 2, files)
        newer = next(path for path in files if path != older)
        start = self.run_lines(newer)[0]
        self.assertEqual(start["event"], "run.start")
        self.assertIs(start["amending"], True)
        self.assertEqual(start["amends"], older.name[:-len(".jsonl")])

    def test_failed_snapshot_starts_no_run(self):
        elsewhere = self.base / "not-a-repository"
        elsewhere.mkdir()
        arguments = ("snapshot", "--repo", str(elsewhere), "--owned", "docs/specs/feat-a.", "--out", "docs/specs/feat-a.guard.json")

        finished = self.run_script("tree_guard", *arguments)

        self.assertNotEqual(finished.returncode, 0)
        event_files = tuple(self.store.rglob("*.jsonl")) if self.store.exists() else ()
        self.assertEqual(event_files, ())

    def test_worktree_run_is_filed_under_the_main_checkout(self):
        linked = self.base / "Sample-wt"
        self.git("worktree", "add", "-q", str(linked))
        (linked / "docs" / "specs").mkdir(parents=True)

        self.snapshot(folder=linked)
        self.write_spec_file("feat-a.md", FEATURE_TEXT, folder=linked)
        self.run_script("check_spec", *SPEC_CHECK, folder=linked)

        lines = self.run_lines(self.only_run_file())
        self.assertEqual(tuple(line["event"] for line in lines), ("run.start", "spec.checked"))
        self.wait_for_summaries()
        self.assertEqual(tuple(self.store.rglob("repo=Sample-wt")), ())


class OutcomeTest(ScriptSandbox):
    def test_piped_check_records_its_own_exit(self):
        self.snapshot()
        self.write_spec_file("feat-a.md", FEATURE_TEXT)
        command = " ".join(
            shlex.quote(part) for part in (sys.executable, str(SCRIPTS / "check_spec.py")) + SPEC_CHECK
        ) + " | tail -n 1"

        piped = subprocess.run(
            ("sh", "-c", command),
            cwd=str(self.sample),
            env=self.environ,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=PROCESS_LIMIT,
        )
        last = self.later_events()[-1]
        direct = self.run_script("check_spec", *SPEC_CHECK)

        self.assertEqual(piped.returncode, 0)
        self.assertEqual(direct.returncode, 1)
        self.assertEqual(last["event"], "spec.checked")
        self.assertEqual(last["exit"], 1)
        self.assertEqual(last["errors"], lines_starting(direct.stdout, "error:"))
        self.assertEqual(last["warnings"], lines_starting(direct.stdout, "warning:"))

    def test_record_check_records_counts_and_complete_check(self):
        self.snapshot()
        record = {
            "seams": [{"name": "a"}, {"name": "b"}],
            "criteria": [{"number": "5.1"}],
            "steps": [],
            "rounds": [{"kind": "intent", "questions": 3, "changed": 0}],
            "status": "in-progress",
        }
        self.write_spec_file("feat-a.record.json", json.dumps(record))

        first = self.run_script("check_record", "docs/specs/feat-a.record.json")
        second = self.run_script("check_record", "--complete", "docs/specs/feat-a.record.json")

        recorded, complete = self.later_events()
        self.assertEqual(recorded["event"], "round.recorded")
        self.assertEqual(recorded["exit"], first.returncode)
        self.assertEqual(
            (recorded["seams"], recorded["criteria"], recorded["steps"], recorded["rounds"]),
            (2, 1, 0, 1),
        )
        self.assertEqual(recorded["errors"], lines_starting(first.stdout, "error:"))
        self.assertEqual(recorded["warnings"], lines_starting(first.stdout, "warning:"))
        self.assertEqual(complete["event"], "steps.checked")
        self.assertEqual(complete["exit"], second.returncode)
        self.assertEqual(complete["errors"], lines_starting(second.stdout, "error:"))
        self.assertEqual(complete["warnings"], lines_starting(second.stdout, "warning:"))

    def test_render_and_items_record_amendment_and_exit(self):
        self.snapshot()
        self.write_spec_file("feat-a.record.json", "{}")
        self.write_spec_file("feat-a.md", FEATURE_TEXT)
        self.write_spec_file("feat-a.amend-2.items.json", "[]")

        rendered = self.run_script(
            "render_record",
            "--record", "docs/specs/feat-a.record.json",
            "--spec", "docs/specs/feat-a.md",
            "--items", "docs/specs/feat-a.amend-2.items.json",
            "--amendment", "2",
        )
        items = self.run_script("check_items", "--amendment", "docs/specs/feat-a.amend-2.items.json")

        spec_event, items_event = self.later_events()
        self.assertEqual(rendered.returncode, 1)
        self.assertEqual(spec_event["event"], "spec.rendered")
        self.assertEqual(spec_event["exit"], 1)
        self.assertEqual(spec_event["amendment"], 2)
        self.assertEqual(items_event["event"], "items.checked")
        self.assertEqual(items_event["exit"], items.returncode)
        self.assertEqual(items_event["errors"], lines_starting(items.stdout, "error:"))
        self.assertEqual(items_event["warnings"], lines_starting(items.stdout, "warning:"))
        self.assertIs(items_event["amendment"], True)

    def test_verify_records_handoff_with_and_without_a_difference(self):
        (self.sample / "README.md").write_text("first\n", encoding="utf-8")
        self.git("add", "README.md")
        self.git("commit", "-q", "-m", "readme")
        self.snapshot()
        verify = ("verify", "--repo", ".", "--snapshot", "docs/specs/feat-a.guard.json")

        (self.sample / "README.md").write_text("changed\n", encoding="utf-8")
        differing = self.run_script("tree_guard", *verify)
        self.git("checkout", "--", "README.md")
        matching = self.run_script("tree_guard", *verify)

        first, second = self.later_events()
        self.assertEqual(differing.returncode, 1, differing.stdout)
        self.assertEqual(matching.returncode, 0, matching.stdout)
        self.assertEqual(first["event"], "run.handoff")
        self.assertEqual(first["exit"], 1)
        self.assertGreaterEqual(first["errors"], 1)
        self.assertEqual(first["errors"], lines_starting(differing.stdout, "error:"))
        self.assertIs(first["clean"], False)
        self.assertEqual(second["event"], "run.handoff")
        self.assertEqual(second["exit"], 0)
        self.assertEqual(second["errors"], 0)
        self.assertIs(second["clean"], True)

    def test_check_that_cannot_run_records_null_counts(self):
        self.snapshot()

        finished = self.run_script("check_spec", *SPEC_CHECK)

        last = self.later_events()[-1]
        self.assertEqual(finished.returncode, 2)
        self.assertEqual(last["event"], "spec.checked")
        self.assertEqual(last["exit"], 2)
        self.assertIsNone(last["errors"])
        self.assertIsNone(last["warnings"])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "file modes do not stop the root user")
    def test_unwritable_store_leaves_exit_and_output_unchanged(self):
        self.write_spec_file("feat-a.md", FEATURE_TEXT)
        unloaded = self.run_script("check_spec", *SPEC_CHECK, environ=without(self.environ, (ROOT_VARIABLE,)))
        self.snapshot()
        run_file = self.only_run_file()
        os.chmod(str(run_file), 0o444)
        self.addCleanup(os.chmod, str(run_file), 0o600)

        loaded = self.run_script("check_spec", *SPEC_CHECK)

        self.assertEqual(unloaded.returncode, 1)
        self.assertEqual(loaded.returncode, 1)
        self.assertEqual(loaded.stdout, unloaded.stdout)
        self.assertTrue(
            any(line.startswith("metrics not written: ") for line in loaded.stderr.splitlines()),
            loaded.stderr,
        )
        self.assertEqual(tuple(line["event"] for line in self.run_lines(run_file)), ("run.start",))


class OutsideLoadedCopyTest(ScriptSandbox):
    def test_snapshot_outside_the_loaded_copy_starts_no_run(self):
        other_copy = self.base / "other-copy"
        other_copy.mkdir()

        self.snapshot(environ=without(self.environ, (ROOT_VARIABLE,)))
        store_after_unset_root = self.store.exists()
        self.snapshot(environ=dict(self.environ, INTERPHASE_PLUGIN_ROOT=str(other_copy)))
        store_after_other_root = self.store.exists()
        self.snapshot()

        self.assertIs(store_after_unset_root, False)
        self.assertIs(store_after_other_root, False)
        self.assertEqual(len(self.run_files()), 1)

    def test_check_of_a_slug_without_a_run_records_nothing(self):
        self.snapshot()
        self.write_spec_file("feat-b.md", FEATURE_TEXT)

        self.run_script("check_spec", "--template", str(TEMPLATE), "docs/specs/feat-b.md")

        names = tuple(path.name for path in self.events.iterdir())
        self.assertEqual(len(names), 1, names)
        self.assertTrue(names[0].startswith("feat-a."))
        self.assertEqual(tuple(line["event"] for line in self.run_lines(self.events / names[0])), ("run.start",))
        self.assertFalse(any(name.startswith("feat-b") for name in names))


if __name__ == "__main__":
    unittest.main()
