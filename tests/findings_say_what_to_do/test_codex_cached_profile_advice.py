import json
import re

from stay_safe.report import inspect, render
from stay_safe.toml import loads
from tests.support import ConfigCase, ReportRuns, gap_items, items, section


FULL_CACHED = ('default_permissions = ":danger-full-access"\n'
               'approval_policy = "never"\nweb_search = "cached"\n')
PROFILE_TABLE = '[permissions.credential-safe]'
LIVE_SEARCH = '**Not checked: whether Codex can use live search.**'


class CachedProfileAdviceTests(ConfigCase, ReportRuns):
    def live_search_step(self, report, source):
        gap, = [item for item in gap_items(report)
                if item.startswith(LIVE_SEARCH) and item.endswith(f'*File `{source}`*')]
        step = gap.split('*What to do:* ')[1].split('\n\n')[0]
        self.assertIn('`web_search = "disabled"`', step)
        return step

    def apply_profile(self, path, *advice, expected_base, base_edit=None):
        inline = [code for block in advice for code in re.findall(r'`([^`\n]+)`', block)]
        selection, = set(code for code in inline if code.startswith('default_permissions = '))
        table_lines = []
        for index, code in enumerate(inline):
            if code == PROFILE_TABLE:
                base = inline[index + 1]
                self.assertTrue(base.startswith('extends = '), base)
                table_lines.extend((code, base_edit or base))
            if code == '[permissions.credential-safe.filesystem]':
                table_lines.extend((code, *inline[index + 1:index + 3]))
        text = '\n'.join([selection, 'approval_policy = "on-request"', 'web_search = "cached"',
                          'shell_environment_policy = { inherit = "core" }', *table_lines])
        parsed = loads(text)
        self.assertEqual(parsed['default_permissions'], 'credential-safe')
        self.assertEqual(parsed['permissions'], {'credential-safe': {
            'extends': expected_base, 'filesystem': {'~/.ssh': 'deny', '~/.aws': 'deny'},
        }})
        path.write_text(text, encoding='utf-8')
        rescan = self.run_cli('--agent', 'codex', '--config', str(path), '--format', 'json')
        self.assertEqual((rescan.returncode, rescan.stderr),
                         (2, '1 thing not checked. See inspection_gaps in the report.\n'))
        report = json.loads(rescan.stdout)
        search, = [entry for entry in report['catalog'] if entry['name'] == 'web_search']
        self.assertEqual(search['observations'], ['cached'])
        self.assertTrue(all('With cached web search and full access' not in gap for gap in report['inspection_gaps']))

    # Why: #1407
    def test_each_cached_search_step_reuses_its_files_profile_and_the_edit_clears_the_gap(self):
        paths = [self.config(FULL_CACHED, f'{index}.toml') for index in (1, 2)]
        args = [arg for path in paths for arg in ('--config', str(path))]
        run = self.run_cli('--agent', 'codex', *args, '--format', 'markdown')
        self.assertEqual((run.returncode, run.stderr), (2, '2 things not checked. See Not checked in the report.\n'))
        findings = items(section(run.stdout, 'Findings'))
        for index, path in enumerate(paths, 1):
            source = f'config-{index}'
            with self.subTest(source=source):
                sandbox, commands, tools = [item for item in findings if f'`{source}:' in item.rsplit('\n', 1)[-1]
                                            and any(f'`{rule}`' in item.rsplit('\n', 1)[-1] for rule in
                                                    ('unrestricted_filesystem', 'commands_without_prompts', 'automatic_tools'))]
                number = re.search(r'^### Finding (\d+)$', sandbox, re.MULTILINE)[1]
                step = self.live_search_step(run.stdout, source)
                read_only, workspace = re.findall(r'`(extends = "[^"]+")`', step)
                for base_edit, expected_base in ((read_only, ':read-only'), (workspace, ':workspace')):
                    with self.subTest(base=expected_base):
                        self.apply_profile(path, sandbox, step, expected_base=expected_base, base_edit=base_edit)
                for advice in (commands, tools, step):
                    self.assertIn(f'](#finding-{number})', advice)
                    self.assertNotIn(PROFILE_TABLE, advice)
        self.assertEqual(run.stdout.count(f'`{PROFILE_TABLE}`'), len(paths))

    # Why: #1407
    def test_cached_search_step_keeps_a_complete_recipe_without_one_for_its_file(self):
        first = self.config(FULL_CACHED, 'first.toml')
        second = self.config(FULL_CACHED, 'second.toml')
        report = inspect([first, second])
        report['risks'] = [risk for risk in report['risks'] if risk['entry'].startswith('config-1:')]
        step = self.live_search_step(render(report), 'config-2')
        self.assertNotIn('](#finding-', step)
        self.apply_profile(second, step, expected_base=':read-only')
