import contextlib
import importlib.util
import json
import os
import pathlib
import re
import sys

RECORD_SUFFIX = ".record.json"
DECISIONS_SUFFIX = ".decisions.md"
IN_PROGRESS = "in-progress"
HEADING = "interphase run in progress: {}"
CONTINUING = "Ignore this unless this conversation is continuing that interphase run. If it is, re-read {} and {}"
WHOLE_PHASES = CONTINUING + " and {} before acting."
PARTS_OF_PHASES = CONTINUING + (
    " before acting, and only these parts of {}, each with one Read call at its offset and limit:"
)
NOTHING_ELSE = (
    "Read no other file of this plugin whole again, except one the reading table in the Rules names for a phase you "
    "have not reached yet, and never open its scripts or schemas. "
    "Open a section of another instruction file only when the phase you are in points at it."
)
PART = "- {}, {}: offset {}, limit {}"
RULES = "Rules"
AMEND = "Amend a spec"
DESIGN = "Phase 6"
WRITE = "Phase 8"
SENT_BACK_TO_DESIGN = (AMEND, WRITE)
APPROVED = re.compile(r"^- read[- ]back approved\b", re.IGNORECASE | re.MULTILINE)
INFERRED_INTENT = re.compile(r"^- I\d+ .*\(inferred\)$", re.MULTILINE)


def load_script(name):
    path = pathlib.Path(__file__).resolve().with_name(name + ".py")
    spec = importlib.util.spec_from_file_location("interphase_resume_" + name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_owned_formats():
    return load_script("owned_formats")


owned_names = load_script("owned_names")
REFUSAL = owned_names.mismatch_lead(owned_names.written_by_interphase("{}"), owned_names.H11)
UNCHECKED = "The record could not be checked against " + owned_names.schema_file(owned_names.H11) + ": {}"


def h11_errors(record):
    try:
        return "errors", tuple(load_owned_formats().errors(owned_names.H11, record))
    except Exception as error:
        return "unchecked", type(error).__name__


def is_folder(path):
    try:
        return path.is_dir()
    except (OSError, ValueError):
        return False


def spec_folders(start):
    origin = pathlib.Path(start).resolve()
    if not is_folder(origin):
        return ()
    return tuple(
        folder
        for folder in (base / "docs" / "specs" for base in (origin,) + tuple(origin.parents))
        if is_folder(folder)
    )


def slugs(spec_folder):
    try:
        names = tuple(entry.name for entry in spec_folder.iterdir())
    except OSError:
        return ()
    return tuple(sorted(
        name[:-len(RECORD_SUFFIX)]
        for name in names
        if name.endswith(RECORD_SUFFIX) and len(name) > len(RECORD_SUFFIX)
    ))


def read_file(path):
    try:
        return "text", path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return "missing", ""
    except (OSError, UnicodeDecodeError) as error:
        return "unreadable", str(error)


def parse_record(outcome):
    kind, value = outcome
    if kind != "text":
        return outcome
    try:
        record = json.loads(value)
    except ValueError as error:
        return "unreadable", str(error)
    if not isinstance(record, dict):
        return "unreadable", "not a JSON object"
    return "record", record


def in_progress(outcome):
    kind, value = outcome
    return kind == "unreadable" or (kind == "record" and value.get("status") == IN_PROGRESS)


def text_of(value):
    return "" if value is None else str(value)


def entries(value):
    return tuple(value) if isinstance(value, list) else ()


def joined(value):
    return ", ".join(text_of(item) for item in entries(value))


def criterion_line(criterion):
    reason = text_of(criterion.get("unproven"))
    return "- {} {} (seam: {}){}".format(
        text_of(criterion.get("number")),
        text_of(criterion.get("title")),
        text_of(criterion.get("seam")),
        " Unproven: " + reason if reason else "",
    )


def step_line(step):
    return "- {}: files {}; criteria {}".format(
        text_of(step.get("name")),
        joined(step.get("files")),
        joined(step.get("criteria")),
    )


def objects(value):
    return tuple(entry for entry in entries(value) if isinstance(entry, dict))


def digest_lines(outcome):
    kind, value = outcome
    if kind == "missing":
        return ("No record yet.",)
    if kind == "unreadable":
        return ("The record could not be read: " + value,)
    return (
        ("Criteria:",)
        + tuple(criterion_line(criterion) for criterion in objects(value.get("criteria")))
        + ("Steps:",)
        + tuple(step_line(step) for step in objects(value.get("steps")))
    )


def refusal_lines(record_path, messages):
    return (REFUSAL.format(record_path),) + tuple("- " + text_of(message) for message in messages)


def record_lines(record_path, outcome):
    kind, value = outcome
    if kind != "record":
        return ("Record digest ({}):".format(record_path),) + digest_lines(outcome)
    checked, found = h11_errors(value)
    if checked == "unchecked":
        return (UNCHECKED.format(found),)
    if found:
        return refusal_lines(record_path, found)
    return ("Record digest ({}):".format(record_path),) + digest_lines(outcome)


def decisions_text(outcome):
    kind, value = outcome
    if kind == "missing":
        return "No decisions file yet.\n"
    if kind == "unreadable":
        return "The decisions file could not be read: {}\n".format(value)
    return value if value == "" or value.endswith("\n") else value + "\n"


def passes_the_complete_check(record):
    try:
        found = load_script("check_record").check(json.dumps(record), complete=True)
    except Exception:
        return False
    return not any(severity == "error" for severity, _ in found)


def is_amended(record):
    return any("amendment" in step for step in objects(record.get("steps")))


def current_part(outcome, decisions):
    kind, record = outcome
    if kind != "record":
        return "Phase 1"
    if is_amended(record):
        return AMEND
    complete = passes_the_complete_check(record)
    if APPROVED.search(decisions):
        return WRITE if complete else DESIGN
    if complete:
        return WRITE if INFERRED_INTENT.search(decisions) else "Phase 7"
    if "feasibility" in record or "probes" in record:
        return DESIGN
    if any(record.get(key) for key in ("rounds", "seams", "criteria", "steps")):
        return "Phase 4"
    return "Phase 3" if "outcomes" in record else "Phase 2"


def phase_sections(text):
    lines = text.splitlines()
    starts = tuple(number for number, line in enumerate(lines, 1) if line.startswith("## "))
    ends = starts[1:] + (len(lines) + 1,)
    return tuple((lines[start - 1][3:], start, end - start) for start, end in zip(starts, ends))


def position_of(sections, part):
    return next(
        (index for index, (title, _, _) in enumerate(sections) if title == part or title.startswith(part + ":")), None
    )


def reading_parts(sections, part):
    rules = position_of(sections, RULES)
    current = position_of(sections, part)
    following = position_of(sections, DESIGN) if part in SENT_BACK_TO_DESIGN else current
    if rules is None or current is None or following is None:
        return ()
    later = tuple(section for index, section in enumerate(sections) if index >= following and index != current)
    return tuple(PART.format("now", *sections[index]) for index in (rules, current)) + tuple(
        PART.format("when you reach it", *section) for section in later
    )


def reading_lines(record_path, decisions_path, phases_path, record, decisions):
    _, phases = read_file(pathlib.Path(phases_path))
    parts = reading_parts(phase_sections(phases), current_part(record, decisions))
    if not parts:
        return (WHOLE_PHASES.format(record_path, decisions_path, phases_path),)
    return (PARTS_OF_PHASES.format(record_path, decisions_path, phases_path),) + parts + (NOTHING_ELSE,)


def block(spec_folder, slug, record, phases_path):
    record_path = spec_folder / (slug + RECORD_SUFFIX)
    decisions_path = spec_folder / (slug + DECISIONS_SUFFIX)
    decisions = decisions_text(read_file(decisions_path))
    return "".join((
        HEADING.format(slug) + "\n",
        "\n".join(reading_lines(record_path, decisions_path, phases_path, record, decisions)) + "\n",
        "\n",
        "Decisions ({}):\n".format(decisions_path),
        decisions,
        "\n",
        "\n".join(record_lines(record_path, record)),
    ))


def blocks(spec_folder, phases_path):
    records = tuple(
        (slug, parse_record(read_file(spec_folder / (slug + RECORD_SUFFIX))))
        for slug in slugs(spec_folder)
    )
    return tuple(
        block(spec_folder, slug, record, phases_path)
        for slug, record in records
        if in_progress(record)
    )


def standard_input():
    try:
        return "" if sys.stdin is None else sys.stdin.read()
    except (OSError, ValueError):
        return ""


def start_folder(stdin_text):
    try:
        payload = json.loads(stdin_text)
    except ValueError:
        return os.getcwd()
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    return cwd if isinstance(cwd, str) and cwd else os.getcwd()


def report(stdin_text):
    text = standard_input() if stdin_text is None else stdin_text
    phases_path = str(pathlib.Path(__file__).resolve().parents[1] / "core" / "phases.md")
    found = tuple(
        text_block
        for folder in spec_folders(start_folder(text))
        for text_block in blocks(folder, phases_path)
    )
    if found:
        print("\n\n".join(found))


def main(stdin_text=None):
    with contextlib.suppress(Exception):
        report(stdin_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
