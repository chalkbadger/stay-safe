import json
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.open_cases.check import CASES, scan
from scripts.open_cases.inputs import INPUTS, check_input
from tests.check_open_cases.fixtures import BOOLEAN_CASE, BOOLEAN_INPUTS


class InputTests(unittest.TestCase):
    def test_scanner_receives_each_issue_input_and_its_one_setting_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'stay_safe'
            package.mkdir()
            (package / '__init__.py').touch()
            (package / '__main__.py').write_text(
                'import json, sys\nfrom pathlib import Path\n'
                'print(json.dumps([sys.argv[1:], Path(sys.argv[4]).read_text()]))')
            self.assertEqual(set(CASES), set(INPUTS))
            cases = {**CASES, BOOLEAN_CASE.issue: BOOLEAN_CASE}
            with patch.dict(INPUTS, BOOLEAN_INPUTS):
                for issue in INPUTS:
                    for side in ('probe', 'control'):
                        with self.subTest(issue=issue, side=side):
                            run = scan(cases[issue], side, 'json', root)
                            self.assertEqual(run.returncode, 0, run.stderr)
                            received_args, contents = json.loads(run.stdout)
                            check_input(issue, side, 'json', received_args, contents)

    def test_a_numeric_zero_is_rejected_in_a_boolean_control(self):
        mistyped = replace(BOOLEAN_CASE, control=BOOLEAN_CASE.control.replace('false', '0'))
        with patch.dict(INPUTS, BOOLEAN_INPUTS), self.assertRaisesRegex(ValueError, 'invalid input'):
            scan(mistyped, 'control', 'json')
