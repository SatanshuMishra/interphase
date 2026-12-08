import importlib.util
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
AGENT = ROOT / "agents" / "spec-reviewer.md"
EXAMPLE = re.compile(r'`(\{"approved"[^`]*\})`')
SENTENCES = (
    "Write each issue as one line starting `- ` that names the section or Step, the problem and why it matters. Start no other line with `- `.",
    "End the reply with one line, outside any code block, holding only a JSON object with two keys: `approved`, `true` when you found no issue and `false` otherwise, and `issues`, the number of issue lines you wrote.",
    'For example, a review that found two issues ends with `{"approved": false, "issues": 2}`, and one that found none ends with `{"approved": true, "issues": 0}`.',
)


def load_summary_fixtures():
    path = pathlib.Path(__file__).resolve().with_name("test_summary_sources.py")
    spec = importlib.util.spec_from_file_location("summary_fixtures", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURES = load_summary_fixtures()


class VerdictCrossingTest(unittest.TestCase):
    def test_the_agent_files_example_lines_are_read(self):
        examples = EXAMPLE.findall(AGENT.read_text(encoding="utf-8"))
        self.assertEqual(len(examples), 2)
        self.assertEqual(sorted(json.loads(example)["approved"] for example in examples), [False, True])
        for example in examples:
            with self.subTest(example=example):
                sandbox = FIXTURES.make_sandbox(self)
                FIXTURES.reviewer_reply(sandbox, "r1", "- Section 4: a\n" + example)
                line = FIXTURES.summarised(self, sandbox, [
                    FIXTURES.dispatched(FIXTURES.moment(10, 40), FIXTURES.REVIEWER, "r1"),
                ])
                expected = json.loads(example)
                self.assertIs(line["review_approved"], expected["approved"])
                self.assertEqual(line["review_issues"], expected["issues"])


class ReviewerInstructionsTest(unittest.TestCase):
    def test_reviewer_is_told_to_end_with_the_verdict_line(self):
        text = AGENT.read_text(encoding="utf-8")
        for sentence in SENTENCES:
            with self.subTest(sentence=sentence):
                self.assertIn(sentence, text)
        positions = [text.index(sentence) for sentence in SENTENCES]
        self.assertLess(text.index("- Tracking talk:"), positions[0])
        self.assertEqual(positions, sorted(positions))
        self.assertLess(positions[-1], text.index("Never edit anything."))
        self.assertNotIn("Output a `Status:` line first.", text)


if __name__ == "__main__":
    unittest.main()
