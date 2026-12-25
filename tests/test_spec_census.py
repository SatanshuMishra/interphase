import contextlib
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRESS = "a press under 0.18 second makes nothing"
SPEC = """# Snow

Pathway: feature.

## 1. Problem

The snow must grow smoothly.

## 2. Intent

- I1 Goal: the snow grows smoothly.

## 3. Likely failure inputs

- F1 The window is resized: each ball stays inside
  the window.

## 4. Decisions

1. A flick throws it; letting go without one drops
   it; a press under 0.18 second makes nothing; pressing a ball picks it up.

### Reuse and change

Reused as is: the timer.

### Assumptions

- The hint shows once (relies on I1).

### Risks

- Drawing may cost more.

## 5. Test seams

### 5.1 The rendered text

WHEN it renders THE SYSTEM SHALL stay out of the census.

## 6. Out of scope

- Sound.
"""
UNITS = (
    (15, "F1 The window is resized: each ball stays inside the window."),
    (20, "A flick throws it"),
    (20, "letting go without one drops it"),
    (21, PRESS),
    (21, "pressing a ball picks it up."),
    (29, "The hint shows once (relies on I1)."),
)
TEXTS = tuple(text for _, text in UNITS)
BRIEF = """# Report

Pathway: feature.

Lane: brief.

## 1. Problem

> Add a total row.

Current: WHEN the report renders THEN the system ends at the last product. Expected: WHEN the report renders THE SYSTEM SHALL end with a total row. Unchanged: WHEN a product row renders THE SYSTEM SHALL CONTINUE TO show its quantity.

## 4. Decisions

### Assumptions

- None
"""


def load(name):
    path = ROOT / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name + "_census_under_test", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def record(cites=(), uncited=(), file="tests/test_snow.py"):
    criterion = {"number": "5.1", "tests": [{"file": file}], **({"cites": list(cites)} if cites else {})}
    return {"criteria": [criterion], **({"uncited": list(uncited)} if uncited else {})}


def uncovered(number, text):
    return "spec line %d states behaviour that no check cites: %s" % (number, text)


def decisions(body):
    return "## 4. Decisions\n\n" + body


class SpecCensusTest(unittest.TestCase):
    def findings(self, source, spec=SPEC):
        return load("spec_census").findings(source, spec)

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = load("spec_census").main(list(argv))
        return code, out.getvalue()

    def test_every_uncited_behaviour_line_is_named_with_its_line_number(self):
        self.assertEqual(self.findings(record()), tuple(uncovered(number, text) for number, text in UNITS))

    def test_a_cited_line_of_any_language_leaves_only_the_uncited_one(self):
        cites = tuple(text for text in TEXTS if text != PRESS)
        for file in ("test/snow_test.dart", "src/snow.test.ts", "test/snow.spec.js", "tests/test_snow.py"):
            with self.subTest(file=file):
                self.assertEqual(self.findings(record(cites, file=file)), (uncovered(21, PRESS),))
                self.assertEqual(self.findings(record(TEXTS, file=file)), ())

    def test_a_line_recorded_with_a_known_kind_needs_no_check(self):
        spec = decisions("1. The snow is not rewritten.\n")
        text = "The snow is not rewritten."
        self.assertEqual(self.findings(record(uncited=({"text": text, "kind": "rejected"},)), spec), ())
        self.assertEqual(
            self.findings(record(uncited=({"text": text, "kind": "untested"},)), spec), (uncovered(3, text),)
        )

    def test_a_citation_no_spec_line_holds_is_stale(self):
        source = record(TEXTS + ("An old line.",), ({"text": "An old reason.", "kind": "rationale"},))
        self.assertEqual(
            self.findings(source),
            (
                "criterion 5.1 cites text no behaviour line of the spec holds: An old line.",
                "uncited lists text no behaviour line of the spec holds: An old reason.",
            ),
        )

    def test_a_line_both_cited_and_uncited_is_refused(self):
        source = record(TEXTS, ({"text": PRESS, "kind": "rationale"},))
        self.assertEqual(
            self.findings(source), ("spec line 21 is cited by a check and listed as uncited: " + PRESS,)
        )

    def test_a_brief_counts_its_expected_and_unchanged_statements(self):
        self.assertEqual(
            self.findings(record(), BRIEF),
            (
                uncovered(11, "Expected: WHEN the report renders THE SYSTEM SHALL end with a total row."),
                uncovered(
                    11, "Unchanged: WHEN a product row renders THE SYSTEM SHALL CONTINUE TO show its quantity."
                ),
            ),
        )

    def test_the_bug_pathways_failure_inputs_are_counted_inside_their_section(self):
        spec = "## 3. Reproduction and cause\n\nIt fails.\n\n### Likely failure inputs\n\n- F1 An empty list: it shows none.\n"
        self.assertEqual(self.findings(record(), spec), (uncovered(7, "F1 An empty list: it shows none."),))

    def test_an_assumptions_intent_tag_alone_is_no_line(self):
        spec = decisions('### Assumptions\n\n- The hint reads "Hold." (relies on I1).\n')
        self.assertEqual(self.findings(record(), spec), (uncovered(5, 'The hint reads "Hold."'),))

    def test_what_the_census_does_not_know_is_reported(self):
        cases = (
            ("an unknown section", "## 7. Extras\n\nIt hums.\n", (uncovered(3, "It hums."),)),
            ("an unknown heading", decisions("### It hums\n"), (uncovered(3, "It hums"),)),
            (
                "a table",
                decisions("| Key | Does |\n|---|---|\n| A | hums |\n"),
                (uncovered(3, "| Key | Does |"), uncovered(5, "| A | hums |")),
            ),
            (
                "a fence holding a heading",
                decisions("```\n## 5. Test seams\n```\n\nIt hums.\n"),
                (uncovered(3, "``` ## 5. Test seams ```"), uncovered(7, "It hums.")),
            ),
            (
                "a fence that never closes",
                "## 1. Problem\n\n```\nlog\n\n## 4. Decisions\n\nIt hums.\n",
                ("spec line 3 opens a code block that never closes, so the lines after it cannot be counted",),
            ),
        )
        for name, spec, expected in cases:
            with self.subTest(name):
                self.assertEqual(self.findings(record(), spec), expected)

    def test_the_command_exits_by_what_it_found(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = pathlib.Path(folder) / "snow.md"
            path = pathlib.Path(folder) / "snow.record.json"
            argv = ("--record", str(path), str(spec))
            spec.write_text(SPEC, encoding="utf-8")
            path.write_text(json.dumps(record(tuple(text for text in TEXTS if text != PRESS))), encoding="utf-8")
            self.assertEqual(self.run_main(argv), (1, "error: " + uncovered(21, PRESS) + "\n"))
            path.write_text(json.dumps(record(TEXTS)), encoding="utf-8")
            self.assertEqual(self.run_main(argv), (0, ""))
            path.write_text("[]", encoding="utf-8")
            self.assertEqual(self.run_main(argv)[0], 2)
            self.assertEqual(self.run_main(argv[:2])[0], 2)


class CitationShapeTest(unittest.TestCase):
    def test_the_record_check_and_the_schema_refuse_the_same_shapes(self):
        check_record = load("check_record")
        formats = load("owned_formats")
        entry = {"text": "It hums.", "kind": "rationale"}
        cases = (
            ("cites", ["It hums."], True),
            ("cites", [], False),
            ("cites", [""], False),
            ("cites", ["It hums.", "It hums."], False),
            ("cites", "It hums.", False),
            ("uncited", [entry], True),
            ("uncited", {}, False),
            ("uncited", [{**entry, "kind": "untested"}], False),
            ("uncited", [{**entry, "kind": []}], False),
            ("uncited", [{"text": "It hums."}], False),
            ("uncited", [{**entry, "text": ""}], False),
        )
        criterion = {"number": "5.1", "title": "Hums", "text": "It hums.", "seam": "unit", "tests": []}
        base = {"status": "in-progress", "seams": [], "criteria": [criterion], "steps": []}
        for key, value, accepted in cases:
            with self.subTest(key=key, value=value):
                source = (
                    {**base, "criteria": [{**criterion, key: value}]} if key == "cites" else {**base, key: value}
                )
                found = [message for _, message in check_record.check(json.dumps(source)) if key in message]
                self.assertEqual(found == [], accepted, found)
                self.assertEqual(formats.errors("h11-interphase-record", source) == (), accepted)

    def test_citing_a_line_leaves_the_feasibility_results_current(self):
        check_record = load("check_record")
        plain = {"criteria": [{"number": "5.1"}]}
        cited = {"criteria": [{"number": "5.1", "cites": ["It hums."]}]}
        self.assertEqual(check_record.feasibility_digest(cited), check_record.feasibility_digest(plain))


if __name__ == "__main__":
    unittest.main()
