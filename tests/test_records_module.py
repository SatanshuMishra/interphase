import importlib.util
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "metrics_record.py"
GIT_LOCATION_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_CEILING_DIRECTORIES")


def load_module():
    spec = importlib.util.spec_from_file_location("metrics_record", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECORD = load_module()


def temporary_folder(test):
    folder = pathlib.Path(os.path.realpath(tempfile.mkdtemp()))
    test.addCleanup(shutil.rmtree, str(folder), True)
    return folder


def isolated_git_environment(test, home):
    patcher = mock.patch.dict(
        os.environ,
        {"HOME": str(home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"},
    )
    patcher.start()
    test.addCleanup(patcher.stop)
    for name in GIT_LOCATION_VARIABLES:
        os.environ.pop(name, None)


def git(folder, *arguments):
    subprocess.run(
        ("git",) + arguments,
        cwd=str(folder),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=True,
        timeout=60,
    )


def repository(base, name):
    folder = base / name
    folder.mkdir()
    git(folder, "init", "-q")
    return folder


class RepositoryNameTest(unittest.TestCase):
    def setUp(self):
        self.base = temporary_folder(self)
        home = self.base / "home"
        home.mkdir()
        isolated_git_environment(self, home)

    def test_main_checkout_is_named_by_its_folder(self):
        main = repository(self.base, "Sample-main")

        self.assertEqual(RECORD.repository_name(main), "Sample-main")

    def test_linked_worktree_is_named_by_its_main_checkout(self):
        main = repository(self.base, "Sample-main")
        git(main, "-c", "user.name=Tester", "-c", "user.email=tester@example.com", "commit", "-q", "--allow-empty", "-m", "start")
        linked = self.base / "Sample-wt"
        git(main, "worktree", "add", "-q", str(linked))
        specs = linked / "docs" / "specs"
        specs.mkdir(parents=True)

        self.assertEqual(RECORD.repository_name(linked), "Sample-main")
        self.assertEqual(RECORD.repository_name(specs), "Sample-main")

    def test_path_outside_git_has_no_name(self):
        outside = self.base / "outside"
        outside.mkdir()

        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.base)}):
            name = RECORD.repository_name(outside)

        self.assertIsNone(name)


class LoadedCopyTest(unittest.TestCase):
    def test_the_copy_the_session_loaded_records(self):
        link = temporary_folder(self) / "plugin"
        link.symlink_to(ROOT, target_is_directory=True)

        self.assertIs(RECORD.loaded_copy({"INTERPHASE_PLUGIN_ROOT": str(ROOT)}), True)
        self.assertIs(RECORD.loaded_copy({"INTERPHASE_PLUGIN_ROOT": str(link)}), True)

    def test_any_other_copy_records_nothing(self):
        other = temporary_folder(self)

        self.assertIs(RECORD.loaded_copy({}), False)
        self.assertIs(RECORD.loaded_copy({"INTERPHASE_PLUGIN_ROOT": ""}), False)
        self.assertIs(RECORD.loaded_copy({"INTERPHASE_PLUGIN_ROOT": str(other)}), False)


if __name__ == "__main__":
    unittest.main()
