from tests.support import without_rule_links
import json
import re

from stay_safe.report import inspect, render
from tests.support import ConfigCase, closing_line, ReportRuns, gap_items, section
from tests.see_every_connection_and_setting.test_plain_gaps import (
    APP_ENABLED_GAP, APP_MODE_GAP, TOOL_ENABLED_GAP, TOOL_MODE_GAP, PLAIN, STEPS, gap_text,
)

BASE = '''approval_policy="on-request"
sandbox_mode="read-only"
notify=["private-program"]
[shell_environment_policy]
inherit="none"
'''
MODE_GAP = 'A tool approval mode is unsupported or invalid; its value was withheld.'
OWN_MODE_GAP = 'A per-tool approval mode is unsupported or invalid; its value was withheld.'
PARENTS = (
    ('mcp_servers.example', 'url="https://private-endpoint.invalid"\ndefault_tools_approval_mode="private-invalid"\n',
     'approval_mode', MODE_GAP, OWN_MODE_GAP, '"approve"', [('automatic_tools', 'mcp_servers.example.tools.lookup')]),
    ('apps.example', 'destructive_enabled=false\ndefault_tools_approval_mode="private-invalid"\n',
     'approval_mode', APP_MODE_GAP, TOOL_MODE_GAP, '"approve"', []),
    ('apps.example', 'destructive_enabled=false\ndefault_tools_approval_mode="prompt"\ndefault_tools_enabled="private-invalid"\n',
     'enabled', APP_ENABLED_GAP, TOOL_ENABLED_GAP, 'true', []),
)


class InheritedGapTests(ConfigCase, ReportRuns):
    def check_report(self, parent, fields, own, gaps, risks):
        path = self.config(BASE + f'[{parent}]\n{fields}[{parent}.tools.lookup]\n{own}')
        report = inspect([path])
        expected = ['config-1: ' + gap for gap in gaps]
        self.assertEqual(report['inspection_gaps'], sorted(expected))
        expected_risks = [('configured_program', 'config-1:notify'),
                          ('legacy_sandbox_credential_reads', 'config-1:sandbox_mode')] + [
            (rule, 'config-1:' + entry) for rule, entry in risks]
        if parent == 'apps.example':
            fixed = path.read_text().replace('default_tools_enabled="private-invalid"', 'default_tools_enabled=true')
            fixed = fixed.replace('enabled="private-override"', 'enabled=true')
            fixed = fixed.replace('"private-invalid"', '"prompt"').replace('"private-override"', '"prompt"')
            corrected = inspect([self.config(fixed)])
            self.assertEqual(corrected['inspection_gaps'], [])
            for rule, entry in expected_risks:
                self.assertIn((rule, entry), [(r['rule'], r['entry']) for r in corrected['risks']])
                self.assertIn(f"Rule `{rule}` · setting `{entry}`", without_rule_links(render(corrected)))
            expected_risks = []
        markdown = render(report)
        self.assertCountEqual(re.findall(r'\*Rule `([^`]+)` · setting `([^`]+)`', without_rule_links(markdown)), expected_risks)
        if parent == 'apps.example':
            problems = section(markdown, "Problems in your config file")
            count = "1 config problem," if len(gaps) == 1 else f"{len(gaps)} config problems,"
            self.assertIn(count, markdown)
            self.assertIn("0 things not checked.", markdown)
            self.assertEqual(section(markdown, "Not checked"), "No other checks are outstanding.")
            for gap in gaps:
                body = PLAIN[gap].split("** ", 1)[1]
                self.assertIn(f"{body} {STEPS[gap]}", problems)
        else:
            self.assertCountEqual(gap_items(markdown), [gap_text(gap) for gap in expected])
            count = '1 thing not checked.' if len(gaps) == 1 else f'{len(gaps)} things not checked.'
            self.assertIn(count, markdown)
        encoded = render(report, 'json')
        decoded = json.loads(encoded)
        self.assertEqual(decoded['inspection_gaps'], sorted(expected))
        self.assertCountEqual([(r['rule'], r['entry']) for r in decoded['risks']], expected_risks)
        for private in ('private-invalid', 'private-override', 'private-program', 'private-endpoint'):
            self.assertNotIn(private, markdown + encoded)

    def test_inherited_invalid_values_report_only_the_parent_in_both_formats(self):
        for parent, fields, key, gap, own_gap, valid, risks in PARENTS:
            with self.subTest(parent=parent, key=key):
                self.check_report(parent, fields, '', [gap], [])

    def test_invalid_tool_overrides_keep_their_own_gap(self):
        for parent, fields, key, gap, own_gap, valid, risks in PARENTS:
            with self.subTest(parent=parent, key=key):
                self.check_report(parent, fields, f'{key}="private-override"\n', [gap, own_gap], [])

    def test_valid_overrides_remain_observable_on_mcp_but_an_unloadable_app_has_no_tool_risks(self):
        for parent, fields, key, gap, own_gap, valid, risks in PARENTS:
            with self.subTest(parent=parent, key=key):
                self.check_report(parent, fields, f'{key}={valid}\n', [gap], risks)

    def test_inherited_gap_cli_remains_incomplete_without_private_values(self):
        parent, fields, *_ = PARENTS[0]
        path = self.config(BASE + f'[{parent}]\n{fields}[{parent}.tools.lookup]\n')
        for format_name in ('markdown', 'json'):
            with self.subTest(format=format_name):
                run = self.run_cli('--config', str(path), '--format', format_name, env={})
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertNotIn('private-invalid', run.stdout + run.stderr)
                self.assertNotIn(str(path), run.stdout + run.stderr)
                if format_name == 'json':
                    self.assertEqual(json.loads(run.stdout)['inspection_gaps'], ['config-1: ' + MODE_GAP])
                else:
                    self.assertEqual(gap_items(run.stdout), [gap_text('config-1: ' + MODE_GAP)])
