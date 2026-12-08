import pathlib
import unittest

OWNER_INPUTS_BRANCH = "- The owner inputs: every name, account and approval the work needs from the user, such as the name a package or product ships under, the account a service or a test runs as, or a sign-off a later step would otherwise wait for. Ask where a credential is kept and the name the project reads it under, never its value."
NO_STEP_WAITS = "No Step, criterion or task waits for the user, asks the user anything or hands work back to the user partway through the build: every owner input is settled before the read-back."
UNATTENDED_OWNER_INPUT = "- Fill an owner input the request and the intent do not give the way the section After the interview fills a gap when it is a name or a choice; mark the criterion that needs an account, a credential or an approval nobody gave unproven with that reason, and let no Step wait for the user."


def questioning_section(heading):
    path = pathlib.Path(__file__).resolve().parents[1] / "core" / "questioning.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index(heading) + 1
    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    return lines[start:end]


class OwnerInputsTest(unittest.TestCase):
    def test_frontier_rounds_ask_for_owner_inputs(self):
        lines = questioning_section("## Frontier rounds")
        self.assertIn(OWNER_INPUTS_BRANCH, lines)
        pre_mortem = next(index for index, line in enumerate(lines) if line.startswith("- The pre-mortem:"))
        self.assertGreater(lines.index(OWNER_INPUTS_BRANCH), pre_mortem)

    def test_no_step_waits_for_the_user(self):
        self.assertIn(NO_STEP_WAITS, questioning_section("## After the interview"))

    def test_unattended_runs_fill_or_mark_owner_inputs(self):
        self.assertIn(UNATTENDED_OWNER_INPUT, questioning_section("## Unattended runs"))


if __name__ == "__main__":
    unittest.main()
