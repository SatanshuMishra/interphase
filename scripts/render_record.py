import hashlib
import importlib.util
import json
import os
import pathlib
import re
import sys

USAGE = "usage: python3 render_record.py --record RECORD --spec SPEC --items ITEMS [--amendment N]"
OPTIONS = ("--items", "--record", "--spec")
AMENDMENT = "--amendment"
RENDERED = "spec.rendered"
CANNOT_RUN = 2
AMENDMENT_RE = re.compile(r"[1-9][0-9]*")
PROVES = "Done-list checks this Step makes pass:"
FAILURE_INPUTS = "Likely failure inputs:"
SENTENCE_ENDS = (".", "!", "?", "\u2026")
CARRIED = ("after", "contract_group", "type", "complexity", "file_notes", "msp")
LINE_BREAK_RE = re.compile(r"\r\n|\r|\n")
SEAMS_HEAD = "Seams:"
DRAFT_HEAD = "Its draft, to adapt to that file and name:"
FENCE_RE = re.compile(r"`+")
RISKS = "### Risks"
CHECK_AUTHOR = "check-author"
CHECK_AUTHOR_OPENING = (
    "Write the acceptance tests below before anything is built, and never write the code they test. "
    "Each test's given and expected result are in the task of the Step its line names. "
    "Write each test in the file and under the name it lists, replacing a test the file already holds under that "
    "name unless its line says it is an existing test, so that it runs its acceptance line: it fails on today's code because the behaviour is absent, "
    "and passes once the behaviour exists. Load the code under test inside each test, never at import time. "
    "Once committed, these files are locked: no builder Step may change them. "
    "Prove each test fails on today's code by an assertion failure or a missing module, never by a crash "
    "in the harness such as a TypeError, a ReferenceError, or a collection, import-time or setup error. "
    "A test that cannot pass inside the files its Step may change is reported back as failed with the reason, "
    "never weakened."
)
EXISTING_FILE_RULE = (
    "A test whose line says it goes into an existing file changes nothing else in that file, "
    "apart from the merges this task lists. "
    "When its line says it is an existing test, add the rows this check needs to that test and keep the rows it has."
)
MERGE_HEAD = "Merge these tests before you add any test or row:"
MERGE_RULE = (
    "Give each merged test one row for each distinct input. Keep every row's input and expected result, and drop a row "
    "only when another row has the same input and the same expected result. The merged test passes on today's code "
    "before any new row is added. Show that the merge lost nothing before you add a row: for each test merged, make "
    "one change to the code under test that fails it, confirm the merged test fails on the same change, and undo the "
    "change."
)


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_record = load_sibling("check_record")
check_spec = load_sibling("check_spec")
spec_census = load_sibling("spec_census")
atomic_file = load_sibling("atomic_file")
handoff_gate = load_sibling("handoff_gate")
metrics_record = load_sibling("metrics_record")
row_homes = load_sibling("row_homes")

STEP_PLACES = {
    row_homes.EXISTING_TEST: "It is an existing test, which gains the rows this check needs.",
    row_homes.NEW_TEST: "It is a new test in an existing file.",
}
AUTHOR_PLACES = {
    row_homes.EXISTING_TEST: (
        "It is an existing test: add the rows this check needs, "
        "and change a row it has only when this check corrects that row."
    ),
    row_homes.NEW_TEST: STEP_PLACES[row_homes.NEW_TEST],
}


def one_line(text):
    return LINE_BREAK_RE.sub(" ", text)


def population(test):
    return "%s cases, %s runs each, pass rate at least %s" % (test["cases"], test["runs"], test["pass_rate"])


def seam_line(seam):
    unrunnable = "" if seam["builder_runs"] else " The builder cannot run it."
    return "- `%s`: %s.%s" % (seam["name"], clause(seam["interface"]), unrunnable)


def clause(text):
    return one_line(text).rstrip(".")


def sentence(text):
    line = one_line(text).rstrip()
    return line if line.endswith(SENTENCE_ENDS) else line + "."


def line_sentence(line):
    surface = line["surface"]
    judged = (
        " three times and judge each run against the rubric: " + clause(line["rubric"])
        if line["kind"] == "judged"
        else ""
    )
    return "%s (%s, %s %s): run `%s` from the repository root%s; it passes when %s." % (
        line["id"],
        line["kind"],
        surface["family"],
        surface["target"],
        one_line(line["command"]),
        judged,
        clause(line["pass"]),
    )


def file_and_name(test):
    return "`%s` `%s`" % (one_line(test["file"]), one_line(test["name"]))


def named_test(test, criterion):
    varying = ", " + population(test) if "varies" in criterion else ""
    return "%s%s." % (file_and_name(test), varying)


def line_sentences(criterion):
    return tuple(line_sentence(line) for line in check_record.criterion_lines(criterion))


def spec_line(criterion):
    stated = tuple(named_test(test, criterion) for test in criterion["tests"]) + line_sentences(criterion)
    return ("`%s`: %s" % (criterion["seam"], " ".join(stated)),) if stated else ()


def criterion_block(criterion):
    unproven = ("Unproven: %s." % clause(criterion["unproven"]),) if "unproven" in criterion else ()
    parts = ("### %s %s" % (criterion["number"], criterion["title"]), criterion["text"])
    return "\n\n".join(parts + spec_line(criterion) + unproven)


def place_sentence(test, places, sentences):
    place = places.get(row_homes.row_subject(test))
    return (sentences[place],) if place in sentences else ()


def tested(test, criterion, places):
    covers = test.get(check_record.COVERS, ())
    return (named_test(test, criterion),) + place_sentence(test, places, STEP_PLACES) + (
        "Given %s." % clause(test["given"]),
        "Expect %s." % clause(test["expect"]),
    ) + (("Covers %s." % clause("; ".join(covers)),) if covers else ())


def task_entry(criterion, seams, places):
    head = "- %s %s: %s" % (criterion["number"], clause(criterion["title"]), sentence(criterion["text"]))
    if "unproven" in criterion:
        reason = "Unproven, %s." % clause(criterion["unproven"])
        return "%s %s" % (head, " ".join((reason,) + line_sentences(criterion)))
    tests = tuple(part for test in criterion["tests"] for part in tested(test, criterion, places))
    interface = clause(seams[criterion["seam"]]["interface"])
    stated = "%s At `%s` (%s): %s" % (
        head,
        criterion["seam"],
        interface,
        " ".join(tests + line_sentences(criterion)),
    )
    return stated + "".join(draft_block(test) for test in criterion["tests"])


def record_errors(record_text):
    return tuple(
        message
        for severity, message in check_record.check(record_text, complete=True)
        if severity == "error"
    )


def task_errors(steps):
    return tuple(
        "step %s has no task" % step["name"]
        for step in steps
        if not (isinstance(step.get("task"), str) and step["task"])
    )


def section_errors(sections):
    if not sections:
        return ("spec has no Test seams section",)
    if len(sections) > 1:
        return ("spec has %d Test seams sections" % len(sections),)
    return ()


def number_errors(criteria, sections):
    if len(sections) != 1:
        return ()
    section = sections[0][1]
    return tuple(
        "criterion %s is outside Test seams section %s; its number must start with '%s.'"
        % (criterion["number"], section, section)
        for criterion in criteria
        if not criterion["number"].startswith(section + ".")
    )


def assumption_errors(steps, lines):
    known = frozenset(check_spec.intent_ids(lines, check_spec.numbered_headings(lines)))
    return tuple(
        "step %s has an assumption that %s: %s" % (step["name"], problem, text)
        for step in steps
        for text in step.get("assumptions", ())
        for problem in assumption_problems(text, known)
    )


def assumption_problems(text, known):
    cited = tuple(match.group(1) for match in check_spec.RELIES.finditer(text))
    if not cited:
        return ("cites no intent line; end it with (relies on I<n>)",)
    return tuple("relies on %s, which is not an intent line of the spec" % name for name in cited if name not in known)


def risks_text(lines):
    starts = tuple(number for number, line in enumerate(lines, start=1) if line.rstrip() == RISKS)
    boundaries = tuple(
        number for number, line in enumerate(lines, start=1) if check_spec.UP_TO_LEVEL_THREE.match(line)
    )
    return one_line("".join(line for start in starts for line in check_spec.section_body(lines, start, boundaries)))


def risk_errors(record, lines):
    listed_risks = risks_text(lines)
    return tuple(
        "repeated failure kind %s is not listed under Risks" % entry["kind"]
        for entry in record["outcomes"]["repeated"]
        if one_line(entry["kind"]) not in listed_risks
    )


def failure_input_errors(lines):
    return tuple(message for _, _, message in check_spec.failure_input_faults(lines))


def failure_inputs(lines):
    listed = tuple(line for _, line in check_spec.failure_input_lines(lines))
    return (FAILURE_INPUTS, "\n".join(listed)) if listed else ()


def homes_errors(record, homes_name, data):
    if not row_homes.changed_since(record, data):
        return ()
    return ("%s changed since lock_feasibility.py ran; run it again" % homes_name,)


def amendment_errors(steps, amendment):
    if amendment is None or steps:
        return ()
    return ("no step has amendment %d" % amendment,)


def terminated(line):
    return line.splitlines()[0] != line


def replace_section(spec_text, lines, start, blocks):
    body = check_spec.section_body(lines, start, check_spec.level_two_lines(lines))
    head = "".join(lines[:start])
    tail = "".join(lines[start + len(body) :])
    joint = "" if terminated(lines[start - 1]) else "\n"
    text = head + joint + "\n" + "".join(block + "\n\n" for block in blocks) + tail
    return text if tail or spec_text.endswith("\n") else text.rstrip("\n")


def task_text(step, entries, untested):
    checks = "\n".join(entries[number] for number in step["criteria"])
    return "\n\n".join((step["task"], PROVES, checks) + untested)


def acceptance(step, criteria):
    entries = tuple(
        {"file": test["file"], "test": test["name"], **({"check": test["check"]} if "check" in test else {})}
        for number in step["criteria"]
        for test in criteria[number]["tests"]
        if test["step"] == step["name"]
    )
    return [entry for position, entry in enumerate(entries) if entry not in entries[:position]]


def within(step, names):
    kept = [name for name in step.get("after", ()) if name in names]
    rest = {key: value for key, value in step.items() if key != "after"}
    return {**rest, "after": kept} if kept else rest


def chosen_steps(steps, amendment):
    if amendment is None:
        return tuple(steps)
    picked = tuple(step for step in steps if step.get("amendment") == amendment)
    names = frozenset(step["name"] for step in picked)
    return tuple(within(step, names) for step in picked)


def carried(step, keys):
    return tuple((key, step[key]) for key in keys if key in step)


def item(step, criteria, entries, untested, source):
    return dict(
        (
            ("name", step["name"]),
            ("task", task_text(step, entries, untested)),
            ("files", list(step["files"])),
            ("source", dict(source)),
            ("acceptance", acceptance(step, criteria)),
        )
        + carried(step, CARRIED)
        + (("spec_ref", list(step["criteria"])),)
        + carried(step, ("assumptions",))
    )


def author_name(msp):
    return CHECK_AUTHOR if msp is None else "%s-%s" % (CHECK_AUTHOR, msp)


def unique_values(values):
    return tuple(value for position, value in enumerate(values) if value not in values[:position])


def owned_rows(criterion, names):
    return tuple(test for test in criterion["tests"] if test["step"] in names)


def locked_criteria(record):
    return tuple(criterion for criterion in record["criteria"] if check_record.has_lines(criterion))


def owner_steps(steps, record):
    owners = frozenset(test["step"] for criterion in locked_criteria(record) for test in criterion["tests"])
    return tuple(step for step in steps if step["name"] in owners)


def fence(text):
    longest = max((len(run) for run in FENCE_RE.findall(text)), default=0)
    return "`" * max(3, longest + 1)


def draft_block(test):
    if check_record.DRAFT not in test:
        return ""
    draft = test[check_record.DRAFT].rstrip("\n")
    mark = fence(draft)
    return "\n  %s\n%s\n%s\n%s" % (DRAFT_HEAD, mark, draft, mark)


def author_line(test, criterion, places):
    line = "- %s: check %s, Step %s." % (file_and_name(test), criterion["number"], test["step"])
    return " ".join((line,) + place_sentence(test, places, AUTHOR_PLACES))


def merge_line(path, merge):
    names = ", ".join("`%s`" % one_line(name) for name in merge["tests"])
    return "- In `%s`, merge %s into one table-driven test named `%s`." % (one_line(path), names, one_line(merge["into"]))


def existing_file_blocks(rows, places, homes):
    held = tuple(test for test in rows if places.get(row_homes.row_subject(test)) in AUTHOR_PLACES)
    merges = tuple(
        merge_line(path, merge)
        for path in check_record.distinct_paths(test["file"] for test in held)
        for merge in row_homes.merges_of(path, homes)
    )
    return ((EXISTING_FILE_RULE,) if held else ()) + (
        (MERGE_HEAD, "\n".join(merges), MERGE_RULE) if merges else ()
    )


def author_files(locked, rows, extra):
    held = tuple(test["file"] for test in rows)
    return [path for path in locked if check_record.check_items.shared_paths((path,), held) or path in extra]


def author_assumptions(group):
    kept = list(unique_values(tuple(text for step in group for text in step.get("assumptions", ()))))
    return (("assumptions", kept),) if kept else ()


def author_group(owners, msp):
    return tuple(step for step in owners if step.get("msp") == msp)


def check_author_item(record, group, msp, label, source, extra, homes):
    names = frozenset(step["name"] for step in group)
    proved = tuple(
        (criterion, owned_rows(criterion, names))
        for criterion in locked_criteria(record)
        if owned_rows(criterion, names)
    )
    rows = tuple(test for _, test_rows in proved for test in test_rows)
    places = row_homes.places_by_subject(record)
    tests = tuple(author_line(test, criterion, places) for criterion, test_rows in proved for test in test_rows)
    task = "\n\n".join((CHECK_AUTHOR_OPENING,) + existing_file_blocks(rows, places, homes) + ("\n".join(tests),))
    labelled = (("msp", label),) if label is not None else ()
    return dict(
        (
            ("name", author_name(msp)),
            ("role", CHECK_AUTHOR),
            ("task", task),
            ("files", author_files(record["locked"], rows, extra)),
            ("source", dict(source)),
            ("acceptance", []),
        )
        + labelled
        + (("spec_ref", [criterion["number"] for criterion, _ in proved]),)
        + author_assumptions(group)
    )


def unowned_by_msp(record, owners, amendment):
    if amendment is not None:
        return {}
    rows = check_record.locked_rows(record["criteria"])
    placed = tuple(
        (path, loaders[0] if len(loaders) == 1 else None)
        for path, loaders in check_record.unheld_loader_msps(record["locked"], rows, owners)
    )
    return {msp: frozenset(path for path, owner in placed if owner == msp) for _, msp in placed}


def author_label(msp, msps, steps):
    if msp is not None:
        return msp
    if msps == (None,) and any("msp" in step for step in steps):
        return CHECK_AUTHOR
    return None


def check_author_items(record, steps, source, amendment, homes):
    if "locked" not in record:
        return ()
    owners = owner_steps(steps, record)
    msps = unique_values(tuple(step.get("msp") for step in owners))
    extra = unowned_by_msp(record, owners, amendment)
    return tuple(
        check_author_item(
            record,
            author_group(owners, msp),
            msp,
            author_label(msp, msps, steps),
            source,
            extra.get(msp, frozenset()),
            homes,
        )
        for msp in msps
    )


def author_for(step, authors):
    own = author_name(step.get("msp"))
    if any(author["name"] == own for author in authors):
        return own
    if any(author.get("msp") == CHECK_AUTHOR for author in authors):
        return CHECK_AUTHOR
    return None


def after_author(entry, author):
    if author is None:
        return entry
    rest = {key: value for key, value in entry.items() if key != "after"}
    return {**rest, "after": [author] + list(entry.get("after", ()))}


def render(record_text, spec_text, spec_path, amendment=None, homes_name="", homes=None):
    rejected = record_errors(record_text)
    if rejected:
        return (rejected, None, None)
    record = json.loads(record_text)
    steps = chosen_steps(record["steps"], amendment)
    lines = tuple(spec_text.splitlines(keepends=True))
    sections = check_spec.seam_sections(check_spec.numbered_headings(lines))
    errors = (
        homes_errors(record, homes_name, homes)
        + task_errors(record["steps"])
        + section_errors(sections)
        + number_errors(record["criteria"], sections)
        + amendment_errors(steps, amendment)
        + assumption_errors(steps, lines)
        + risk_errors(record, lines)
        + failure_input_errors(lines)
        + spec_census.findings(record, spec_text)
    )
    if errors:
        return (errors, None, None)
    criteria = {criterion["number"]: criterion for criterion in record["criteria"]}
    by_name = {seam["name"]: seam for seam in record["seams"]}
    places = row_homes.places_by_subject(record)
    entries = {number: task_entry(criterion, by_name, places) for number, criterion in criteria.items()}
    seams = (SEAMS_HEAD, "\n".join(seam_line(seam) for seam in record["seams"]))
    ordered = seams + tuple(criterion_block(criterion) for criterion in record["criteria"])
    new_spec_text = replace_section(spec_text, lines, sections[0][0], ordered)
    source = {"path": spec_path, "sha256": hashlib.sha256(new_spec_text.encode("utf-8")).hexdigest()}
    authors = check_author_items(record, steps, source, amendment, row_homes.sound_entries(homes))
    untested = failure_inputs(lines)
    items = [
        after_author(item(step, criteria, entries, untested, source), author_for(step, authors)) for step in steps
    ]
    return ((), new_spec_text, list(authors) + items)


def parse_arguments(argv):
    pairs = tuple(zip(argv[0::2], argv[1::2]))
    options = tuple(sorted(option for option, _ in pairs))
    if len(argv) % 2 or options not in (OPTIONS, tuple(sorted(OPTIONS + (AMENDMENT,)))):
        return None
    if any(value in OPTIONS + (AMENDMENT,) for _, value in pairs):
        return None
    values = dict(pairs)
    amendment = values.get(AMENDMENT)
    if amendment is not None and not AMENDMENT_RE.fullmatch(amendment):
        return None
    return values["--record"], values["--spec"], values["--items"], None if amendment is None else int(amendment)


def read_text(path):
    try:
        return pathlib.Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def write_bytes(path, data):
    try:
        atomic_file.replace(path, data)
    except OSError:
        return False
    return True


def refusal(messages):
    print("\n".join("error: " + message for message in messages))
    return 1


def record_outcome(spec_path, event, fields):
    if not metrics_record.loaded_copy(os.environ):
        return
    resolved = os.path.abspath(spec_path)
    slug = metrics_record.slug_of(resolved)
    tree = None if slug is None else metrics_record.work_tree(os.path.dirname(resolved))
    if tree is not None:
        metrics_record.record_event(os.environ, tree, slug, event, fields)


def main(argv):
    arguments = parse_arguments(argv)
    if arguments is None:
        print(USAGE, file=sys.stderr)
        return CANNOT_RUN
    code = rendered(*arguments)
    record_outcome(arguments[0], RENDERED, {"exit": code, "amendment": arguments[3]})
    return code


def rendered(record_path, spec_path, items_path, amendment):
    texts = tuple((path, read_text(path)) for path in (record_path, spec_path))
    unreadable = tuple(path for path, text in texts if text is None)
    if unreadable:
        print("\n".join("cannot read: " + path for path in unreadable), file=sys.stderr)
        return 2
    homes_path = row_homes.homes_path(record_path)
    try:
        homes = row_homes.read_homes(record_path)
    except OSError:
        print("cannot read: %s" % homes_path, file=sys.stderr)
        return CANNOT_RUN
    refused = handoff_gate.record_gate(record_path, texts[0][1], True)
    if refused:
        return refusal(refused)
    errors, spec_text, items = render(
        texts[0][1], texts[1][1], os.path.abspath(spec_path), amendment, homes_path.name, homes
    )
    if errors:
        return refusal(errors)
    refused = handoff_gate.items_gate(items_path, items, spec_text, amendment is not None)
    if refused:
        return refusal(refused)
    outputs = (
        (spec_path, spec_text.encode("utf-8")),
        (items_path, (json.dumps(items, indent=2, ensure_ascii=False) + "\n").encode("utf-8")),
    )
    for path, data in outputs:
        if not write_bytes(path, data):
            print("cannot write: " + path, file=sys.stderr)
            return 2
        print("wrote " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
