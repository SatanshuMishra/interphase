import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WRITERS = (
    ("run.start", "tree_guard.py"),
    ("run.handoff", "tree_guard.py"),
    ("round.recorded", "check_record.py"),
    ("steps.checked", "check_record.py"),
    ("spec.rendered", "render_record.py"),
    ("spec.checked", "check_spec.py"),
    ("items.checked", "check_items.py"),
)
SENTENCES = (
    "Each of interphase's scripts records its own event when it runs, with its own exit code, "
    "and a hook records each read-back answer and each dispatch of interphase's own agents; "
    "a run summary is rebuilt after each event.",
    "A run is filed under the name of the repository's main checkout, "
    "also when interphase runs in a worktree.",
)


def strings(value):
    if isinstance(value, str):
        return (value,)
    if isinstance(value, dict):
        return tuple(text for pair in value.items() for part in pair for text in strings(part))
    if isinstance(value, list):
        return tuple(text for part in value for text in strings(part))
    return ()


class CatalogueSourcesTest(unittest.TestCase):
    def test_catalogue_describes_the_new_events_and_writers(self):
        catalogue = json.loads((ROOT / "metrics" / "catalogue.json").read_text(encoding="utf-8"))
        events = catalogue["events"]
        self.assertEqual(set(events["agent.dispatched"]["fields"]), {"agent", "agent_id", "matched"})
        self.assertEqual(set(events["readback.asked"]["fields"]), {"approved", "matched"})
        self.assertNotIn("review.done", events)
        for event, script in WRITERS:
            with self.subTest(event=event):
                self.assertIn(script, events[event]["writer"])
        for objective in catalogue["objectives"]:
            for reference in objective["measured_by"]:
                with self.subTest(reference=reference):
                    kind, _, rest = reference.partition(".")
                    self.assertIn(kind, ("event", "summary"))
                    if kind == "summary":
                        self.assertIn(rest, catalogue["summary"]["fields"])
                    else:
                        event, _, field = rest.rpartition(".")
                        self.assertIn(field, events.get(event, {}).get("fields", {}))
        for text in strings(catalogue):
            self.assertNotIn("Bash call", text)
            self.assertNotIn("last check or review", text)
        self.assertIn(
            "null when the verify exits 2",
            events["run.handoff"]["fields"]["clean"]["measured_from"],
        )


class ReadmeSourcesTest(unittest.TestCase):
    def test_readme_says_scripts_record_their_own_events(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        section = text.split("\n## What it records\n", 1)[1].split("\n## ", 1)[0]
        for sentence in SENTENCES:
            with self.subTest(sentence=sentence):
                self.assertIn(sentence, section)
        self.assertNotIn("A hook records an event at each check", text)


if __name__ == "__main__":
    unittest.main()
