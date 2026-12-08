import json
import pathlib
import re
import unittest

PREVIOUS_RELEASE = (0, 19, 0)
RECORDS_RELEASE = "0.20.0"
VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
ENTRY_HEADING = "## "
NAMED_IN_ENTRY = (
    "metrics_record.py",
    "agent.dispatched",
    "INTERPHASE_PLUGIN_ROOT",
    "main checkout",
    "owner input",
)


def repository_root():
    return pathlib.Path(__file__).resolve().parents[1]


def entry_for(lines, version):
    heading = ENTRY_HEADING + version
    if heading not in lines:
        return ()
    start = lines.index(heading)
    end = next(
        (position for position in range(start + 1, len(lines)) if lines[position].startswith(ENTRY_HEADING)),
        len(lines),
    )
    return tuple(lines[start:end])


class RecordsReleaseTest(unittest.TestCase):
    def test_manifest_version_is_newer_than_0_19_0(self):
        manifest_path = repository_root() / ".claude-plugin" / "plugin.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("name"), "interphase", manifest)
        version = manifest.get("version")
        self.assertIsInstance(version, str, manifest)
        self.assertIsNotNone(VERSION_RE.fullmatch(version), version)
        self.assertGreater(tuple(int(part) for part in version.split(".")), PREVIOUS_RELEASE, version)

    def test_changelog_holds_the_0_20_0_entry(self):
        changelog = repository_root() / "CHANGELOG.md"
        lines = changelog.read_text(encoding="utf-8").splitlines()
        entry = entry_for(lines, RECORDS_RELEASE)
        self.assertNotEqual(entry, (), "CHANGELOG.md has no line '## " + RECORDS_RELEASE + "'")
        text = "\n".join(entry)
        for phrase in NAMED_IN_ENTRY:
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
