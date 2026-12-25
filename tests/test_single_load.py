import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORE_FILE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/core/([\w/<>-]+\.md)")
TABLE_HEADING = "| File | Read it in |"
PHASES = "phases.md"
PATHWAYS = "pathways/<pathway>.md"
TEMPLATES = "templates/spec-<pathway>.md"
BRIEF_TEMPLATE = "templates/spec-brief.md"
SCHEMA_SOURCE = re.compile(r"contracts/|\.schema\.json")
READS = r"(?i)\b(?:re-?)?(?:read|open|load|cat|see)\s+(?:the\s+\w+\s+)?`?\"?"
READS_CORE_FILE = re.compile(READS + r"\$\{CLAUDE_PLUGIN_ROOT\}/core/")
READS_SCRIPT = re.compile(READS + r"(?:\$\{CLAUDE_PLUGIN_ROOT\}/scripts/|[\w/]*\.py)")
READ_ONCE_RULE = (
    "15. Read each of this plugin's instruction files whole, once, with the Read tool, in the phase the table below "
    "names; a later mention of a file points at text you have already read. Never print one again with cat, sed or "
    "grep. After a summary of the conversation, read again only the parts the current phase needs, each with one Read "
    "call that has an offset and a limit, never a whole file."
)
RUN_NEVER_READ_RULE = (
    "16. Run this plugin's scripts and never open them or the schemas in its contracts folder: a script's own message "
    "says what to fix, and `${CLAUDE_PLUGIN_ROOT}/core/items.md` states every format you write."
)


def read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def instruction_files():
    return tuple(
        path.relative_to(ROOT).as_posix()
        for folder in ("core", "skills", "agents")
        for path in sorted((ROOT / folder).rglob("*.md"))
    )


def section(text, heading, level):
    lines = text.splitlines()
    if heading not in lines:
        return ""
    start = lines.index(heading) + 1
    end = next(
        (index for index in range(start, len(lines)) if re.match(r"#{1,%d} " % level, lines[index])), len(lines)
    )
    return "\n".join(lines[start:end])


def reading_rows():
    lines = read("core/phases.md").splitlines()
    if TABLE_HEADING not in lines:
        return ()
    start = lines.index(TABLE_HEADING) + 2
    end = next(index for index in range(start, len(lines)) if not lines[index].startswith("|"))
    return tuple(tuple(cell.strip() for cell in line.strip("|").split("|")) for line in lines[start:end])


def general_name(name):
    if name.startswith("pathways/"):
        return PATHWAYS
    if name.startswith("templates/"):
        return BRIEF_TEMPLATE if name == BRIEF_TEMPLATE else TEMPLATES
    return name


def named_core_files():
    return frozenset(
        general_name(name) for relative in instruction_files() for name in CORE_FILE.findall(read(relative))
    ) - {PHASES}


def matching_lines(pattern):
    return [
        "%s: %s" % (relative, line)
        for relative in instruction_files()
        for line in read(relative).splitlines()
        if pattern.search(line)
    ]


def property_names(node):
    return tuple(node.get("properties", {}))


class SingleLoadTest(unittest.TestCase):
    def test_phases_states_the_two_reading_rules(self):
        rules = section(read("core/phases.md"), "## Rules", 2).splitlines()
        self.assertIn(READ_ONCE_RULE, rules)
        self.assertIn(RUN_NEVER_READ_RULE, rules)

    def test_every_instruction_file_is_read_in_exactly_one_phase(self):
        rows = reading_rows()
        listed = [general_name(name) for files, _ in rows for name in CORE_FILE.findall(files)]
        self.assertEqual(sorted(listed), sorted(named_core_files()))
        for files, phase in rows:
            with self.subTest(files=files):
                self.assertEqual(len(re.findall(r"Phase \d+", phase)), 1, phase)

    def test_only_a_skill_tells_the_session_to_read_phases(self):
        found = matching_lines(READS_CORE_FILE)
        self.assertEqual([line for line in found if not line.startswith("skills/")], [])
        self.assertEqual([line for line in found if "/core/phases.md" not in line], [])
        self.assertEqual([line for line in found if "whole, once, with the Read tool" not in line], [])

    def test_no_instruction_sends_the_reader_to_a_schema_or_a_script_source(self):
        self.assertEqual(matching_lines(SCHEMA_SOURCE), [])
        self.assertEqual(matching_lines(READS_SCRIPT), [])

    def test_the_items_guide_states_the_whole_acceptance_line_format(self):
        schema = json.loads(read("contracts/k1-acceptance.schema.json"))
        surface = schema["properties"]["surface"]
        guide = section(read("core/items.md"), "### Acceptance line", 3)
        rows = dict(re.findall(r"^\| `(\w+)` \| (.*) \|$", guide, re.MULTILINE))
        unlisted = set(property_names(schema) + property_names(surface)) - set(rows) - {"rubric", "trials"}
        self.assertEqual(unlisted, set())
        for field, values in (
            ("kind", schema["properties"]["kind"]["enum"]),
            ("family", surface["properties"]["family"]["enum"]),
        ):
            with self.subTest(field=field):
                self.assertEqual(re.findall(r"`(\w+)`", rows[field]), values)
        self.assertIn("a judged line also has a `rubric` and `trials` of %d" % schema["properties"]["trials"]["const"], guide)
        self.assertIn("an exact line has neither", guide)
        self.assertIn("exit 0 is a pass, 1 is a fail and any other exit means it could not run", guide)

    def test_the_items_guide_says_which_tests_refer_to_a_changed_file(self):
        guide = section(read("core/items.md"), "### Tests that refer to a changed file", 3)
        self.assertIn("Never search for them yourself: `lock_feasibility.py` prints each one", guide)


if __name__ == "__main__":
    unittest.main()
