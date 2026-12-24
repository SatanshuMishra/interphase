import pathlib
import unittest

PLAYBOOK_HEADINGS = (
    "## Ground",
    "## Probes",
    "## Questions",
    "## Extra step",
    "## Acceptance",
    "## Steps",
)



def repo_root():
    return pathlib.Path(__file__).resolve().parents[1]


def read(relative):
    return (repo_root() / relative).read_text(encoding="utf-8")


def playbook_section(heading):
    lines = read("core/pathways/bug.md").splitlines()
    start = lines.index(heading) + 1
    end = start
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    return lines[start:end]




class PathwayBugTest(unittest.TestCase):
    def test_bug_playbook_has_every_section(self):
        text = read("core/pathways/bug.md")
        lines = text.splitlines()
        found = tuple(line for line in lines if line in PLAYBOOK_HEADINGS)
        self.assertEqual(found, PLAYBOOK_HEADINGS)
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/scripts/probe.py", text)
        for relative in ("core/pathways/bug.md", "core/templates/spec-bug.md"):
            self.assertNotIn("mitosis", read(relative).lower(), relative)

    def test_bug_playbook_designs_steps_during_the_interview(self):
        steps_text = "\n".join(playbook_section("## Steps"))
        self.assertIn("Design the Steps during the interview", steps_text)
        acceptance_text = "\n".join(playbook_section("## Acceptance"))
        self.assertIn("Make the draft failing test criterion 5.1.", acceptance_text)

    def test_bug_playbook_fixes_every_place_with_the_same_fault(self):
        ground = "\n".join(playbook_section("## Ground"))
        self.assertIn(
            "Follow `${CLAUDE_PLUGIN_ROOT}/core/practices.md` to find every other place with the same fault.",
            ground,
        )
        acceptance = "\n".join(playbook_section("## Acceptance"))
        self.assertIn(
            "- Make the reproduction check 5.1: its test fails on the old code and passes after the fix.", acceptance
        )
        self.assertIn(
            "- Make each other place the sweep finds a check of its own, or a case of one table-driven check, whose "
            "test fails before the fix.",
            acceptance,
        )

    def test_bug_probe_ends_at_the_cause(self):
        probes = "\n".join(playbook_section("## Probes"))
        self.assertIn("A probe ends when its hypothesis is confirmed or refuted.", probes)
        self.assertIn("Never build, test or repair the fix inside a probe", probes)
        self.assertIn(
            "follow the rule for it in Phase 3 of `${CLAUDE_PLUGIN_ROOT}/core/phases.md`",
            probes,
        )

    def test_bug_steps_use_the_record(self):
        steps = "\n".join(playbook_section("## Steps"))
        self.assertIn(
            "Record the draft test in the record as a row of criterion 5.1: the path where it belongs as its `file`, "
            "the fix Step as its `step` and the draft's full text as its `draft`. Add that path to the record's "
            "`locked` list, never to the fix Step's `files`.",
            steps,
        )
        self.assertNotIn("in the fix Step's `task`", steps)
        self.assertIn("List criterion 5.1 in the fix Step's `criteria`", steps)
        self.assertNotIn("in the fix Step's `acceptance`", steps)
        self.assertNotIn("in its `spec_ref`", steps)

    def test_bug_acceptance_follows_the_variation_rules(self):
        acceptance = "\n".join(playbook_section("## Acceptance"))
        self.assertIn("`${CLAUDE_PLUGIN_ROOT}/core/variation.md`", acceptance)


    def test_bug_playbook_lists_behaviour_that_already_works_as_unaffected(self):
        acceptance = "\n".join(playbook_section("## Acceptance"))
        self.assertIn(
            "- Write no criterion for behaviour that already works: list each existing test that shows it in the "
            "record's `unaffected`, with why the fix cannot break it.",
            acceptance,
        )
        self.assertNotIn("Add checks that the unchanged behaviour still works.", acceptance)

    def test_an_unattended_bug_that_does_not_reproduce_stops_with_a_reason(self):
        ground = "\n".join(playbook_section("## Ground"))
        self.assertIn(
            "An unattended run instead sets the record's `status` to `stopped` with a `stop` whose `phase` is "
            "`ground` and whose `reason` says what was run and seen, verifies the guard as Phase 10 says, reports it and stops.",
            ground,
        )

    def test_bug_playbook_cites_criteria_in_the_fix_boundary(self):
        lines = read("core/pathways/bug.md").splitlines()
        expected = '  - Expected: "WHEN <condition> THE SYSTEM SHALL <right behaviour>", citing the acceptance criterion that states it.'
        unchanged = '  - Unchanged: "WHEN <other condition> THE SYSTEM SHALL CONTINUE TO <behaviour that already works>", naming the existing test that shows it when there is one.'
        self.assertIn(expected, lines)
        self.assertIn(unchanged, lines)
        self.assertEqual(lines.index(unchanged), lines.index(expected) + 1)


if __name__ == "__main__":
    unittest.main()
