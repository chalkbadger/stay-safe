import json
import tempfile
import unittest
from pathlib import Path

from scripts.open_cases.check import CASES, scan
from stay_safe.toml import loads


class InputTests(unittest.TestCase):
    def test_scanner_receives_the_six_issue_inputs_and_their_one_setting_controls(self):
        baseline = {'approval_policy': 'on-request', 'sandbox_mode': 'workspace-write',
                    'shell_environment_policy': {'inherit': 'none'}}
        pairs = {
            182: [{'apps': {'calendar': {'approvals_reviewer': value}}} for value in (7, 'user')],
            183: [{'sandbox_workspace_write': {'network_access': False, 'exclude_slash_tmp': value}}
                  for value in ('yes', False)],
            186: [{'mcp_servers': {'demo': {'url': 'https://example.invalid/mcp', **extra}}}
                  for extra in ({'args': []}, {})],
            251: [{'model_providers': {'amazon-bedrock': {'aws': {}, 'supports_websockets': value}}}
                  for value in (True, False)],
            252: ['prefix_rule(pattern=["curl", "-I"], decision="allow")', ''],
            301: ['prefix_rule(pattern=["git", "status"])', 'prefix_rule(pattern=["git", "status"], decision="allow")'],
        }
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'stay_safe'
            package.mkdir()
            (package / '__init__.py').touch()
            (package / '__main__.py').write_text(
                'import json, sys\nfrom pathlib import Path\n'
                'print(json.dumps([sys.argv[1:], Path(sys.argv[4]).read_text()]))')
            self.assertEqual(set(CASES), set(pairs))
            for issue, (probe, control) in pairs.items():
                config = issue not in (252, 301)
                args = ['--agent', 'codex', '--config' if config else '--rules',
                        'case.toml' if config else 'case.rules', '--format', 'json']
                for side, setting in [('probe', probe), ('control', control)]:
                    with self.subTest(issue=issue, side=side):
                        run = scan(CASES[issue], side, 'json', root)
                        self.assertEqual(run.returncode, 0, run.stderr)
                        received_args, contents = json.loads(run.stdout)
                        self.assertEqual(received_args, args)
                        if config:
                            self.assertEqual(loads(contents), {**baseline, **setting})
                        else:
                            self.assertEqual(contents.strip(), setting)
