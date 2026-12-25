import decimal
import fnmatch
import importlib.util
import itertools
import json
import os
import pathlib
import posixpath
import re
import subprocess
import sys

USAGE = "usage: python3 lock_feasibility.py --record RECORD --repo ROOT"
OPTIONS = ("--record", "--repo")
LARGEST_NUMBER = decimal.Decimal(sys.float_info.max)
LONGEST_NUMBER = 15
PASSED = "pass"
FAILED = "fail"
ISOLATING_VARIABLES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
)
QUIET_VARIABLES = {"GIT_TERMINAL_PROMPT": "0", "GIT_PAGER": "cat", "PAGER": "cat", "CI": "1"}
TEST_FOLDERS = frozenset(("test", "tests", "__tests__", "spec"))
TEST_NAMES = ("test_*", "*_test.*", "*.test.*", "*.spec.*")
GENERIC_STEMS = frozenset(
    ("index", "page", "layout", "route", "template", "loading", "error", "main", "mod", "lib", "utils", "__init__")
)
TEST_PREFIX = "test_"
TEST_SUFFIXES = ("_test", ".test", ".spec", "_spec")
STEM_JOINTS = ("_", "-", ".")
MOST_CANDIDATES = 3
SCRIPT_TEST_RE = re.compile(r"^\s*(?:it|test)(?:\.(?:only|skip|each|concurrent|failing|fails|todo))*\s*[(`]", re.MULTILINE)
SCRIPT_EXTENSIONS = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts")
TEST_PATTERNS = {
    ".py": re.compile(r"^\s*(?:async\s+)?def\s+test\w*\s*\(", re.MULTILINE),
    ".dart": re.compile(r"^\s*(?:test|testWidgets)\s*\(", re.MULTILINE),
    ".go": re.compile(r"^func\s+Test\w*\s*\(", re.MULTILINE),
    **{extension: SCRIPT_TEST_RE for extension in SCRIPT_EXTENSIONS},
}
QUOTED_RE = re.compile(r"'([^'\n]*)'|\"([^\"\n]*)\"")
LITERAL = r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`"""
LITERAL_RE = re.compile(LITERAL)
LITERALS = r"((?:(?:%s)[\s+]*)+)" % LITERAL
SCRIPT_NAME_RE = re.compile(
    r"^\s*(?:it|test)(?:\.(?:only|skip|each|concurrent|failing|fails|todo))*\s*"
    r"(?:\((?:[^()\n]|\([^()\n]*\))*\)\s*|`[^`]*`\s*)?\(\s*" + LITERALS,
    re.MULTILINE,
)
NAME_PATTERNS = {
    ".py": re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(", re.MULTILINE),
    ".dart": re.compile(r"^\s*(?:test|testWidgets)\s*\(\s*" + LITERALS, re.MULTILINE),
    ".go": re.compile(r"^func\s+(Test\w*)\s*\(", re.MULTILINE),
    **{extension: SCRIPT_NAME_RE for extension in SCRIPT_EXTENSIONS},
}
ESCAPED_RE = re.compile(r"\\(.)", re.DOTALL)
TESTS_FOLDER = "__tests__"


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


atomic_file = load_sibling("atomic_file")
check_items = load_sibling("check_items")
check_record = load_sibling("check_record")
row_homes = load_sibling("row_homes")


class CannotStart(Exception):
    pass


def environment():
    kept = {key: value for key, value in os.environ.items() if key not in ISOLATING_VARIABLES}
    return {**kept, **QUIET_VARIABLES}


def run(arguments, cwd, shell=False):
    try:
        return subprocess.run(
            arguments,
            cwd=cwd,
            shell=shell,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment(),
        )
    except OSError as exc:
        raise CannotStart(str(exc))


def decode(raw):
    return raw.decode("utf-8", "replace")


def git(root, *arguments):
    return run(["git", "--no-optional-locks"] + list(arguments), root)


def failure_text(result):
    return decode(result.stderr).strip() or decode(result.stdout).strip() or "exit %d" % result.returncode


def work_tree_root(path):
    if not pathlib.Path(path).is_dir():
        return None
    try:
        inside = git(path, "rev-parse", "--is-inside-work-tree")
        if inside.returncode != 0 or decode(inside.stdout).strip() != "true":
            return None
        top = git(path, "rev-parse", "--show-toplevel")
    except CannotStart:
        return None
    return decode(top.stdout).rstrip("\n") if top.returncode == 0 else None


def has_head(root):
    return git(root, "rev-parse", "--verify", "-q", "HEAD").returncode == 0


def head_files(root):
    if not has_head(root):
        return ()
    listed = git(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    if listed.returncode != 0:
        raise CannotStart("git ls-tree failed: " + failure_text(listed))
    entries = (entry.partition("\t") for entry in decode(listed.stdout).split("\0") if entry)
    return tuple(sorted(name for header, _, name in entries if header.split(" ")[1:2] == ["blob"]))


def head_text(root, path):
    shown = git(root, "show", "HEAD:" + path)
    if shown.returncode != 0:
        raise CannotStart("git show HEAD:%s failed: %s" % (path, failure_text(shown)))
    return decode(shown.stdout)


def result(check, subject, passed, detail):
    return {"check": check, "subject": subject, "status": PASSED if passed else FAILED, "detail": detail}


def record_steps(record):
    steps = record.get("steps")
    return tuple(step for step in steps if isinstance(step, dict)) if isinstance(steps, list) else ()


def record_locked(record):
    return check_record.record_locked(record) or frozenset()


def path_list(row, key):
    value = row.get(key)
    return tuple(path for path in value if check_items.is_text(path)) if isinstance(value, list) else ()


def locked_rows(record):
    criteria = record.get("criteria")
    return check_record.locked_rows(criteria if isinstance(criteria, list) else ())


def written_files(step_name, steps):
    return frozenset(path for step in check_record.steps_through(step_name, steps) for path in check_items.step_files(step))


def is_at(path, paths):
    return bool(check_items.shared_paths((path,), paths))


def is_file_in(path, paths):
    return posixpath.normpath(path) in frozenset(posixpath.normpath(other) for other in paths)


def load_detail(path, step, at_head, writable, locked):
    if is_file_in(path, at_head):
        return (True, "at HEAD")
    if is_file_in(path, writable):
        return (True, "written by %s or a Step it comes after" % step)
    if is_file_in(path, locked):
        return (True, "a locked path")
    return (False, "not at HEAD and written by no Step at or before %s" % step)


def load_results(row, at_head, writable, locked):
    return tuple(
        result("loads", "%s %s" % (row_homes.row_subject(row), path), passed, detail)
        for path in path_list(row, check_record.LOADS)
        for passed, detail in (load_detail(path, row["step"], at_head, writable, locked),)
    )


def need_results(row, writable):
    return tuple(
        result(
            "needs",
            "%s %s" % (row_homes.row_subject(row), path),
            is_at(path, writable),
            "written by %s or a Step it comes after" % row["step"]
            if is_at(path, writable)
            else "outside the write-sets of %s and the Steps it comes after" % row["step"],
        )
        for path in path_list(row, check_record.NEEDS)
    )


def loads_exist(row, at_head):
    return all(is_file_in(path, at_head) for path in path_list(row, check_record.LOADS))


class Checkout:
    def __init__(self, root):
        self.root = root
        self.made = None

    def path(self):
        if self.made is None:
            self.made = self.create()
        return self.made

    def create(self):
        try:
            created = run([sys.executable, "probe.py", "create", "--repo", self.root], str(script_folder()))
        except CannotStart as exc:
            return (None, "cannot make a checkout of HEAD: %s" % exc)
        lines = decode(created.stdout).splitlines()
        if created.returncode != 0 or not lines:
            return (None, "cannot make a checkout of HEAD: %s" % failure_text(created))
        return (lines[-1], None)

    def remove(self):
        if self.made is None or self.made[0] is None:
            return None
        try:
            removed = run(
                [sys.executable, "probe.py", "remove", "--repo", self.root, "--path", self.made[0]],
                str(script_folder()),
            )
        except CannotStart as exc:
            return "cannot remove the checkout %s: %s" % (self.made[0], exc)
        return None if removed.returncode == 0 else "cannot remove the checkout %s: %s" % (
            self.made[0],
            failure_text(removed),
        )


def script_folder():
    return pathlib.Path(__file__).resolve().parent


def absent_outcome(absent, checkout):
    folder, problem = checkout.path()
    if folder is None:
        return (False, problem)
    try:
        ran = run(absent["command"], folder, shell=True)
    except CannotStart as exc:
        return (False, "cannot run the absent command: %s" % exc)
    if absent["shows"] in decode(ran.stdout) or absent["shows"] in decode(ran.stderr):
        return (True, "the output shows %s" % absent["shows"])
    return (False, "already passing on today's code: the output lacks %s" % absent["shows"])


def has_word(text, word):
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text) is not None


def amendment_of(step):
    number = step.get("amendment")
    return number if check_record.is_count(number, 1) else 0


def built_before(row, steps, at_head, root):
    latest = max((amendment_of(step) for step in steps), default=0)
    owner = check_record.steps_by_name(steps).get(row["step"])
    if owner is None or amendment_of(owner) >= latest or not is_file_in(row["file"], at_head):
        return None
    return latest if has_word(head_text(root, row["file"]), row["name"]) else None


def absent_results(row, steps, at_head, checkout):
    if not loads_exist(row, at_head):
        return ()
    amendment = built_before(row, steps, at_head, checkout.root)
    if amendment is not None:
        return (
            result(
                "absent",
                row_homes.row_subject(row),
                True,
                "built before amendment %d: its locked test is at HEAD" % amendment,
            ),
        )
    absent = row.get(check_record.ABSENT)
    if absent is None:
        return (result("absent", row_homes.row_subject(row), False, "no absent, though every load exists at HEAD"),)
    if not check_record.is_absent(absent):
        return (
            result("absent", row_homes.row_subject(row), False, "absent is not an object with exactly command and shows"),
        )
    passed, detail = absent_outcome(absent, checkout)
    return (result("absent", row_homes.row_subject(row), passed, detail),)


def row_results(row, steps, at_head, locked, checkout):
    writable = written_files(row["step"], steps)
    return (
        load_results(row, at_head, writable, locked)
        + need_results(row, writable)
        + absent_results(row, steps, at_head, checkout)
    )


def parsed_number(text):
    try:
        number = decimal.Decimal(text)
    except decimal.InvalidOperation:
        return None
    return number if number.is_finite() and abs(number) <= LARGEST_NUMBER else None


def last_line(text):
    lines = tuple(line.strip() for line in text.splitlines() if line.strip())
    return lines[-1] if lines else ""


def measured(command, checkout):
    folder, problem = checkout.path()
    if folder is None:
        return (None, problem)
    try:
        ran = run(command, folder, shell=True)
    except CannotStart as exc:
        return (None, "`%s` cannot run: %s" % (command, exc))
    if ran.returncode != 0:
        said = last_line(decode(ran.stderr)) or last_line(decode(ran.stdout)) or "it printed nothing"
        return (None, "`%s` exited %d: %s" % (command, ran.returncode, said))
    shown = last_line(decode(ran.stdout))
    if not shown:
        return (None, "`%s` printed nothing" % command)
    number = parsed_number(shown)
    if number is None:
        return (None, "the last line of `%s` is %r, which is not a finite number" % (command, shown))
    return (number, None)


def number_text(number):
    short = number.normalize()
    return format(short, "f") if -LONGEST_NUMBER <= short.adjusted() <= LONGEST_NUMBER else str(short)


def size_text(number, target):
    return "%s %s" % (number_text(number), target["unit"])


def target_limit(target, today):
    if "limit" in target:
        return decimal.Decimal(str(target["limit"]))
    return decimal.Decimal(str(target["times_today"])) * today


def planned_measures(target):
    if "probe" in target:
        return (("the best value that can be reached", target["probe"]),)
    return tuple(("the smallest size of %s" % entry["part"], entry["command"]) for entry in target["parts"])


def reach_text(target, values):
    if "probe" in target:
        return "the best that can be reached is %s" % size_text(values[0], target)
    shares = ", ".join(
        "%s %s (held by: %s)" % (entry["part"], size_text(value, target), entry["held_by"])
        for entry, value in zip(target["parts"], values)
    )
    return "its parts add up to %s at their smallest: %s" % (size_text(sum(values), target), shares)


def target_outcome(target, checkout):
    planned = (("today's value", target["today"]),) + planned_measures(target)
    found = tuple((what,) + measured(command, checkout) for what, command in planned)
    problems = tuple("%s could not be measured here: %s" % (what, problem) for what, _, problem in found if problem)
    if problems:
        return (False, "; ".join(problems))
    today, *values = tuple(number for _, number, _ in found)
    limit = target_limit(target, today)
    at_most = target["bound"] == check_record.AT_MOST
    passed = sum(values) <= limit if at_most else sum(values) >= limit
    return (
        passed,
        "today it is %s and the target is %s %s%s %s"
        % (
            size_text(today, target),
            target["bound"].replace("-", " "),
            size_text(limit, target),
            ";" if passed else ", but",
            reach_text(target, values),
        ),
    )


def claims(step, criterion):
    return criterion.get("number") in check_record.step_criteria(step)


def proving_rows(criterion, rows, steps):
    own = check_record.criterion_tests(criterion)
    if own:
        return own
    claiming = frozenset(name for name, step in check_record.steps_by_name(steps).items() if claims(step, criterion))
    return tuple(row for row in rows if row["step"] in claiming)


def delivered_before(criterion, rows, steps, at_head, root):
    latest = max((amendment_of(step) for step in steps), default=0)
    amending = tuple(step for step in steps if amendment_of(step) == latest)
    if not latest or any(claims(step, criterion) for step in amending):
        return None
    proving = proving_rows(criterion, rows, steps)
    return latest if proving and all(built_before(row, steps, at_head, root) for row in proving) else None


def target_result(who, criterion, rows, steps, at_head, checkout):
    subject = criterion["number"] if check_items.is_text(criterion.get("number")) else who
    amendment = delivered_before(criterion, rows, steps, at_head, checkout.root)
    if amendment is not None:
        return result("target", subject, True, "agreed before amendment %d, which does not claim it" % amendment)
    problems = check_record.check_target(who, criterion)
    if problems:
        return result("target", subject, False, "; ".join(message for _, message in problems))
    passed, detail = target_outcome(criterion[check_record.TARGET], checkout)
    return result("target", subject, passed, detail)


def target_results(record, steps, at_head, checkout):
    return tuple(
        target_result(who, criterion, locked_rows(record), steps, at_head, checkout)
        for who, criterion in check_record.target_criteria(record)
    )


def is_test_file(path):
    parts = path.split("/")
    name = parts[-1]
    return bool(TEST_FOLDERS.intersection(parts[:-1])) or any(
        fnmatch.fnmatchcase(name, pattern) for pattern in TEST_NAMES
    )


def file_stem(path):
    return posixpath.splitext(posixpath.basename(path))[0]


def file_extension(path):
    return posixpath.splitext(path)[1]


def tested_stem(test):
    stem = file_stem(test)
    bare = stem[len(TEST_PREFIX) :] if stem.startswith(TEST_PREFIX) else stem
    return next((bare[: -len(suffix)] for suffix in TEST_SUFFIXES if bare.endswith(suffix)), bare)


def plain(stem):
    return stem.replace("-", "_").lower()


def is_named_for(test, product):
    stem = plain(file_stem(product))
    rest = plain(tested_stem(test))
    return stem not in GENERIC_STEMS and (rest == stem or rest.startswith(tuple(stem + joint for joint in STEM_JOINTS)))


def is_named_test(path):
    parts = path.split("/")
    return (
        TESTS_FOLDER in parts[:-1]
        or any(fnmatch.fnmatchcase(parts[-1], pattern) for pattern in TEST_NAMES)
        or file_stem(path).endswith(TEST_SUFFIXES)
    )


def same_language(path, other):
    one, two = file_extension(path), file_extension(other)
    return one == two or (one in SCRIPT_EXTENSIONS and two in SCRIPT_EXTENSIONS)


def folders_shared(test, product):
    beside = tuple(part for part in test.split("/")[:-1] if part not in TEST_FOLDERS)
    pairs = zip(reversed(beside), reversed(product.split("/")[:-1]))
    return sum(1 for _ in itertools.takewhile(lambda pair: pair[0] == pair[1], pairs))


def owners(test, products):
    named = tuple(product for product in products if is_named_for(test, product))
    longest = max((len(file_stem(product)) for product in named), default=0)
    closest = tuple(product for product in named if len(file_stem(product)) == longest)
    nearest = max((folders_shared(test, product) for product in closest), default=0)
    return frozenset(product for product in closest if folders_shared(test, product) == nearest)


def tested_files(row, steps, at_head):
    needs = path_list(row, check_record.NEEDS)
    if needs:
        return needs
    owner = check_record.steps_by_name(steps).get(row["step"], {})
    return tuple(
        path for path in sorted(check_items.step_files(owner)) if is_file_in(path, at_head) and not is_test_file(path)
    )


def home_candidates(row, steps, at_head):
    products = frozenset(posixpath.normpath(product) for product in tested_files(row, steps, at_head))
    stems = frozenset(plain(file_stem(product)) for product in products)
    named = tuple(
        test
        for test in at_head
        if is_named_test(test)
        and same_language(test, row["file"])
        and any(is_named_for(test, product) for product in products)
    )
    code = tuple(path for path in at_head if not is_test_file(path))
    found = tuple(
        test
        for test in named
        if products & owners(test, products | frozenset(path for path in code if same_language(path, test)))
    )
    return tuple(sorted(found, key=lambda test: (plain(tested_stem(test)) not in stems, test)))


def unquoted(literals):
    return "".join(ESCAPED_RE.sub(r"\1", literal[1:-1]) for literal in LITERAL_RE.findall(literals))


def test_names(path, text):
    pattern = NAME_PATTERNS.get(file_extension(path))
    if pattern is None:
        return None
    names = pattern.findall(text)
    return tuple(names if file_extension(path) in (".py", ".go") else (unquoted(name) for name in names))


def names_test(name, held):
    return row_homes.same_test(name, held) or name.endswith(" " + held)


def holds_test(path, text, name):
    held = test_names(path, text)
    if held is None:
        return any(has_word(text, form) for form in row_homes.name_forms(name))
    return any(names_test(name, other) for other in held)


def test_count(path, text):
    pattern = TEST_PATTERNS.get(file_extension(path))
    return None if pattern is None else len(pattern.findall(text))


def home_text(root, path):
    return head_text(root, posixpath.normpath(path))


def existing_place(row, entries, root):
    merges = row_homes.merges_of(row["file"], entries)
    if any(row_homes.same_test(row["name"], merge["into"]) for merge in merges):
        return row_homes.EXISTING_TEST
    held = holds_test(row["file"], home_text(root, row["file"]), row["name"])
    return row_homes.EXISTING_TEST if held else row_homes.NEW_TEST


def named_candidates(candidates):
    shown = ", ".join(candidates[:MOST_CANDIDATES])
    more = len(candidates) - MOST_CANDIDATES
    return "%s and %d more" % (shown, more) if more > 0 else shown


def new_file_home(row, steps, at_head, entries, homes_name):
    candidates = home_candidates(row, steps, at_head)
    if not candidates:
        return (True, "%s: no test file at HEAD is named for the code it tests" % row_homes.NEW_FILE)
    entry = row_homes.entry_for(row["file"], entries)
    if entry is not None and row_homes.NEW in entry:
        return (True, "%s: %s" % (row_homes.NEW_FILE, entry[row_homes.NEW]))
    return (
        False,
        "%s, though HEAD holds %s, named for the code it tests; name one of them as the row's file, "
        "or list %s in %s with new and why none of them can hold its tests"
        % (row_homes.NEW_FILE, named_candidates(candidates), row["file"], homes_name),
    )


def row_home_result(row, steps, at_head, entries, homes_name, root):
    if is_file_in(row["file"], at_head):
        passed, detail = (True, existing_place(row, entries, root))
    else:
        passed, detail = new_file_home(row, steps, at_head, entries, homes_name)
    return result(row_homes.HOME, row_homes.row_subject(row), passed, detail)


def holding_text(path, root):
    count = test_count(path, home_text(root, path))
    return "" if count is None else "it holds %d %s today; " % (count, "test" if count == 1 else "tests")


def file_home_result(path, entries, homes_name, root):
    held = holding_text(path, root)
    entry = row_homes.entry_for(path, entries)
    if entry is not None and row_homes.DISTINCT in entry:
        return result(row_homes.HOME, path, True, "%sdistinct: %s" % (held, entry[row_homes.DISTINCT]))
    if entry is not None and row_homes.MERGE in entry:
        merges = "; ".join("%s into %s" % (", ".join(merge["tests"]), merge["into"]) for merge in entry[row_homes.MERGE])
        return result(row_homes.HOME, path, True, "%smerge: %s" % (held, merges))
    return result(
        row_homes.HOME,
        path,
        False,
        "%slist it in %s with merge, naming the tests that %s, or with distinct and why no two do"
        % (held, homes_name, row_homes.SHARED_OUTCOME),
    )


def shape_faults(data, homes_name):
    entries = row_homes.parsed(data)
    if entries is None:
        return ((homes_name, row_homes.NOT_AN_ARRAY),)
    return tuple((homes_name, message) for entry in entries for message in row_homes.entry_faults(entry))


def merge_head_faults(entry, rows, text):
    path = entry["file"]
    merges = entry[row_homes.MERGE]
    named = tuple(name for merge in merges for name in merge["tests"])
    unheld = tuple(
        (path, "merge names %s, which is not a test the file holds at HEAD" % name)
        for name in named
        if not holds_test(path, text, name)
    )
    repeated = tuple(
        (path, "merge names %s in two merges" % name)
        for position, name in enumerate(named)
        if name not in named[:position] and name in named[position + 1 :] and holds_test(path, text, name)
    )
    unlisted = tuple(
        (path, "merge puts tests into %s, which the file holds at HEAD; list it among the tests merged" % merge["into"])
        for merge in merges
        if holds_test(path, text, merge["into"])
        and not any(row_homes.same_test(merge["into"], name) for name in merge["tests"])
    )
    merged_away = tuple(
        (path, "merge takes away the row's test %s; name %s as the row's test" % (row["name"], merge["into"]))
        for merge in merges
        for row in rows
        if not row_homes.same_test(row["name"], merge["into"])
        and any(row_homes.same_test(row["name"], name) for name in merge["tests"])
    )
    return unheld + repeated + unlisted + merged_away


def head_faults(entry, rows, at_head, root):
    path = entry["file"]
    held = is_file_in(path, at_head)
    kind = row_homes.declaration(entry)
    if kind == row_homes.NEW:
        return ((path, "new is for a file that is not there, and this one is at HEAD"),) if held else ()
    if not held:
        return ((path, "%s is for an existing file, and this one is not at HEAD" % kind),)
    return merge_head_faults(entry, rows, home_text(root, path)) if kind == row_homes.MERGE else ()


def rows_of(path, rows):
    return tuple(row for row in rows if row_homes.same_file(row["file"], path))


def entry_head_faults(entry, rows, judged, at_head, root):
    path = entry["file"]
    if not rows_of(path, rows):
        return ((path, "it is listed, and no row names it"),)
    return head_faults(entry, rows_of(path, rows), at_head, root) if rows_of(path, judged) else ()


def repeated_entry_faults(entries):
    return tuple(
        (entry["file"], "it is listed twice")
        for position, entry in enumerate(entries)
        if row_homes.entry_for(entry["file"], entries[:position]) is not None
    )


def homes_file_results(data, rows, judged, at_head, homes_name, root):
    if data is None:
        return ()
    entries = row_homes.sound_entries(data)
    faults = (
        shape_faults(data, homes_name)
        + repeated_entry_faults(entries)
        + tuple(fault for entry in entries for fault in entry_head_faults(entry, rows, judged, at_head, root))
    )
    return tuple(result(row_homes.HOME, path, False, "%s: %s" % (homes_name, message)) for path, message in faults) + (
        result(row_homes.HOMES, homes_name, True, row_homes.digest_detail(data)),
    )


def home_results(rows, steps, at_head, root, homes_name, data):
    judged = tuple(row for row in rows if built_before(row, steps, at_head, root) is None)
    entries = row_homes.sound_entries(data)
    existing = check_record.distinct_paths(row["file"] for row in judged if is_file_in(row["file"], at_head))
    return (
        tuple(row_home_result(row, steps, at_head, entries, homes_name, root) for row in judged)
        + tuple(file_home_result(path, entries, homes_name, root) for path in existing)
        + homes_file_results(data, rows, judged, at_head, homes_name, root)
    )


def path_refs(test, changed):
    stem_path, _ = posixpath.splitext(changed)
    folder = posixpath.dirname(changed)
    name = posixpath.basename(changed)
    stem = posixpath.splitext(name)[0]
    last = posixpath.basename(folder)
    nested = (last + "/" + stem, last + "." + stem, "from %s import %s" % (last, stem)) if last else ()
    sibling = ("./" + stem,) if posixpath.dirname(test) == folder else ()
    return (stem_path,) + nested + sibling


def names_file(text, changed):
    name = posixpath.basename(changed)
    if posixpath.splitext(name)[0] in GENERIC_STEMS:
        return False
    return has_word(text, name)


def refers_to_changed(test, text, changed):
    return any(ref in text for ref in path_refs(test, changed)) or names_file(text, changed)


def quoted_globs(text):
    return tuple(
        quoted
        for match in QUOTED_RE.finditer(text)
        for quoted in (match.group(1) if match.group(1) is not None else match.group(2),)
        if "*" in quoted
    )


def matches_glob(path, glob):
    try:
        return fnmatch.fnmatchcase(path, glob)
    except re.error:
        return False


def refers_to_new(text, new):
    return any(matches_glob(new, glob) for glob in quoted_globs(text))


def first_writer(path, steps):
    writers = tuple(
        step["name"]
        for step in steps
        if check_items.is_text(step.get("name")) and is_at(path, check_items.step_files(step))
    )
    return writers[0] if writers else "a Step"


def unaffected_reasons(record):
    entries = record.get("unaffected")
    return tuple(
        (entry["file"], entry["reason"])
        for entry in (entries if isinstance(entries, list) else ())
        if isinstance(entry, dict)
        and all(check_items.is_text(entry.get(key)) for key in check_record.UNAFFECTED_KEYS)
    )


def reason_for(path, reasons):
    return next((reason for listed, reason in reasons if is_at(path, (listed,))), None)


def candidate_results(test, referred, steps, reasons):
    reason = reason_for(test, reasons)
    return tuple(
        result(
            "unaffected",
            test,
            reason is not None,
            "listed in unaffected: %s" % reason
            if reason is not None
            else "refers to %s, which %s writes; give it to a Step or list it in unaffected"
            % (path, first_writer(path, steps)),
        )
        for path in referred
    )


def unaffected_results(record, steps, at_head, locked, root):
    listed = frozenset(path for step in steps for path in check_items.step_files(step))
    changed = tuple(path for path in at_head if is_at(path, listed))
    created = tuple(sorted(path for path in listed if not is_at(path, at_head)))
    if not changed and not created:
        return ()
    owned = listed | locked
    candidates = tuple(path for path in at_head if is_test_file(path) and not is_at(path, owned))
    reasons = unaffected_reasons(record)
    return tuple(
        entry
        for test in candidates
        for text in (head_text(root, test),)
        for entry in candidate_results(
            test,
            tuple(path for path in changed if refers_to_changed(test, text, path))
            + tuple(path for path in created if refers_to_new(text, path)),
            steps,
            reasons,
        )
    )


def all_results(record, root, checkout, homes_name, homes):
    at_head = head_files(root)
    steps = record_steps(record)
    locked = record_locked(record)
    rows = tuple(
        entry for row in locked_rows(record) for entry in row_results(row, steps, at_head, locked, checkout)
    )
    placed = home_results(locked_rows(record), steps, at_head, root, homes_name, homes)
    targets = target_results(record, steps, at_head, checkout)
    return rows + placed + targets + unaffected_results(record, steps, at_head, locked, root)


def checked(record, root, homes_name, homes):
    checkout = Checkout(root)
    try:
        results = all_results(record, root, checkout, homes_name, homes)
    finally:
        leftover = checkout.remove()
    return results, leftover


def parse_arguments(argv):
    if len(argv) != 4:
        return None
    pairs = dict(zip(argv[0::2], argv[1::2]))
    if sorted(pairs) != sorted(OPTIONS) or any(value.startswith("-") for value in pairs.values()):
        return None
    return pairs["--record"], pairs["--repo"]


def read_record(path):
    try:
        record = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError):
        return None
    return record if isinstance(record, dict) and check_items.is_unicode(record) else None


def write_record(path, record):
    try:
        atomic_file.replace(path, (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    except (OSError, UnicodeEncodeError):
        return False
    return True


def main(argv):
    arguments = parse_arguments(argv)
    if arguments is None:
        print(USAGE, file=sys.stderr)
        return 2
    record_path, repo = arguments
    root = work_tree_root(repo)
    if root is None:
        print("cannot read: " + repo, file=sys.stderr)
        return 2
    record = read_record(record_path)
    if record is None:
        print("cannot read: " + record_path, file=sys.stderr)
        return 2
    homes_path = row_homes.homes_path(record_path)
    try:
        homes = row_homes.read_homes(record_path)
    except OSError:
        print("cannot read: %s" % homes_path, file=sys.stderr)
        return 2
    try:
        results, leftover = checked(record, root, homes_path.name, homes)
    except CannotStart as exc:
        print("cannot run git in %s: %s" % (repo, exc), file=sys.stderr)
        return 2
    feasibility = {"digest": check_record.feasibility_digest(record, results), "results": list(results)}
    if not write_record(record_path, {**record, "feasibility": feasibility}):
        print("cannot write: " + record_path, file=sys.stderr)
        return 2
    unmet = tuple(entry for entry in results if entry["status"] != PASSED)
    for entry in unmet:
        print("%s: %s %s: %s" % (entry["status"], entry["check"], entry["subject"], entry["detail"]))
    print("feasibility: %d passed, %d not passed" % (len(results) - len(unmet), len(unmet)))
    if leftover is not None:
        print("warning: " + leftover, file=sys.stderr)
    return 1 if unmet else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
