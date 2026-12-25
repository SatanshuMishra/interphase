import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import test_check_record as cr
from feasibility_fixture import feasible, passed_results, record_checker

owned_formats = record_checker.owned_formats
H11 = "h11-interphase-record"
PART = {"part": "flowers", "held_by": "flowers keep today's resolution", "command": "echo 60"}
PARTS_TARGET = {"unit": "MB", "bound": "at-most", "times_today": 0.5, "today": "echo 100", "parts": [PART]}
PROBE_TARGET = {"unit": "frames per second", "bound": "at-least", "limit": 60, "today": "echo 30", "probe": "echo 75"}
PASSED = {"check": "target", "subject": "5.1", "status": "pass", "detail": "today 100 MB"}


def without_keys(target, *keys):
    return {key: value for key, value in target.items() if key not in keys}


MALFORMED = (
    ("not an object", "half"),
    ("unknown key", {**PROBE_TARGET, "timeout": 30}),
    ("no unit", without_keys(PROBE_TARGET, "unit")),
    ("empty unit", {**PROBE_TARGET, "unit": ""}),
    ("strange bound", {**PROBE_TARGET, "bound": "about"}),
    ("no today", without_keys(PROBE_TARGET, "today")),
    ("neither limit nor times_today", without_keys(PROBE_TARGET, "limit")),
    ("both limit and times_today", {**PROBE_TARGET, "times_today": 2}),
    ("limit as text", {**PROBE_TARGET, "limit": "60"}),
    ("limit as a boolean", {**PROBE_TARGET, "limit": True}),
    ("times_today of zero", {**PARTS_TARGET, "times_today": 0}),
    ("neither parts nor probe", without_keys(PROBE_TARGET, "probe")),
    ("both parts and probe", {**PARTS_TARGET, "probe": "echo 40"}),
    ("no part", {**PARTS_TARGET, "parts": []}),
    ("a part with no rule", {**PARTS_TARGET, "parts": [without_keys(PART, "held_by")]}),
    ("parts of a floor", {**PARTS_TARGET, "bound": "at-least"}),
)


def with_target(target):
    return cr.with_criterion(target=target)


def errors(record, complete=False):
    return cr.messages(record_checker.check(json.dumps(record), complete), "error")


def sealed(record, results):
    return {**record, "feasibility": {"digest": record_checker.feasibility_digest(record, results), "results": results}}


class TargetShapeTest(unittest.TestCase):
    def test_a_criterion_may_state_a_measured_target(self):
        for target in (PARTS_TARGET, PROBE_TARGET):
            with self.subTest(bound=target["bound"]):
                self.assertEqual(errors(with_target(target)), ())

    def test_a_malformed_target_is_refused_by_the_check_and_the_format(self):
        for label, target in MALFORMED:
            with self.subTest(label):
                record = with_target(target)
                found = errors(record)
                self.assertTrue(found)
                self.assertTrue(all(message.startswith("criterion 5.1 target ") for message in found), found)
                self.assertNotEqual(owned_formats.errors(H11, record), ())

    def test_a_limit_that_is_not_finite_is_refused(self):
        for limit in (float("nan"), float("inf"), 10**400):
            with self.subTest(limit=str(limit)[:5]):
                self.assertEqual(len(errors(with_target({**PROBE_TARGET, "limit": limit}))), 1)

    def test_the_owned_format_holds_a_target_and_a_record_without_one(self):
        for record in (cr.base_record(), with_target(PARTS_TARGET), with_target(PROBE_TARGET)):
            self.assertEqual(tuple(owned_formats.errors(H11, record)), ())


class TargetFeasibilityTest(unittest.TestCase):
    def test_a_target_with_no_feasibility_results_is_refused(self):
        unlocked = {
            **cr.base_record(),
            "criteria": [{**cr.PHONE_CRITERION, "number": "5.1", "target": PROBE_TARGET}],
            "seams": [cr.PHONE_SEAM],
        }
        record = {key: value for key, value in unlocked.items() if key != "locked"}
        self.assertEqual(
            errors(record, True),
            ("record holds a measured target but no feasibility results; run lock_feasibility.py",),
        )

    def test_a_target_the_feasibility_check_never_judged_is_refused(self):
        self.assertEqual(
            errors(feasible(with_target(PARTS_TARGET)), True),
            ("criterion 5.1 has a target the feasibility results do not judge; run lock_feasibility.py",),
        )

    def test_a_judged_target_is_accepted(self):
        record = with_target(PARTS_TARGET)
        self.assertEqual(errors(sealed(record, passed_results(record) + [PASSED]), True), ())

    def test_a_target_changed_after_it_was_judged_is_refused(self):
        record = with_target(PARTS_TARGET)
        judged = sealed(record, passed_results(record) + [PASSED])
        eased = cr.change(judged, "criteria", 0, target={**PARTS_TARGET, "times_today": 0.6})
        self.assertEqual(errors(eased, True), (record_checker.STALE_FEASIBILITY,))


if __name__ == "__main__":
    unittest.main()
