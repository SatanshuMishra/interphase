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
SESSION_ENV = SCRIPTS / "session_env.py"
TEMPLATE = CHECKOUT / "core" / "templates" / "spec-feature.md"
MANIFEST = CHECKOUT / "hooks" / "hooks.json"
ENVIRONMENT_FILE = "CLAUDE_ENV_FILE"
ROOT_VARIABLE = "INTERPHASE_PLUGIN_ROOT"
EXPORT_PREFIX = "export " + ROOT_VARIABLE + "="
OTHER_LINE = "export OTHER=1"
READ_BACK = '. "$1"; printf %s "$' + ROOT_VARIABLE + '"'
REMOVED_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "PLUGIN_METRICS_PARENT", ROOT_VARIABLE, ENVIRONMENT_FILE)
GIT_LOCATION_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_CEILING_DIRECTORIES")
SESSION = "s-1"
SESSION_ENV_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_env.py"'
RESUME_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/resume_context.py"'
METRICS_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/metrics_hook.py"'
PROCESS_LIMIT = 120
SUMMARY_LIMIT = 30
POLL_INTERVAL = 0.05


def without(environ, names):
    return {name: value for name, value in environ.items() if name not in names}


def wait_until(condition, limit):
    deadline = time.monotonic() + limit
    while not condition():
        if time.monotonic() >= deadline:
            return False
        time.sleep(POLL_INTERVAL)
    return True


def run(arguments, folder, environ):
    return subprocess.run(
        arguments,
        cwd=str(folder),
        env=environ,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        timeout=PROCESS_LIMIT,
    )


class TemporaryFolders(unittest.TestCase):
    def setUp(self):
        self.base = pathlib.Path(os.path.realpath(tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, str(self.base), True)
        home = self.base / "home"
        home.mkdir()
        self.store = self.base / "store"
        self.environ = dict(
            without(os.environ, REMOVED_VARIABLES + GIT_LOCATION_VARIABLES),
            HOME=str(home),
            PLUGIN_METRICS_DIR=str(self.store),
        )

    def folder(self, name):
        made = self.base / name
        made.mkdir(parents=True)
        return made

    def session_env(self, environment_file, script=SESSION_ENV, folder=None):
        environ = dict(self.environ, **{ENVIRONMENT_FILE: str(environment_file)})
        return run((sys.executable, str(script)), folder or self.base, environ)

    def read_back(self, environment_file):
        finished = run(("sh", "-c", READ_BACK, "sh", str(environment_file)), self.base, self.environ)
        self.assertEqual(finished.returncode, 0, finished.stderr)
        return finished.stdout


class SessionEnvTest(TemporaryFolders):
    def test_export_line_names_the_plugin_folder_once(self):
        environment_file = self.folder("session") / "env.sh"
        environment_file.write_text(OTHER_LINE + "\n", encoding="utf-8")

        first = self.session_env(environment_file)
        second = self.session_env(environment_file)

        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        lines = environment_file.read_text(encoding="utf-8").splitlines()
        self.assertIn(OTHER_LINE, lines)
        self.assertEqual(sum(1 for line in lines if line.startswith(EXPORT_PREFIX)), 1, lines)
        self.assertEqual(self.read_back(environment_file), str(CHECKOUT))

    def test_quoted_path_reads_back_unchanged(self):
        plugin = self.base / "my plug'in"
        shutil.copytree(str(SCRIPTS), str(plugin / "scripts"))
        environment_file = self.folder("session") / "env.sh"
        environment_file.write_text("", encoding="utf-8")

        finished = self.session_env(environment_file, script=plugin / "scripts" / "session_env.py")

        self.assertEqual(finished.returncode, 0, finished.stderr)
        self.assertEqual(self.read_back(environment_file), os.path.realpath(str(plugin)))

    def test_no_environment_file_writes_nothing(self):
        working = self.folder("working")

        unset = run((sys.executable, str(SESSION_ENV)), working, self.environ)
        empty = self.session_env("", folder=working)

        for finished in (unset, empty):
            with self.subTest(args=finished.args):
                self.assertEqual(finished.returncode, 0, finished.stderr)
                self.assertEqual(finished.stdout, "")
        self.assertEqual(os.listdir(str(working)), [])


class ManifestTest(unittest.TestCase):
    def test_manifest_registers_the_export_and_drops_bash(self):
        hooks = json.loads(MANIFEST.read_text(encoding="utf-8"))["hooks"]

        session_start = hooks["SessionStart"]
        unmatched = [entry for entry in session_start if "matcher" not in entry]
        self.assertEqual(unmatched, [{"hooks": [{"type": "command", "command": SESSION_ENV_COMMAND, "timeout": 10}]}])
        resume = [{"type": "command", "command": RESUME_COMMAND, "timeout": 10}]
        for matcher in ("compact", "clear"):
            with self.subTest(matcher=matcher):
                self.assertIn({"matcher": matcher, "hooks": resume}, session_start)
        self.assertEqual(
            hooks["PostToolUse"],
            [{
                "matcher": "^(Agent|Task|AskUserQuestion)$",
                "hooks": [{"type": "command", "command": METRICS_COMMAND, "timeout": 10}],
            }],
        )
        self.assertNotIn("PostToolUseFailure", hooks)


class LoadedCopyCrossingTest(TemporaryFolders):
    def setUp(self):
        super().setUp()
        self.addCleanup(self.wait_for_summaries)
        self.sample = self.folder("Sample")
        self.environ = dict(
            self.environ,
            CLAUDE_CODE_SESSION_ID=SESSION,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
        )
        for arguments in (
            ("init", "-q"),
            ("config", "user.name", "Tester"),
            ("config", "user.email", "tester@example.com"),
            ("commit", "-q", "--allow-empty", "-m", "start"),
        ):
            finished = run(("git",) + arguments, self.sample, self.environ)
            self.assertEqual(finished.returncode, 0, finished.stderr)
        (self.sample / "docs" / "specs").mkdir(parents=True)
        self.events = self.store / "plugin=interphase" / "kind=event" / "repo=Sample"
        self.summaries = self.store / "plugin=interphase" / "kind=summary" / "repo=Sample"

    def run_files(self):
        if not self.events.is_dir():
            return ()
        return tuple(sorted(path for path in self.events.iterdir() if path.name.startswith("feat-a.")))

    def summaries_written(self):
        runs = tuple(path.name[:-len(".jsonl")] for path in self.run_files())
        return all((self.summaries / (name + ".json")).exists() for name in runs)

    def wait_for_summaries(self):
        wait_until(self.summaries_written, SUMMARY_LIMIT)

    def test_sourced_file_makes_the_scripts_record(self):
        environment_file = self.folder("session") / "env.sh"
        environment_file.write_text("", encoding="utf-8")
        written = self.session_env(environment_file)
        self.assertEqual(written.returncode, 0, written.stderr)
        (self.sample / "docs" / "specs" / "feat-a.md").write_text("Pathway: feature.", encoding="utf-8")
        python = shlex.quote(sys.executable)
        command = "; ".join((
            ". " + shlex.quote(str(environment_file)),
            " ".join((
                python, shlex.quote(str(SCRIPTS / "tree_guard.py")),
                "snapshot --repo . --owned docs/specs/feat-a. --out docs/specs/feat-a.guard.json",
            )),
            " ".join((
                python, shlex.quote(str(SCRIPTS / "check_spec.py")),
                "--template", shlex.quote(str(TEMPLATE)), "docs/specs/feat-a.md",
            )),
        ))

        run(("sh", "-c", command), self.sample, self.environ)

        files = self.run_files()
        self.assertEqual(len(files), 1, files)
        lines = tuple(json.loads(line) for line in files[0].read_text(encoding="utf-8").splitlines())
        self.assertEqual(tuple(line["event"] for line in lines), ("run.start", "spec.checked"))
        self.assertEqual(lines[1]["exit"], 1)


if __name__ == "__main__":
    unittest.main()
