import json
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from scripts.open_cases.check import CASES, scan
from scripts.open_cases.inputs import INPUTS, check_input


class InputTests(unittest.TestCase):
    def test_scanner_receives_the_six_issue_inputs_and_their_one_setting_controls(self):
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

    def test_a_numeric_zero_is_rejected_in_either_boolean_control(self):
        for issue in (183, 251):
            pair = CASES[issue]
            mistyped = replace(pair, control=pair.control.replace('false', '0'))
            with self.subTest(issue=issue):
                with self.assertRaisesRegex(ValueError, 'invalid input'):
                    scan(mistyped, 'control', 'json')
