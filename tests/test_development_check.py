import ast
import hashlib
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
ISSUE_CITATION = r'(?:#\d+|https://github\.com/[\w.-]+/[\w.-]+/issues/\d+)'
WHY = re.compile(rf'# Why: {ISSUE_CITATION}(, {ISSUE_CITATION})*')


TOMLI_2_3_0 = {
    "stay_safe/_tomli/__init__.py": "ab310697c40786a8103c2b8bcdf2b23c8b87dca28fb297fe5153db674a69043e",
    "stay_safe/_tomli/_parser.py": "6cef2d5189a7c80d8aea6e139db41b7d4aa6205703bfb986d4ab82f60a915660",
    "stay_safe/_tomli/_re.py": "9fcf88a3c64ad54f85ea3ce583b3da6dce3484b149b1ac04dae34b287f70ee25",
    "stay_safe/_tomli/_types.py": "f864c6d9552a929c7032ace654ee05ef26ca75d21b027b801d77e65907138b74",
}


def comments_and_docstrings(root):
    names = subprocess.run(['git', 'ls-files', '-z', '--', '*.py'], cwd=root, check=True, capture_output=True,
                           text=True).stdout.split('\0')
    found = []
    for name in filter(None, names):
        path = root / name
        if not path.is_file():
            continue
        source = path.read_text(encoding='utf-8')
        if name in TOMLI_2_3_0:
            if hashlib.sha256(source.encode("utf-8")).hexdigest() != TOMLI_2_3_0[name]:
                found.append(f"{name}: differs from pinned Tomli 2.3.0")
            continue
        tree = ast.parse(source)
        cited = set()
        if name.startswith('tests/'):
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    cited |= {line - 1 for line in [node.lineno] + [d.lineno for d in node.decorator_list]}
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT and not (
                    token.start[0] in cited and token.line.strip() == token.string and WHY.fullmatch(token.string)):
                found.append(f'{name}:{token.start[0]}: comment')
        for node in ast.walk(tree):
            if isinstance(node, DOCUMENTED) and ast.get_docstring(node, clean=False) is not None:
                found.append(f'{name}:{node.body[0].lineno}: docstring')
    return sorted(found)


class TestEnvironmentTests(unittest.TestCase):
    # Why: #1304
    def test_loading_test_package_keeps_parent_session_out_of_the_scan(self):
        script = """
import os
import sys
from unittest.mock import patch

import tests
from stay_safe.cli import main

os.chdir(sys.argv[1])
with patch("stay_safe.claude_startup.running_options", return_value=[b"--dangerously-skip-permissions"]):
    status = main(["--agent", "claude", "--format", "json"])
inherited = sorted(name for name in os.environ if name == "CLAUDECODE" or name.startswith("CLAUDE_CODE_"))
if inherited:
    raise AssertionError(f"Scan inherited {inherited}")
raise SystemExit(status)
"""
        with tempfile.TemporaryDirectory() as home:
            settings = Path(home) / ".claude"
            settings.mkdir()
            (settings / "settings.json").write_text("{}", encoding="utf-8")
            env = {
                "HOME": home,
                "PYTHONPATH": str(ROOT / "tests" / "fixture_site"),
                "CLAUDECODE": "1",
                "CLAUDE_CODE_SESSION_ID": "12345678-1234-1234-1234-123456789abc",
                "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "true",
                "CLAUDE_CODE_TEST_SENTINEL": "inherited",
            }
            run = subprocess.run(
                [sys.executable, "-B", "-c", script, home],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=15,
            )
        self.assertTrue(run.stdout, run.stderr)
        self.assertEqual(
            [risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == "claude_startup_permission_flag"],
            [],
        )
        self.assertEqual(run.returncode, 0, run.stderr)


class NoCommentsTests(unittest.TestCase):
    def test_code_has_no_comments_or_docstrings(self):
        self.assertEqual(comments_and_docstrings(ROOT), [])

    def test_each_comment_and_docstring_is_named_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'stay_safe').mkdir()
            (root / 'tests' / 'nested').mkdir(parents=True)
            (root / 'setup.py').write_text('x = 1  # inline\n')
            (root / 'check_tests.py').write_text("'''Module.'''\n")
            (root / 'stay_safe' / 'code.py').write_text(
                'text = "# not a comment"\n\n\nclass Thing:\n    """Class."""\n\n    def run(self):\n'
                '        # full line\n        return text\n')
            (root / 'tests' / 'nested' / 'test_thing.py').write_text(
                'async def check():\n    """Function."""\n    """Not a docstring."""\n')
            (root / 'tools').mkdir()
            (root / 'tools' / 'script.py').write_text('# tracked anywhere\n')
            (root / 'untracked.py').write_text('# not committed\n')
            (root / 'docs.md').write_text('# Heading\n')
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', 'add', '--', '*.py', 'docs.md', ':!untracked.py'], cwd=root, check=True)
            self.assertEqual(comments_and_docstrings(root), [
                'check_tests.py:1: docstring',
                'setup.py:1: comment',
                'stay_safe/code.py:5: docstring',
                'stay_safe/code.py:8: comment',
                'tests/nested/test_thing.py:2: docstring',
                'tools/script.py:1: comment',
            ])

    def test_only_issue_citations_directly_above_test_functions_are_allowed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'stay_safe').mkdir()
            (root / 'tests' / 'nested').mkdir(parents=True)
            (root / 'tests' / 'nested' / 'test_cited.py').write_text(
                'import unittest\n\n\n# Why: #12\ndef test_function():\n    pass\n\n\n'
                'class Cases(unittest.TestCase):\n    # Why: #3, #45, https://github.com/example/harness/issues/67\n'
                '    @unittest.skip("x")\n'
                '    def test_decorated(self):\n        pass\n\n    # Why: #7\n'
                '    async def test_async(self):\n        pass\n')
            (root / 'tests' / 'test_not_cited.py').write_text(
                '# Why: #9\nvalue = 1\nother = 2  # Why: #9\n\n\n# Why: #9\n\ndef test_gap():\n    pass\n\n\n'
                '# Why: #9 and #10\ndef test_text():\n    pass\n\n\n# Why: #9,#10\ndef test_spacing():\n    pass\n\n\n'
                '# Why: #9\nclass Later:\n    pass\n\n\nthird = 3  # Why: #9\ndef test_inline():\n    pass\n')
            (root / 'stay_safe' / 'code.py').write_text('# Why: #9\ndef run():\n    pass\n')
            subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
            subprocess.run(['git', 'add', '--', '*.py'], cwd=root, check=True)
            self.assertEqual(comments_and_docstrings(root), [
                'stay_safe/code.py:1: comment',
                'tests/test_not_cited.py:12: comment',
                'tests/test_not_cited.py:17: comment',
                'tests/test_not_cited.py:1: comment',
                'tests/test_not_cited.py:22: comment',
                'tests/test_not_cited.py:27: comment',
                'tests/test_not_cited.py:3: comment',
                'tests/test_not_cited.py:6: comment',
            ])


class ReadmeClaimsTests(unittest.TestCase):
    # Why: #1333
    def test_the_readme_links_every_category_of_claims(self):
        text = (ROOT / "contracts/claims.md").read_text(encoding="utf-8")
        contents = text.split("\n## [", 1)[0]
        categories = re.findall(r"^### (.+)$", contents, re.M)
        self.assertTrue(categories)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for category in categories:
            anchor = re.sub(r"[^a-z0-9 _-]", "", category.lower()).replace(" ", "-")
            with self.subTest(category):
                self.assertIn(f"](contracts/claims.md#{anchor})", readme)


class LayoutCheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_baseline.py').write_text(
            'import unittest\nclass Baseline(unittest.TestCase):\n'
            '    def test_baseline(self):\n        self.assertTrue(True)\n')
        script = ROOT / 'check_tests.py'
        if script.exists():
            shutil.copyfile(script, self.root / script.name)
        develop = (ROOT / 'CONTRIBUTING.md').read_text().split('## Development tests\n', 1)[1].split('\n## ', 1)[0]
        command = re.search(r'`(python3 [^`]+)`', develop).group(1)
        self.command = [sys.executable, *shlex.split(command)[1:]]

    def run_check(self):
        result = subprocess.run(self.command, cwd=self.root, capture_output=True, text=True, timeout=15)
        return result.returncode, result.stdout + result.stderr

    def sentinel(self, folder, passing=False, filename='test_sentinel.py'):
        path = self.root / 'tests' / folder / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('import unittest\nclass Sentinel(unittest.TestCase):\n'
                        '    def test_sentinel(self):\n'
                        f'        self.assertTrue({passing!r}, "sentinel executed")\n')

    def test_missing_direct_and_intermediate_markers_stop_the_complete_check(self):
        for folder, missing, filename in [('direct', 'direct', 'test_sentinel.py'),
                                           ('direct', 'direct', 'test.py'),
                                           ('outer/inner', 'outer', 'testplain.py')]:
            with self.subTest(folder=folder, filename=filename):
                self.sentinel(folder, filename=filename)
                if '/' in folder:
                    (self.root / 'tests' / folder / '__init__.py').touch()
                code, output = self.run_check()
                self.assertNotEqual(code, 0, output)
                self.assertIn(f'Missing package marker: tests/{missing}/__init__.py', output)
                self.assertNotIn('\nOK', output)
                self.assertNotIn('sentinel executed', output)
                shutil.rmtree(self.root / 'tests' / folder.split('/')[0])

    def test_restored_markers_run_the_failing_sentinel_then_allow_its_pass(self):
        self.sentinel('outer/inner', filename='testplain.py')
        for folder in ['outer', 'outer/inner']:
            (self.root / 'tests' / folder / '__init__.py').touch()
        code, output = self.run_check()
        self.assertNotEqual(code, 0, output)
        self.assertIn('sentinel executed', output)
        self.assertIn('FAILED (failures=1)', output)
        self.sentinel('outer/inner', passing=True, filename='testplain.py')
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertIn('Ran 2 tests', output)
        self.assertIn('\nOK', output)

    def test_folders_without_matching_tests_do_not_need_markers(self):
        (self.root / 'tests' / 'helpers' / 'nested').mkdir(parents=True)
        (self.root / 'tests' / 'helpers' / 'nested' / 'helper.py').write_text('')
        self.sentinel('real', passing=True)
        (self.root / 'tests' / 'real' / '__init__.py').touch()
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertIn('Ran 2 tests', output)


if __name__ == '__main__':
    unittest.main()
