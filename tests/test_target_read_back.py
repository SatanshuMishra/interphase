import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import test_read_back_lines as rb
from feasibility_fixture import passed_results, record_checker

HEADING = "Targets that cannot be met or measured here"
TARGET = {"unit": "MB", "bound": "at-most", "times_today": 0.5, "today": "echo 100", "probe": "echo 86"}
DETAIL = "today it is 100 MB and the target is at most 50 MB, but the best that can be reached is 86 MB"
QUESTION = (
    "- 5.1 The total adds up: " + DETAIL + ". Change the limit, relax the rule that holds it out of reach, "
    "or drop the measured target from the check?"
)


def with_target(status):
    record = rb.complete_record()
    first = {**record["criteria"][0], "target": TARGET}
    targeted = {**record, "criteria": [first] + record["criteria"][1:]}
    results = passed_results(targeted) + [{"check": "target", "subject": "5.1", "status": status, "detail": DETAIL}]
    digest = record_checker.feasibility_digest(targeted, results)
    return {**targeted, "feasibility": {"digest": digest, "results": results}}


def printed(record):
    with tempfile.TemporaryDirectory() as base:
        path = pathlib.Path(base) / "demo.record.json"
        path.write_text(rb.json.dumps(record), encoding="utf-8")
        code, output = rb.run([rb.script_path("read_back.py"), "--record", path], base)
    return code, output.splitlines()


class TargetReadBackTest(unittest.TestCase):
    def test_a_failed_target_is_put_to_the_owner_with_its_figures_and_choices(self):
        code, lines = printed(with_target("fail"))
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines[-2:], [HEADING, QUESTION])

    def test_a_target_within_reach_asks_nothing(self):
        plain = rb.complete_record()
        for label, record in (("reached", with_target("pass")), ("no target", plain)):
            with self.subTest(label):
                self.assertEqual(printed(record), printed(plain))
                self.assertNotIn(HEADING, printed(record)[1])


if __name__ == "__main__":
    unittest.main()
