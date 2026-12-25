import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCOUT = "`interphase:scout`"
CHECKER = "`interphase:checker`"
COMMANDS = (
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/surface_probe.py" --record docs/specs/<slug>.record.json --repo .',
    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/lock_feasibility.py" --record docs/specs/<slug>.record.json --repo .',
)
GROUNDED_PATHWAYS = ("bug", "feature", "project", "prototype")


def read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def section(relative, heading):
    _, _, rest = read(relative).partition(heading + "\n")
    return re.split(r"^## ", rest, maxsplit=1, flags=re.MULTILINE)[0]


def phase_six_of_the_brief_lane():
    return next(line for line in read("core/brief.md").splitlines() if line.startswith("- Phase 6:"))


class DelegatedReadingTest(unittest.TestCase):
    def test_grounding_sends_broad_reading_to_the_scout(self):
        ground = section("core/phases.md", "## Phase 3: Ground")
        for phrase in (
            "Send broad reading to the " + SCOUT + " agent",
            "read yourself only the lines a decision rests on",
            "When the agent cannot be dispatched, do its reading yourself.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, ground)
        self.assertNotIn("Read the code you need to understand yourself.", ground)

    def test_every_pathway_sends_its_investigation_reading_to_the_scout(self):
        for pathway in GROUNDED_PATHWAYS:
            with self.subTest(pathway=pathway):
                ground = section("core/pathways/%s.md" % pathway, "## Ground")
                self.assertRegex(ground, r"through the " + SCOUT + r" agent, as Phase 3 says")

    def test_both_lanes_send_the_feasibility_check_to_the_checker(self):
        for lane, text in (
            ("full", section("core/phases.md", "## Phase 6: Design the Steps")),
            ("brief", phase_six_of_the_brief_lane()),
        ):
            with self.subTest(lane=lane):
                self.assertIn("ispatch the " + CHECKER + " agent", text)
                self.assertLess(text.index(CHECKER), text.index(COMMANDS[0]))
                self.assertLess(text.index(COMMANDS[0]), text.index(COMMANDS[1]))

    def test_the_session_fixes_the_design_and_can_run_the_checks_itself(self):
        design = section("core/phases.md", "## Phase 6: Design the Steps")
        self.assertIn("Fix the design yourself and dispatch it again", design)
        self.assertIn("When the agent cannot be dispatched, run both commands yourself.", design)

    def test_the_checker_runs_the_phase_six_commands_and_reports_only_failures(self):
        checker = read("agents/checker.md") if (ROOT / "agents" / "checker.md").is_file() else ""
        for phrase in COMMANDS + (
            "`--unattended`",
            "You never ask the user anything.",
            "Never edit a file yourself",
            "Return only the results that did not pass",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, checker)


if __name__ == "__main__":
    unittest.main()
