from pathlib import Path
import subprocess
import unicodedata
import unittest

from tests.support import hang_guard


ROOT = Path(__file__).resolve().parents[1]
LOADED_NAMES = {"claude.md", "claude.local.md", "agents.md", "agents.override.md", "gemini.md", "skill.md",
                ".mcp.json", "hooks.json", "package.json"}
LOADED_FOLDERS = {".agents", ".claude", ".codex", ".cursor", ".gemini", ".husky", ".vscode"}
NOT_YET_INERT = {"tests/companion_runs", "tests/report_size_fixtures/cc-discovery",
                 "tests/report_size_fixtures/cc-multi-warning"}


def loaded_by_an_agent(path):
    *folders, name = path.lower().split("/")
    return name in LOADED_NAMES or not LOADED_FOLDERS.isdisjoint(folders)


def hidden_characters(text):
    return any(unicodedata.category(character) == "Cf" for character in text)


class InertFixtureTests(unittest.TestCase):
    def tracked(self):
        names = subprocess.run(["git", "ls-files", "-z", "--", "tests"], cwd=ROOT, check=True, capture_output=True,
                               encoding="utf-8", timeout=hang_guard()).stdout
        return names.split("\0")[:-1]

    # Why: #1513
    def test_no_committed_fixture_has_a_name_agents_load(self):
        live = {path for path in self.tracked() if loaded_by_an_agent(path)}
        allowed = {path for path in live if any(path.startswith(folder + "/") for folder in NOT_YET_INERT)}
        self.assertEqual(sorted(live - allowed), [],
                         "Store these in a .project file, so they get their real names only in a temporary folder.")
        for folder in NOT_YET_INERT:
            self.assertTrue(any(path.startswith(folder + "/") for path in allowed),
                            f"{folder} is inert now. Delete it from NOT_YET_INERT.")

    # Why: #1513
    def test_no_committed_test_file_has_hidden_characters(self):
        hidden = [path for path in self.tracked()
                  if (ROOT / path).is_file() and hidden_characters((ROOT / path).read_bytes().decode("utf-8", "replace"))]
        self.assertEqual(hidden, [], "Write hidden characters as escapes, such as \\u200b.")

    # Why: #1513
    def test_agent_names_and_hidden_characters_are_recognized(self):
        for path in ("tests/a/CLAUDE.md", "tests/a/claude.local.md", "tests/a/.claude/settings.json",
                     "tests/a/.claude/skills/b/SKILL.md", "tests/a/.mcp.json", "tests/a/AGENTS.md"):
            with self.subTest(path=path):
                self.assertTrue(loaded_by_an_agent(path))
        for path in ("tests/a/cc-instructions.project", "tests/see_what_claude/test_claude.py"):
            with self.subTest(path=path):
                self.assertFalse(loaded_by_an_agent(path))
        self.assertTrue(hidden_characters("a\u200bb"))
        self.assertTrue(hidden_characters("a\u202eb"))
        self.assertFalse(hidden_characters("plain text"))


if __name__ == "__main__":
    unittest.main()
