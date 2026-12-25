import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import test_lock_feasibility as lf

PYTHON = lf.python_command
HALVED = {"unit": "MB", "bound": "at-most", "times_today": 0.5, "today": PYTHON("measure.py", "total")}
FLOWERS = {"part": "flowers", "held_by": "flowers keep today's resolution", "command": PYTHON("measure.py", "flowers")}
LAND = {"part": "land", "held_by": "land is never cropped", "command": PYTHON("measure.py", "land")}
MEASURE = "import sys\nprint('measuring')\nprint({'total': 100, 'flowers': 60, 'land': 26}[sys.argv[1]])\nprint()\n"
FLOOR = {"unit": "frames per second", "bound": "at-least", "limit": 60, "today": "echo 30"}
PROJECTS = (
    ("flutter", "pubspec.yaml", "name: meadow\n"),
    ("typescript", "tsconfig.json", "{}\n"),
    ("javascript", "package.json", "{}\n"),
    ("python", "pyproject.toml", "[project]\nname = 'meadow'\n"),
)


def printing(*values):
    return [
        {"part": "part %d" % position, "held_by": "rule %d" % position, "command": "echo %s" % value}
        for position, value in enumerate(values, 1)
    ]


def criterion_with(target):
    return {**lf.feasible_record()["criteria"][0], "target": target}


def with_target(target):
    return {**lf.feasible_record(), "criteria": [criterion_with(target)]}


def unproven_record(target, step):
    criterion = {
        "number": "5.1",
        "title": "The meadow holds half the memory",
        "text": "The meadow holds at most half of today's image memory.",
        "seam": "script-cli",
        "tests": [],
        "unproven": "needs the owner's phone",
        "target": target,
    }
    return {"status": "in-progress", "seams": [lf.SEAM], "criteria": [criterion], "steps": [step]}


def target_detail(stored):
    found, = [entry for entry in lf.results(stored) if entry["check"] == "target"]
    return found["detail"]


class TargetFeasibilityCase(lf.FeasibilityCase):
    def judged(self, target, extra=(("measure.py", MEASURE),)):
        code, output, path = self.checked(with_target(target), extra)
        found = [entry for entry in lf.results(self.stored(path)) if entry["check"] == "target"]
        self.assertEqual([entry["subject"] for entry in found], ["5.1"], output)
        self.assertEqual(code, 0 if found[0]["status"] == "pass" else 1, output)
        return found[0], output


class TargetFeasibilityTest(TargetFeasibilityCase):
    def test_a_halved_target_whose_parts_add_up_to_more_is_refused_with_its_figures(self):
        found, output = self.judged({**HALVED, "parts": [FLOWERS, LAND]})
        self.assertEqual(
            found["detail"],
            "today it is 100 MB and the target is at most 50 MB, but its parts add up to 86 MB at their smallest: "
            "flowers 60 MB (held by: flowers keep today's resolution), land 26 MB (held by: land is never cropped)",
        )
        self.assertEqual(found["status"], "fail")
        self.assertIn("fail: target 5.1: " + found["detail"], output.splitlines())

    def test_a_target_equal_to_the_sum_of_its_parts_is_reachable(self):
        found, _ = self.judged({"unit": "s", "bound": "at-most", "limit": 0.3, "today": "echo 1", "parts": printing(0.1, 0.1, 0.1)})
        self.assertEqual(found["status"], "pass", found)

    def test_a_probe_shows_whether_a_target_can_be_reached(self):
        for target, status in (
            ({**FLOOR, "probe": "echo 60"}, "pass"),
            ({**FLOOR, "probe": "echo 45"}, "fail"),
            ({**FLOOR, "bound": "at-most", "probe": "echo 45"}, "pass"),
            ({**FLOOR, "bound": "at-most", "probe": "echo 75"}, "fail"),
        ):
            with self.subTest(bound=target["bound"], probe=target["probe"]):
                self.setUp()
                found, _ = self.judged(target)
                self.assertEqual(found["status"], status, found)

    def test_a_value_that_cannot_be_measured_fails_with_the_command_and_the_reason(self):
        for command, reason in (
            ("echo no device >&2; exit 3", "exited 3: no device"),
            ("echo 65.7 MB", "is '65.7 MB', which is not a finite number"),
            ("echo nan", "is 'nan', which is not a finite number"),
            ("true", "printed nothing"),
        ):
            for where in ("today", "probe"):
                with self.subTest(command=command, where=where):
                    self.setUp()
                    found, _ = self.judged({**FLOOR, "probe": "echo 75", where: command})
                    self.assertEqual(found["status"], "fail")
                    self.assertIn("`%s`" % command, found["detail"])
                    self.assertIn(reason, found["detail"])

    def test_a_target_with_no_showing_fails(self):
        found, _ = self.judged(FLOOR)
        self.assertEqual(found["status"], "fail")
        self.assertIn("neither of parts and probe", found["detail"])

    def test_a_target_is_measured_on_committed_head_in_any_kind_of_project(self):
        for label, manifest, text in PROJECTS:
            with self.subTest(label):
                self.setUp()
                self.make_repository(((manifest, text), ("size.txt", "40\n")))
                self.write("size.txt", "10\n")
                target = {**HALVED, "today": "test -f %s && cat size.txt" % manifest, "probe": "echo 20"}
                path = self.write_record(with_target(target))
                code, output = self.feasibility(path)
                self.assertEqual(code, 0, output)
                self.assertIn("today it is 40 MB", target_detail(self.stored(path)))

    def test_an_unproven_target_is_judged(self):
        self.make_repository()
        path = self.write_record(unproven_record({**HALVED, "today": "echo 100", "probe": "echo 86"}, lf.step(lf.STEP, [lf.EXTRA])))
        code, output = self.feasibility(path)
        self.assertEqual(code, 1, output)
        self.assertTrue(lf.failure_lines(output, "target 5.1"), output)


class AmendedTargetTest(TargetFeasibilityCase):
    def amended(self, criteria, built=((lf.ROW_FILE, lf.LOCKED_TEST),)):
        target = {**HALVED, "today": "echo 50", "probe": "echo 50"}
        entry = with_target(target)
        added = {**lf.step(lf.AMENDMENT_STEP, [lf.EXTRA]), "amendment": 1, "criteria": criteria}
        code, output, path = self.checked({**entry, "steps": entry["steps"] + [added]}, built)
        return code, output, path

    def test_a_target_no_amendment_step_claims_is_not_measured_against_the_built_product(self):
        code, output, path = self.amended(["5.2"])
        self.assertEqual(code, 0, output)
        self.assertIn("amendment 1", target_detail(self.stored(path)))

    def test_a_target_the_amendment_claims_is_judged_again(self):
        code, output, _ = self.amended(["5.1"])
        self.assertEqual(code, 1, output)
        self.assertTrue(lf.failure_lines(output, "target 5.1", "25 MB"), output)

    def unproven_amended(self, built, claimed_by_its_own_step=False):
        base = lf.feasible_record()
        unproven = {
            "number": "5.3",
            "title": "The meadow holds half the memory",
            "text": "The meadow holds at most half of today's image memory.",
            "seam": "script-cli",
            "tests": [],
            "unproven": "needs the owner's phone",
            "target": {**HALVED, "today": "echo 50", "probe": "echo 50"},
        }
        owner = {**base["steps"][0], "criteria": ["5.1"] if claimed_by_its_own_step else ["5.1", "5.3"]}
        alone = [{**lf.step("measure-memory", ["src/memory.py"]), "criteria": ["5.3"]}] if claimed_by_its_own_step else []
        added = {**lf.step(lf.AMENDMENT_STEP, [lf.EXTRA]), "amendment": 1, "criteria": ["5.2"]}
        return self.checked({**base, "criteria": base["criteria"] + [unproven], "steps": [owner] + alone + [added]}, built)

    def test_an_unproven_target_no_build_delivered_is_still_judged_at_an_amendment(self):
        code, output, _ = self.unproven_amended(built=())
        self.assertEqual(code, 1, output)
        self.assertTrue(lf.failure_lines(output, "target 5.3", "25 MB"), output)

    def test_an_unproven_target_whose_step_locks_no_test_is_judged_at_every_amendment(self):
        code, output, _ = self.unproven_amended(built=((lf.ROW_FILE, lf.LOCKED_TEST),), claimed_by_its_own_step=True)
        self.assertEqual(code, 1, output)
        self.assertTrue(lf.failure_lines(output, "target 5.3", "25 MB"), output)

    def test_an_unproven_target_is_not_measured_again_once_its_step_is_built(self):
        code, output, path = self.unproven_amended(built=((lf.ROW_FILE, lf.LOCKED_TEST),))
        self.assertEqual(code, 0, output)
        self.assertIn("amendment 1", target_detail(self.stored(path)))

    def test_a_target_no_build_delivered_is_still_judged_at_an_amendment(self):
        code, output, _ = self.amended(["5.2"], built=())
        self.assertEqual(code, 1, output)
        self.assertTrue(lf.failure_lines(output, "target 5.1", "25 MB"), output)


if __name__ == "__main__":
    unittest.main()
