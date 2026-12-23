import json
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.open_cases.cases import BASE
from scripts.open_cases.check import CASES, scan
from scripts.open_cases.inputs import INPUTS, check_input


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
            for issue in INPUTS:
                for side in ('probe', 'control'):
                    with self.subTest(issue=issue, side=side):
                        run = scan(CASES[issue], side, 'json', root)
                        self.assertEqual(run.returncode, 0, run.stderr)
                        received_args, contents = json.loads(run.stdout)
                        check_input(issue, side, 'json', received_args, contents)

    def test_a_numeric_zero_is_rejected_in_a_boolean_control(self):
        pair = replace(CASES[182], issue=999, shared=BASE + '[sandbox_workspace_write]\n',
                       control='exclude_slash_tmp = 0\n')
        with patch.dict(INPUTS, {999: [{}, {'sandbox_workspace_write': {'exclude_slash_tmp': False}}]}):
            with self.assertRaisesRegex(ValueError, 'invalid input'):
                scan(pair, 'control', 'json')
