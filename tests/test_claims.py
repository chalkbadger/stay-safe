import ast
from importlib import import_module
from pathlib import Path
import unittest

from stay_safe.claims import Claim, Rule
from stay_safe.rules import RULES


TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
MODULES = [import_module(f"stay_safe.claims.{path.stem}") for path in sorted((ROOT / "stay_safe" / "claims").glob("*.py"))
           if path.stem != "__init__"]


def claims(module):
    return [value for value in vars(module).values() if isinstance(value, Claim)]


class ClaimTests(unittest.TestCase):
    # Why: #1513
    def test_each_claim_answers_every_question_and_names_tests_that_exist(self):
        functions = {}
        for module in MODULES:
            self.assertTrue(claims(module), module.__name__)
            for claim in claims(module):
                with self.subTest(module=module.__name__, claim=claim.what_we_claim):
                    self.assertTrue(all(vars(claim).values()))
                    for reference in claim.tests:
                        name, test = reference.split("::")
                        if name not in functions:
                            tree = ast.parse((TESTS / name).read_text(encoding="utf-8"))
                            functions[name] = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
                        self.assertIn(test, functions[name])

    # Why: #1513
    def test_each_moved_rule_links_to_the_file_that_defines_it(self):
        moved = {value.id: module for module in MODULES for value in vars(module).values() if isinstance(value, Rule)}
        for rule in RULES:
            module = moved.get(rule.id)
            expected = Path(module.__file__).relative_to(ROOT).as_posix() if module else "stay_safe/rules.py"
            with self.subTest(rule=rule.id):
                self.assertEqual(rule.source, expected)


if __name__ == "__main__":
    unittest.main()
