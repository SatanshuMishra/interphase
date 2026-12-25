import pathlib
import unittest

AGENT_FILES = ("agents/checker.md", "agents/scout.md")
WRITING_TOOLS = frozenset({"Edit", "Write", "NotebookEdit", "Agent"})
FORBIDDEN_TOOLS = {"agents/checker.md": WRITING_TOOLS, "agents/scout.md": WRITING_TOOLS | {"Bash"}}
EXPECTED = {
    "agents/checker.md": {
        "name": "checker",
        "description": "Use when interphase needs the acceptance surfaces probed and the locked tests checked against the committed code, and each failure explained by its cause.",
        "tools": "Read, Grep, Glob, Bash",
        "model": "opus",
        "effort": "high",
    },
    "agents/scout.md": {
        "name": "scout",
        "description": "Use when interphase needs outside documentation looked up, or needs to know where something is in the codebase, and each answer can be cited and checked.",
        "tools": "Read, Grep, Glob, WebFetch, WebSearch",
        "model": "sonnet",
        "effort": "high",
    },
}


def repo_root():
    return pathlib.Path(__file__).resolve().parents[1]


def read_agent(relative):
    return (repo_root() / relative).read_text(encoding="utf-8")


def strip_quotes(value):
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def split_frontmatter(text):
    lines = text.splitlines()
    fences = [index for index, line in enumerate(lines) if line == "---"][:2]
    if len(fences) < 2:
        return (), "\n".join(lines)
    return tuple(lines[fences[0] + 1:fences[1]]), "\n".join(lines[fences[1] + 1:])


def parse_frontmatter(text):
    header, _ = split_frontmatter(text)
    pairs = (line.split(":", 1) for line in header if ":" in line)
    return {key.strip(): strip_quotes(value.strip()) for key, value in pairs}


def tool_names(frontmatter):
    return frozenset(part.strip() for part in frontmatter.get("tools", "").split(","))


class AgentsTest(unittest.TestCase):
    def test_agents_are_read_only(self):
        for relative in AGENT_FILES:
            with self.subTest(agent=relative):
                text = read_agent(relative)
                frontmatter = parse_frontmatter(text)
                self.assertIn("tools", frontmatter)
                self.assertEqual(tool_names(frontmatter) & FORBIDDEN_TOOLS[relative], frozenset())
                self.assertNotIn("mitosis", text.lower())

    def test_agents_have_their_verbatim_frontmatter(self):
        for relative, expected in EXPECTED.items():
            with self.subTest(agent=relative):
                frontmatter = parse_frontmatter(read_agent(relative))
                actual = {key: frontmatter.get(key) for key in expected}
                self.assertEqual(actual, expected)

    def test_scout_answers_with_locations(self):
        _, body = split_frontmatter(read_agent("agents/scout.md"))
        self.assertIn("followed by the exact text of that line, quoted", body)
        self.assertNotIn("Cite each fact with a `path:line` reference or a URL.", body)


if __name__ == "__main__":
    unittest.main()
