import collections
import functools
import importlib.util
import itertools
import json
import pathlib
import re
import sys

USAGE = "usage: python3 spec_census.py --record RECORD SPEC"
CANNOT_RUN = 2
BRIEF_LANE = "Lane: brief."
PROBLEM = "problem"
RENDERED_SECTION = "test seams"
FAILURE_INPUTS = "likely failure inputs"
ASSUMPTIONS = "assumptions"
SECTIONS_WITHOUT_BEHAVIOUR = (
    PROBLEM,
    "intent",
    "evidence",
    "reproduction and cause",
    RENDERED_SECTION,
    "out of scope",
)
PARTS_WITHOUT_BEHAVIOUR = ("reuse and change", "risks")
TEMPLATE_PARTS = PARTS_WITHOUT_BEHAVIOUR + (FAILURE_INPUTS, ASSUMPTIONS)
TODAY = "Current:"
HEADING = re.compile(r"^(#{1,6})\s+(?:\d+\.\s+)?(.*?)\s*$")
FENCE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(`{3,}|~{3,})")
MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
TABLE_ROW = re.compile(r"^\s*\|")
UNIT_END = re.compile(r"(?:(?P<sentence>[.!?][\"'\u201d\u2019)\]*_`]*)|;)\s+")
STATES_SOMETHING = re.compile(r"\w")
INTENT_TAG = re.compile(r"\(relies on I\d+\)\.?", re.IGNORECASE)

Unit = collections.namedtuple("Unit", "number text")
Block = collections.namedtuple("Block", "rows whole counted")
Reading = collections.namedtuple("Reading", "brief section part fence open blocks")


def load_sibling(name):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_record = load_sibling("check_record")
check_spec = load_sibling("check_spec")


def holds_behaviour(reading):
    if reading.section in (None, RENDERED_SECTION):
        return False
    if reading.part == FAILURE_INPUTS:
        return True
    if reading.part in PARTS_WITHOUT_BEHAVIOUR:
        return False
    if reading.section == PROBLEM:
        return reading.brief
    return reading.section not in SECTIONS_WITHOUT_BEHAVIOUR


def with_block(reading, number, line, whole=False):
    block = Block(((number, line),), whole, holds_behaviour(reading))
    return reading._replace(blocks=reading.blocks + (block,), open=not whole)


def with_row(reading, number, line):
    last = reading.blocks[-1]
    grown = last._replace(rows=last.rows + ((number, line),))
    return reading._replace(blocks=reading.blocks[:-1] + (grown,))


def closes(fence, line):
    mark = line.strip()
    return len(mark) >= len(fence) and mark == fence[0] * len(mark)


def after_heading(reading, number, level, title):
    name = title.lower()
    if level == 1 and reading.section is None:
        return reading
    if level <= 2:
        return reading._replace(section=name, part=None, open=False)
    entered = reading._replace(part=name if level == 3 else reading.part)
    if name in TEMPLATE_PARTS:
        return entered._replace(open=False)
    return with_block(entered, number, title)._replace(open=False)


def read_line(reading, entry):
    number, line = entry
    if reading.fence is not None:
        grown = with_row(reading, number, line)
        return grown._replace(fence=None) if closes(reading.fence, line) else grown
    fence = FENCE.match(line)
    if fence:
        return with_block(reading, number, line, whole=True)._replace(fence=fence.group(1))
    heading = HEADING.match(line)
    if heading:
        return after_heading(reading, number, len(heading.group(1)), heading.group(2))
    quoted_request = reading.section == PROBLEM and line.lstrip().startswith(">")
    if not line.strip() or quoted_request or line.strip() == check_spec.NONE_LINE:
        return reading._replace(open=False)
    if reading.open and not MARKER.match(line) and not TABLE_ROW.match(line):
        return with_row(reading, number, line)
    return with_block(reading, number, line)


def read_spec(spec_text):
    lines = spec_text.splitlines()
    opening = tuple(itertools.takewhile(lambda line: not check_spec.LEVEL_TWO.match(line), lines))
    brief = any(line.strip() == BRIEF_LANE for line in opening)
    return functools.reduce(read_line, enumerate(lines, start=1), Reading(brief, None, None, None, False, ()))


def pieces(text):
    ends = tuple(UNIT_END.finditer(text))
    starts = (0,) + tuple(match.end() for match in ends)
    stops = tuple(match.end("sentence") if match.group("sentence") else match.start() for match in ends)
    return tuple((start, text[start:stop]) for start, stop in zip(starts, stops + (len(text),)))


def is_counted(piece):
    return bool(STATES_SOMETHING.search(piece)) and not piece.startswith(TODAY) and not INTENT_TAG.fullmatch(piece)


def block_units(block):
    rows = tuple(
        (number, " ".join((MARKER.sub("", line, count=1) if index == 0 and not block.whole else line).split()))
        for index, (number, line) in enumerate(block.rows)
    )
    filled = tuple(row for row in rows if row[1])
    text = " ".join(line for _, line in filled)
    if block.whole:
        return (Unit(rows[0][0], text),)
    row_starts = tuple(itertools.accumulate((0,) + tuple(len(line) + 1 for _, line in filled[:-1])))
    return tuple(
        Unit(max(number for (number, _), begins in zip(filled, row_starts) if begins <= start), piece)
        for start, piece in pieces(text)
        if is_counted(piece)
    )


def behaviour_units(reading):
    closed = reading.blocks if reading.fence is None else reading.blocks[:-1]
    return tuple(unit for block in closed if block.counted for unit in block_units(block))


def citations(record):
    return tuple(
        (check_record.criterion_label(index, criterion), text)
        for index, criterion in enumerate(check_record.part(record, "criteria"))
        if isinstance(criterion, dict)
        for text in check_record.part(criterion, check_record.CITES)
        if check_record.check_items.is_text(text)
    )


def uncited_texts(record):
    return tuple(
        entry["text"] for entry in check_record.part(record, check_record.UNCITED) if check_record.is_uncited(entry)
    )


def unclosed(reading):
    if reading.fence is None:
        return ()
    number = reading.blocks[-1].rows[0][0]
    return (
        "spec line %d opens a code block that never closes, so the lines after it cannot be counted" % number,
    )


def unit_findings(unit, cited, uncited):
    if unit.text in cited and unit.text in uncited:
        return ("spec line %d is cited by a check and listed as uncited: %s" % unit,)
    if unit.text in cited or unit.text in uncited:
        return ()
    return ("spec line %d states behaviour that no check cites: %s" % unit,)


def findings(record, spec_text):
    reading = read_spec(spec_text)
    units = behaviour_units(reading)
    held = frozenset(unit.text for unit in units)
    cites = citations(record)
    uncited = uncited_texts(record)
    cited = frozenset(text for _, text in cites)
    return (
        unclosed(reading)
        + tuple(message for unit in units for message in unit_findings(unit, cited, frozenset(uncited)))
        + tuple(
            "%s cites text no behaviour line of the spec holds: %s" % (who, text)
            for who, text in cites
            if text not in held
        )
        + tuple(
            "uncited lists text no behaviour line of the spec holds: %s" % text
            for text in uncited
            if text not in held
        )
    )


def parsed_record(text):
    try:
        record = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return record if isinstance(record, dict) else None


def main(argv):
    if len(argv) != 3 or argv[0] != "--record":
        print(USAGE, file=sys.stderr)
        return CANNOT_RUN
    record_path, spec_path = argv[1:]
    record_text, spec_text = (check_spec.read_text(path) for path in (record_path, spec_path))
    record = None if record_text is None else parsed_record(record_text)
    unreadable = tuple(path for path, value in ((record_path, record), (spec_path, spec_text)) if value is None)
    if unreadable:
        print("cannot read: " + ", ".join(unreadable), file=sys.stderr)
        return CANNOT_RUN
    found = findings(record, spec_text)
    for message in found:
        print("error: " + message)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
