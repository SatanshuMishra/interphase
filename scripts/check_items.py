import hashlib
import importlib.util
import json
import os
import pathlib
import posixpath
import re
import sys

FIELDS = frozenset(
    (
        "name",
        "task",
        "files",
        "source",
        "acceptance",
        "after",
        "contract_group",
        "type",
        "complexity",
        "file_notes",
        "msp",
        "spec_ref",
        "assumptions",
        "role",
    )
)
REQUIRED = ("name", "task", "files", "source", "acceptance")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(\d+(?:\.\d+)*)\.?[ \t]+(.*?)[ \t]*$")
FENCE_RE = re.compile(r"^ {0,3}(```|~~~)")
USAGE = "usage: python3 check_items.py [--amendment] ITEMS"
CRITERIA_SECTION = "test seams"
CHECK_AUTHOR = "check-author"
AMENDMENT = "--amendment"
CHECKED = "items.checked"
CANNOT_RUN = 2
UNCLAIMED = ("acceptance criterion ", " is claimed by no step's spec_ref")
SCRIPT_EXTENSIONS = (".js", ".jsx", ".mjs", ".ts", ".tsx")
EXPORT_FILES = (
    ("__init__.py", (".py",)),
    ("index.js", SCRIPT_EXTENSIONS),
    ("index.jsx", SCRIPT_EXTENSIONS),
    ("index.mjs", SCRIPT_EXTENSIONS),
    ("index.ts", SCRIPT_EXTENSIONS),
    ("index.tsx", SCRIPT_EXTENSIONS),
    ("mod.rs", (".rs",)),
)


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


metrics_record = load_sibling("metrics_record")


def error(message):
    return ("error", 0, message)


def warning(message):
    return ("warning", 0, message)


def is_text(value):
    return isinstance(value, str) and value != ""


def is_unicode(value):
    try:
        json.dumps(value, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def is_text_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def label(index, step):
    name = step.get("name") if isinstance(step, dict) else None
    return "step %r" % name if isinstance(name, str) else "step %d" % (index + 1)


def check_fields(who, step):
    unknown = tuple(
        error("%s has unknown field %r" % (who, key)) for key in sorted(step) if key not in FIELDS
    )
    missing = tuple(
        error("%s lacks required field %r" % (who, key)) for key in REQUIRED if key not in step
    )
    return unknown + missing


def check_name(who, step):
    if "name" not in step:
        return ()
    name = step["name"]
    if not isinstance(name, str) or not NAME_RE.match(name):
        return (error("%s has a name that is not lowercase kebab-case" % who),)
    return ()


def check_task(who, step):
    if "task" in step and not is_text(step["task"]):
        return (error("%s has a task that is not a non-empty string" % who),)
    return ()


def bad_path(path):
    return os.path.isabs(path) or path.startswith("\\") or ".." in re.split(r"[\\/]", path)


def check_files(who, step):
    if "files" not in step:
        return ()
    files = step["files"]
    if not isinstance(files, list) or not files or not all(is_text(item) for item in files):
        return (error("%s has files that is not a non-empty list of non-empty strings" % who),)
    return tuple(
        error("%s has files entry %r that is absolute or holds a '..' segment" % (who, path))
        for path in files
        if bad_path(path)
    )


def is_author(step):
    return isinstance(step, dict) and step.get("role") == CHECK_AUTHOR


def check_role(who, step):
    if "role" in step and step["role"] != CHECK_AUTHOR:
        return (error("%s has role %r; the only allowed role is %r" % (who, step["role"], CHECK_AUTHOR)),)
    return ()


def step_files(step):
    files = step.get("files")
    return frozenset(item for item in files if isinstance(item, str)) if isinstance(files, list) else frozenset()


def path_key(path):
    return posixpath.normpath(path).casefold()


def path_keys(paths):
    return frozenset(path_key(path) for path in paths)


def shared_paths(paths, others):
    keys = path_keys(others)
    return tuple(path for path in sorted(paths) if path_key(path) in keys)


def well_formed_entry(entry):
    return isinstance(entry, dict) and is_text(entry.get("file")) and is_text(entry.get("test"))


def check_acceptance_entry(who, entry):
    if not well_formed_entry(entry):
        return (error("%s has an acceptance entry that is not an object with non-empty string file and test" % who),)
    return ()


def check_acceptance(who, step):
    if "acceptance" not in step:
        return ()
    acceptance = step["acceptance"]
    if not isinstance(acceptance, list):
        return (error("%s has acceptance that is not a list" % who),)
    if is_author(step):
        return (error("%s has role %s, so its acceptance must be empty" % (who, CHECK_AUTHOR)),) if acceptance else ()
    if not acceptance:
        return (warning("%s has an empty acceptance list" % who),)
    return tuple(finding for entry in acceptance for finding in check_acceptance_entry(who, entry))


def check_after_shape(who, step):
    if "after" in step and not is_text_list(step["after"]):
        return (error("%s has after that is not a list of strings" % who),)
    return ()


def check_source_shape(who, step):
    if "source" not in step:
        return ()
    source = step["source"]
    if not isinstance(source, dict):
        return (error("%s has a source that is not an object" % who),)
    path = source.get("path")
    sha = source.get("sha256")
    path_findings = () if isinstance(path, str) and os.path.isabs(path) else (
        error("%s has a source.path that is not absolute" % who),
    )
    sha_findings = () if isinstance(sha, str) and SHA_RE.match(sha) else (
        error("%s has a source.sha256 that is not 64 lowercase hex digits" % who),
    )
    return path_findings + sha_findings


def check_type(who, step):
    if "type" not in step:
        return ()
    if step["type"] != "contract":
        return (error("%s has type %r; the only allowed type is 'contract'" % (who, step["type"])),)
    if "contract_group" not in step:
        return (error("%s has type 'contract' but no contract_group" % who),)
    return ()


def check_complexity(who, step):
    if "complexity" in step and step["complexity"] not in ("simple", "complex"):
        return (error("%s has complexity that is not 'simple' or 'complex'" % who),)
    return ()


def check_file_notes(who, step):
    if "file_notes" not in step:
        return ()
    notes = step["file_notes"]
    if not isinstance(notes, dict) or not all(isinstance(value, str) for value in notes.values()):
        return (error("%s has file_notes that is not an object of string values" % who),)
    files = step_files(step)
    return tuple(
        error("%s has file_notes key %r that is not in its files" % (who, key))
        for key in sorted(notes)
        if key not in files
    )


def check_labels(who, step):
    return tuple(
        error("%s has %s that is not a non-empty string" % (who, key))
        for key in ("msp", "contract_group")
        if key in step and not is_text(step[key])
    )


def check_assumptions(who, step):
    if "assumptions" not in step:
        return ()
    assumptions = step["assumptions"]
    if not is_text_list(assumptions):
        return (error("%s has assumptions that is not a list of strings" % who),)
    return ()


def check_spec_ref_shape(who, step):
    if "spec_ref" not in step:
        return (warning("%s has no spec_ref" % who),)
    if not is_text_list(step["spec_ref"]):
        return (error("%s has spec_ref that is not a list of strings" % who),)
    return ()


STEP_CHECKS = (
    check_fields,
    check_name,
    check_task,
    check_files,
    check_acceptance,
    check_after_shape,
    check_source_shape,
    check_type,
    check_complexity,
    check_file_notes,
    check_labels,
    check_assumptions,
    check_spec_ref_shape,
    check_role,
)


def check_step(index, step):
    who = label(index, step)
    if not isinstance(step, dict):
        return (error("%s is not an object" % who),)
    return tuple(finding for check in STEP_CHECKS for finding in check(who, step))


def named_steps(steps):
    return tuple(
        (index, step)
        for index, step in enumerate(steps)
        if isinstance(step, dict) and isinstance(step.get("name"), str)
    )


def check_duplicates(steps):
    names = tuple(step["name"] for _, step in named_steps(steps))
    duplicated = sorted(frozenset(name for name in names if names.count(name) > 1))
    return tuple(error("step %r: name is duplicated" % name) for name in duplicated)


def after_list(step):
    after = step.get("after", ())
    return tuple(after) if is_text_list(after) else ()


def after_graph(steps):
    pairs = tuple((step["name"], after_list(step)) for _, step in named_steps(steps))
    names = frozenset(name for name, _ in pairs)
    return {name: tuple(dep for dep in deps if dep in names) for name, deps in pairs}


def reachable(graph, start):
    seen = frozenset()
    frontier = frozenset(graph.get(start, ()))
    while frontier:
        seen = seen | frontier
        frontier = frozenset(dep for node in frontier for dep in graph.get(node, ())) - seen
    return seen


def check_after_names(steps):
    names = frozenset(step["name"] for _, step in named_steps(steps))
    return tuple(
        error("%s: after names unknown step %r" % (label(index, step), dep))
        for index, step in enumerate(steps)
        if isinstance(step, dict)
        for dep in after_list(step)
        if dep not in names
    )


def check_cycles(graph):
    members = sorted(name for name in graph if name in reachable(graph, name))
    if not members:
        return ()
    return (error("after edges form a cycle among steps: %s" % ", ".join(members)),)


def check_sources(steps):
    sourced = tuple(
        (index, step) for index, step in enumerate(steps) if isinstance(step, dict) and "source" in step
    )
    if not sourced:
        return ()
    first = sourced[0][1]["source"]
    return tuple(
        error("%s: source differs from the first step's source" % label(index, step))
        for index, step in sourced[1:]
        if step["source"] != first
    )


def contract_groups(steps):
    groups = sorted(
        frozenset(
            step["contract_group"]
            for _, step in named_steps(steps)
            if is_text(step.get("contract_group"))
        )
    )
    return tuple(
        (group, tuple(step for _, step in named_steps(steps) if step.get("contract_group") == group))
        for group in groups
    )


def check_group(group, members, graph):
    contracts = tuple(step["name"] for step in members if step.get("type") == "contract")
    if len(contracts) > 1:
        return (error("contract_group %r has more than one contract step: %s" % (group, ", ".join(contracts))),)
    if not contracts:
        return ()
    contract = contracts[0]
    return tuple(
        error(
            "step %r: in contract_group %r but does not reach contract step %r through after"
            % (step["name"], group, contract)
        )
        for step in members
        if step["name"] != contract and contract not in reachable(graph, step["name"])
    )


def check_contracts(steps, graph):
    return tuple(
        finding for group, members in contract_groups(steps) for finding in check_group(group, members, graph)
    )


def linked(graph, first, second):
    return second in reachable(graph, first) or first in reachable(graph, second)


def check_shared_files(steps, graph):
    named = tuple(step for _, step in named_steps(steps))
    return tuple(
        warning(
            "steps %r and %r share file %r with no order between them; order them with after"
            % (first["name"], second["name"], path)
        )
        for position, first in enumerate(named)
        for second in named[position + 1 :]
        if not linked(graph, first["name"], second["name"])
        for path in shared_paths(step_files(first), step_files(second))
    )


def export_extensions(path):
    name = path.rpartition("/")[2]
    return next((extensions for export, extensions in EXPORT_FILES if export == name), ())


def folder_modules(folder, extensions, export, files):
    prefix = folder + "/"
    return tuple(
        path
        for path in sorted(files)
        if path.startswith(prefix)
        and "/" not in path[len(prefix) :]
        and path != export
        and path.endswith(extensions)
    )


def check_export_file(position, step, export, named, graph):
    folder = export.rpartition("/")[0]
    extensions = export_extensions(export)
    if not folder or not extensions:
        return ()
    before = reachable(graph, step["name"])
    return tuple(
        warning(
            "step %r writes export file %r but does not come after step %r, which writes %r in the same folder"
            % (step["name"], export, other["name"], modules[0])
        )
        for other_position, other in enumerate(named)
        if other_position != position and other["name"] not in before
        for modules in (folder_modules(folder, extensions, export, step_files(other)),)
        if modules
    )


def check_export_files(steps, graph):
    named = tuple(step for _, step in named_steps(steps))
    return tuple(
        finding
        for position, step in enumerate(named)
        for export in sorted(step_files(step))
        for finding in check_export_file(position, step, export, named, graph)
    )


def authored_before(step, steps, graph):
    before = reachable(graph, step["name"]) if isinstance(step.get("name"), str) else frozenset()
    return frozenset(
        path for _, other in named_steps(steps) if is_author(other) and other["name"] in before for path in step_files(other)
    )


def entries(step):
    acceptance = step.get("acceptance")
    return tuple(entry for entry in acceptance if well_formed_entry(entry)) if isinstance(acceptance, list) else ()


def check_acceptance_files(steps, graph):
    return tuple(
        error(
            "%s has acceptance file %r that is not in its files or the files of a %s step it comes after"
            % (label(index, step), entry["file"], CHECK_AUTHOR)
        )
        for index, step in enumerate(steps)
        if isinstance(step, dict)
        for allowed in (path_keys(step_files(step) | authored_before(step, steps, graph)),)
        for entry in entries(step)
        if path_key(entry["file"]) not in allowed
    )


def check_author_order(steps):
    first = next((index for index, step in enumerate(steps) if not is_author(step)), len(steps))
    return tuple(
        error(
            "%s has role %s but comes after %s, which does not; %s steps come first"
            % (label(index, step), CHECK_AUTHOR, label(first, steps[first]), CHECK_AUTHOR)
        )
        for index, step in enumerate(steps)
        if index > first and is_author(step)
    )


def msp_of(step):
    msp = step.get("msp")
    return msp if isinstance(msp, str) else None


def author_msp(author):
    return None if author.get("name") == CHECK_AUTHOR else msp_of(author)


def describe_msp(msp):
    return "no msp" if msp is None else "msp %r" % msp


def check_author_msps(authors):
    return tuple(
        error(
            "%s steps %r and %r both carry %s; each %s step needs its own msp"
            % (CHECK_AUTHOR, first["name"], second["name"], describe_msp(author_msp(first)), CHECK_AUTHOR)
        )
        for position, second in enumerate(authors)
        for first in (next(author for author in authors[:position + 1] if author_msp(author) == author_msp(second)),)
        if first is not second
    )


def check_lock_leakage(others, authors):
    return tuple(
        error(
            "%s with %s has acceptance file %r, which %s step %r with %s writes"
            % (
                label(index, step),
                describe_msp(msp_of(step)),
                entry["file"],
                CHECK_AUTHOR,
                author["name"],
                describe_msp(author_msp(author)),
            )
        )
        for index, step in others
        for entry in entries(step)
        for author in authors
        if author_msp(author) is not None
        and author_msp(author) != msp_of(step)
        and path_key(entry["file"]) in path_keys(step_files(author))
    )


def naming_msps(others, path):
    return tuple(
        sorted(
            frozenset(
                describe_msp(msp_of(step))
                for _, step in others
                for entry in entries(step)
                if path_key(entry["file"]) == path_key(path)
            )
        )
    )


def check_unlabelled_split(others, authors):
    return tuple(
        error(
            "%s step %r writes file %r, which acceptance entries of steps with %s name; "
            "a locked file belongs to one msp" % (CHECK_AUTHOR, author["name"], path, " and ".join(msps))
        )
        for author in authors
        if author_msp(author) is None
        for path in sorted(step_files(author))
        for msps in (naming_msps(others, path),)
        if len(msps) > 1
    )


def check_author_lane(steps):
    authors = tuple(step for _, step in named_steps(steps) if is_author(step))
    others = tuple((index, step) for index, step in enumerate(steps) if isinstance(step, dict) and not is_author(step))
    unordered = tuple(
        error("%s does not name %s step %r in its after" % (label(index, step), CHECK_AUTHOR, author["name"]))
        for index, step in others
        for author in authors
        if author_msp(author) == msp_of(step) and author["name"] not in after_list(step)
    )
    written = tuple(
        error("%s lists file %r, which %s step %r writes" % (label(index, step), path, CHECK_AUTHOR, author["name"]))
        for index, step in others
        for author in authors
        for path in shared_paths(step_files(step), step_files(author))
    )
    return (
        check_author_order(steps)
        + check_author_msps(authors)
        + unordered
        + check_lock_leakage(others, authors)
        + check_unlabelled_split(others, authors)
        + written
    )


def check_hazards(steps, graph):
    return check_shared_files(steps, graph) + check_export_files(steps, graph)


def parse_headings(text):
    in_fence = False
    headings = []
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        match = None if in_fence else HEADING_RE.match(line)
        if match:
            headings.append((len(match.group(1)), match.group(2), match.group(3)))
    return tuple(headings)


def spec_source(steps):
    source = next(
        (step["source"] for step in steps if isinstance(step, dict) and isinstance(step.get("source"), dict)),
        None,
    )
    if source is None:
        return None
    path = source.get("path")
    sha = source.get("sha256")
    if not isinstance(path, str) or not os.path.isabs(path):
        return None
    return (path, sha if isinstance(sha, str) and SHA_RE.match(sha) else None)


def read_spec(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return None


def ref_numbers(ref, headings):
    return tuple(number for _, number, title in headings if ref in (number, title, "%s %s" % (number, title)))


def spec_refs(step):
    refs = step.get("spec_ref", ())
    return tuple(refs) if is_text_list(refs) else ()


def check_spec_refs(steps, headings):
    return tuple(
        error("%s: spec_ref %r matches no numbered heading in the spec" % (label(index, step), ref))
        for index, step in enumerate(steps)
        if isinstance(step, dict)
        for ref in spec_refs(step)
        if not ref_numbers(ref, headings)
    )


def criteria_start(headings):
    return next(
        (
            position
            for position, (level, _, title) in enumerate(headings)
            if level == 2 and title.strip().lower() == CRITERIA_SECTION
        ),
        None,
    )


def section_body(headings, start):
    end = next(
        (position for position in range(start + 1, len(headings)) if headings[position][0] <= 2),
        len(headings),
    )
    return headings[start + 1 : end]


def acceptance_criteria(headings):
    start = criteria_start(headings)
    if start is None:
        return (None, ())
    section = headings[start][1]
    criteria = tuple(
        (number, title)
        for level, number, title in section_body(headings, start)
        if level >= 3 and number.startswith(section + ".")
    )
    return (section, criteria)


def leaf_criteria(criteria):
    numbers = tuple(number for number, _ in criteria)
    return tuple(
        (number, title)
        for number, title in criteria
        if not any(other.startswith(number + ".") for other in numbers)
    )


def claimed_numbers(step, headings, section):
    return frozenset(
        number for ref in spec_refs(step) for number in ref_numbers(ref, headings) if number != section
    )


def covers(number, criterion):
    return criterion == number or criterion.startswith(number + ".")


def claims_criterion(numbers, criteria):
    return any(
        covers(number, criterion) or number.startswith(criterion + ".")
        for number in numbers
        for criterion, _ in criteria
    )


def check_criteria(steps, headings):
    section, criteria = acceptance_criteria(headings)
    if not criteria:
        return (warning("spec has no numbered acceptance criteria to trace"),)
    claimed = frozenset(
        number
        for step in steps
        if isinstance(step, dict)
        for number in claimed_numbers(step, headings, section)
    )
    unclaimed = tuple(
        error("acceptance criterion %s %s is claimed by no step's spec_ref" % (number, title))
        for number, title in leaf_criteria(criteria)
        if not any(covers(item, number) for item in claimed)
    )
    idle = tuple(
        warning("%s claims no acceptance criterion" % label(index, step))
        for index, step in named_steps(steps)
        if not claims_criterion(claimed_numbers(step, headings, section), criteria)
    )
    return unclaimed + idle


def check_spec_data(steps, data):
    source = spec_source(steps)
    if source is None:
        return ()
    return check_spec_bytes(steps, source[0], source[1], data)


def check_spec(steps):
    source = spec_source(steps)
    if source is None:
        return ()
    path, sha = source
    data = read_spec(path)
    if data is None:
        return (error("spec file %s is missing" % path),)
    return check_spec_bytes(steps, path, sha, data)


def check_spec_bytes(steps, path, sha, data):
    digest = hashlib.sha256(data).hexdigest()
    mismatch = (
        (error("sha256 mismatch for %s: items say %s, file is %s" % (path, sha, digest)),)
        if sha is not None and sha != digest
        else ()
    )
    headings = parse_headings(data.decode("utf-8", errors="replace"))
    return mismatch + check_spec_refs(steps, headings) + check_criteria(steps, headings)


def check_step_rules(steps):
    graph = after_graph(steps)
    per_step = tuple(finding for index, step in enumerate(steps) for finding in check_step(index, step))
    return (
        per_step
        + check_duplicates(steps)
        + check_after_names(steps)
        + check_cycles(graph)
        + check_sources(steps)
        + check_contracts(steps, graph)
        + check_acceptance_files(steps, graph)
        + check_author_lane(steps)
        + check_hazards(steps, graph)
    )


def check_text(text):
    try:
        steps = json.loads(text)
    except ValueError as exc:
        return (error("items file is not valid JSON: %s" % exc),)
    return check_value(steps, check_spec)


def shape_findings(steps):
    if not isinstance(steps, list):
        return (error("items file is not a JSON array"),)
    if not steps:
        return (error("items file is an empty array"),)
    return ()


def check_value(steps, spec_check):
    return shape_findings(steps) or check_step_rules(steps) + spec_check(steps)


def check_file(path):
    with open(path, "r", encoding="utf-8") as handle:
        return check_text(handle.read())


def parse_arguments(argv):
    flags = tuple(argument for argument in argv if argument == AMENDMENT)
    paths = tuple(argument for argument in argv if argument != AMENDMENT)
    if len(flags) > 1 or len(paths) != 1:
        return None
    return paths[0], bool(flags)


def unclaimed(finding):
    message = finding[2]
    return message.startswith(UNCLAIMED[0]) and message.endswith(UNCLAIMED[1])


def amendment_findings(findings):
    return tuple(finding for finding in findings if not unclaimed(finding))


def finding_counts(code, severities):
    if code == CANNOT_RUN:
        return {"errors": None, "warnings": None}
    return {"errors": severities.count("error"), "warnings": severities.count("warning")}


def record_outcome(spec_path, event, fields):
    if not metrics_record.loaded_copy(os.environ):
        return
    resolved = os.path.abspath(spec_path)
    slug = metrics_record.slug_of(resolved)
    tree = None if slug is None else metrics_record.work_tree(os.path.dirname(resolved))
    if tree is not None:
        metrics_record.record_event(os.environ, tree, slug, event, fields)


def checked(path, amendment):
    try:
        found = check_file(path)
    except (OSError, UnicodeDecodeError) as exc:
        print("error: cannot read %s: %s" % (path, exc))
        return CANNOT_RUN, ()
    findings = amendment_findings(found) if amendment else found
    for severity, _, message in findings:
        print("%s: %s" % (severity, message))
    return 1 if any(severity == "error" for severity, _, _ in findings) else 0, findings


def main(argv):
    arguments = parse_arguments(argv)
    if arguments is None:
        print(USAGE, file=sys.stderr)
        return CANNOT_RUN
    path, amendment = arguments
    code, findings = checked(path, amendment)
    counts = finding_counts(code, tuple(severity for severity, _, _ in findings))
    record_outcome(path, CHECKED, dict({"exit": code}, **counts, amendment=amendment))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
