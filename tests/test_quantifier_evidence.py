import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from tests.support import hang_guard

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "list_quantifier_evidence.py"

BASE = (
    "# claims\n"
    "\n"
    "## Contents\n"
    "\n"
    "- [Every report format](#sample-i-can-scan)\n"
    "\n"
    "## [sample] I can scan.\n"
    "Tests: [tests/sample/](../tests/sample/)\n"
    "\n"
    "### Formats\n"
    "Tests: [test_s.py](../tests/sample/test_s.py)\n"
    "\n"
    "- I scan a file and see the warning in every report format. <!-- test_s.py::test_formats -->\n"
    "- I scan a file and see the warning. <!-- test_s.py::test_one -->\n"
)
FORMATS = ("I scan a file and see the warning in every report format.", "test_s.py::test_formats")
NEW = "- I scan two files and see only one warning. <!-- test_s.py::test_two -->\n"
PLAIN = "- I scan two files and see two warnings. <!-- test_s.py::test_plain -->\n"
SUMMARY = "New or changed evidence lines with every, any, all, only or never: {}\n"
CHECK = "Check that each listed line's test covers the whole set.\n"


def load():
    if not SCRIPT.is_file():
        raise AssertionError("scripts/list_quantifier_evidence.py is missing")
    spec = importlib.util.spec_from_file_location("list_quantifier_evidence", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def single(sentence, reference="test_s.py::test_one"):
    return BASE.split("- I scan a file and see the warning in every")[0] + f"- {sentence} <!-- {reference} -->\n"


class ListedLinesTests(unittest.TestCase):
    def setUp(self):
        self.script = load()

    def test_a_new_line_with_a_quantifier_is_listed_with_its_test_reference(self):
        head = BASE + NEW + PLAIN
        self.assertEqual(self.script.listed(head, BASE),
                         [(15, "I scan two files and see only one warning.", "test_s.py::test_two")])

    def test_a_reworded_line_or_a_changed_test_reference_counts_as_changed(self):
        reworded = BASE.replace("see the warning in every", "see a warning in every")
        self.assertEqual(self.script.listed(reworded, BASE),
                         [(13, "I scan a file and see a warning in every report format.", "test_s.py::test_formats")])
        retargeted = BASE.replace("test_s.py::test_formats -->", "test_s.py::test_markdown -->")
        self.assertEqual(self.script.listed(retargeted, BASE),
                         [(13, FORMATS[0], "test_s.py::test_markdown")])

    def test_a_line_unchanged_from_the_base_is_not_listed(self):
        self.assertEqual(self.script.listed(BASE, BASE), [])
        lines = BASE.splitlines(keepends=True)
        reordered = "".join(lines[:12] + [lines[13], lines[12]])
        self.assertEqual(self.script.listed(reordered, BASE), [])

    def test_each_word_in_any_case_lists_a_line(self):
        for word in ("Every", "ANY", "all", "Only", "nEver"):
            with self.subTest(word=word):
                sentence = f"I scan {word} file and see the warning."
                self.assertEqual(self.script.listed(single(sentence), None),
                                 [(13, sentence, "test_s.py::test_one")])

    def test_words_beside_a_code_span_or_in_link_text_still_list_a_line(self):
        for sentence in ("I run `stay-safe` on all files and see the warning.",
                         "I follow [every step](https://example.com/guide) and see the report."):
            with self.subTest(sentence=sentence):
                self.assertEqual(self.script.listed(single(sentence), None),
                                 [(13, sentence, "test_s.py::test_one")])

    def test_words_in_a_code_span_a_link_address_the_hidden_comment_or_longer_words_are_not_listed(self):
        cases = {
            "code span": ("I run `stay-safe --all` and see the report.", "test_s.py::test_one"),
            "double code span": ("I set ``a `never` b`` and see the warning.", "test_s.py::test_one"),
            "link address": ("I follow [the guide](https://example.com/every/only) and see the steps.",
                             "test_s.py::test_one"),
            "hidden comment": ("I scan a file and see the warning.", "test_all.py::test_every_format_only"),
            "longer words": ("The company allowed anyone to see everything, nevertheless.", "test_s.py::test_one"),
        }
        for name, (sentence, reference) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.script.listed(single(sentence, reference), None), [])

    def test_the_contents_list_is_not_listed(self):
        self.assertEqual(self.script.listed(BASE, None), [(13,) + FORMATS])


class CommandTests(unittest.TestCase):
    def setUp(self):
        if not SCRIPT.is_file():
            raise AssertionError("scripts/list_quantifier_evidence.py is missing")
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.repo = Path(self.folder.name) / "repo"
        (self.repo / "scripts").mkdir(parents=True)
        (self.repo / "contracts").mkdir()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update(HOME=self.folder.name, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Test",
                        GIT_AUTHOR_EMAIL="test@example.com", GIT_COMMITTER_NAME="Test",
                        GIT_COMMITTER_EMAIL="test@example.com")
        self.git("init", "-q")
        shutil.copy(SCRIPT, self.repo / "scripts" / SCRIPT.name)
        self.git("add", ".")
        self.git("commit", "-q", "-m", "script only")
        self.git("tag", "empty")
        self.write(BASE)
        self.git("add", ".")
        self.git("commit", "-q", "-m", "base")
        self.git("tag", "base")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, timeout=hang_guard(60))

    def write(self, text):
        (self.repo / "contracts" / "claims.md").write_text(text, encoding="utf-8")

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", "scripts/list_quantifier_evidence.py", *args],
                              cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=hang_guard(60))

    def test_a_base_revision_lists_only_new_or_changed_lines_and_exits_0(self):
        result = self.run_script("base")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, SUMMARY.format(0), ""))
        self.write(BASE + NEW)
        self.git("commit", "-q", "-am", "new line")
        self.write((BASE + NEW).replace("see the warning in every", "see a warning in every") + PLAIN)
        result = self.run_script("base")
        expected = (
            "contracts/claims.md:13: I scan a file and see a warning in every report format. "
            "[test_s.py::test_formats]\n"
            "contracts/claims.md:15: I scan two files and see only one warning. [test_s.py::test_two]\n"
            + SUMMARY.format(2) + CHECK
        )
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected, ""))

    def test_lines_the_base_branch_changed_after_the_branch_point_are_not_listed(self):
        self.git("checkout", "-q", "-b", "later")
        self.write(BASE.replace("every report format", "every format"))
        self.git("commit", "-q", "-am", "main moved")
        self.git("checkout", "-q", "base")
        result = self.run_script("later")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, SUMMARY.format(0), ""))

    def test_all_lists_the_matching_lines_already_on_the_base(self):
        result = self.run_script("--all")
        expected = (
            "contracts/claims.md:13: I scan a file and see the warning in every report format. "
            "[test_s.py::test_formats]\n"
            "Evidence lines with every, any, all, only or never: 1\n" + CHECK
        )
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected, ""))

    def test_an_unreadable_base_revision_or_file_exits_nonzero_with_the_reason(self):
        for args, reason in ((["no-such-revision"], "Can't read contracts/claims.md at no-such-revision: "),
                             (["empty"], "Can't read contracts/claims.md at empty: ")):
            with self.subTest(args=args):
                result = self.run_script(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith(reason), result.stderr)
        (self.repo / "contracts" / "claims.md").unlink()
        for args in (["--all"], ["base"]):
            with self.subTest(args=args):
                result = self.run_script(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("Can't read contracts/claims.md: "), result.stderr)


if __name__ == "__main__":
    unittest.main()
