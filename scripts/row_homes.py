import hashlib
import importlib.util
import json
import pathlib
import re

RECORD_SUFFIX = ".record.json"
HOMES_SUFFIX = ".homes.json"
HOME = "home"
HOMES = "homes"
NEW = "new"
MERGE = "merge"
DISTINCT = "distinct"
DECLARATIONS = (NEW, MERGE, DISTINCT)
MERGE_KEYS = frozenset(("into", "tests"))
EXISTING_TEST = "a row of an existing test"
NEW_TEST = "a new test in an existing file"
NEW_FILE = "a new test file"
PLACES = (EXISTING_TEST, NEW_TEST, NEW_FILE)
SHARED_OUTCOME = "assert the same outcome through the same interface"
LAST_PART_RE = re.compile(r"\.|::")
NOT_AN_ARRAY = "is not a JSON array"
WRONG_KEYS = "an entry is not an object with exactly file and one of new, merge and distinct"
WRONG_FILE = "an entry has a file that is not a repository-relative path"
WRONG_REASON = "%s has %s that is not a non-empty text"
WRONG_MERGE = (
    "%s has merge that is not a non-empty list of objects with exactly into, a test name, "
    "and tests, a list of test names"
)
SHORT_MERGE = "%s merges fewer than two tests into %s"


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_items = load_sibling("check_items")


def homes_path(record_path):
    path = pathlib.Path(record_path)
    stem = path.name[: -len(RECORD_SUFFIX)] if path.name.endswith(RECORD_SUFFIX) else path.stem
    return path.with_name(stem + HOMES_SUFFIX)


def read_homes(record_path):
    try:
        return homes_path(record_path).read_bytes()
    except FileNotFoundError:
        return None


def digest_detail(data):
    return "sha256 " + hashlib.sha256(data).hexdigest()


def parsed(data):
    try:
        value = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    return tuple(value) if isinstance(value, list) else None


def is_reason(value):
    return check_items.is_text(value) and value.strip() != ""


def is_merge(value):
    return (
        isinstance(value, dict)
        and frozenset(value) == MERGE_KEYS
        and is_reason(value["into"])
        and isinstance(value["tests"], list)
        and all(is_reason(name) for name in value["tests"])
    )


def declaration(entry):
    return next(key for key in DECLARATIONS if key in entry)


def merge_faults(entry):
    merges = entry[MERGE]
    if not (isinstance(merges, list) and merges and all(is_merge(merge) for merge in merges)):
        return (WRONG_MERGE % entry["file"],)
    return tuple(
        SHORT_MERGE % (entry["file"], merge["into"]) for merge in merges if len(frozenset(merge["tests"])) < 2
    )


def entry_faults(entry):
    if (
        not isinstance(entry, dict)
        or not check_items.is_unicode(entry)
        or len(entry) != 2
        or "file" not in entry
        or not any(key in entry for key in DECLARATIONS)
    ):
        return (WRONG_KEYS,)
    if not check_items.is_text(entry["file"]) or check_items.bad_path(entry["file"]):
        return (WRONG_FILE,)
    kind = declaration(entry)
    if kind == MERGE:
        return merge_faults(entry)
    return () if is_reason(entry[kind]) else (WRONG_REASON % (entry["file"], kind),)


def sound_entries(data):
    entries = (parsed(data) if data is not None else None) or ()
    return tuple(entry for entry in entries if not entry_faults(entry))


def same_file(path, other):
    return check_items.path_key(path) == check_items.path_key(other)


def entry_for(path, entries):
    return next((entry for entry in entries if same_file(entry["file"], path)), None)


def merges_of(path, entries):
    entry = entry_for(path, entries)
    return tuple(entry[MERGE]) if entry is not None and MERGE in entry else ()


def name_forms(name):
    last = LAST_PART_RE.split(name)[-1]
    return (name, last) if last.strip() and not any(part.isspace() for part in name) else (name,)


def same_test(name, other):
    return name in name_forms(other) or other in name_forms(name)


def row_subject(row):
    return "%s::%s" % (row["file"], row["name"])


def place_in(detail):
    return next((place for place in PLACES if detail.startswith(place)), None)


def feasibility_results(record):
    return tuple(record.get("feasibility", {}).get("results", ()))


def places_by_subject(record):
    return {
        entry["subject"]: place_in(entry["detail"])
        for entry in feasibility_results(record)
        if entry["check"] == HOME and place_in(entry["detail"]) is not None
    }


def changed_since(record, data):
    judged = tuple(entry["detail"] for entry in feasibility_results(record) if entry["check"] == HOMES)
    return judged != (() if data is None else (digest_detail(data),))
