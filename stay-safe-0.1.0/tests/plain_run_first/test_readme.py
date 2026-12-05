import unittest

from tests.support import ROOT


def commands(text):
    """Every non-blank line inside fenced code blocks, in reading order."""
    found, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif fenced and line.strip():
            found.append(line.strip())
    return found


class ReadmeTests(unittest.TestCase):
    def test_first_commands_clone_a_release_tag_and_run_the_diagnostic_without_an_agent(self):
        first = commands((ROOT / "README.md").read_text(encoding="utf-8"))[:3]
        self.assertRegex(first[0], r"^git clone --branch v\d+\.\d+\.\d+ https://github\.com/chalkbadger/stay-safe\.git$")
        self.assertEqual(first[1:], ["cd stay-safe", "python3 -m stay_safe"])
