import ast
from pathlib import Path
import unittest

from stay_safe.claims import Claim, secrets


FOLDER = Path(__file__).parent
CLAIMS = [value for value in vars(secrets).values() if isinstance(value, Claim)]


class SecretsClaimTests(unittest.TestCase):
    # Why: #1513
    def test_each_claim_answers_every_question_and_names_tests_that_exist(self):
        self.assertEqual(len(CLAIMS), 4)
        for claim in CLAIMS:
            with self.subTest(claim=claim.what_we_claim):
                self.assertTrue(all(vars(claim).values()))
                for reference in claim.tests:
                    name, test = reference.split("::")
                    functions = {node.name for node in ast.walk(ast.parse((FOLDER / name).read_text(encoding="utf-8")))
                                 if isinstance(node, ast.FunctionDef)}
                    self.assertIn(test, functions)


if __name__ == "__main__":
    unittest.main()
