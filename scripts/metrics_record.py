import datetime
import importlib.util
import os
import pathlib
import re
import subprocess
import sys

PLUGIN = "interphase"
SCRIPTS = pathlib.Path(__file__).resolve().parent
PLUGIN_FOLDER = SCRIPTS.parent
ROOT_VARIABLE = "INTERPHASE_PLUGIN_ROOT"
RUN_FILE = re.compile(r"(.+)\.([0-9]{8}T[0-9]{6}Z)\.jsonl")
SPEC_FOLDER = ("docs", "specs")
GIT_FOLDER_SUFFIX = ".git"
HANDED_OFF = "handed-off"
HANDOFF = "run.handoff"
START = "run.start"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FILES = load_script("metrics_files")
WRITER = load_script("metrics_writer")


def git_output(path, arguments):
    try:
        finished = subprocess.run(
            ("git",) + arguments,
            cwd=str(path),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except (OSError, ValueError, TypeError):
        return None
    text = os.fsdecode(finished.stdout).rstrip("\n")
    return text if finished.returncode == 0 and text else None


def work_tree(path):
    top = git_output(path, ("rev-parse", "--show-toplevel"))
    return None if top is None else pathlib.Path(top)


def repository_name(path):
    common = git_output(path, ("rev-parse", "--path-format=absolute", "--git-common-dir"))
    if common is None:
        return None
    folder = pathlib.PurePath(common)
    if folder.name.endswith(GIT_FOLDER_SUFFIX):
        return folder.parent.name or None
    tree = work_tree(path)
    return None if tree is None else tree.name or None


def loaded_copy(environ):
    named = environ.get(ROOT_VARIABLE)
    if not isinstance(named, str) or not named:
        return False
    return os.path.realpath(named) == os.path.realpath(str(PLUGIN_FOLDER))


def slug_of(path):
    if not path:
        return None
    parts = pathlib.PurePosixPath(path)
    if parts.parent.parts[-2:] != SPEC_FOLDER:
        return None
    slug = parts.name.split(".", 1)[0]
    return slug if slug and "." in parts.name else None


def event_folder(environ, repository):
    return pathlib.Path(WRITER.event_path(WRITER.store_root(environ), PLUGIN, repository, "x")).parent


def runs(environ, repository):
    if not isinstance(repository, str) or not repository:
        return ()
    try:
        names = tuple(entry.name for entry in event_folder(environ, repository).iterdir())
    except OSError:
        return ()
    matches = tuple(RUN_FILE.fullmatch(name) for name in names)
    return tuple(sorted(
        ((found.group(2), found.group(1), found.group(0)[:-len(".jsonl")]) for found in matches if found),
        reverse=True,
    ))


def newest_run(environ, repository, slug):
    return next((run for _, run_slug, run in runs(environ, repository) if run_slug == slug), None)


def run_events(environ, repository, run):
    if not isinstance(repository, str) or not repository:
        return ()
    return FILES.json_lines(event_folder(environ, repository) / (run + ".jsonl"))


def open_run(environ, repository, session):
    def belongs(lines):
        return bool(lines) and lines[-1].get("session") == session and not any(line.get("event") == HANDOFF for line in lines)
    return next(
        ((slug, run) for _, slug, run in runs(environ, repository) if belongs(run_events(environ, repository, run))),
        None,
    )


def handed_off(tree, slug):
    root = pathlib.Path(tree)
    record_path = root / SPEC_FOLDER[0] / SPEC_FOLDER[1] / (slug + ".record.json")
    record = FILES.json_text(FILES.repository_text(root, record_path))
    return isinstance(record, dict) and record.get("status") == HANDED_OFF


def catalogue():
    return FILES.read_json(PLUGIN_FOLDER / "metrics" / "catalogue.json")


def start_summary(environ, tree, slug, run):
    try:
        subprocess.Popen(
            [sys.executable, str(SCRIPTS / "metrics_summary.py"), "--repo", str(tree), "--slug", slug, "--run", run],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=dict(environ),
        )
    except OSError:
        return


def record(environ, tree, slug, run, event, fields):
    repository = repository_name(tree)
    version = FILES.plugin_version(PLUGIN_FOLDER)
    described = catalogue()
    warnings = tuple(
        warning
        for warning in (
            WRITER.append_event(PLUGIN, version, repository, run, event, fields, environ=environ),
            WRITER.write_catalogue(PLUGIN, described, environ=environ) if described is not None else None,
        )
        if warning is not None
    )
    for warning in warnings:
        sys.stderr.write(warning + "\n")
    if not warnings:
        start_summary(environ, tree, slug, run)


def start_run(environ, tree, slug):
    if not loaded_copy(environ):
        return
    amending = handed_off(tree, slug)
    amends = newest_run(environ, repository_name(tree), slug) if amending else None
    moment = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    fields = {"slug": slug, "amends": amends, "amending": amending}
    record(environ, tree, slug, WRITER.run_id(slug, moment), START, fields)


def record_event(environ, tree, slug, event, fields):
    if not loaded_copy(environ):
        return
    run = newest_run(environ, repository_name(tree), slug)
    if run is None:
        return
    record(environ, tree, slug, run, event, fields)
