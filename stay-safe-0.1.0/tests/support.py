from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Saved approval words that do not look like names: key-like words, an email, a path, a flag,
# words with a space, newline or `|`, an 81-character word, `..` and an empty word.
HARD_WORDS = ['sk-private-secret', 'ghp_private-secret', 'github_pat_private-secret', 'alice@example.com',
              '/private/path', '--private-flag', 'private value', 'private\nvalue', 'private|value', 'x' * 81, '..', '']
# The program names a saved approval's first word may show, copied from stay-safe issue #89.
PROGRAMS = ('git gh npm npx pnpm yarn node python python3 pip pip3 uv cargo go make docker kubectl curl wget ssh '
            'bash sh rm mv cp chmod').split()
# First words close to a listed name that must stay withheld: a path, another case, a longer or shorter name,
# surrounding space and a version suffix.
NEAR_PROGRAMS = ['/usr/bin/git', './git', 'Git', 'GIT', 'gitk', 'git-lfs', 'r', ' git', 'git ', 'python3.12']


class ConfigCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def config(self, text, name="config.toml"):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path
