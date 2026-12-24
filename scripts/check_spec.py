import functools
import importlib.util
import os
import pathlib
import re
import sys

NUMBERED = re.compile(r"^## (\d+)\. (.+)$")
LEVEL_TWO = re.compile(r"^## ")
PLACEHOLDER = re.compile(r"\{\{")
MARKER = re.compile(r"\b(TBD|TODO|FIXME|XXX)\b")
VAGUE_WORDS = (
    "robust", "intuitive", "user-friendly", "seamless", "seamlessly", "fast",
    "quickly", "easy", "easily", "simple", "simply", "gracefully", "reasonable",
    "appropriate", "appropriately", "efficient", "efficiently", "scalable",
    "flexible", "clean", "nice", "better", "optimal",
)
VAGUE = re.compile(r"\b(" + "|".join(re.escape(word) for word in VAGUE_WORDS) + r")\b", re.IGNORECASE)
SEAM_SECTION = "test seams"
INTENT_SECTION = "intent"
ASSUMPTIONS = "### Assumptions"
UP_TO_LEVEL_THREE = re.compile(r"^#{1,3} ")
INTENT_LINE = re.compile(r"^- (I\d+) \S")
INTENT_SHAPE = re.compile(r"^- I\d+ [A-Z][^:]*: \S")
INFERRED_OPENING = "(inferred"
INFERRED_MARKER = " (inferred)"
RELIES = re.compile(r"\brelies on (I\d+)\b", re.IGNORECASE)
NONE_LINE = "- None"
FAILURE_INPUT = re.compile(r"^- F(\d+)\b")
FAILURE_INPUT_SHAPE = re.compile(r"^- F\d+ \S.*?: \S")
MOST_FAILURE_INPUTS = 5
FAILURE_HEADING = re.compile(r"^#{2,3} (?:\d+\. )?Likely failure inputs\s*$")
CONTINUATION = re.compile(r"^\s+\S")
USAGE = "usage: check_spec.py --template TEMPLATE SPEC"
CHECKED = "spec.checked"
CANNOT_RUN = 2


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


metrics_record = load_sibling("metrics_record")


def numbered_headings(lines):
    return tuple(
        (number, line.rstrip())
        for number, line in enumerate(lines, start=1)
        if NUMBERED.match(line.rstrip())
    )


def level_two_lines(lines):
    return tuple(
        number for number, line in enumerate(lines, start=1) if LEVEL_TWO.match(line)
    )


def section_body(lines, start, boundaries):
    following = tuple(number for number in boundaries if number > start)
    end = following[0] if following else len(lines) + 1
    return tuple(lines[start:end - 1])


def missing_sections(template_headings, spec_headings):
    present = frozenset(heading for _, heading in spec_headings)
    return tuple(
        ("error", 0, "missing section: " + heading)
        for _, heading in template_headings
        if heading not in present
    )


def out_of_order(template_headings, spec_headings):
    positions = {heading: index for index, (_, heading) in enumerate(template_headings)}
    ranked = tuple(
        (number, heading, positions[heading])
        for number, heading in spec_headings
        if heading in positions
    )
    return tuple(
        ("error", current[0], "line {}: out of order: {} comes after {}".format(current[0], current[1], previous[1]))
        for previous, current in zip(ranked, ranked[1:])
        if current[2] <= previous[2]
    )


def unnumbered_headings(lines):
    return tuple(
        ("error", number, "line {}: unnumbered heading: {}".format(number, line.rstrip()))
        for number, line in enumerate(lines, start=1)
        if LEVEL_TWO.match(line) and not NUMBERED.match(line.rstrip())
    )


def placeholders(lines):
    return tuple(
        ("error", number, "line {}: placeholder left in spec".format(number))
        for number, line in enumerate(lines, start=1)
        if PLACEHOLDER.search(line)
    )


def unfinished_markers(lines):
    return tuple(
        ("error", number, "line {}: unfinished marker {}".format(number, match.group(1)))
        for number, line in enumerate(lines, start=1)
        for match in MARKER.finditer(line)
    )


def empty_sections(lines, spec_headings):
    boundaries = level_two_lines(lines)
    return tuple(
        ("error", number, "line {}: empty section: {}".format(number, heading))
        for number, heading in spec_headings
        if not any(line.strip() for line in section_body(lines, number, boundaries))
    )


def criterion_heading(number):
    return re.compile(r"^#{3,6}[ \t]+" + re.escape(number) + r"\.\d+(\.\d+)*\.?[ \t]+\S")


def seam_sections(spec_headings):
    matches = tuple((line_number, NUMBERED.match(heading)) for line_number, heading in spec_headings)
    return tuple(
        (line_number, match.group(1))
        for line_number, match in matches
        if match.group(2).strip().lower() == SEAM_SECTION
    )


def unnumbered_criteria(lines, spec_headings):
    boundaries = level_two_lines(lines)
    return tuple(
        ("error", line_number, "line {}: test seams has no numbered criterion heading such as ### {}.1".format(line_number, number))
        for line_number, number in seam_sections(spec_headings)
        if not any(criterion_heading(number).match(line) for line in section_body(lines, line_number, boundaries))
    )


def intent_ids(lines, spec_headings):
    boundaries = level_two_lines(lines)
    return tuple(
        match.group(1)
        for line_number, heading in spec_headings
        if heading_title(heading).lower() == INTENT_SECTION
        for match in (INTENT_LINE.match(line) for line in section_body(lines, line_number, boundaries))
        if match
    )


def missing_intent(lines, spec_headings):
    intent = tuple(number for number, heading in spec_headings if heading_title(heading).lower() == INTENT_SECTION)
    if not intent or intent_ids(lines, spec_headings):
        return ()
    return (("error", intent[0], "line {}: intent has no line such as - I1 Goal: <goal>".format(intent[0])),)


def intent_lines(lines, spec_headings):
    boundaries = level_two_lines(lines)
    return tuple(
        (offset, line.rstrip(), match.group(1))
        for line_number, heading in spec_headings
        if heading_title(heading).lower() == INTENT_SECTION
        for offset, line in enumerate(section_body(lines, line_number, boundaries), start=line_number + 1)
        for match in (INTENT_LINE.match(line),)
        if match
    )


def intent_line_faults(number, line, intent_id, seen):
    inferred_openings = line.lower().count(INFERRED_OPENING)
    return (
        (("error", number, "line {}: intent line {} is not shaped - {} <Kind>: <text>".format(number, intent_id, intent_id)),)
        * (not INTENT_SHAPE.match(line))
        + (
            (
                "error",
                number,
                'line {}: intent line {} carries (inferred) other than as its last word; end it with " (inferred)" in the spec and the decisions file'.format(
                    number, intent_id
                ),
            ),
        )
        * (inferred_openings > 0 and (inferred_openings > 1 or not line.endswith(INFERRED_MARKER)))
        + (("error", number, "line {}: intent line {} repeats an earlier id".format(number, intent_id)),)
        * (intent_id in seen)
    )


def intent_shape(lines, spec_headings):
    found = intent_lines(lines, spec_headings)
    return tuple(
        fault
        for position, (number, line, intent_id) in enumerate(found)
        for fault in intent_line_faults(number, line, intent_id, frozenset(item[2] for item in found[:position]))
    )


def unknown_intent(lines, spec_headings):
    known = frozenset(intent_ids(lines, spec_headings))
    return tuple(
        ("error", number, "line {}: relies on {}, which is not an intent line".format(number, match.group(1)))
        for number, line in enumerate(lines, start=1)
        for match in RELIES.finditer(line)
        if match.group(1) not in known
    )


def assumption_lines(lines):
    starts = tuple(number for number, line in enumerate(lines, start=1) if line.rstrip() == ASSUMPTIONS)
    boundaries = tuple(number for number, line in enumerate(lines, start=1) if UP_TO_LEVEL_THREE.match(line))
    return tuple(
        (offset, line)
        for start in starts
        for offset, line in enumerate(section_body(lines, start, boundaries), start=start + 1)
        if line.startswith("- ") and line.rstrip() != NONE_LINE
    )


def uncited_assumptions(lines):
    return tuple(
        ("error", number, "line {}: assumption cites no intent line; end it with (relies on I<n>)".format(number))
        for number, line in assumption_lines(lines)
        if not RELIES.search(line)
    )


def failure_section(lines):
    boundaries = tuple(number for number, line in enumerate(lines, start=1) if UP_TO_LEVEL_THREE.match(line))
    return tuple(
        (offset, line.rstrip())
        for start, heading in enumerate(lines, start=1)
        if FAILURE_HEADING.match(heading)
        for offset, line in enumerate(section_body(lines, start, boundaries), start=start + 1)
    )


def with_section_line(bullets, entry):
    number, line = entry
    if line.startswith("- "):
        return bullets + ((number, line),)
    if bullets and CONTINUATION.match(line):
        first, text = bullets[-1]
        return bullets[:-1] + ((first, text + " " + line.strip()),)
    return bullets


def failure_bullets(lines):
    return functools.reduce(with_section_line, failure_section(lines), ())


def failure_input_lines(lines):
    return tuple((number, line) for number, line in failure_bullets(lines) if FAILURE_INPUT.match(line))


def stray_failure_bullets(lines):
    return tuple(
        (
            "error",
            number,
            "line {}: a bullet under Likely failure inputs is neither"
            " - F<n> <input>: <what the product must do> nor - None".format(number),
        )
        for number, line in failure_bullets(lines)
        if not FAILURE_INPUT.match(line) and line != NONE_LINE
    )


def failure_input_faults(lines):
    found = failure_input_lines(lines)
    numbered = tuple(
        (number, line, int(FAILURE_INPUT.match(line).group(1)), expected)
        for expected, (number, line) in enumerate(found, start=1)
    )
    surplus = tuple(
        (
            "error",
            number,
            "line {}: the spec lists {} likely failure inputs; the most is {}".format(
                number, len(found), MOST_FAILURE_INPUTS
            ),
        )
        for number, _ in found[MOST_FAILURE_INPUTS : MOST_FAILURE_INPUTS + 1]
    )
    misnumbered = tuple(
        ("error", number, "line {}: failure input F{} is out of order; expected F{}".format(number, given, expected))
        for number, _, given, expected in numbered
        if given != expected
    )
    unshaped = tuple(
        (
            "error",
            number,
            "line {}: failure input F{} is not shaped - F{} <input>: <what the product must do>".format(
                number, given, given
            ),
        )
        for number, line, given, _ in numbered
        if not FAILURE_INPUT_SHAPE.match(line)
    )
    return stray_failure_bullets(lines) + surplus + misnumbered + unshaped


def vague_words(lines):
    return tuple(
        ("warning", number, "line {}: vague word {}".format(number, match.group(1)))
        for number, line in enumerate(lines, start=1)
        for match in VAGUE.finditer(line)
    )


def heading_title(line):
    numbered = NUMBERED.match(line.rstrip())
    return numbered.group(2).strip() if numbered else line.rstrip()[3:].strip()


def check(template_text, spec_text):
    template_lines = tuple(template_text.splitlines())
    spec_lines = tuple(spec_text.splitlines())
    template_headings = numbered_headings(template_lines)
    spec_headings = numbered_headings(spec_lines)
    return (
        missing_sections(template_headings, spec_headings)
        + out_of_order(template_headings, spec_headings)
        + unnumbered_headings(spec_lines)
        + placeholders(spec_lines)
        + unfinished_markers(spec_lines)
        + empty_sections(spec_lines, spec_headings)
        + unnumbered_criteria(spec_lines, spec_headings)
        + missing_intent(spec_lines, spec_headings)
        + intent_shape(spec_lines, spec_headings)
        + unknown_intent(spec_lines, spec_headings)
        + uncited_assumptions(spec_lines)
        + failure_input_faults(spec_lines)
        + vague_words(spec_lines)
    )


def parse_arguments(argv):
    if len(argv) != 3:
        return None
    if argv[0] == "--template":
        return argv[1], argv[2]
    if argv[1] == "--template":
        return argv[2], argv[0]
    return None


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


def record_outcome(spec_path, event, fields):
    if not metrics_record.loaded_copy(os.environ):
        return
    resolved = os.path.abspath(spec_path)
    slug = metrics_record.slug_of(resolved)
    tree = None if slug is None else metrics_record.work_tree(os.path.dirname(resolved))
    if tree is not None:
        metrics_record.record_event(os.environ, tree, slug, event, fields)


def checked(template_path, spec_path):
    texts = tuple((path, read_text(path)) for path in (template_path, spec_path))
    unreadable = tuple(path for path, text in texts if text is None)
    if unreadable:
        print("cannot read: " + ", ".join(unreadable), file=sys.stderr)
        return CANNOT_RUN, ()
    findings = check(texts[0][1], texts[1][1])
    for severity, _, message in findings:
        print("{}: {}".format(severity, message))
    return 1 if any(severity == "error" for severity, _, _ in findings) else 0, findings


def main(argv):
    arguments = parse_arguments(argv)
    if arguments is None:
        print(USAGE, file=sys.stderr)
        return CANNOT_RUN
    template_path, spec_path = arguments
    code, findings = checked(template_path, spec_path)
    severities = tuple(severity for severity, _, _ in findings)
    record_outcome(spec_path, CHECKED, dict({"exit": code}, **finding_counts(code, severities)))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
