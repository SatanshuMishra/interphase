import os
import pathlib
import shutil
import unittest

PLUGIN_CACHE = os.sep + os.path.join(".claude", "plugins", "cache") + os.sep


def search_path():
    return os.pathsep.join(folder for folder in os.environ.get("PATH", "").split(os.pathsep) if PLUGIN_CACHE not in folder + os.sep)


def installed():
    found = shutil.which("claude", path=search_path())
    if found is None:
        if os.environ.get("CI"):
            raise unittest.SkipTest("the real claude CLI is not installed on CI; these tests run on the release machine")
        raise AssertionError("the real claude CLI is not on PATH; install Claude Code before running the release tests")
    return pathlib.Path(found).resolve()


def linked_into(folder):
    link = pathlib.Path(folder) / "claude"
    link.symlink_to(installed())
    return link
