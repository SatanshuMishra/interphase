import contextlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from feasibility_fixture import feasible

ROOT = pathlib.Path(__file__).resolve().parents[1]
PHASES = str(ROOT / "core" / "phases.md")
HEADING = "interphase run in progress: "
DECISIONS_TEXT = "# Decisions\n\n- Totals are kept in cents.\n- The report runs nightly.\n"
READ_NOTHING_ELSE = (
    "Read no other file of this plugin whole again, except one the reading table in the Rules names for a phase you "
    "have not reached yet, and never open its scripts or schemas. Open a section of another instruction file only "
    "when the phase you are in points at it."
)
APPROVAL = "- Read-back approved.\n"
INFERRED = "# Decisions\n\n## Intent\n\n- I1 Goal: Totals add up. (inferred)\n"
SMALL_PHASES = (
    "# Shared phases\n\nLead.\n\n## Rules\n\n1. One.\n\n"
    + "".join("## Phase %d: Part %d\n\n- Do part %d.\n\n" % (number, number, number) for number in range(1, 11))
    + "## Amend a spec\n\n- Keep the slug.\n"
)
SECRETS = ("SECRET-SEAM", "SECRET-CATCH", "SECRET-TEXT", "SECRET-TEST", "SECRET-TASK", "SECRET-CASE")


def record(**fields):
    return {"seams": [], "criteria": [], "steps": [], "status": "in-progress", **fields}


def full_record():
    return record(
        seams=[
            {
                "name": "unit-tests",
                "interface": "SECRET-SEAM",
                "catches": "SECRET-CATCH",
                "misses": "how the total is drawn",
                "builder_runs": True,
            },
            {
                "name": "phone-screen",
                "interface": "the total drawn on a Galaxy Note10+",
                "catches": "a total drawn late",
                "misses": "a wrong total",
                "builder_runs": False,
            },
        ],
        criteria=[
            {
                "number": "5.1",
                "title": "Totals add up",
                "text": "SECRET-TEXT",
                "seam": "unit-tests",
                "case_table": "security",
                "domains": [{"name": "payload", "over": "SECRET-CASE", "classes": ["absent", "present"]}],
                "tests": [
                    {
                        "file": "tests/test_app.py",
                        "name": "SECRET-TEST",
                        "given": "a total of 3",
                        "expect": "3 is returned",
                        "step": "build-app",
                        "covers": ["payload: absent", "payload: present"],
                    }
                ],
            },
            {
                "number": "5.2",
                "title": "Fast on the phone",
                "text": "The total shows within a second.",
                "seam": "phone-screen",
                "tests": [],
                "unproven": "needs the phone",
            },
        ],
        steps=[
            {
                "name": "build-app",
                "files": ["src/app.py", "tests/test_app.py"],
                "criteria": ["5.1", "5.2"],
                "task": "SECRET-TASK",
            }
        ],
    )


def heading_lines(text):
    return tuple((number, line[3:]) for number, line in enumerate(text.splitlines(), 1) if line.startswith("## "))


def reading_line(when, text, title):
    headings = heading_lines(text)
    start = next(number for number, found in headings if found == title)
    end = min((number for number, _ in headings if number > start), default=len(text.splitlines()) + 1) - 1
    return "- %s, %s: offset %d, limit %d" % (when, title, start, end - start + 1)


def reading_lines(text, current):
    titles = tuple(title for _, title in heading_lines(text))
    position = titles.index(current)
    now = tuple(reading_line("now", text, title) for title in (titles[0], current))
    return now + tuple(reading_line("when you reach it", text, title) for title in titles[position + 1:])


def written_lines(text):
    titles = tuple(title for _, title in heading_lines(text))
    spec = next(title for title in titles if title.startswith("Phase 8:"))
    design = next(position for position, title in enumerate(titles) if title.startswith("Phase 6:"))
    now = tuple(reading_line("now", text, title) for title in (titles[0], spec))
    return now + tuple(reading_line("when you reach it", text, title) for title in titles[design:] if title != spec)


def finished_record(**fields):
    base = record(
        seams=[
            {
                "name": "unit-tests",
                "interface": "the total function",
                "catches": "a wrong total",
                "misses": "how the total is drawn",
                "builder_runs": True,
            }
        ],
        criteria=[
            {
                "number": "5.1",
                "title": "Totals add up",
                "text": "WHEN the app adds a list, THE SYSTEM SHALL return its total.",
                "seam": "unit-tests",
                "acceptance": [
                    {
                        "id": "C1.1",
                        "kind": "exact",
                        "surface": {"family": "library", "target": "total"},
                        "command": "python3 -m unittest tests.test_total",
                        "pass": "the test passes",
                    }
                ],
                "tests": [
                    {
                        "file": "tests/test_total.py",
                        "name": "test_total",
                        "given": "1 and 2",
                        "expect": "3 is returned",
                        "step": "build-total",
                        "check": "C1.1",
                        "loads": ["src/total.py"],
                        "needs": ["src/total.py"],
                    }
                ],
            }
        ],
        steps=[{"name": "build-total", "files": ["src/total.py"], "criteria": ["5.1"]}],
        locked=["tests/test_total.py"],
        rounds=[{"kind": "intent", "questions": 3, "changed": 0}],
        outcomes={"store": "/var/empty/trajectories.jsonl", "entries": 0, "repeated": []},
        probes=[{"check": "C1.1", "probe": "command", "target": "python3", "status": "pass", "detail": "/usr/bin/python3"}],
    )
    return feasible({**base, **fields})


def without(entry, *keys):
    return {key: value for key, value in entry.items() if key not in keys}


class ResumeContextTest(unittest.TestCase):
    def load(self):
        spec = importlib.util.spec_from_file_location("resume_context", str(ROOT / "scripts" / "resume_context.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run_main(self, module, stdin_text):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module.main(stdin_text)
        return code, out.getvalue()

    def session(self, module, folder):
        return self.run_main(module, json.dumps({"cwd": str(folder)}))

    def specs(self, root):
        folder = root / "docs" / "specs"
        folder.mkdir(parents=True)
        return folder

    def write(self, folder, name, content):
        path = folder / name
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return path

    def ignore_line(self, folder, slug):
        return (
            "Ignore this unless this conversation is continuing that interphase run. If it is, re-read "
            + str(folder / (slug + ".record.json"))
            + " and "
            + str(folder / (slug + ".decisions.md"))
            + " before acting, and only these parts of "
            + PHASES
            + ", each with one Read call at its offset and limit:"
        )

    def parts_named(self, entry, decisions, phases_text=None):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            phases = pathlib.Path(PHASES) if phases_text is None else self.write(root, "phases.md", phases_text)
            self.write(folder, "app.record.json", entry)
            if decisions is not None:
                self.write(folder, "app.decisions.md", decisions)
            (found,) = module.blocks(folder, str(phases))
            named = tuple(line for line in found.splitlines() if ": offset " in line)
            return named, found, phases.read_text(encoding="utf-8")

    def block_for(self, output, slug):
        start = output.index(HEADING + slug + "\n")
        following = output.find("\n" + HEADING, start)
        return output[start:] if following == -1 else output[start:following]

    def test_runs_marked_in_progress_are_reported(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            self.write(folder, "beta.record.json", record())
            self.write(folder, "alpha.record.json", record(
                criteria=[{"number": "5.1", "title": "Totals add up", "text": "The total adds up.", "seam": "unit-tests", "tests": []}],
                steps=[{"name": "build-app", "files": ["src/app.py"], "criteria": ["5.1"]}],
            ))
            self.write(folder, "alpha.decisions.md", DECISIONS_TEXT)
            code, output = self.session(module, root)
        self.assertEqual(code, 0)
        self.assertIn(HEADING + "alpha", output)
        self.assertLess(output.index(HEADING + "alpha"), output.index(HEADING + "beta"))
        self.assertIn("\n\n" + HEADING + "beta", output)
        self.assertNotIn("\n\n\n" + HEADING + "beta", output)
        self.assertIn(DECISIONS_TEXT, self.block_for(output, "alpha"))
        self.assertIn("No decisions file yet.", self.block_for(output, "beta").splitlines())

    def test_only_the_record_status_decides(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            self.write(folder, "done.record.json", record(status="handed-off"))
            self.write(folder, "old.record.json", {"seams": [], "criteria": [], "steps": []})
            self.write(folder, "guarded.guard.json", {"head": "abc"})
            self.write(folder, "guarded.decisions.md", DECISIONS_TEXT)
            self.write(folder, "lone.items.json", [])
            self.write(folder, "lone.md", "# Lone spec\n")
            self.assertEqual(self.session(module, root), (0, ""))

            done_record = (folder / "done.record.json").stat().st_mtime
            os.utime(self.write(folder, "done.items.json", []), (done_record - 3600, done_record - 3600))
            self.assertEqual(self.session(module, root), (0, ""))

            live_record = self.write(folder, "live.record.json", record()).stat().st_mtime
            os.utime(self.write(folder, "live.items.json", []), (live_record + 3600, live_record + 3600))
            code, output = self.session(module, root)
            self.assertEqual(code, 0)
            self.assertEqual(
                tuple(line for line in output.splitlines() if line.startswith(HEADING)),
                (HEADING + "live",),
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            self.write(self.specs(root), "root-run.record.json", record())
            package = root / "pkg"
            self.write(self.specs(package), "package-run.record.json", record(status="handed-off"))
            code, output = self.session(module, package)
        self.assertEqual(code, 0)
        self.assertEqual(
            tuple(line for line in output.splitlines() if line.startswith(HEADING)),
            (HEADING + "root-run",),
        )

    def test_the_block_carries_decisions_and_the_digest_only(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            self.write(folder, "app.record.json", full_record())
            self.write(folder, "app.decisions.md", DECISIONS_TEXT)
            code, output = self.session(module, root)
        expected = "".join((
            HEADING + "app\n",
            self.ignore_line(folder, "app") + "\n",
            "\n".join(reading_lines(pathlib.Path(PHASES).read_text(encoding="utf-8"), "Phase 4: Interview")) + "\n",
            READ_NOTHING_ELSE + "\n",
            "\n",
            "Decisions (" + str(folder / "app.decisions.md") + "):\n",
            DECISIONS_TEXT,
            "\n",
            "Record digest (" + str(folder / "app.record.json") + "):\n",
            "Criteria:\n",
            "- 5.1 Totals add up (seam: unit-tests)\n",
            "- 5.2 Fast on the phone (seam: phone-screen) Unproven: needs the phone\n",
            "Steps:\n",
            "- build-app: files src/app.py, tests/test_app.py; criteria 5.1, 5.2\n",
        ))
        self.assertEqual(code, 0)
        self.assertEqual(output, expected)
        for secret in SECRETS:
            self.assertNotIn(secret, output)

    def test_the_run_is_found_from_the_session_folder(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            self.write(self.specs(root), "app.record.json", record())
            nested = root / "app" / "src"
            nested.mkdir(parents=True)
            code, output = self.session(module, nested)
            self.assertEqual(code, 0)
            self.assertIn(HEADING + "app\n", output)

            working = os.getcwd()
            try:
                os.chdir(str(root))
                for stdin_text in ("not json", "{}", "", "[]", json.dumps({"cwd": ""})):
                    with self.subTest(stdin_text=stdin_text):
                        code, output = self.run_main(module, stdin_text)
                        self.assertEqual(code, 0)
                        self.assertIn(HEADING + "app\n", output)
            finally:
                os.chdir(working)

    def test_the_hook_never_disrupts_a_session(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            start = pathlib.Path(tmp).resolve()
            ambient = "\n\n".join(
                text_block
                for folder in module.spec_folders(start)
                for text_block in module.blocks(folder, PHASES)
            )
            self.assertEqual(self.session(module, start), (0, ambient + "\n" if ambient else ""))

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            self.write(folder, "first.record.json", record(status="handed-off"))
            self.write(folder, "second.record.json", record(status="handed-off"))
            self.assertEqual(self.session(module, root), (0, ""))

            self.write(folder, "broken.record.json", "{not json")
            self.write(folder, "listed.record.json", "[]")
            (folder / "unreadable.decisions.md").write_bytes(b"\xff\xfe- not UTF-8\n")
            self.write(folder, "unreadable.record.json", record())
            code, output = self.session(module, root)
            self.assertEqual(code, 0)
            for slug in ("broken", "listed"):
                with self.subTest(slug=slug):
                    lines = self.block_for(output, slug).splitlines()
                    self.assertEqual(lines[:2], [HEADING + slug, self.ignore_line(folder, slug)])
                    self.assertTrue(any(line.startswith("The record could not be read:") for line in lines), lines)
            self.assertTrue(any(
                line.startswith("The decisions file could not be read:")
                for line in self.block_for(output, "unreadable").splitlines()
            ))

            self.assertEqual(self.session(module, root / "missing"), (0, ""))

            working = os.getcwd()
            stdin = sys.stdin

            class Unreadable:
                def read(self):
                    raise OSError("standard input is closed")

            try:
                os.chdir(str(root))
                sys.stdin = Unreadable()
                code, output = self.run_main(module, None)
            finally:
                sys.stdin = stdin
                os.chdir(working)
            self.assertEqual(code, 0)
            self.assertIn(HEADING + "broken\n", output)

    def test_a_partly_written_record_is_refused_not_digested(self):
        module = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp).resolve()
            folder = self.specs(root)
            self.write(folder, "partial.record.json", {
                "status": "in-progress",
                "criteria": [
                    {"number": "5.1", "title": "No seam"},
                    {"number": 5.2, "title": "Numeric", "seam": "unit-tests"},
                    {"number": "5.3", "title": None, "seam": None, "unproven": None},
                    {"number": "5.4", "title": "Listed", "seam": ["unit-tests"], "unproven": ""},
                    {"number": "5.5", "title": "Old shape", "where": ["phone"], "unproven": "needs the phone"},
                    "junk",
                ],
            })
            self.write(folder, "partial.decisions.md", DECISIONS_TEXT)
            code, output = self.session(module, root)
        self.assertEqual(code, 0)
        record_path = str(folder / "partial.record.json")
        lines = self.block_for(output, "partial").splitlines()
        refusal = record_path + " (written by interphase) does not match h11-interphase-record.schema.json:"
        self.assertEqual(lines[:2], [HEADING + "partial", self.ignore_line(folder, "partial")])
        self.assertIn(DECISIONS_TEXT, self.block_for(output, "partial"))
        self.assertIn(refusal, lines)
        errors = lines[lines.index(refusal) + 1:]
        for pointer in ("# required", "#/criteria/0 required", "#/criteria/1/number type", "#/criteria/5 type"):
            with self.subTest(pointer=pointer):
                self.assertTrue(any(line.startswith("- " + pointer) for line in errors), errors)
        self.assertTrue(all(line.startswith("- #") for line in errors), errors)
        self.assertEqual([line for line in lines if line in ("Criteria:", "Steps:")], [])
        self.assertFalse(any(line.startswith("Record digest") for line in lines), lines)
        self.assertFalse(any(line.startswith("- 5.") for line in lines), lines)

    def test_the_block_names_the_parts_the_current_phase_needs(self):
        finished = finished_record()
        failed = {**finished["feasibility"]["results"][0], "status": "fail"}
        unmet = {**finished, "feasibility": {**finished["feasibility"], "results": [failed]}}
        amended = {**finished, "steps": [{**finished["steps"][0], "amendment": 1}]}
        changed = {**finished, "steps": [{**finished["steps"][0], "files": ["src/total.py", "src/new.py"]}]}
        cases = (
            ("nothing recorded yet", record(), DECISIONS_TEXT, "Phase 2: Classify"),
            ("grounded", record(outcomes=finished["outcomes"]), DECISIONS_TEXT, "Phase 3: Ground"),
            ("one round", record(rounds=finished["rounds"]), DECISIONS_TEXT, "Phase 4: Interview"),
            ("no probes yet", without(finished, "probes", "feasibility"), DECISIONS_TEXT, "Phase 4: Interview"),
            ("probed", without(finished, "feasibility"), DECISIONS_TEXT, "Phase 6: Design the Steps"),
            ("a failed check", unmet, DECISIONS_TEXT, "Phase 6: Design the Steps"),
            ("changed since the check", changed, DECISIONS_TEXT, "Phase 6: Design the Steps"),
            ("ready to read back", finished, DECISIONS_TEXT, "Phase 7: Read back"),
            ("only spoken of", finished, "- Nothing ships until the read-back is approved.\n", "Phase 7: Read back"),
            ("approved with a failed check", unmet, DECISIONS_TEXT + APPROVAL, "Phase 6: Design the Steps"),
            ("approved and changed since the check", changed, DECISIONS_TEXT + APPROVAL, "Phase 6: Design the Steps"),
            ("unattended and unchecked", without(finished, "feasibility"), INFERRED, "Phase 6: Design the Steps"),
        )
        for label, entry, decisions, current in cases:
            with self.subTest(label):
                named, found, phases = self.parts_named(entry, decisions)
                self.assertEqual(named, reading_lines(phases, current))
                self.assertIn(READ_NOTHING_ELSE, found.splitlines())
        for label, decisions in (
            ("approved", DECISIONS_TEXT + APPROVAL),
            ("approved in the owner's words", "- Read-back approved by the owner on 2026-12-24.\n"),
            ("unattended and complete", INFERRED),
        ):
            with self.subTest(label):
                named, _, phases = self.parts_named(finished, decisions)
                self.assertEqual(named, written_lines(phases))
        with self.subTest("an amendment"):
            named, _, phases = self.parts_named(amended, DECISIONS_TEXT + APPROVAL)
            titles = tuple(title for _, title in heading_lines(phases))
            self.assertEqual(
                named,
                tuple(reading_line("now", phases, title) for title in (titles[0], "Amend a spec"))
                + tuple(
                    reading_line("when you reach it", phases, title)
                    for title in titles[titles.index("Phase 6: Design the Steps"):-1]
                ),
            )

    def test_an_unreadable_record_names_the_first_phase(self):
        named, _, phases = self.parts_named("{not json", None)
        self.assertEqual(named, reading_lines(phases, "Phase 1: Intake"))

    def test_the_line_ranges_come_from_the_file_as_it_is(self):
        named, _, phases = self.parts_named(finished_record(), APPROVAL, SMALL_PHASES)
        self.assertEqual(named, written_lines(phases))
        self.assertEqual(named[0], "- now, Rules: offset 5, limit 4")

    def test_a_phases_file_without_its_headings_is_named_whole(self):
        named, found, _ = self.parts_named(finished_record(), APPROVAL, "# Shared phases\n\nLead.\n")
        self.assertEqual(named, ())
        self.assertIn("phases.md before acting.", found.splitlines()[1])


if __name__ == "__main__":
    unittest.main()
