import hashlib
import importlib.util
import json
import os
import pathlib
import re
import sys

USAGE = "usage: python3 check_record.py [--complete] RECORD"
COMPLETE = "--complete"
RECORDED = "round.recorded"
COMPLETE_CHECKED = "steps.checked"
COUNTED_LISTS = ("seams", "criteria", "steps", "rounds")
CANNOT_RUN = 2
RECORD_KEYS = ("seams", "criteria", "steps")
STOPPED = "stopped"
STATUSES = ("in-progress", "handed-off", STOPPED)
OPTIONAL_RECORD_KEYS = ("status", "rounds", "locked", "probes", "stop", "outcomes", "unaffected", "feasibility", "uncited")
SEAM_KEYS = ("name", "interface", "catches", "misses", "builder_runs")
CRITERION_KEYS = (
    "number",
    "title",
    "text",
    "seam",
    "tests",
    "unproven",
    "varies",
    "case_table",
    "domains",
    "acceptance",
    "target",
    "cites",
)
CRITERION_REQUIRED = ("number", "title", "text", "seam", "tests")
CASE_TABLES = ("security", "refusal")
DOMAIN_KEYS = ("name", "over", "classes")
TEST_KEYS = ("file", "name", "given", "expect", "step")
TARGET = "target"
TARGET_KEYS = ("unit", "bound", "limit", "times_today", "today", "parts", "probe")
TARGET_REQUIRED = ("unit", "bound", "today")
TARGET_CHOICES = (("limit", "times_today"), ("parts", "probe"))
AT_MOST = "at-most"
BOUNDS = (AT_MOST, "at-least")
PART_KEYS = ("part", "held_by", "command")
LOADS = "loads"
NEEDS = "needs"
ABSENT = "absent"
ROW_PATH_KEYS = (LOADS, NEEDS)
ROW_FEASIBILITY_KEYS = ROW_PATH_KEYS + (ABSENT,)
ABSENT_KEYS = ("command", "shows")
COVERS = "covers"
CHECK = "check"
DRAFT = "draft"
CITES = "cites"
UNCITED = "uncited"
UNCITED_KEYS = ("text", "kind")
UNCITED_KINDS = ("current", "unchanged", "rationale", "rejected", "structure", "label")
VARIES = ("input", "output", "measured")
POPULATION_KEYS = ("cases", "runs", "pass_rate")
STEP_KEYS = (
    "name",
    "files",
    "criteria",
    "task",
    "after",
    "contract_group",
    "type",
    "complexity",
    "file_notes",
    "msp",
    "assumptions",
    "amendment",
)
STEP_REQUIRED = ("name", "files", "criteria")
RESERVED_STEP = "check-author"
MSP_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
RENDERED_KEYS = ("source", "acceptance", "spec_ref")
NUMBER_RE = re.compile(r"[0-9]+\.[0-9]+")
ROUND_KEYS = ("kind", "questions", "changed")
ROUND_KINDS = ("intent", "frontier")
PROBE_KEYS = ("check", "probe", "target", "status", "detail")
PROBE_STATUSES = ("pass", "fail")
STOP_KEYS = ("phase", "reason")
OUTCOME_KEYS = ("store", "entries", "repeated")
REPEATED_KEYS = ("kind", "count")
NOT_UNICODE = "record holds text that is not valid Unicode"
UNAFFECTED_KEYS = ("file", "reason")
FEASIBILITY_KEYS = ("digest", "results")
RESULT_KEYS = ("check", "subject", "status", "detail")
RESULT_STATUSES = ("pass", "fail")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")
DIGEST_PARTS = ("seams", "criteria", "locked", "unaffected")
DIGEST_STEP_KEYS = ("name", "files", "after", "msp", "amendment")
NO_FEASIBILITY = "record has a locked list but no feasibility results; run lock_feasibility.py"
NO_TEXT_FEASIBILITY = "record holds a text criterion but no feasibility results; run lock_feasibility.py"
NO_TARGET_FEASIBILITY = "record holds a measured target but no feasibility results; run lock_feasibility.py"
STALE_FEASIBILITY = "the record changed since lock_feasibility.py ran; run it again"
FEWEST_CHECKS = 5
MOST_CHECKS = 20


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_items = load_sibling("check_items")
owned_formats = load_sibling("owned_formats")
surface_probe = load_sibling("surface_probe")
record_seams = load_sibling("record_seams")
metrics_record = load_sibling("metrics_record")
K1 = "k1-acceptance"
K2 = "k2-locked"
K2_LOCKED = "/properties/locked"
ITEM_STEP_CHECKS = (
    check_items.check_name,
    check_items.check_files,
    check_items.check_after_shape,
    check_items.check_type,
    check_items.check_complexity,
    check_items.check_file_notes,
    check_items.check_labels,
    check_items.check_assumptions,
)


def error(message):
    return ("error", message)


def warning(message):
    return ("warning", message)


def missing(message, complete):
    return error(message) if complete else warning(message)


def from_items(findings):
    return tuple((severity, message) for severity, _, message in findings)


def is_count(value, least):
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def is_rate(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= 1


def is_finite(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and -sys.float_info.max <= value <= sys.float_info.max
    )


def duplicated(values):
    return tuple(sorted(frozenset(value for value in values if values.count(value) > 1)))


def unique(values):
    return tuple(value for position, value in enumerate(values) if value not in values[:position])


def part(record, key):
    value = record.get(key)
    return tuple(value) if isinstance(value, list) else ()


def unknown_keys(who, item, allowed):
    return tuple(error("%s has unknown key %r" % (who, key)) for key in sorted(item) if key not in allowed)


def missing_keys(who, item, required):
    return tuple(error("%s lacks required key %r" % (who, key)) for key in required if key not in item)


def text_fields(who, item, keys):
    return tuple(
        error("%s has %s that is not a non-empty string" % (who, key))
        for key in keys
        if key in item and not check_items.is_text(item[key])
    )


def check_shape(record):
    unknown = tuple(
        error("record has unknown key %r" % key)
        for key in sorted(record)
        if key not in RECORD_KEYS + OPTIONAL_RECORD_KEYS
    )
    absent = tuple(error("record lacks key %r" % key) for key in RECORD_KEYS if key not in record)
    not_lists = tuple(
        error("record key %r is not a list" % key)
        for key in RECORD_KEYS
        if key in record and not isinstance(record[key], list)
    )
    return unknown + absent + not_lists + check_status(record)


def check_status(record):
    if "status" not in record:
        return (error("record lacks key 'status'"),)
    if record["status"] in STATUSES and isinstance(record["status"], str):
        return ()
    return (error("record status %r is not %s" % (record["status"], " or ".join(repr(value) for value in STATUSES))),)


def check_missing_parts(record, complete):
    return tuple(missing("record has no %s" % key, complete) for key in RECORD_KEYS if record.get(key) == [])


def named_label(kind, index, entry, key="name"):
    name = entry.get(key) if isinstance(entry, dict) else None
    return "%s %r" % (kind, name) if check_items.is_text(name) else "%s %d" % (kind, index + 1)


def check_kebab_name(who, entry):
    if "name" not in entry:
        return ()
    name = entry["name"]
    if isinstance(name, str) and check_items.NAME_RE.match(name):
        return ()
    return (error("%s has a name that is not lowercase kebab-case" % who),)


def check_builder_runs(who, seam):
    if "builder_runs" in seam and not isinstance(seam["builder_runs"], bool):
        return (error("%s has builder_runs that is not true or false" % who),)
    return ()


def check_seam(index, seam):
    who = named_label("seam", index, seam)
    if not isinstance(seam, dict):
        return (error("%s is not an object" % who),)
    return (
        unknown_keys(who, seam, SEAM_KEYS)
        + missing_keys(who, seam, SEAM_KEYS)
        + check_kebab_name(who, seam)
        + text_fields(who, seam, ("interface", "catches", "misses"))
        + check_builder_runs(who, seam)
    )


def seam_names(seams):
    return tuple(seam["name"] for seam in seams if isinstance(seam, dict) and check_items.is_text(seam.get("name")))


def check_seams(seams, criteria, complete):
    per_seam = tuple(finding for index, seam in enumerate(seams) for finding in check_seam(index, seam))
    repeated = tuple(error("seam name %r is duplicated" % name) for name in duplicated(seam_names(seams)))
    used = frozenset(record_seams.criterion_seam(criterion) for criterion in criteria)
    idle = tuple(
        missing("seam %r is used by no criterion" % name, complete)
        for name in unique(seam_names(seams))
        if name not in used
    )
    return per_seam + repeated + idle + check_text_seam(seams)


def step_criteria(step):
    claims = step.get("criteria")
    return tuple(claims) if check_items.is_text_list(claims) else ()


def steps_by_name(steps):
    return {
        step["name"]: step for step in steps if isinstance(step, dict) and isinstance(step.get("name"), str)
    }


def steps_through(step_name, steps):
    by_name = steps_by_name(steps)
    if step_name not in by_name:
        return ()
    reached = frozenset((step_name,)) | check_items.reachable(check_items.after_graph(steps), step_name)
    return tuple(step for name, step in by_name.items() if name in reached)


def criterion_label(index, criterion):
    number = criterion.get("number") if isinstance(criterion, dict) else None
    return "criterion %s" % number if check_items.is_text(number) else "criterion %d" % (index + 1)


def criterion_numbers(criteria):
    return tuple(
        criterion["number"]
        for criterion in criteria
        if isinstance(criterion, dict) and check_items.is_text(criterion.get("number"))
    )


def check_number(who, criterion):
    if "number" not in criterion:
        return ()
    number = criterion["number"]
    if isinstance(number, str) and NUMBER_RE.fullmatch(number):
        return ()
    return (error("%s has a number that is not digits, one dot and digits, such as 5.3" % who),)


def check_seam_name(who, criterion, known):
    seam = record_seams.criterion_seam(criterion)
    if seam is None or seam in known:
        return ()
    return (error("%s names unknown seam %r" % (who, seam)),)


def well_formed(test):
    return isinstance(test, dict) and all(check_items.is_text(test.get(key)) for key in TEST_KEYS)


def entry_label(who, position, test):
    name = test.get("name") if isinstance(test, dict) else None
    return "%s test %r" % (who, name) if check_items.is_text(name) else "%s test %d" % (who, position + 1)


def check_built_file(tag, test, step):
    if check_items.shared_paths((test["file"],), check_items.step_files(step)):
        return ()
    return (error("%s has file %r, which is not in the files of step %r" % (tag, test["file"], test["step"])),)


def check_locked_file(tag, test, step, locked):
    listed = (
        (error("%s has file %s, which step %r lists in its files" % (tag, test["file"], test["step"])),)
        if check_items.shared_paths((test["file"],), check_items.step_files(step))
        else ()
    )
    unlocked = (
        (error("%s has file %s, which is not in the record's locked list" % (tag, test["file"])),)
        if locked is not None and not check_items.shared_paths((test["file"],), locked)
        else ()
    )
    return listed + unlocked


def check_test_step(tag, test, criterion, by_name, locked):
    step = by_name.get(test["step"])
    if step is None:
        return (error("%s names unknown step %r" % (tag, test["step"])),)
    number = criterion.get("number")
    outside = (
        check_locked_file(tag, test, step, locked) if has_lines(criterion) else check_built_file(tag, test, step)
    )
    unclaimed = (
        ()
        if not check_items.is_text(number) or number in step_criteria(step)
        else (
            error(
                "%s names step %r, which does not list criterion %s in its criteria" % (tag, test["step"], number)
            ),
        )
    )
    return outside + unclaimed


def check_population(who, position, test):
    tag = "%s test %d" % (who, position + 1)
    counts = tuple(
        error("%s has %s that is not an integer of at least %d" % (tag, key, least))
        for key, least in (("cases", 1), ("runs", 2))
        if key in test and not is_count(test[key], least)
    )
    rate = (
        (error("%s has pass_rate that is not a number above 0 and at most 1" % tag),)
        if "pass_rate" in test and not is_rate(test["pass_rate"])
        else ()
    )
    return missing_keys(tag, test, POPULATION_KEYS) + counts + rate


def criterion_domains(criterion):
    domains = criterion.get("domains")
    if not isinstance(domains, list):
        return ()
    return tuple(domain for domain in domains if isinstance(domain, dict) and check_items.is_text(domain.get("name")))


def domain_classes(domain):
    classes = domain.get("classes")
    return tuple(name for name in classes if check_items.is_text(name)) if isinstance(classes, list) else ()


def class_pairs(criterion):
    return unique(
        tuple((domain["name"], name) for domain in criterion_domains(criterion) for name in domain_classes(domain))
    )


def check_cover(tag, entry, criterion):
    head, separator, tail = entry.partition(": ")
    if not separator:
        return (error("%s covers %r, which is not '<domain>: <class>'" % (tag, entry)),)
    if head not in frozenset(domain["name"] for domain in criterion_domains(criterion)):
        return (error("%s covers unknown domain %r" % (tag, head)),)
    if (head, tail) not in class_pairs(criterion):
        return (error("%s covers unknown class %r of domain %r" % (tag, tail, head)),)
    return ()


def check_covers(tag, test, criterion):
    if COVERS not in test:
        return ()
    covers = test[COVERS]
    if not isinstance(covers, list) or not covers or not all(check_items.is_text(entry) for entry in covers):
        return (error("%s has covers that is not a non-empty list of non-empty strings" % tag),)
    return tuple(finding for entry in covers for finding in check_cover(tag, entry, criterion))


def check_check(tag, test, criterion, complete):
    if not has_lines(criterion):
        return ()
    if CHECK not in test:
        return (missing("%s names no acceptance line in check" % tag, complete),)
    if test[CHECK] in line_ids(criterion):
        return ()
    return (error("%s names unknown acceptance line %s" % (tag, test[CHECK])),)


def is_path_list(value):
    return (
        isinstance(value, list)
        and bool(value)
        and all(check_items.is_text(path) and not check_items.bad_path(path) for path in value)
    )


def check_row_paths(tag, test, criterion, complete):
    shapes = tuple(
        error("%s has %s that is not a non-empty list of repository-relative paths" % (tag, key))
        for key in ROW_PATH_KEYS
        if key in test and not is_path_list(test[key])
    )
    required = (
        tuple(
            error("%s lacks %s, which every row of a criterion with acceptance lines states" % (tag, key))
            for key in ROW_PATH_KEYS
            if key not in test
        )
        if complete and has_lines(criterion)
        else ()
    )
    return shapes + required


def is_absent(value):
    return is_entry(value, ABSENT_KEYS) and all(check_items.is_text(value[key]) for key in ABSENT_KEYS)


def check_absent(tag, test):
    if ABSENT not in test or is_absent(test[ABSENT]):
        return ()
    return (error("%s has absent that is not an object with exactly non-empty string command and shows" % tag),)


def check_draft(tag, test):
    if DRAFT not in test or check_items.is_text(test[DRAFT]):
        return ()
    return (error("%s has draft that is not a non-empty string" % tag),)


def check_test(who, position, test, criterion, by_name, locked, complete):
    tag = entry_label(who, position, test)
    if not well_formed(test):
        return (error("%s is not an object with non-empty string file, name, given, expect and step" % tag),)
    varying = "varies" in criterion
    tabled = "case_table" in criterion
    allowed = (
        TEST_KEYS
        + ROW_FEASIBILITY_KEYS
        + ((COVERS,) if tabled else ())
        + (POPULATION_KEYS if varying else ())
        + ((CHECK, DRAFT) if has_lines(criterion) else ())
    )
    population = check_population(who, position, test) if varying else ()
    return (
        unknown_keys(tag, test, allowed)
        + check_covers(tag, test, criterion)
        + check_check(tag, test, criterion, complete)
        + check_row_paths(tag, test, criterion, complete)
        + check_absent(tag, test)
        + check_draft(tag, test)
        + population
        + check_test_step(tag, test, criterion, by_name, locked)
    )


def check_tests(who, criterion, by_name, locked, complete):
    if "tests" not in criterion:
        return ()
    tests = criterion["tests"]
    if not isinstance(tests, list):
        return (error("%s has tests that is not a list" % who),)
    return tuple(
        finding
        for position, test in enumerate(tests)
        for finding in check_test(who, position, test, criterion, by_name, locked, complete)
    )


def criterion_lines(criterion):
    lines = criterion.get("acceptance") if isinstance(criterion, dict) else None
    return tuple(lines) if isinstance(lines, list) else ()


def has_lines(criterion):
    return bool(criterion_lines(criterion))


def line_ids(criterion):
    return tuple(
        line["id"]
        for line in criterion_lines(criterion)
        if isinstance(line, dict) and check_items.is_text(line.get("id"))
    )


def check_line_id(who, criterion, position, line):
    number = criterion.get("number")
    if not isinstance(line, dict) or not check_items.is_text(line.get("id")):
        return ()
    if not isinstance(number, str) or not NUMBER_RE.fullmatch(number):
        return ()
    expected = "C%s.%d" % (number.partition(".")[2], position)
    if line["id"] == expected:
        return ()
    return (error("%s acceptance line %d has id %s; expected %s" % (who, position, line["id"], expected)),)


def check_line(who, criterion, position, line):
    shape = tuple(
        error("%s acceptance line %d does not match K1: %s" % (who, position, message))
        for message in owned_formats.errors(K1, line)
    )
    return shape + check_line_id(who, criterion, position, line)


def check_acceptance(who, criterion):
    if "acceptance" not in criterion:
        return ()
    if not has_lines(criterion):
        return (error("%s has acceptance that is not a non-empty list of K1 lines" % who),)
    return tuple(
        finding
        for position, line in enumerate(criterion_lines(criterion), 1)
        for finding in check_line(who, criterion, position, line)
    )


def check_text_rows(who, criterion):
    if not record_seams.is_text_criterion(criterion):
        return ()
    return tuple(
        error("%s is a text criterion and carries test row '%s'; a lint command decides it, never a test" % (who, test["name"]))
        for test in criterion_tests(criterion)
    )


def check_text_seam(seams):
    return tuple(
        error("seam '%s' is reserved for text criteria and must have builder_runs true" % record_seams.TEXT_SEAM)
        for seam in seams
        if isinstance(seam, dict)
        and seam.get("name") == record_seams.TEXT_SEAM
        and seam.get("builder_runs") is not True
    )


def check_implemented(who, criterion, complete):
    if "unproven" in criterion or record_seams.is_text_criterion(criterion):
        return ()
    named = frozenset(check_names(criterion))
    return tuple(
        missing("%s acceptance line %s is implemented by no test" % (who, line_id), complete)
        for line_id in unique(line_ids(criterion))
        if line_id not in named
    )


def check_one_check(who, criterion):
    lines = len(criterion_lines(criterion))
    rows = len(criterion_tests(criterion))
    return (
        (error("%s has %d acceptance lines; a done-list check has one" % (who, lines)),) if lines > 1 else ()
    ) + ((error("%s has %d test rows; a done-list check names one test" % (who, rows)),) if rows > 1 else ())


def domain_label(who, position, domain):
    name = domain.get("name") if isinstance(domain, dict) else None
    return "%s domain %r" % (who, name) if check_items.is_text(name) else "%s domain %d" % (who, position + 1)


def check_classes(who, domain):
    if "classes" not in domain:
        return ()
    classes = domain["classes"]
    if not isinstance(classes, list) or len(classes) < 2 or not all(check_items.is_text(name) for name in classes):
        return (error("%s has classes that is not a list of at least two non-empty strings" % who),)
    return tuple(error("%s lists class %r more than once" % (who, name)) for name in duplicated(tuple(classes)))


def check_domain(who, position, domain):
    tag = domain_label(who, position, domain)
    if not isinstance(domain, dict):
        return (error("%s is not an object" % tag),)
    return (
        unknown_keys(tag, domain, DOMAIN_KEYS)
        + missing_keys(tag, domain, DOMAIN_KEYS)
        + check_kebab_name(tag, domain)
        + text_fields(tag, domain, ("over",))
        + check_classes(tag, domain)
    )


def domain_names(domains):
    return tuple(
        domain["name"] for domain in domains if isinstance(domain, dict) and check_items.is_text(domain.get("name"))
    )


def check_case_table(who, criterion):
    tabled = "case_table" in criterion
    if tabled and criterion["case_table"] not in CASE_TABLES:
        return (
            error(
                "%s has case_table %r, which is not %s"
                % (who, criterion["case_table"], " or ".join(repr(kind) for kind in CASE_TABLES))
            ),
        )
    if tabled and "domains" not in criterion:
        return (error("%s has case_table but no domains" % who),)
    if "domains" in criterion and not tabled:
        return (
            error("%s has domains but no case_table; a case table is only for security or refusal behaviour" % who),
        )
    return ()


def check_domains(who, criterion):
    if "domains" not in criterion:
        return ()
    domains = criterion["domains"]
    if not isinstance(domains, list) or not domains:
        return (error("%s has domains that is not a non-empty list" % who),)
    per_domain = tuple(
        finding for position, domain in enumerate(domains) for finding in check_domain(who, position, domain)
    )
    repeated = tuple(
        error("%s domain name %r is duplicated" % (who, name)) for name in duplicated(domain_names(domains))
    )
    return per_domain + repeated


def criterion_tests(criterion):
    tests = criterion.get("tests")
    return tuple(test for test in tests if well_formed(test)) if isinstance(tests, list) else ()


def check_names(criterion):
    return tuple(test[CHECK] for test in criterion_tests(criterion) if check_items.is_text(test.get(CHECK)))


def covered(criterion):
    return frozenset(
        tuple(entry.partition(": ")[0::2])
        for test in criterion_tests(criterion)
        for entry in (test.get(COVERS) if isinstance(test.get(COVERS), list) else ())
        if isinstance(entry, str) and ": " in entry
    )


def check_coverage(who, criterion, complete):
    if "unproven" in criterion:
        return ()
    done = covered(criterion)
    return tuple(
        missing("%s has no test covering class %r of domain %r" % (who, name, domain), complete)
        for domain, name in class_pairs(criterion)
        if (domain, name) not in done
    )


def check_varies(who, criterion):
    if "varies" not in criterion:
        return ()
    varies = criterion["varies"]
    if isinstance(varies, str) and varies in VARIES:
        return ()
    return (error("%s has varies %r, which is not %s" % (who, varies, " or ".join(repr(kind) for kind in VARIES))),)


def check_proof(who, criterion, builders, complete):
    runnable = record_seams.criterion_seam(criterion) in builders
    tests = criterion_tests(criterion)
    unproven = "unproven" in criterion
    if not runnable:
        if unproven:
            return ()
        return (missing("%s sits at a seam the builder cannot run and is not marked unproven" % who, complete),)
    tested = (
        (
            error(
                "%s is marked unproven but has tests at a seam the builder runs: %s"
                % (who, ", ".join(test["name"] for test in tests))
            ),
        )
        if unproven and tests
        else ()
    )
    unlined = (
        ()
        if has_lines(criterion)
        else (missing("%s sits at a seam the builder runs and has no acceptance line" % who, complete),)
    )
    return tested + unlined


def check_target_choices(who, target):
    return tuple(
        error("%s has %s of %s; it holds exactly one" % (who, "both" if held else "neither", " and ".join(keys)))
        for keys in TARGET_CHOICES
        for held in (all(key in target for key in keys),)
        if held or not any(key in target for key in keys)
    )


def check_target_numbers(who, target):
    limit = (
        (error("%s has limit that is not a finite number" % who),)
        if "limit" in target and not is_finite(target["limit"])
        else ()
    )
    share = target.get("times_today")
    times = (
        (error("%s has times_today that is not a finite number above 0" % who),)
        if "times_today" in target and not (is_finite(share) and share > 0)
        else ()
    )
    return limit + times


def check_target_bound(who, target):
    if "bound" in target and target["bound"] not in BOUNDS:
        return (error("%s has bound that is not %s" % (who, " or ".join(repr(bound) for bound in BOUNDS))),)
    if "parts" in target and target.get("bound", AT_MOST) != AT_MOST:
        return (error("%s has parts, which add up to a smallest size and show only an at-most bound" % who),)
    return ()


def is_target_part(entry):
    return is_entry(entry, PART_KEYS) and all(check_items.is_text(entry[key]) for key in PART_KEYS)


def check_target_parts(who, target):
    if "parts" not in target:
        return ()
    parts = target["parts"]
    if isinstance(parts, list) and parts and all(is_target_part(entry) for entry in parts):
        return ()
    return (
        error(
            "%s has parts that is not a non-empty list of objects with exactly non-empty string %s"
            % (who, ", ".join(PART_KEYS))
        ),
    )


def check_target(who, criterion):
    if TARGET not in criterion:
        return ()
    target = criterion[TARGET]
    tag = "%s target" % who
    if not isinstance(target, dict):
        return (error("%s is not an object" % tag),)
    return (
        unknown_keys(tag, target, TARGET_KEYS)
        + missing_keys(tag, target, TARGET_REQUIRED)
        + text_fields(tag, target, ("unit", "today", "probe"))
        + check_target_choices(tag, target)
        + check_target_bound(tag, target)
        + check_target_numbers(tag, target)
        + check_target_parts(tag, target)
    )


def check_cites(who, criterion):
    if CITES not in criterion:
        return ()
    cites = criterion[CITES]
    if check_items.is_text_list(cites) and cites and all(cites) and not duplicated(cites):
        return ()
    return (error("%s has cites that is not a non-empty list of distinct non-empty strings" % who),)


def check_criterion(index, criterion, known, builders, by_name, locked, complete):
    who = criterion_label(index, criterion)
    if not isinstance(criterion, dict):
        return (error("%s is not an object" % who),)
    return (
        unknown_keys(who, criterion, CRITERION_KEYS)
        + missing_keys(who, criterion, CRITERION_REQUIRED)
        + check_number(who, criterion)
        + text_fields(who, criterion, ("title", "text", "seam", "unproven"))
        + check_seam_name(who, criterion, known)
        + check_varies(who, criterion)
        + check_case_table(who, criterion)
        + check_domains(who, criterion)
        + check_acceptance(who, criterion)
        + check_tests(who, criterion, by_name, locked, complete)
        + check_text_rows(who, criterion)
        + check_one_check(who, criterion)
        + check_implemented(who, criterion, complete)
        + check_proof(who, criterion, builders, complete)
        + check_coverage(who, criterion, complete)
        + check_target(who, criterion)
        + check_cites(who, criterion)
    )


def part_checks(criteria, steps):
    built = tuple(step for step in steps if isinstance(step, dict))
    names = unique(tuple(step_msp(step) for step in built))
    if names in ((), (None,)):
        return (("the done list", len(criteria)),)
    numbers = frozenset(criterion_numbers(criteria))
    return tuple(
        (
            "the part with no msp" if name is None else "part %s" % name,
            len(numbers & claimed_by(built, name)),
        )
        for name in names
    )


def claimed_by(steps, msp):
    return frozenset(number for step in steps if step_msp(step) == msp for number in step_criteria(step))


def check_done_list(criteria, steps, complete):
    large = tuple(
        warning(
            "%s holds %d checks; a part usually holds %d to %d: merge checks at one seam, "
            "cut what the intent does not need, or split the part" % (name, count, FEWEST_CHECKS, MOST_CHECKS)
        )
        for name, count in part_checks(criteria, steps)
        if count > MOST_CHECKS
    )
    small = (
        (
            warning(
                "the done list holds %d checks; a full spec holds %d to %d"
                % (len(criteria), FEWEST_CHECKS, MOST_CHECKS)
            ),
        )
        if complete and 0 < len(criteria) < FEWEST_CHECKS
        else ()
    )
    return large + small


def check_criteria(criteria, seams, steps, locked, complete):
    known = frozenset(seam_names(seams))
    builders = record_seams.builder_seams(seams)
    by_name = steps_by_name(steps)
    per_criterion = tuple(
        finding
        for index, criterion in enumerate(criteria)
        for finding in check_criterion(index, criterion, known, builders, by_name, locked, complete)
    )
    numbers = criterion_numbers(criteria)
    repeated = tuple(error("criterion number %s is duplicated" % number) for number in duplicated(numbers))
    ids = tuple(line_id for criterion in criteria for line_id in line_ids(criterion))
    shared = tuple(error("acceptance line id %s is duplicated" % line_id) for line_id in duplicated(ids))
    claimed = frozenset(number for step in steps if isinstance(step, dict) for number in step_criteria(step))
    unclaimed = tuple(
        missing("criterion %s is claimed by no step" % number, complete)
        for number in unique(numbers)
        if number not in claimed
    )
    return per_criterion + repeated + shared + unclaimed + check_done_list(criteria, steps, complete)


def check_step_keys(who, step):
    return tuple(
        error("%s holds %r, which the render script fills" % (who, key))
        if key in RENDERED_KEYS
        else error("%s has unknown key %r" % (who, key))
        for key in sorted(step)
        if key not in STEP_KEYS
    )


def is_reserved(name):
    return isinstance(name, str) and (name == RESERVED_STEP or name.startswith(RESERVED_STEP + "-"))


def check_reserved_name(step):
    if not is_reserved(step.get("name")):
        return ()
    return (error("step name %r is reserved for the rendered %s Step" % (step["name"], RESERVED_STEP)),)


def check_step_criteria(who, step, numbers):
    if "criteria" not in step:
        return ()
    claims = step["criteria"]
    if not isinstance(claims, list) or not claims or not all(isinstance(claim, str) for claim in claims):
        return (error("%s has criteria that is not a non-empty list of strings" % who),)
    unknown = tuple(
        error("%s claims unknown criterion %r" % (who, claim)) for claim in claims if claim not in numbers
    )
    repeated = tuple(
        error("%s lists criterion %r more than once" % (who, claim)) for claim in duplicated(tuple(claims))
    )
    return unknown + repeated


def check_step_task(who, step):
    if "task" in step and not isinstance(step["task"], str):
        return (error("%s has a task that is not a string" % who),)
    return ()


def check_amendment(who, step):
    if "amendment" in step and not is_count(step["amendment"], 1):
        return (error("%s has amendment that is not an integer of at least 1" % who),)
    return ()


def check_step(index, step, numbers):
    who = check_items.label(index, step)
    if not isinstance(step, dict):
        return (error("%s is not an object" % who),)
    return (
        check_step_keys(who, step)
        + missing_keys(who, step, STEP_REQUIRED)
        + check_reserved_name(step)
        + check_step_criteria(who, step, numbers)
        + check_step_task(who, step)
        + check_amendment(who, step)
        + tuple(finding for rule in ITEM_STEP_CHECKS for finding in from_items(rule(who, step)))
    )


def check_steps(steps, criteria):
    numbers = frozenset(criterion_numbers(criteria))
    per_step = tuple(finding for index, step in enumerate(steps) for finding in check_step(index, step, numbers))
    graph = check_items.after_graph(steps)
    shared = (
        check_items.check_duplicates(steps)
        + check_items.check_after_names(steps)
        + check_items.check_cycles(graph)
        + check_items.check_contracts(steps, graph)
        + check_items.check_hazards(steps, graph)
    )
    return per_step + from_items(shared)


def check_round_kind(who, entry):
    if "kind" not in entry or entry["kind"] in ROUND_KINDS and isinstance(entry["kind"], str):
        return ()
    return (error("%s has kind that is not %s" % (who, " or ".join(repr(kind) for kind in ROUND_KINDS))),)


def check_round_counts(who, entry):
    questions = entry.get("questions")
    asked = (
        ()
        if "questions" not in entry or is_count(questions, 1)
        else (error("%s has questions that is not a whole number of at least one" % who),)
    )
    ceiling = questions if is_count(questions, 1) else None
    changed = entry.get("changed")
    valid = is_count(changed, 0) and (ceiling is None or changed <= ceiling)
    answered = (
        ()
        if "changed" not in entry or valid
        else (error("%s has changed that is not a whole number from zero to its questions" % who),)
    )
    return asked + answered


def check_round(index, entry):
    who = "round %d" % (index + 1)
    if not isinstance(entry, dict):
        return (error("%s is not an object" % who),)
    return (
        unknown_keys(who, entry, ROUND_KEYS)
        + missing_keys(who, entry, ROUND_KEYS)
        + check_round_kind(who, entry)
        + check_round_counts(who, entry)
    )


def check_rounds(record):
    if "rounds" not in record:
        return ()
    rounds = record["rounds"]
    if not isinstance(rounds, list):
        return (error("record key 'rounds' is not a list"),)
    return tuple(finding for index, entry in enumerate(rounds) for finding in check_round(index, entry))


def record_locked(record):
    if "locked" not in record:
        return None
    paths = record["locked"]
    return frozenset(path for path in paths if isinstance(path, str)) if isinstance(paths, list) else frozenset()


def check_locked(record, criteria, steps, complete):
    if "locked" in record:
        shape = tuple(
            error("record locked does not match K2: %s" % message)
            for message in owned_formats.part_errors(K2, K2_LOCKED, record["locked"])
        )
    elif any(has_lines(criterion) and not record_seams.is_text_criterion(criterion) for criterion in criteria):
        shape = (missing("record has no locked list, but criteria have acceptance lines", complete),)
    else:
        shape = ()
    locked = record_locked(record) or frozenset()
    written = tuple(
        error("%s lists locked path %s" % (check_items.label(index, step), path))
        for index, step in enumerate(steps)
        if isinstance(step, dict)
        for path in check_items.shared_paths(check_items.step_files(step), locked)
    )
    return shape + written


def locked_rows(criteria):
    return tuple(test for criterion in criteria if has_lines(criterion) for test in criterion_tests(criterion))


def label_of(msp):
    return "msp %r" % msp if isinstance(msp, str) else "no msp"


def msp_label(step):
    return label_of(step.get("msp"))


def row_labels(rows, by_name):
    labels = tuple(msp_label(by_name[test["step"]]) for test in rows if test["step"] in by_name)
    return tuple(text for position, text in enumerate(labels) if text not in labels[:position])


def distinct_paths(paths):
    texts = tuple(path for path in paths if isinstance(path, str))
    keys = tuple(check_items.path_key(path) for path in texts)
    return tuple(path for position, path in enumerate(texts) if keys[position] not in keys[:position])


def rows_in(path, rows):
    key = check_items.path_key(path)
    return tuple(test for test in rows if check_items.path_key(test["file"]) == key)


def check_locked_msps(record, criteria, steps, complete):
    paths = record.get("locked")
    if not complete or not isinstance(paths, list):
        return ()
    rows = locked_rows(criteria)
    by_name = steps_by_name(steps)
    return tuple(
        error("locked file %s holds rows of Steps of %s; each locked file belongs to one msp" % (path, " and ".join(labels)))
        for path in distinct_paths(paths)
        for labels in (row_labels(rows_in(path, rows), by_name),)
        if len(labels) > 1
    )


def loading_rows(path, rows):
    return tuple(
        test
        for test in rows
        if isinstance(test.get(LOADS), list)
        if check_items.shared_paths((path,), tuple(load for load in test[LOADS] if isinstance(load, str)))
    )


def step_msp(step):
    msp = step.get("msp")
    return msp if isinstance(msp, str) else None


def unheld_loader_msps(paths, rows, steps):
    by_name = steps_by_name(steps)
    return tuple(
        (path, tuple(dict.fromkeys(step_msp(by_name[test["step"]]) for test in loading_rows(path, rows) if test["step"] in by_name)))
        for path in distinct_paths(paths)
        if not rows_in(path, rows)
    )


def unheld_locked_error(path, loader_msps, owner_labels):
    loader_labels = tuple(label_of(msp) for msp in loader_msps)
    if len(loader_labels) > 1:
        return (
            error(
                "locked file %s holds no row and is loaded by rows of Steps of %s; each locked file belongs to one msp"
                % (path, " and ".join(loader_labels))
            ),
        )
    if not loader_labels and owner_labels and "no msp" not in owner_labels:
        return (
            error(
                "locked file %s holds no row and no locked row loads it, so no msp's check-author would write it"
                % path
            ),
        )
    return ()


def check_unheld_locked(record, criteria, steps, complete):
    paths = record.get("locked")
    if not complete or not isinstance(paths, list):
        return ()
    rows = locked_rows(criteria)
    owner_labels = row_labels(rows, steps_by_name(steps))
    return tuple(
        found
        for path, loader_msps in unheld_loader_msps(paths, rows, steps)
        for found in unheld_locked_error(path, loader_msps, owner_labels)
    )


def check_owner_msps(criteria, steps, complete):
    if not complete:
        return ()
    owners = frozenset(test["step"] for test in locked_rows(criteria))
    return tuple(
        error("%s owns a locked row and has msp %r, which is not lowercase kebab-case" % (check_items.label(index, step), step["msp"]))
        for index, step in enumerate(steps)
        if isinstance(step, dict) and check_items.is_text(step.get("name")) and step["name"] in owners
        if isinstance(step.get("msp"), str) and not MSP_RE.fullmatch(step["msp"])
    )


def is_entry(entry, keys):
    return isinstance(entry, dict) and sorted(entry) == sorted(keys)


def check_probe(index, entry):
    who = "record probes entry %d" % (index + 1)
    if not is_entry(entry, PROBE_KEYS) or not all(check_items.is_text(entry[key]) for key in PROBE_KEYS):
        return (error("%s is not an object with exactly non-empty string %s" % (who, ", ".join(PROBE_KEYS))),)
    if entry["status"] in PROBE_STATUSES:
        return ()
    return (error("%s has status %r, which is not 'pass' or 'fail'" % (who, entry["status"])),)


def check_probes(record):
    if "probes" not in record:
        return ()
    probes = record["probes"]
    if not isinstance(probes, list):
        return (error("record probes is not a list"),)
    return tuple(finding for index, entry in enumerate(probes) for finding in check_probe(index, entry))


def stored_probes(record):
    probes = record.get("probes")
    return {
        (entry["check"], entry["probe"], entry["target"]): entry
        for entry in (probes if isinstance(probes, list) else ())
        if is_entry(entry, PROBE_KEYS) and all(check_items.is_text(entry[key]) for key in PROBE_KEYS)
    }


def check_probed(who, criterion, line, name, target, stored, builders):
    entry = stored.get((line["id"], name, target))
    if entry is None:
        return (error("acceptance line %s has no %s probe for %s; run surface_probe.py" % (line["id"], name, target)),)
    if entry["status"] != record_seams.FAILED:
        return ()
    if record_seams.is_blocking(criterion, entry["status"], builders):
        return (
            error(
                "%s sits at a seam the builder runs, but the %s probe of %s failed: %s"
                % (who, name, line["id"], entry["detail"])
            ),
        )
    return (
        warning(
            "%s sits at a seam the builder cannot run, and the %s probe of %s failed: %s"
            % (who, name, line["id"], entry["detail"])
        ),
    )


def check_surface_probes(record, seams, complete):
    if not complete:
        return ()
    stored = stored_probes(record)
    builders = record_seams.builder_seams(seams)
    criteria = part(record, "criteria")
    return tuple(
        finding
        for criterion, line, name, target in surface_probe.planned(record)
        for finding in check_probed(
            criterion_label(criteria.index(criterion), criterion), criterion, line, name, target, stored, builders
        )
    )


def check_unaffected_entry(index, entry):
    if is_entry(entry, UNAFFECTED_KEYS) and all(check_items.is_text(entry[key]) for key in UNAFFECTED_KEYS):
        return ()
    return (
        error(
            "record unaffected entry %d is not an object with exactly non-empty string file and reason" % (index + 1)
        ),
    )


def check_unaffected(record):
    if "unaffected" not in record:
        return ()
    entries = record["unaffected"]
    if not isinstance(entries, list):
        return (error("record unaffected is not a list"),)
    return tuple(finding for index, entry in enumerate(entries) for finding in check_unaffected_entry(index, entry))


def digest_step(step):
    return {key: step[key] for key in DIGEST_STEP_KEYS if key in step} if isinstance(step, dict) else step


def failed_results(results):
    return [entry for entry in results if not isinstance(entry, dict) or entry.get("status") != "pass"]


def without_cites(criteria):
    if not isinstance(criteria, list):
        return criteria
    return [
        {key: value for key, value in criterion.items() if key != CITES} if isinstance(criterion, dict) else criterion
        for criterion in criteria
    ]


def feasibility_digest(record, results=()):
    judged = {key: record.get(key, []) for key in DIGEST_PARTS}
    listed = record.get("steps", [])
    steps = [digest_step(step) for step in listed] if isinstance(listed, list) else listed
    sealed = {**judged, "criteria": without_cites(judged["criteria"]), "steps": steps, "failed": failed_results(results)}
    canonical = json.dumps(sealed, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def is_result(entry):
    return (
        is_entry(entry, RESULT_KEYS)
        and all(check_items.is_text(entry[key]) for key in RESULT_KEYS)
        and entry["status"] in RESULT_STATUSES
    )


def is_feasibility(value):
    return (
        is_entry(value, FEASIBILITY_KEYS)
        and isinstance(value["digest"], str)
        and DIGEST_RE.fullmatch(value["digest"]) is not None
        and isinstance(value["results"], list)
        and all(is_result(entry) for entry in value["results"])
    )


def check_feasibility_shape(record):
    if "feasibility" not in record or is_feasibility(record["feasibility"]):
        return ()
    return (
        error(
            "record feasibility is not an object with exactly a digest of 64 lowercase hex digits and results, "
            "a list of objects with exactly non-empty string check, subject, status ('pass' or 'fail') and detail"
        ),
    )


def holds_text_criterion(record):
    return any(record_seams.is_text_criterion(criterion) for criterion in part(record, "criteria"))


def target_criteria(record):
    return tuple(
        (criterion_label(index, criterion), criterion)
        for index, criterion in enumerate(part(record, "criteria"))
        if isinstance(criterion, dict) and TARGET in criterion
    )


def check_targets_judged(record, results):
    judged = frozenset(entry["subject"] for entry in results if entry["check"] == TARGET)
    return tuple(
        error("%s has a target the feasibility results do not judge; run lock_feasibility.py" % who)
        for who, criterion in target_criteria(record)
        if check_items.is_text(criterion.get("number")) and criterion["number"] not in judged
    )


def check_feasibility(record, complete):
    has_locked = isinstance(record.get("locked"), list)
    has_text = holds_text_criterion(record)
    if not complete or not (has_locked or has_text or target_criteria(record)):
        return ()
    if "feasibility" not in record:
        absent = NO_FEASIBILITY if has_locked else NO_TEXT_FEASIBILITY if has_text else NO_TARGET_FEASIBILITY
        return (error(absent),)
    feasibility = record["feasibility"]
    if not is_feasibility(feasibility):
        return ()
    current = feasibility_digest(record, feasibility["results"])
    stale = () if feasibility["digest"] == current else (error(STALE_FEASIBILITY),)
    failed = tuple(
        error("feasibility check %s of %s failed: %s" % (entry["check"], entry["subject"], entry["detail"]))
        for entry in feasibility["results"]
        if entry["status"] != "pass"
    )
    return stale + failed + check_targets_judged(record, feasibility["results"])


def check_stopped(record, complete):
    if not complete or record.get("status") != STOPPED:
        return ()
    stop = record.get("stop")
    reason = stop.get("reason") if isinstance(stop, dict) else None
    return (error("record status is stopped: %s" % (reason if check_items.is_text(reason) else "no stop reason")),)


def check_stop(record):
    stopped = record.get("status") == STOPPED
    if "stop" not in record:
        return (error("record status is 'stopped' but the record has no stop"),) if stopped else ()
    if not stopped:
        return (error("record has stop but its status is not 'stopped'"),)
    stop = record["stop"]
    if is_entry(stop, STOP_KEYS) and all(check_items.is_text(stop[key]) for key in STOP_KEYS):
        return ()
    return (error("record stop is not an object with exactly non-empty string phase and reason"),)


def is_repeated(entry):
    return is_entry(entry, REPEATED_KEYS) and check_items.is_text(entry["kind"]) and is_count(entry["count"], 2)


def check_outcomes(record, complete):
    if "outcomes" not in record:
        return (error("record has no outcomes; run outcomes.py before planning"),) if complete else ()
    outcomes = record["outcomes"]
    if not is_entry(outcomes, OUTCOME_KEYS):
        return (error("record outcomes is not an object with exactly store, entries and repeated"),)
    repeated = outcomes["repeated"]
    rules = (
        ("store", check_items.is_text(outcomes["store"]), "a non-empty string"),
        ("entries", is_count(outcomes["entries"], 0), "an integer of at least 0"),
        (
            "repeated",
            isinstance(repeated, list) and all(is_repeated(entry) for entry in repeated),
            "a list of objects with exactly a non-empty string kind and an integer count of at least 2",
        ),
    )
    return tuple(
        error("record outcomes has %s that is not %s" % (key, shape)) for key, valid, shape in rules if not valid
    )


def is_uncited(entry):
    return (
        is_entry(entry, UNCITED_KEYS)
        and all(check_items.is_text(entry[key]) for key in UNCITED_KEYS)
        and entry["kind"] in UNCITED_KINDS
    )


def check_uncited(record):
    if UNCITED not in record:
        return ()
    entries = record[UNCITED]
    if not isinstance(entries, list):
        return (error("record key 'uncited' is not a list"),)
    return tuple(
        error(
            "uncited entry %d is not an object with exactly a non-empty string text and a kind that is %s"
            % (index + 1, " or ".join(repr(kind) for kind in UNCITED_KINDS))
        )
        for index, entry in enumerate(entries)
        if not is_uncited(entry)
    )


def check(text, complete=False):
    try:
        record = json.loads(text)
    except (ValueError, RecursionError) as exc:
        return (error("record is not valid JSON: %s" % exc),)
    if not check_items.is_unicode(record):
        return (error(NOT_UNICODE),)
    if not isinstance(record, dict):
        return (error("record is not a JSON object"),)
    seams = part(record, "seams")
    criteria = part(record, "criteria")
    steps = part(record, "steps")
    return (
        check_shape(record)
        + check_seams(seams, criteria, complete)
        + check_criteria(criteria, seams, steps, record_locked(record), complete)
        + check_steps(steps, criteria)
        + check_locked(record, criteria, steps, complete)
        + check_locked_msps(record, criteria, steps, complete)
        + check_unheld_locked(record, criteria, steps, complete)
        + check_owner_msps(criteria, steps, complete)
        + check_probes(record)
        + check_surface_probes(record, seams, complete)
        + check_unaffected(record)
        + check_uncited(record)
        + check_feasibility_shape(record)
        + check_feasibility(record, complete)
        + check_stop(record)
        + check_stopped(record, complete)
        + check_outcomes(record, complete)
        + check_rounds(record)
        + check_missing_parts(record, complete)
    )


def parse_arguments(argv):
    flags = tuple(argument for argument in argv if argument == COMPLETE)
    paths = tuple(argument for argument in argv if argument != COMPLETE)
    if len(flags) > 1 or len(paths) != 1 or paths[0].startswith("-"):
        return None
    return paths[0], bool(flags)


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def finding_counts(code, severities):
    if code == CANNOT_RUN:
        return {"errors": None, "warnings": None}
    return {"errors": severities.count("error"), "warnings": severities.count("warning")}


def list_counts(text):
    try:
        record = json.loads(text) if text is not None else None
    except (ValueError, RecursionError):
        record = None
    values = record if isinstance(record, dict) else {}
    return {name: len(values[name]) if isinstance(values.get(name), list) else None for name in COUNTED_LISTS}


def record_outcome(spec_path, event, fields):
    if not metrics_record.loaded_copy(os.environ):
        return
    resolved = os.path.abspath(spec_path)
    slug = metrics_record.slug_of(resolved)
    tree = None if slug is None else metrics_record.work_tree(os.path.dirname(resolved))
    if tree is not None:
        metrics_record.record_event(os.environ, tree, slug, event, fields)


def checked(path, text, complete):
    if text is None:
        print("cannot read: " + path, file=sys.stderr)
        return CANNOT_RUN, ()
    findings = check(text, complete)
    for severity, message in findings:
        print("%s: %s" % (severity, message))
    return 1 if any(severity == "error" for severity, _ in findings) else 0, findings


def outcome_fields(code, findings, text, complete):
    counts = finding_counts(code, tuple(severity for severity, _ in findings))
    if complete:
        return dict({"exit": code}, **counts)
    return dict({"exit": code}, **counts, **list_counts(text))


def main(argv):
    arguments = parse_arguments(argv)
    if arguments is None:
        print(USAGE, file=sys.stderr)
        return CANNOT_RUN
    path, complete = arguments
    text = read_text(path)
    code, findings = checked(path, text, complete)
    event = COMPLETE_CHECKED if complete else RECORDED
    record_outcome(path, event, outcome_fields(code, findings, text, complete))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
