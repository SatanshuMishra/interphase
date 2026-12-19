import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUESTIONING = ROOT / "core" / "questioning.md"
PHASES = ROOT / "core" / "phases.md"
REVIEWER = ROOT / "agents" / "spec-reviewer.md"
TEMPLATE_NAMES = ("spec-brief.md", "spec-bug.md", "spec-feature.md", "spec-project.md", "spec-prototype.md")
INSTRUCTION_GLOBS = ("core/*.md", "core/pathways/*.md", "core/templates/*.md", "agents/*.md", "skills/*/SKILL.md")
CASE_WORDS = (
    "tinyfmt",
    "ledgerlite",
    "month_bounds",
    "round1",
    "clip",
    "on_or_before",
    "shout",
    "note-width",
    "max-width",
    "percent",
    "emoji",
    "ellipsis",
)
SECTION = "## Code the request hands over"
SECTION_LINES = [
    SECTION,
    "",
    "Code the request hands over, such as a helper it says to use, is evidence of what the user wants, "
    "never a decision to keep its defects.",
    "",
    "- Run it in Phase 3 like any other fact, against the request's own words, the intent and the inputs "
    "a real path delivers.",
    "- A defect is a result of that code a user of the product would call wrong: a crash, wrong output a user sees, "
    "or a result that breaks the request's own words or the intent. An input that reaches the code only because the "
    "code the spec writes chooses to pass it is no path a user delivers, so a result on it is not a defect: write that "
    "code so it never passes that input, and keep the hand-over as given.",
    "- Fix every defect you find in the spec. Keep what the hand-over settles that is not defective, such as its name, "
    "its signature and where it lives, and state the corrected behaviour with the reading the intent best supports. "
    "Never write an intent line, a decision or a criterion that binds the spec to the code as written.",
    "- Before the read-back of an attended run, put each defect in the next round, with the fix as the recommended "
    "answer. After it, and in an unattended run, write the fix to Assumptions as the section After the interview says, "
    "one assumption per defect, each naming the defect and what the code does today, a defect the spec avoids by how "
    "it calls the code included, so the owner can reject it.",
    "- Only the owner can accept a known defect, by an answer recorded in the decisions file. Never list one under "
    "Risks, put its fix in Out of scope, or write an assumption that keeps it.",
]
OUTSIDE_FACTS_START = "- Run every fact about software outside the repository"
GROUND_BULLET = (
    "- Run code the request hands over, and fix each defect it shows, as the section Code the request hands over of "
    "`${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says."
)
RISKS_START = "- List every repeated failure kind"
RISKS_BULLET = (
    "- List every repeated failure kind of the record's `outcomes` under Risks, then every other risk, or `- None` "
    "when there is none. A risk is something that might go wrong; a defect already known in code the spec ships, the "
    "code the request hands over included, is never a risk, and neither is wrong output a fix the spec states still "
    "gives on the defect's kind: fix it as the sections Code the request hands over and A fix of wrong output of "
    "`${CLAUDE_PLUGIN_ROOT}/core/questioning.md` say. The render script refuses a spec that leaves a repeated "
    "failure kind out of Risks."
)
OLD_PLACEHOLDER_TEXT = "every repeated failure kind outcomes.py wrote to the record, then every other risk, or - None}}"
PLACEHOLDER = (
    "{{every repeated failure kind outcomes.py wrote to the record, then every other risk, or - None; "
    "never a defect known in code the spec ships}}"
)
ASSUMPTION_START = "- Assumption:"
KNOWN_DEFECT_LINE = (
    "- Known defect: a Risks line, an Out of scope line, an assumption, a decision or a criterion that keeps a defect "
    "the spec or its evidence shows in code the spec ships, the code the request hands over included, or wrong output "
    "a fix the spec states still gives on the defect's kind, when no answer of the owner's in the decisions file "
    "accepts it."
)


def lines_of(path):
    return path.read_text(encoding="utf-8").splitlines()


def section_of(lines, heading):
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


class HandedOverCodeTest(unittest.TestCase):
    def test_questioning_fixes_defects_in_handed_over_code(self):
        lines = lines_of(QUESTIONING)
        self.assertIn(SECTION, lines)
        start = lines.index(SECTION)
        self.assertGreater(start, lines.index("## Domain language"))
        end = start + len(SECTION_LINES)
        self.assertEqual(lines[start:end], SECTION_LINES)
        self.assertEqual(lines[end : end + 2], ["", "## A fix of wrong output"])
        between = lines[lines.index("## Domain language") + 1 : start]
        self.assertEqual([line for line in between if line.startswith("## ")], [])

    def test_instruction_files_name_no_case(self):
        self.assertIn(SECTION, lines_of(QUESTIONING))
        found = []
        for pattern in INSTRUCTION_GLOBS:
            for path in sorted(ROOT.glob(pattern)):
                text = path.read_text(encoding="utf-8").lower()
                found.extend(
                    (path.relative_to(ROOT).as_posix(), word)
                    for word in CASE_WORDS
                    if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text)
                )
        self.assertEqual(found, [])

    def test_phases_ground_runs_handed_over_code(self):
        ground = section_of(lines_of(PHASES), "## Phase 3: Ground")
        outside = [i for i, line in enumerate(ground) if line.startswith(OUTSIDE_FACTS_START)]
        self.assertEqual(len(outside), 1)
        self.assertEqual(ground[outside[0] + 1], GROUND_BULLET)

    def test_phases_keep_known_defects_out_of_risks(self):
        write = section_of(lines_of(PHASES), "## Phase 8: Write the spec and the Steps")
        self.assertEqual([line for line in write if line.startswith(RISKS_START)], [RISKS_BULLET])

    def test_every_template_keeps_known_defects_out_of_risks(self):
        for name in TEMPLATE_NAMES:
            with self.subTest(template=name):
                lines = lines_of(ROOT / "core" / "templates" / name)
                self.assertEqual(lines[lines.index("### Risks") + 2], PLACEHOLDER)
                self.assertEqual([line for line in lines if OLD_PLACEHOLDER_TEXT in line], [])

    def test_spec_reviewer_reports_a_known_defect_a_spec_keeps(self):
        lines = lines_of(REVIEWER)
        assumption = [i for i, line in enumerate(lines) if line.startswith(ASSUMPTION_START)]
        self.assertEqual(len(assumption), 1)
        self.assertEqual(lines[assumption[0] + 1], KNOWN_DEFECT_LINE)


if __name__ == "__main__":
    unittest.main()
