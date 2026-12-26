import json
import re

from stay_safe.toml import loads
from tests.support import ConfigCase, ReportRuns, items, section


class SharedProfileAdviceTests(ConfigCase, ReportRuns):
    def rescan_with_advice(self, path, recipe, recommendation, search_setting, expected_policy, expected_base):
        inline = re.findall(r'`([^`\n]+)`', recipe)
        selection, = [code for code in inline if code.startswith('default_permissions = ')]
        workspace, read_only = [code for code in inline if code.startswith('extends = ')]
        profile = inline.index('[permissions.credential-safe]')
        filesystem = inline.index('[permissions.credential-safe.filesystem]')
        policy, = re.findall(r'`(approval_policy = "[^"]+")`', recommendation)
        text = '\n'.join([
            selection, policy, 'shell_environment_policy = { inherit = "core" }', *search_setting,
            inline[profile], read_only if expected_base == ':read-only' else workspace,
            *inline[filesystem:filesystem + 3],
        ])
        parsed = loads(text)
        self.assertEqual(parsed['approval_policy'], expected_policy)
        self.assertEqual(parsed['default_permissions'], 'credential-safe')
        self.assertEqual(parsed['permissions'], {'credential-safe': {
            'extends': expected_base, 'filesystem': {'~/.ssh': 'deny', '~/.aws': 'deny'},
        }})
        path.write_text(text, encoding='utf-8')
        run = self.run_cli('--agent', 'codex', '--config', str(path), '--format', 'json')
        self.assertEqual((run.returncode, run.stderr),
                         (2, '1 thing not checked. See inspection_gaps in the report.\n'))
        report = json.loads(run.stdout)
        for rule in ('unrestricted_filesystem', 'automatic_tools', 'profile_credential_reads'):
            self.assert_no_finding(report, rule)
        if expected_policy == 'on-request':
            self.assert_no_finding(report, 'commands_without_prompts')

    # Why: #1418
    def test_each_files_recommendations_share_one_applicable_profile(self):
        for search in (None, 'live', 'disabled'):
            with self.subTest(search=search):
                search_setting = [] if search is None else [f'web_search = "{search}"']
                self.check_profile_advice(search_setting)

    def check_profile_advice(self, search_setting):
        paths = [self.config('\n'.join([
            'default_permissions = ":danger-full-access"', f'approval_policy = "{policy}"',
            'shell_environment_policy = { inherit = "core" }', *search_setting,
        ]), f'{policy}.toml') for policy in ('never', 'on-request')]
        args = [arg for path in paths for arg in ('--config', str(path))]
        run = self.run_cli('--agent', 'codex', *args, '--format', 'markdown')
        self.assertEqual((run.returncode, run.stderr), (0, ''))
        overview = run.stdout.split('**What to change**\n\n', 1)[1].split('\n\n', 1)[0]
        findings = items(section(run.stdout, 'Findings'))

        for index, path in enumerate(paths, 1):
            source = f'config-{index}'
            with self.subTest(source=source):
                sandbox, commands, *tools = [item for item in findings
                                             if f'`{source}:' in item.rsplit('\n', 1)[-1]]
                self.assertIn('`unrestricted_filesystem`', sandbox.rsplit('\n', 1)[-1])
                self.assertIn('`commands_without_prompts`', commands.rsplit('\n', 1)[-1])
                number = re.search(r'^### Finding (\d+)$', sandbox, re.MULTILINE)[1]
                target = f'](#finding-{number})'
                summary, = [line for line in overview.splitlines() if f"[Finding {number}{target}" in line and f"(`{source}`)" in line]
                self.assertNotIn('`[permissions.credential-safe]`', summary)
                recommendation = commands.split('*What to do:* ', 1)[1].split('\n\n', 1)[0]
                self.assertIn(target, recommendation)
                self.rescan_with_advice(path, sandbox, recommendation, search_setting, 'on-request', ':workspace')
                if index == 1:
                    tool, = tools
                    self.assertIn('`automatic_tools`', tool.rsplit('\n', 1)[-1])
                    alternative = tool.split('*Alternative if you want to keep prompts off:* ', 1)[1]
                    self.assertIn(target, alternative)
                    self.rescan_with_advice(path, sandbox, alternative, search_setting, 'never', ':read-only')
                    command_number = re.search(r'^### Finding (\d+)$', commands, re.MULTILINE)[1]
                    command_summary, = [line for line in overview.splitlines()
                                        if f'](#finding-{command_number}) (`{source}`)' in line]
                    self.assertIn(target, command_summary)

        self.assertEqual(run.stdout.count('`[permissions.credential-safe]`'), len(paths))
