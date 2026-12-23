import pathlib
import unittest

PATHWAYS = ("feature", "bug", "project", "prototype")
FEATURE_SENTENCE = (
    "Put a behaviour's error, empty and permission states into that check's given and expected result when the "
    "intent needs them, and otherwise into the spec's likely failure inputs."
)
BUG_SENTENCE = (
    "Make each other place the sweep finds a check of its own, or a case of one table-driven check, whose test "
    "fails before the fix."
)
PROJECT_SENTENCE = "Give the foundations acceptance lines for the build and for CI."
PROTOTYPE_SENTENCE = (
    "Write one judged check per screen, with a rubric and three trials, and name the screen's states in what the "
    "check is given."
)
PHASE_FOUR_BULLET = "- Write a text criterion as Phase 4 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md` says."
REMOVED_PHRASES = (
    "user story",
    "its error state, its empty state and its permission state",
    "A text criterion is a criterion about the repository's own authored text",
)


def acceptance_section(pathway):
    path = pathlib.Path(__file__).resolve().parents[1] / "core" / "pathways" / (pathway + ".md")
    lines = path.read_text(encoding="utf-8").splitlines()
    starts = [position for position, line in enumerate(lines) if line == "## Acceptance"]
    if not starts:
        return ""
    start = starts[0]
    ends = [position for position in range(start + 1, len(lines)) if lines[position].startswith("## ")]
    return "\n".join(lines[start + 1 : ends[0] if ends else len(lines)])


class PathwayLineKindsTest(unittest.TestCase):
    def assert_acceptance_holds(self, pathway, sentence):
        body = acceptance_section(pathway)
        self.assertNotEqual(body, "", pathway)
        self.assertIn(sentence, body)

    def test_feature_places_error_empty_and_permission_states(self):
        self.assert_acceptance_holds("feature", FEATURE_SENTENCE)

    def test_bug_checks_each_other_place_the_sweep_finds(self):
        self.assert_acceptance_holds("bug", BUG_SENTENCE)

    def test_project_requires_build_and_ci_lines(self):
        self.assert_acceptance_holds("project", PROJECT_SENTENCE)

    def test_prototype_requires_one_judged_check_per_screen(self):
        self.assert_acceptance_holds("prototype", PROTOTYPE_SENTENCE)


class PathwayDoneListTest(unittest.TestCase):
    def test_no_pathway_asks_for_user_stories_or_a_line_per_state(self):
        for pathway in PATHWAYS:
            body = acceptance_section(pathway)
            with self.subTest(pathway=pathway):
                self.assertNotEqual(body, "")
                self.assertEqual([phrase for phrase in REMOVED_PHRASES if phrase in body], [])
                self.assertEqual(
                    [line for line in body.splitlines() if "Phase 4 of" in line], [PHASE_FOUR_BULLET]
                )


if __name__ == "__main__":
    unittest.main()
