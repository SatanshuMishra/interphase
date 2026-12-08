import os
import pathlib
import shlex
import sys

ENVIRONMENT_FILE = "CLAUDE_ENV_FILE"
ROOT_VARIABLE = "INTERPHASE_PLUGIN_ROOT"
EXPORT_PREFIX = "export " + ROOT_VARIABLE + "="
PLUGIN_FOLDER = pathlib.Path(os.path.realpath(__file__)).parent.parent


def export_line(folder):
    return EXPORT_PREFIX + shlex.quote(str(folder))


def kept_lines(text):
    return tuple(line for line in text.splitlines() if not line.startswith(EXPORT_PREFIX))


def rewritten(text, folder):
    return "".join(line + "\n" for line in kept_lines(text) + (export_line(folder),))


def read_existing(path):
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def write_environment(path, folder):
    path.write_text(rewritten(read_existing(path), folder), encoding="utf-8")


def main(environ, stderr):
    named = environ.get(ENVIRONMENT_FILE, "")
    if not named:
        return 0
    try:
        write_environment(pathlib.Path(named), PLUGIN_FOLDER)
    except (OSError, UnicodeError) as error:
        stderr.write("interphase session_env: could not write the environment file: " + type(error).__name__ + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(os.environ, sys.stderr))
