import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from test_feasibility_instructions import bullets, positions, read, section

PHASES = "core/phases.md"
PHASE_SIX = "## Phase 6: Design the Steps"
CHOICES = "change the limit, relax the rule that holds it out of reach, or drop the measured target from the check"


class TargetInstructionsTest(unittest.TestCase):
    def test_phase_four_writes_a_target_for_every_criterion_that_states_one(self):
        written = [line for line in bullets(section(PHASES, "## Phase 4: Interview")) if "measured target" in line]
        self.assertEqual(len(written), 1, written)
        self.assertIn("an unproven criterion included", written[0])
        for key in ("unit", "bound", "limit", "times_today", "today", "parts", "held_by", "probe"):
            with self.subTest(key=key):
                self.assertIn("`" + key + "`", written[0])

    def test_phase_six_puts_a_failed_target_to_the_owner_before_approval(self):
        steps = bullets(section(PHASES, PHASE_SIX))
        checked = positions(steps, "lock_feasibility.py", "--record")
        asked = positions(steps, "attended run", "failed `target` result", "before the read-back", CHOICES, "recommend")
        complete = positions(steps, "check_record.py", "--complete")
        self.assertEqual((len(checked), len(asked)), (1, 1), steps)
        self.assertLess(checked[0], asked[0])
        self.assertLess(asked[0], complete[0])

    def test_phase_six_stops_a_run_that_cannot_ask_and_never_changes_the_target(self):
        body = section(PHASES, PHASE_SIX)
        self.assertIn("Never change the target, or the rule that holds it, on your own.", body)
        self.assertIn(
            "In an unattended run, after the approval and in an amendment, a failed `target` result stops the run", body
        )

    def test_an_amendment_restates_a_share_of_today_as_its_limit(self):
        amend = [line for line in bullets(section(PHASES, "## Amend a spec")) if "`times_today`" in line]
        self.assertEqual(len(amend), 1, amend)
        self.assertIn("`limit`", amend[0])

    def test_the_brief_lane_asks_about_a_failed_target_in_phase_six(self):
        design = [line for line in bullets(section("core/brief.md", "## What changes")) if line.startswith("- Phase 6:")]
        self.assertIn("failed `target` result", design[0])

    def test_the_rules_for_filling_gaps_except_a_failed_target(self):
        for heading in ("## After the interview", "## Unattended runs"):
            with self.subTest(heading):
                self.assertIn("measured target", section("core/questioning.md", heading))

    def test_the_record_guide_and_the_readme_describe_a_target(self):
        for relative in ("core/items.md", "README.md"):
            with self.subTest(relative):
                text = read(relative)
                for key in ("`target`", "`times_today`", "`parts`", "`probe`"):
                    self.assertIn(key, text)
        self.assertIn("`target`", section("core/variation.md", "## Measured on a device"))

    def test_the_glossary_defines_a_measured_target(self):
        self.assertIn("**Measured target**:", read("GLOSSARY.md").splitlines())


if __name__ == "__main__":
    unittest.main()
