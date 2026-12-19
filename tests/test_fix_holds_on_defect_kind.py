import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUESTIONING = ROOT / "core" / "questioning.md"
PHASES = ROOT / "core" / "phases.md"
REVIEWER = ROOT / "agents" / "spec-reviewer.md"
TEMPLATES = ROOT / "core" / "templates"
INSTRUCTION_GLOBS = ("core/*.md", "core/pathways/*.md", "core/templates/*.md", "agents/*.md", "skills/*/SKILL.md")
HELD_OUT_WORDS = (
    "grapheme",
    "segmenter",
    "casefold",
    "localecompare",
    "fromisocalendar",
    "sortrows",
    "too_long",
    "week_bounds",
    "initials",
    "skin-tone",
    "zwj",
    "combining",
    "collator",
    "unicode",
    "code point",
    "code unit",
    "surrogate",
    "alphabetical",
)
HANDED_OVER = "## Code the request hands over"
SECTION = "## A fix of wrong output"
SECTION_LINES = [
    SECTION,
    "",
    "A fix the spec states for wrong output, in code the request hands over or in code a bug spec repairs, holds "
    "only when it is right on the defect's kind: the inputs that showed the defect, and every other input a real path "
    "delivers that a user expects to be treated the same way but that is built differently underneath.",
    "",
    "- Run the corrected behaviour in Phase 3 on each input of the defect's kind and on an ordinary input, outside the "
    "working tree, as Phase 3 runs any fact about outside software: the language or library call the fix relies on, "
    "given that input. Write each input and what the call gave into the decision that rests on it.",
    "- Name each input of the defect's kind in a row of the criterion that states the fix, with the output a user "
    "expects.",
    "- Wrong output the fix still gives on an input of the defect's kind is the same defect, whatever fixing it takes, "
    "a new dependency included: fix it with the rest of the defect, and never list it under Risks, put its fix in Out "
    "of scope, or write an assumption that keeps it. Only the owner can accept it, by an answer recorded in the "
    "decisions file.",
]
HAND_OVER_BULLET = (
    "- Run code the request hands over, and fix each defect it shows, as the section Code the request hands over of "
    "`${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says."
)
DEFECT_KIND_BULLET = (
    "- Run every fix the spec states for wrong output on the defect's kind, and fix what it still gets wrong, as the "
    "section A fix of wrong output of `${CLAUDE_PLUGIN_ROOT}/core/questioning.md` says."
)
OUT_OF_SCOPE = "## 6. Out of scope"
WIDENED = "; never the fix of a known defect"
BRIEF_TEXT = "the Unchanged statements, and anything else the request could reasonably be read to include"
SPEC_TEXT = "what could reasonably be in scope but is not, at least one item"
PROTOTYPE_TEXT = "what is out of scope, including anything the mockup shows that will not be built"
TEMPLATE_TEXTS = {
    "spec-brief.md": BRIEF_TEXT,
    "spec-bug.md": SPEC_TEXT,
    "spec-feature.md": SPEC_TEXT,
    "spec-project.md": SPEC_TEXT,
    "spec-prototype.md": PROTOTYPE_TEXT,
}
KNOWN_DEFECT_START = "- Known defect:"
DEFECT_KIND_LINE = (
    "- Defect's kind: a fix of wrong output whose criterion names only the inputs that showed the defect, and no "
    "other input a real path delivers that a user expects to be treated the same way but that is built differently "
    "underneath."
)


def lines_of(path):
    return path.read_text(encoding="utf-8").splitlines()


def section_of(lines, heading):
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def placeholder(text):
    return "{{" + text + "}}"


def whole_word(word):
    return re.compile(rf"(?<![\w-]){re.escape(word)}(?:s|es)?(?![\w-])")


class FixHoldsOnDefectKindTest(unittest.TestCase):
    def test_questioning_checks_a_fix_on_the_defects_kind(self):
        lines = lines_of(QUESTIONING)
        self.assertIn(SECTION, lines)
        start = lines.index(SECTION)
        headings_before = [line for line in lines[:start] if line.startswith("## ")]
        self.assertEqual(headings_before[-1], HANDED_OVER)
        end = start + len(SECTION_LINES)
        self.assertEqual(lines[start:end], SECTION_LINES)
        self.assertEqual(lines[end : end + 2], ["", "## Test seams"])

    def test_instruction_files_name_no_held_out_case(self):
        self.assertIn(SECTION, lines_of(QUESTIONING))
        patterns = {word: whole_word(word) for word in HELD_OUT_WORDS}
        found = []
        for glob in INSTRUCTION_GLOBS:
            for path in sorted(ROOT.glob(glob)):
                text = path.read_text(encoding="utf-8").lower()
                found.extend(
                    (path.relative_to(ROOT).as_posix(), word)
                    for word, pattern in patterns.items()
                    if pattern.search(text)
                )
        self.assertEqual(found, [])

    def test_phases_ground_runs_a_fix_on_the_defects_kind(self):
        ground = section_of(lines_of(PHASES), "## Phase 3: Ground")
        hand_over = [i for i, line in enumerate(ground) if line == HAND_OVER_BULLET]
        self.assertEqual(len(hand_over), 1)
        self.assertEqual(ground[hand_over[0] + 1 : hand_over[0] + 2], [DEFECT_KIND_BULLET])

    def test_every_template_keeps_a_known_defects_fix_in_scope(self):
        for name, text in TEMPLATE_TEXTS.items():
            with self.subTest(template=name):
                lines = lines_of(TEMPLATES / name)
                self.assertIn(OUT_OF_SCOPE, lines)
                heading = lines.index(OUT_OF_SCOPE)
                self.assertEqual(lines[heading + 2 : heading + 3], [placeholder(text + WIDENED)])
                self.assertNotIn(placeholder(text), lines)

    def test_spec_reviewer_checks_a_fix_on_the_defects_kind(self):
        lines = lines_of(REVIEWER)
        known = [i for i, line in enumerate(lines) if line.startswith(KNOWN_DEFECT_START)]
        self.assertEqual(len(known), 1)
        self.assertEqual(lines[known[0] + 1 : known[0] + 2], [DEFECT_KIND_LINE])


if __name__ == "__main__":
    unittest.main()
