import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import test_lock_feasibility as locks
import test_surface_probes as surfaces
import test_tree_guard as guards

MANY_PATHS = tuple("src/part_%d.py" % number for number in range(40))


def quiet_lines(output):
    return tuple(output.splitlines())


class LockFeasibilityOutputTest(locks.FeasibilityCase):
    def run_feasibility(self, entry):
        self.make_repository(extra=tuple((path, "VALUE = 1\n") for path in MANY_PATHS))
        path = self.write_record(entry)
        code, output = self.feasibility(path)
        return code, output, locks.results(self.stored(path))

    def test_a_record_that_passes_prints_only_its_count(self):
        paths = [locks.TOTAL] + list(MANY_PATHS)
        entry = locks.record(locks.row(paths, [locks.TOTAL], locks.total_absent()), [locks.step(locks.STEP, [locks.TOTAL])])
        code, output, stored = self.run_feasibility(entry)
        self.assertEqual(code, 0, output)
        self.assertGreater(len(stored), len(MANY_PATHS))
        self.assertEqual(quiet_lines(output), ("feasibility: %d passed, 0 not passed" % len(stored),))

    def test_each_failed_check_is_printed_whole_before_the_count(self):
        missing = tuple("src/missing_%d.py" % number for number in range(25))
        entry = locks.record(locks.row([locks.TOTAL] + list(missing), [locks.TOTAL]), [locks.step(locks.STEP, [locks.TOTAL])])
        code, output, stored = self.run_feasibility(entry)
        failed = tuple(found for found in stored if found["status"] == "fail")
        self.assertEqual(code, 1, output)
        self.assertEqual(len(failed), len(missing))
        self.assertEqual(
            quiet_lines(output),
            tuple("fail: %(check)s %(subject)s: %(detail)s" % found for found in failed)
            + ("feasibility: %d passed, %d not passed" % (len(stored) - len(failed), len(failed)),),
        )


class SurfaceProbeOutputTest(unittest.TestCase):
    def probed(self, lines):
        with tempfile.TemporaryDirectory() as base:
            folder = surfaces.path_folder(base, stubs=surfaces.STUBS)
            record_path = surfaces.write_record(base, surfaces.record_of(lines))
            code, output = surfaces.surface_probe(base, record_path, folder)
            return code, output, surfaces.read_record(record_path)["probes"]

    def test_probes_that_pass_print_only_their_count(self):
        code, output, stored = self.probed((surfaces.CLI_LINE, surfaces.BROWSER_LINE))
        self.assertEqual(code, 0, output)
        self.assertEqual(quiet_lines(output), ("probes: %d passed, 0 not passed" % len(stored),))

    def test_each_failed_probe_is_printed_whole_before_the_count(self):
        code, output, stored = self.probed((surfaces.CLI_LINE, surfaces.MOBILE_LINE))
        failed = tuple(probe for probe in stored if probe["status"] == "fail")
        self.assertEqual(code, 1, output)
        self.assertTrue(failed, output)
        self.assertEqual(
            quiet_lines(output),
            tuple("fail: %(check)s %(probe)s %(target)s: %(detail)s" % probe for probe in failed)
            + ("probes: %d passed, %d not passed" % (len(stored) - len(failed), len(failed)),),
        )


class TreeGuardOutputTest(unittest.TestCase):
    def test_removed_caches_print_one_count_and_every_error_stays(self):
        guard = guards.load_script("tree_guard")
        with tempfile.TemporaryDirectory() as root, guards.isolated_git_config(root):
            repo = guards.seed_repository(root)
            snapshot = pathlib.Path(root) / "guard.json"
            self.assertEqual(
                guards.run_main(guard, ["snapshot", "--repo", str(repo), "--out", str(snapshot)])[0], 0
            )
            for number in range(12):
                guards.write_file(repo / "pkg" / "__pycache__" / ("part_%d.cpython-312.pyc" % number))
            guards.write_file(repo / "stray.txt", "left behind\n")
            code, output = guards.run_main(guard, ["verify", "--repo", str(repo), "--snapshot", str(snapshot)])
        self.assertEqual(code, 1, output)
        errors = guards.errors_of(output)
        self.assertTrue(any("stray.txt" in line for line in errors), output)
        self.assertEqual(quiet_lines(output)[0], "removed cache paths: 13")
        self.assertEqual(quiet_lines(output)[1:], tuple(errors))


if __name__ == "__main__":
    unittest.main()
