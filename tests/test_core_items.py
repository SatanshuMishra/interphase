import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

HEADINGS = (
    "## Output files",
    "## Interview record",
    "## Citing the spec's behaviour lines",
    "## Items format",
    "## Designing Steps",
    "## Writing a task",
    "## Checking the result",
)

FIELDS = (
    "name",
    "task",
    "files",
    "source",
    "acceptance",
    "after",
    "contract_group",
    "type",
    "complexity",
    "file_notes",
    "msp",
    "spec_ref",
    "assumptions",
    "role",
)

STEP_FILES = ("core/items.md",)


def read_guide():
    return (ROOT / "core" / "items.md").read_text(encoding="utf-8")


def section(text, heading):
    lines = text.splitlines()
    start = lines.index(heading) + 1
    rest = lines[start:]
    end = next((i for i, line in enumerate(rest) if line.startswith("## ")), len(rest))
    return "\n".join(rest[:end])


class CoreItemsTest(unittest.TestCase):
    def test_items_guide_has_every_section_in_order(self):
        lines = read_guide().splitlines()
        positions = tuple(lines.index(h) if h in lines else -1 for h in HEADINGS)
        for heading, position in zip(HEADINGS, positions):
            self.assertNotEqual(position, -1, heading)
        self.assertEqual(list(positions), sorted(positions))
        for relative in STEP_FILES:
            content = (ROOT / relative).read_text(encoding="utf-8")
            self.assertNotIn("mitosis", content.lower(), relative)

    def test_items_guide_documents_every_field(self):
        text = read_guide()
        for field in FIELDS:
            self.assertIn("`" + field + "`", text, field)
        items = section(text, "## Items format")
        self.assertRegex(items, re.compile(r"only value[^.\n]*`type`[^.\n]*`contract`|`type`[^\n]*only the value `contract`"))

    def test_items_guide_designs_steps_during_the_interview(self):
        text = read_guide()
        designing = section(text, "## Designing Steps")
        self.assertIn("Design the Steps during the interview", designing)
        self.assertIn("Never derive them by reading the finished spec.", designing)

    def test_items_guide_has_no_size_cap_or_ignore_rule(self):
        text = read_guide()
        for forbidden in ("400", "gitignore", "Work breakdown"):
            self.assertNotIn(forbidden, text, forbidden)

    def test_items_guide_keeps_tasks_independent_of_the_spec(self):
        text = read_guide()
        writing = section(text, "## Writing a task")
        self.assertIn("Restate in the task everything the Step needs from the spec, and never write \"see above\".", writing)
        output = section(text, "## Output files")
        self.assertIn("Each must be usable without the other.", output)

    def test_items_guide_shares_logic_between_steps(self):
        text = read_guide()
        designing = section(text, "## Designing Steps")
        self.assertIn("Give logic that two Steps need to one Step, and make the others come after it.", designing)
        self.assertIn("Never keep Steps' files apart by copying logic.", designing)
        writing = section(text, "## Writing a task")
        self.assertIn(
            "Carry into the task every Reuse and change line the Step touches: what to reuse as is and never copy, what to keep separate, and which existing code to change.",
            writing,
        )

    def test_items_guide_documents_the_record(self):
        text = read_guide()
        self.assertIn("`<slug>.record.json`", section(text, "## Output files"))
        record = section(text, "## Interview record")
        for needle in (
            "`seams`",
            "`criteria`",
            "`steps`",
            "`builder_runs`",
            "`unproven`",
            "scripts/render_record.py",
        ):
            self.assertIn(needle, record, needle)
        self.assertNotIn("after every question round", record)

    def test_items_guide_documents_the_census(self):
        text = read_guide()
        rows = [line for line in section(text, "## Interview record").splitlines() if line.startswith("| `")]
        self.assertTrue(any(line.startswith("| `criteria` |") and "`cites`" in line for line in rows))
        uncited = next((line for line in rows if line.startswith("| `uncited` |")), "")
        for kind in ("current", "unchanged", "rationale", "rejected", "structure", "label"):
            self.assertIn("`" + kind + "`", uncited, kind)
        citing = section(text, "## Citing the spec's behaviour lines")
        for phrase in (
            "Cite a line from a check only when its test's `given` and `expect` would fail if the product broke that line.",
            "Never use `uncited` to silence a behaviour that lacks a check.",
        ):
            self.assertIn(phrase, citing)

    def test_record_lists_rounds(self):
        record = section(read_guide(), "## Interview record")
        rows = [line for line in record.splitlines() if line.startswith("| `rounds` |")]
        self.assertEqual(len(rows), 1)
        for word in ("kind", "questions", "changed"):
            self.assertIn(word, rows[0], word)
        self.assertIn("without rounds", record)

    def test_items_guide_documents_the_run_status(self):
        record = section(read_guide(), "## Interview record")
        self.assertIn("and a `status`:", record)
        self.assertIn("`status` is `in-progress` from phase 1 and `handed-off` once phase 10 finishes.", record)
        self.assertIn(
            "A record without `status` predates the field: the hook treats it as finished, and `check_record.py` reports it.",
            record,
        )

    def test_items_guide_documents_varying_criteria(self):
        text = read_guide()
        record = section(text, "## Interview record")
        for needle in ("`varies`", "`input`", "`output`", "`measured`", "`cases`", "`runs`", "`pass_rate`"):
            self.assertIn(needle, record, needle)
        items = section(text, "## Items format")
        self.assertIn("The items file's fields do not change", items)

    def test_items_guide_says_where_acceptance_is_empty_and_that_spec_ref_is_required(self):
        items = section(read_guide(), "## Items format")
        self.assertIn(
            "the list is empty on the check-author Step and on a Step whose every criterion is marked unproven, which the items check warns about",
            items,
        )
        self.assertIn("| `spec_ref` | yes | list of the numbers of the acceptance criteria the Step's tests prove", items)
        self.assertNotIn("only when nothing can be tested", items)

    def test_small_requests_get_one_step_per_item(self):
        designing = section(read_guide(), "## Designing Steps").splitlines()
        self.assertIn("- Give a small request one Step per item.", designing)
        self.assertNotIn("- Give a small request one Step.", designing)


    def test_record_table_names_the_new_keys(self):
        rows = section(read_guide(), "## Interview record").splitlines()
        cells = {
            "seams": "`name` (lowercase kebab-case, unique), `interface` (the public interface tests observe behaviour at), `catches` (what tests there catch), `misses` (what they miss), `builder_runs` (`true` when whoever builds a Step can run tests there)",
            "criteria": "`number` (such as `5.3`, starting with the number of the spec's Test seams section), `title`, `text`, `seam` (the name of the agreed seam its tests sit at), `acceptance` (a list of its one acceptance line, as `${CLAUDE_PLUGIN_ROOT}/contracts/k1-acceptance.schema.json` states it) for every criterion at a seam the builder runs, `tests` (a list of its one row, with `file`, `name`, `given`, `expect`, `step`, when the criterion has an acceptance line `check` (the id of the acceptance line it implements), `loads` (every repository file the test imports or reads), `needs` (the files whose code must change for it to pass, each written by the row's Step or a Step it comes after) and, when every load exists at HEAD, `absent` (a `command` run with no input and the text it `shows` today), on a bug's reproduction row `draft` (the draft test in full), and, when the criterion has a case table, `covers` (every class of its domains)), `unproven` (the reason) only when no test the builder runs can prove it, `varies` (`input`, `output` or `measured`) only when the behaviour differs from run to run, and, only for security-sensitive or refusal behaviour, `case_table` (`security` or `refusal`) with `domains` (each with `name`, `over` and `classes`) for the inputs it reads, and, only when the criterion states a measured target, `target` (`unit`, `bound` (`at-most` or `at-least`), one of `limit` and `times_today` (a share of today's value), `today` (the command that measures today's value) and one of `parts` (each with `part`, `held_by` and `command`) and `probe` (a command)); the test of a varying criterion also carries `cases`, `runs` (at least 2) and `pass_rate`; from phase 8, `cites` (the exact text of each behaviour line of the spec its test measures)",
            "steps": "`name` (never `check-author` and never starting `check-author-`, which the render script reserves), `files`, `criteria` (the numbers its tests prove), `task` once written, `amendment` (the number of the amendment that added it) only when an amendment added it, and any optional field of the items format except `source`, `acceptance`, `spec_ref` and `role`",
            "locked": "the repository-relative path of every test file a row of a criterion with acceptance lines names, as `${CLAUDE_PLUGIN_ROOT}/contracts/k2-locked.schema.json` states it; no Step lists a locked path in its `files`",
        }
        for key, cell in cells.items():
            with self.subTest(key=key):
                self.assertIn("| `" + key + "` | " + cell + " |", rows)

    def test_items_guide_documents_the_check_author_step(self):
        text = read_guide()
        items = section(text, "## Items format")
        self.assertIn("the only value `role` may take is `check-author`.", items)
        record = section(text, "## Interview record")
        self.assertIn("When the record has a `locked` list, it writes one check-author Step per msp", record)
        designing = section(text, "## Designing Steps").splitlines()
        self.assertIn(
            "- Never design a check-author Step and never name a Step `check-author` or a name starting `check-author-`. The render script writes one per msp from the record's `locked` list and puts each in the `after` of every other Step of its msp, so each msp's locked tests ship before anything in it is built and no builder Step changes them.",
            designing,
        )
        self.assertIn(
            "- List in `files` every path the Step creates or changes, including its tests, except a locked path.",
            designing,
        )

    def test_items_guide_describes_a_criterion_as_one_check(self):
        self.assertIn(
            "A criterion is one check of the done list: one acceptance line and one test row, or one table-driven test when it covers several inputs. The record check refuses a second line or row, and warns, without refusing, about a part that holds more than 20 checks and a list that holds fewer than 5.",
            section(read_guide(), "## Interview record").split("\n\n"),
        )

    def test_items_guide_explains_case_tables(self):
        paragraphs = section(read_guide(), "## Interview record").split("\n\n")
        starts = tuple(
            i for i, p in enumerate(paragraphs) if p.startswith("Give every criterion a test at a seam the builder runs")
        )
        self.assertEqual(len(starts), 1)
        self.assertEqual(
            paragraphs[starts[0] + 1],
            "In a case table, each domain lists the classes of one input that the code tells apart, and the criterion's one row covers them all, each named `<domain>: <class>`. The record check reports a class the row does not cover, domains on a criterion with no `case_table`, and a `case_table` with no domains.",
        )

    def test_the_task_guide_names_what_the_render_script_adds(self):
        writing = section(read_guide(), "## Writing a task")
        self.assertIn(
            "After the task you write, the render script adds each done-list check the Step makes pass, by its number, title and text, with its test by file and name, what the test is given and expects and its acceptance line, then the spec's likely failure inputs. The task adds what a check does not say: the public names and signatures other Steps call, and what the Step must leave as it is.",
            writing,
        )
        self.assertNotIn("Tell the builder to write every row", writing)
        self.assertNotIn("draft test", writing)
        self.assertNotIn("with what it asserts", writing)

    def test_amendment_items_are_checked_with_the_option(self):
        checking = section(read_guide(), "## Checking the result")
        self.assertIn(
            "Check an amendment items file with `python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/check_items.py\" --amendment docs/specs/<slug>.amend-<n>.items.json`; it then does not report the criteria the amendment does not claim.",
            checking,
        )


if __name__ == "__main__":
    unittest.main()
