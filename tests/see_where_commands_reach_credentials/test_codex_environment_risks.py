import json
import subprocess
import sys
from unittest.mock import patch

from stay_safe.report import inspect, render
from tests.support import without_rule_links, hang_guard
from tests.support import closing_line
from tests.support import ConfigCase, ROOT, finding_items

BASE = 'approval_policy="on-request"\napprovals_reviewer="user"\nsandbox_mode="read-only"\n'
DEFAULTS = ['inherit: all (default)', 'ignore_default_excludes: true (default)']
DEFAULT_TITLE = "By default, Codex passes environment variables to the commands it runs."
EXPLICIT_TITLE = "Your config tells Codex to pass environment variables to the commands it runs."
TOKEN_EXAMPLE = ("For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
                 "the token has permission to read.")


class EnvironmentInheritanceTests(ConfigCase):
    # Why: #369
    def test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding(self):
        empty = self.config("", "empty.toml")
        explicit = self.config('[shell_environment_policy]\ninherit = "all"', "explicit.toml")
        for paths, titles in (([empty], [DEFAULT_TITLE]), ([explicit], [EXPLICIT_TITLE]),
                              ([explicit, empty], [EXPLICIT_TITLE, DEFAULT_TITLE])):
            with self.subTest(paths=paths):
                markdown = render(inspect(paths), "markdown")
                overview = markdown.split("\n## Findings (", 1)[0]
                self.assertTrue(overview.split("\n\n")[4].startswith("stay-safe read "))
                self.assertNotIn("No Codex config file found", overview)
                blocks = finding_items(markdown)
                self.assertEqual(len(blocks), len(titles))
                for number, (block, title) in enumerate(zip(blocks, titles), 1):
                    label = f" (`config-{number}`)" if len(paths) > 1 else ""
                    self.assertIn(f"{number}. [Inherited environment variables](#finding-{number}){label}\n", overview)
                    self.assertTrue(block.startswith(f"**{title}** {TOKEN_EXAMPLE}"), block)
                    self.assertIn(f"`config-{number}:shell_environment_policy`", block)
                self.assertEqual(markdown.count("GITHUB_TOKEN"), len(titles))

    def test_absent_empty_partial_and_explicit_policies_identify_each_setting(self):
        for policy, observations in [
            ('', DEFAULTS),
            ('shell_environment_policy={}', DEFAULTS),
            ('[shell_environment_policy]', DEFAULTS),
            ('[shell_environment_policy]\ninherit="all"',
             ['inherit: all (explicit)', 'ignore_default_excludes: true (default)']),
            ('[shell_environment_policy]\nignore_default_excludes=true',
             ['inherit: all (default)', 'ignore_default_excludes: true (explicit)']),
            ('[shell_environment_policy]\ninherit="all"\nignore_default_excludes=true',
             ['inherit: all (explicit)', 'ignore_default_excludes: true (explicit)']),
        ]:
            with self.subTest(policy=policy):
                report = inspect([self.config(BASE + policy)])
                self.assertEqual([e for e in report['catalog'] if e['name'] == 'shell_environment_policy'], [{
                    'id': 'config-1:shell_environment_policy', 'source': 'config-1',
                    'name': 'shell_environment_policy', 'kind': 'permission', 'observations': observations,
                }])
                self.assertEqual([(r['rule'], r['entry'], r['configured_evidence'], r['incidents'])
                                  for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads'],
                                 [('environment_inheritance', 'config-1:shell_environment_policy', observations, ['I23'])])
                self.assertEqual(report['inspection_gaps'], [])

    def test_only_full_inheritance_matches_regardless_of_name_filtering(self):
        for inherit in ('all', 'none', 'core'):
            for excludes in ('true', 'false'):
                with self.subTest(inherit=inherit, excludes=excludes):
                    policy = f'[shell_environment_policy]\ninherit="{inherit}"\nignore_default_excludes={excludes}'
                    report = inspect([self.config('approval_policy="never"\nsandbox_mode="read-only"\n' + policy)])
                    expected = ['commands_without_prompts']
                    if inherit == 'all':
                        expected.append('environment_inheritance')
                    self.assertEqual([r['rule'] for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads'], expected)
                    self.assertEqual(report['catalog'][-1]['observations'],
                                     [f'inherit: {inherit} (explicit)', f'ignore_default_excludes: {excludes} (explicit)'])
                    self.assertEqual(report['inspection_gaps'], [])
        for policy, observations, rules in [
            ('inherit="none"', ['inherit: none (explicit)', 'ignore_default_excludes: true (default)'], []),
            ('inherit="core"', ['inherit: core (explicit)', 'ignore_default_excludes: true (default)'], []),
            ('ignore_default_excludes=false', ['inherit: all (default)', 'ignore_default_excludes: false (explicit)'],
             ['environment_inheritance']),
        ]:
            with self.subTest(partial=policy):
                report = inspect([self.config(BASE + '[shell_environment_policy]\n' + policy)])
                self.assertEqual([r['rule'] for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads'], rules)
                self.assertEqual(report['catalog'][-1]['observations'], observations)
                self.assertEqual(report['inspection_gaps'], [])

    def test_invalid_fields_are_gaps_without_fabricated_defaults(self):
        table = 'config-1: shell_environment_policy must be a table.'
        inherit = 'config-1: shell_environment_policy.inherit is unsupported or invalid; its value was withheld.'
        excludes = 'config-1: shell_environment_policy.ignore_default_excludes has an invalid boolean; its behavior is unknown.'
        for policy, gap in [
            *[('shell_environment_policy=' + value, table) for value in ('"private-value"', '[]', 'false')],
            *[('[shell_environment_policy]\ninherit=' + value, inherit)
              for value in ('"private-value"', '"ALL"', 'true', '1', '[]', '{}')],
            *[('[shell_environment_policy]\nignore_default_excludes=' + value, excludes)
              for value in ('"private-value"', '1', '0', '[]', '{}')],
        ]:
            with self.subTest(policy=policy):
                report = inspect([self.config('approval_policy="never"\nsandbox_mode="read-only"\n' + policy)])
                self.assertEqual([r['rule'] for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads'], ['commands_without_prompts'])
                self.assertEqual([e['name'] for e in report['catalog']], ['approval_policy', 'approvals_reviewer', 'features.apps', 'sandbox_mode'])
                self.assertEqual(report['inspection_gaps'], [gap])
                self.assertNotIn('PRIVATE_NAME', render(report))
                self.assertNotIn('private-value', render(report, 'json'))

    # Why: #244, #1345, #1381
    def test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown(self):
        gap = ("stay-safe doesn't read the other fields under [shell_environment_policy], so it can't tell "
               "which variables commands receive.")
        scope = "Other fields in this policy can change which variables reach commands. Stay-safe doesn't read those fields."
        for field in ('exclude=[]', 'include_only=[]', 'set={}', 'filters={}', 'experimental_use_profile=false',
                      'exclude=["PRIVATE_NAME"]', 'include_only=["PRIVATE_NAME"]', 'set={PRIVATE_NAME="private-value"}',
                      'filters={PRIVATE_NAME="exclude"}', 'experimental_use_profile=true', '"PRIVATE_NAME"="private-value"'):
            for inherit, excludes in ((None, None), ("all", "true"), ("all", "false"), ("core", "false"), ("none", "false")):
                with self.subTest(field=field, inherit=inherit, excludes=excludes):
                    policy = '[shell_environment_policy]\n' + field
                    if inherit:
                        policy += f'\ninherit="{inherit}"\nignore_default_excludes={excludes}'
                    report = inspect([self.config(BASE + policy)])
                    self.assertEqual(report["inspection_gaps"], ["config-1: " + gap])
                    observations = report["catalog"][-1]["observations"]
                    expected = ([f"inherit: {inherit} (explicit)", f"ignore_default_excludes: {excludes} (explicit)"]
                                if inherit else DEFAULTS)
                    self.assertEqual(observations, expected + ["final environment not checked"])
                    self.assertEqual([r["rule"] for r in report["risks"] if r["rule"] != "legacy_sandbox_credential_reads"],
                                     ["environment_inheritance"] if inherit in (None, "all") else [])
                    markdown = render(report)
                    environment_risks = [r for r in report["risks"] if r["rule"] == "environment_inheritance"]
                    if environment_risks:
                        self.assertEqual(environment_risks[0]["explanation"], f"{TOKEN_EXAMPLE} {scope}")
                        title = EXPLICIT_TITLE if inherit else DEFAULT_TITLE
                        self.assertIn(f"**{title}** {TOKEN_EXAMPLE} {scope}", markdown)
                    self.assertIn("**Not checked: other fields under `[shell_environment_policy]`.** " + scope, markdown)
                    for fmt in ("plain", "markdown", "html", "json", "sarif"):
                        text = render(report, fmt)
                        self.assertNotIn("PRIVATE_NAME", text)
                        self.assertNotIn("private-value", text)

    def test_rejected_files_never_gain_default_entries(self):
        missing = self.root / 'missing.toml'
        malformed = self.config('model="private-value', 'malformed.toml')
        invalid_bytes = self.root / 'invalid.toml'
        invalid_bytes.write_bytes(b'\xff')
        unreadable = self.config(BASE, 'unreadable.toml')
        for path in (missing, malformed, invalid_bytes, self.root):
            with self.subTest(path=path.name):
                report = inspect([path])
                self.assertEqual((report['catalog'], report['risks']), ([], []))
                self.assertEqual(report['file_inspection'], 'incomplete')
        with patch('stay_safe.codex.os.open', side_effect=PermissionError):
            report = inspect([unreadable])
        self.assertEqual((report['catalog'], report['risks'], report['inspection_gaps']), ([], [], [
            'config-1: Selected config file could not be read. Check its permissions and that it is a readable regular file.']))

    # Why: #1381
    def test_cli_formats_keep_evidence_citations_and_honest_status(self):
        for config, status in [('model="example"', 2), (BASE, 0)]:
            path = self.config(config)
            for format_name in ('markdown', 'json'):
                with self.subTest(config=config, format=format_name):
                    run = subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--config', str(path),
                                          '--format', format_name], cwd=ROOT, text=True,
                                         capture_output=True, timeout=hang_guard())
                    self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status == 2 else ""))
                    if format_name == 'json':
                        report = json.loads(run.stdout)
                        risk, = [risk for risk in report['risks'] if risk['rule'] == 'environment_inheritance']
                        self.assertEqual(risk["explanation"], TOKEN_EXAMPLE)
                        self.assertEqual((risk['rule'], risk['entry'], risk['configured_evidence'], risk['incidents']),
                                         ('environment_inheritance', 'config-1:shell_environment_policy', DEFAULTS, ['I23']))
                        self.assertEqual(report['incident_status'], 'reported, not verified')
                        revision = report['provenance']['source_revision']
                        prefix = f'https://github.com/chalkbadger/stay-safe/blob/{revision}/'
                        self.assertEqual(risk['interpretation_source'], prefix + 'harnesses/codex.md')
                        self.assertEqual(risk['rule_source'], prefix + 'stay_safe/claims/secrets.py')
                        self.assertEqual(report['incident_links']['I23'], prefix + 'incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command')
                    else:
                        self.assertIn(f"**{DEFAULT_TITLE}** {TOKEN_EXAMPLE}" + '\n\n*How it has gone wrong:* ', run.stdout)
                        self.assertIn('\n\n*Rule `environment_inheritance` · setting `config-1:shell_environment_policy` = '
                                      + '`' + '; '.join(DEFAULTS) + '`*\n', without_rule_links(run.stdout))
                        self.assertIn('(reported, not verified)', run.stdout)
                        self.assertRegex(run.stdout, r'\[I23\]\(https://github.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/incidents.md#i23-')
                        self.assertIn('/harnesses/codex.md)', run.stdout)

    # Why: #1975
    def test_daemon_restart_stays_in_the_inheritance_check(self):
        restart = "codex app-server daemon restart"
        for policy in ("", "all", "core", "none"):
            report = inspect([self.config(BASE + (f'shell_environment_policy.inherit = "{policy}"' if policy else ""))])
            for fmt in ("plain", "markdown", "html", "json", "sarif"):
                with self.subTest(policy=policy, fmt=fmt):
                    text = render(report, fmt)
                    shown = policy in ("", "all") and fmt in ("plain", "markdown", "html")
                    self.assertEqual(text.count(restart), int(shown))
                    if shown:
                        line = next(line for line in text.splitlines() if restart in line)
                        self.assertIn("--check-env", line)
                        self.assertIn("Codex can keep a helper running after you close it.", line)
                        self.assertIn("After you remove a token or change this setting, run", line)
                        if fmt == "markdown":
                            self.assertTrue(line.startswith("*Check:*"))
                            self.assertLessEqual(len(line.split("that command.")[1]), 150)

    # Why: #1989
    def test_set_can_pass_values_even_with_core_but_filters_remain_unchecked(self):
        note = ('Commands Codex runs can receive the values under [shell_environment_policy.set], '
                'even with inherit = "core".')
        for policy in ('[shell_environment_policy]\ninherit="core"\ninclude_only=["OTHER"]\nset={PRIVATE_NAME="private-value"}',
                       'shell_environment_policy.inherit="core"\n[shell_environment_policy.set]\nPRIVATE_NAME="private-value"'):
            report = inspect([self.config(BASE + policy)])
            for fmt in ("markdown", "json", "sarif"):
                text = render(report, fmt)
                self.assertIn("shell_environment_policy.set", text)
                self.assertIn(note, " ".join(text.replace(r'\"', '"').split()))
                self.assertIn("include_only", text)
                self.assertNotIn("PRIVATE_NAME", text)
                self.assertNotIn("private-value", text)
                self.assertNotIn("OTHER", text)
        for value in ("{}", "false", '{X="a", Y=2}'):
            report = inspect([self.config(BASE + 'shell_environment_policy.set=' + value)])
            self.assertNotIn("Commands Codex runs can receive", render(report))
