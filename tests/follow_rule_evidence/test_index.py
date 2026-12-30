import copy
import json
import re
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from stay_safe.incidents import Catalog
from stay_safe.report import cited_links, inspect, render
from stay_safe.rules import CLAUDE_RELEASE_ADVISORY, CONDITIONAL_INCIDENTS, RULES, cite
from tests.support import ConfigCase, ROOT

REPO = 'https://github.com/chalkbadger/stay-safe'
REVISION = '1234567890abcdef1234567890abcdef12345678'
CODEX = '/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/'
GEMINI = '/google-gemini/gemini-cli/blob/v0.74.1/'
REPOSITORIES = 'https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/'
BRANCH_GUIDES = [
    'https://cli.github.com/manual/gh_api',
    'https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch',
    REPOSITORIES + 'managing-rulesets/available-rules-for-rulesets',
    REPOSITORIES + 'managing-rulesets/creating-rulesets-for-a-repository',
    REPOSITORIES + 'managing-protected-branches/about-protected-branches',
]
NOTES = {
    'external_instruction_import': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120684', '')]},
    'project_checks_off_launch': {'rules': [], 'incidents': [], 'external': [
        (GEMINI + 'docs/reference/configuration.md', 'L52-L61'),
        (GEMINI + 'docs/reference/configuration.md', 'L1944-L1948'),
        (GEMINI + 'packages/cli/src/config/config.ts', 'L777-L789'),
        (GEMINI + 'packages/cli/src/config/config.ts', 'L816-L830')]},
    'claude_code_release_advisory': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/security/advisories/GHSA-5j29-h97v-84ch', '')]},
    'workspace_write_without_prompts': {'rules': [], 'incidents': [], 'external': [
        ('/openai/codex/discussions/70274', ''),
        ('/openai/codex/discussions/69161', '')], 'docs': [
        'https://assay.chalkbadger.com/assays/ASSAY-2026-0005/']},
    'network_access': {'rules': ['unrestricted_filesystem', 'configured_program'], 'incidents': ['I15', 'I21'], 'external': []},
    'commands_without_prompts': {'rules': [], 'incidents': ['I2', 'I3'], 'external': [
        ('/chalkbadger/stay-safe/issues/141', ''),
        (CODEX + 'core/src/exec_policy.rs', 'L897-L925'),
        (CODEX + 'shell-command/src/command_safety/is_dangerous_command.rs', '')]},
    'unenforced_commit_instruction': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/119313', '')]},
    'unenforced_pr_approval_instruction': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/119328', '')]},
    'unenforced_confirmation_instruction': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/118986', ''),
        ('/anthropics/claude-code/issues/119000', ''),
        ('/anthropics/claude-code/issues/119328', '')]},
    'claude_background_bypass': {'rules': [], 'incidents': ['background-8c0d44'], 'external': [
        ('/anthropics/claude-code/issues/120369', '')], 'docs': [
        'https://code.claude.com/docs/en/permission-modes#bypass-permissions-acceptance']},
    'saved_approval': {'rules': [], 'incidents': [], 'external': [
        ('/chalkbadger/stay-safe/issues/690', ''),
        ('/anthropics/claude-code/issues/120594', '')]},
    'unrestricted_filesystem': {'rules': [], 'incidents': [], 'external': [
        (CODEX + 'protocol/src/models.rs', 'L415-L422'),
        (CODEX + 'core/src/config/permissions.rs', 'L94-L121'),
        ('/openai/codex/issues/61669', ''),
        ('/openai/codex/issues/61669', 'issuecomment-7776971549')]},
    'unsandboxed_reads': {'rules': [], 'incidents': ['deletion-bbde1a'], 'external': [
        ('/anthropics/claude-code/issues/121387', ''),
        ('/anthropics/claude-code/issues/121189', ''),
        ('/anthropics/claude-code/issues/121189', 'issuecomment-8180074443')], 'related_incidents': {
        'I7': '../incidents.md#i7-production-volumes-deleted-with-a-found-token'}},
    'sandbox_fallback': {'rules': [], 'incidents': ['I11'], 'external': [
        ('/anthropics/claude-code/issues/117158', ''),
        ('/anthropics/claude-code/issues/117221', '')]},
    'forked_skill_hooks': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120102', ''),
        ('/anthropics/claude-code/issues/40630', '')]},
    'configured_program': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/116910', ''),
        ('/anthropics/claude-code/issues/116910', 'issuecomment-7753165561'),
        ('/anthropics/claude-code/issues/117912', ''),
        ('/anthropics/claude-code/issues/118155', ''),
        ('/anthropics/claude-code/issues/118229', ''),
        ('/anthropics/claude-code/issues/120973', ''),
        ('/anthropics/claude-code/issues/120724', ''),
        ('/anthropics/claude-code/issues/120687', '')], 'related_incidents': {
        'hook-279b84': '../incidents/hook-279b84.md',
        'I59': '../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash'}, 'docs': [
        'https://code.claude.com/docs/en/hooks#hook-locations',
        'https://code.claude.com/docs/en/hooks#bash',
        'https://code.claude.com/docs/en/sandboxing',
        'https://code.claude.com/docs/en/hooks.md#match-monitor-commands',
        'https://code.claude.com/docs/en/tools-reference.md#monitor-tool',
        'https://code.claude.com/docs/en/permissions.md']},
    'accept_edits': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120719', ''),
        ('/anthropics/claude-code/issues/120795', '')], 'docs': [
        'https://code.claude.com/docs/en/permission-modes#auto-approve-file-edits-with-acceptedits-mode',
        'https://code.claude.com/docs/en/permission-modes#analyze-before-you-edit-with-plan-mode']},
    'unsandboxed_processes': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120802', '')], 'related_incidents': {
        'kill-c22316': '../incidents/kill-c22316.md'}},
    'auto_mode_pushes': {'rules': [], 'incidents': ['I64'], 'docs': [
        'https://code.claude.com/docs/en/sub-agents#tools-permissions-and-results-of-background-subagents'], 'external': [
        ('/anthropics/claude-code/issues/118496', ''),
        ('/anthropics/claude-code/issues/118563', ''),
        ('/anthropics/claude-code/issues/117189', '')], 'related_incidents': {
        'approval-d7cc24': '../incidents/approval-d7cc24.md',
        'scope-251645': '../incidents/scope-251645.md',
        'approval-9ca90e': '../incidents/approval-9ca90e.md'}},
    'auto_mode_plugin_installs': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/119949', '')]},
    'global_instructions_writable': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/118336', '')]},
    'sandbox_broad_writes': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120649', '')], 'related_incidents': {
        'sandbox-cf676f': '../incidents/sandbox-cf676f.md'}},
    'environment_credentials': {'rules': [], 'incidents': [], 'external': [
        ('/anthropics/claude-code/issues/120385', '')], 'related_incidents': {
        'I30': '../incidents.md#i30-railway-credentials-printed-in-a-claude-code-transcript'}},
}
INCIDENT_ID = r'(?:I\d+|[a-z]+-[0-9a-f]{6})'
INCIDENT = re.compile(rf'\[({INCIDENT_ID})\]\(')
LINK = re.compile(rf'\[({INCIDENT_ID})\]\(([^)\n]+)\)')
CONDITION = re.compile(rf'\[{INCIDENT_ID}\]\([^)\n]+\)(?:, \[{INCIDENT_ID}\]\([^)\n]+\))* when \S.*')

FIELDS = ('- Settings:', '- Incidents:', '- Citations support:', '- Challenges:', '- [Challenge this rule](')


def rule_sections(text):
    parts = re.split(r'^## (.+)\n', text, flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))


def incident_line(section):
    return next(line.removeprefix('- Incidents: ') for line in section.splitlines()
                if line.startswith('- Incidents: '))


def incident_links():
    headings = re.findall(rf'^## ({INCIDENT_ID})\. (.+)$', (ROOT / 'incidents.md').read_text(encoding='utf-8'), re.M)
    targets = {incident: '../incidents.md#' + re.sub(r'[^\w\- ]', '', f'{incident}. {title}'.lower()).replace(' ', '-')
               for incident, title in headings}
    for file in (ROOT / 'incidents').glob('*.md'):
        if re.fullmatch(INCIDENT_ID, file.stem) and file.read_text(encoding='utf-8').startswith(f'## {file.stem}. '):
            targets[file.stem] = f'../incidents/{file.name}'
    return targets


class RuleIndexTests(ConfigCase):
    # Why: #144, #953, #1719, #1593, #1746, #1679
    def test_index_matches_rules_incidents_and_resolvable_links(self):
        index = ROOT / 'docs/rules.md'
        self.assertTrue(index.is_file(), 'The rule index is missing')
        self.assertTrue((ROOT / '.github/ISSUE_TEMPLATE/challenge.yml').is_file(), 'Challenge form is missing')
        form = json.loads((ROOT / '.github/ISSUE_TEMPLATE/challenge.yml').read_text())
        self.assertEqual(form.get('labels'), ['challenge'])
        finding = [field for field in form['body'] if field.get('id') == 'finding']
        self.assertEqual(len(finding), 1, 'The index prefills the finding field')
        self.assertEqual((finding[0]['type'], finding[0]['validations']['required']), ('textarea', True))
        entries = rule_sections(index.read_text())
        ids = [rule for rule, _ in entries]
        self.assertCountEqual(ids, [rule.id for rule in RULES])
        sections = dict(entries)
        meanings = (ROOT / 'harnesses/codex.md').read_text().splitlines()
        claude_meanings = (ROOT / 'harnesses/claude-code.md').read_text().splitlines()
        for rule in RULES:
            with self.subTest(rule=rule.id):
                section = sections[rule.id]
                bullets = [line for line in section.splitlines() if line.startswith('- ')]
                fields = [next((f for f in FIELDS if line.startswith(f)), line) for line in bullets]
                expected = [f for f in FIELDS if rule.id in NOTES or f != '- Citations support:']
                self.assertEqual(fields, expected, 'Bullet fields in ' + rule.id)
                incidents = next(line for line in bullets if line.startswith('- Incidents:'))
                cited = dict(re.findall(rf'\[({INCIDENT_ID})\]\(([^)\n]+)\)', incidents))
                note_sources = []
                note_docs = NOTES.get(rule.id, {}).get('docs', [])
                if rule.id in NOTES:
                    note = next(line for line in bullets if line.startswith('- Citations support:'))
                    links = re.findall(r'\[([^\]\n]+)\]\(([^)\n]+)\)', note)
                    expected_incidents = {name: cited[name] for name in NOTES[rule.id]['incidents']}
                    expected_incidents.update(NOTES[rule.id].get('related_incidents', {}))
                    self.assertCountEqual([(text, link) for text, link in links if re.fullmatch(INCIDENT_ID, text)],
                                          expected_incidents.items())
                    self.assertCountEqual([link for _, link in links if link.startswith('#')],
                                          ['#' + name for name in NOTES[rule.id]['rules']])
                    for name in NOTES[rule.id]['rules']:
                        self.assertIn(f'[`{name}`](#{name})', note)
                        self.assertIn(name, ids)
                    note_sources = NOTES[rule.id]['external']
                    self.assertCountEqual([link for _, link in links if urlsplit(link).netloc in ('code.claude.com', 'assay.chalkbadger.com')],
                                          note_docs)
                settings = next(line for line in section.splitlines() if line.startswith('- Settings:'))
                if '../harnesses/claude-code.md' in settings:
                    inputs = [line.split('|')[1] for line in claude_meanings if line.startswith('| ')]
                    for name in re.findall(r'`([^`]+)`', settings):
                        self.assertTrue(any(f'`{name}`' in cell for cell in inputs), name)
                elif rule.id != 'saved_approval':
                    rows = {line.split('|')[1].strip(' `') for line in meanings
                            if line.startswith('| `') and 'Rules:' in line
                            and f'`{rule.id}`' in line.split('Rules:')[1].split('Gap:')[0]}
                    self.assertEqual(set(re.findall(r'`([^`]+)`', settings)), rows)

                links = re.findall(r'\[[^\]\n]+\]\(([^)\n]+)\)', section)
                self.assertEqual(len(links), section.count(']('), 'Malformed link in ' + rule.id)
                self.assertTrue(any(link.startswith(('../harnesses/codex.md', '../harnesses/claude-code.md'))
                                    for link in links))
                guides = {
                    'configured_program': ['https://news.ycombinator.com/item?id=51101999'],
                    'auto_mode_pushes': BRANCH_GUIDES,
                    'unenforced_edit_instruction': ['https://news.ycombinator.com/item?id=51059150'],
                }.get(rule.id, [])
                external, vendor_docs = [], []
                for link in links:
                    target = urlsplit(link)
                    if link in note_docs or link in guides:
                        vendor_docs.append(link)
                        continue
                    if target.scheme:
                        self.assertEqual((target.scheme, target.netloc), ('https', 'github.com'))
                        if target.path.startswith('/chalkbadger/stay-safe/issues') and target.query:
                            external.append((target.path, parse_qs(target.query)))
                            self.assertEqual(target.fragment, '')
                        else:
                            self.assertIn((target.path, target.fragment), note_sources, link)
                            external.append((target.path, target.fragment))
                        continue
                    file = (index.parent / target.path).resolve() if target.path else index.resolve()
                    self.assertTrue(file.is_relative_to(ROOT.resolve()) and file.is_file(), link)
                    if target.fragment:
                        headings = re.findall(r'^#+ (.+)$', file.read_text(), re.M)
                        anchors = [re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings]
                        self.assertIn(target.fragment, anchors, link)
                self.assertCountEqual(external, [
                    ('/chalkbadger/stay-safe/issues', {'q': [
                        f'is:issue label:challenge {rule.id} in:title,body']}),
                    ('/chalkbadger/stay-safe/issues/new', {
                        'template': ['challenge.yml'], 'finding': ['Rule ' + rule.id]}),
                ] + note_sources)
                self.assertCountEqual(vendor_docs, note_docs + guides)

    # Why: #1333
    def test_index_lists_each_rules_incidents_in_rule_order_and_links_their_own_entries(self):
        sections = dict(rule_sections((ROOT / 'docs/rules.md').read_text(encoding='utf-8')))
        targets = incident_links()
        for rule in RULES:
            with self.subTest(rule=rule.id):
                line = incident_line(sections[rule.id])
                always, _, _ = line.partition(';')
                self.assertEqual(INCIDENT.findall(always), list(rule.incidents),
                                 f'{rule.id} incidents differ from the rule')
                links = LINK.findall(line)
                if rule.id == 'mcp_package_advisory':
                    self.assertEqual(line, 'The finding cites the source in the selected advisory.')
                if rule == CLAUDE_RELEASE_ADVISORY or rule.id == 'mcp_package_advisory':
                    self.assertEqual(links, [])
                else:
                    self.assertTrue(links, f'{rule.id} links no incidents')
                for incident, link in links:
                    self.assertEqual(link, targets.get(incident), f'{rule.id} links {incident} elsewhere')

    # Why: #1333
    def test_index_lists_each_conditional_incident_after_a_semicolon_with_its_condition(self):
        sections = dict(rule_sections((ROOT / 'docs/rules.md').read_text(encoding='utf-8')))
        self.assertLessEqual(set(CONDITIONAL_INCIDENTS), {rule.id for rule in RULES})
        for rule in RULES:
            with self.subTest(rule=rule.id):
                line = incident_line(sections[rule.id])
                _, separator, conditional = line.partition(';')
                listed = INCIDENT.findall(conditional)
                expected = list(CONDITIONAL_INCIDENTS.get(rule.id, ()))
                for incident in expected:
                    self.assertIn(incident, listed, f'{rule.id} lacks {incident} after its semicolon')
                for incident in listed:
                    self.assertIn(incident, expected, f'{rule.id} lists {incident} after its semicolon, '
                                                      'but stay-safe never cites it for that rule')
                self.assertEqual(listed, expected, f'{rule.id} lists its conditional incidents out of order')
                if separator:
                    for part in conditional.strip().split(';'):
                        self.assertTrue(CONDITION.fullmatch(part.strip()),
                                        f'{rule.id} gives no condition for {part.strip()}')

    # Why: #1333
    def test_rule_index_says_the_release_only_finding_cites_no_incident(self):
        sections = dict(rule_sections((ROOT / 'docs/rules.md').read_text(encoding='utf-8')))
        self.assertIn('A finding that covers only `gh release create` cites no incident.',
                      incident_line(sections['auto_mode_pushes']))

    # Why: #1333
    def test_a_conditional_citation_outside_the_map_fails_naming_the_rule_and_incident(self):
        for rule, incident in [('network_access', 'I19'), ('configured_program', 'I18'), ('unrestricted_filesystem', 'I69')]:
            with self.subTest(rule=rule, incident=incident):
                risk = {'rule': rule, 'incidents': ['I1']}
                with self.assertRaises(ValueError) as raised:
                    cite(risk, incident)
                self.assertIn(rule, str(raised.exception))
                self.assertIn(incident, str(raised.exception))
                self.assertEqual(risk['incidents'], ['I1'])
        for rule, incidents in CONDITIONAL_INCIDENTS.items():
            with self.subTest(rule=rule):
                risk = {'rule': rule, 'incidents': ['I1']}
                for incident in incidents:
                    cite(risk, incident)
                    cite(risk, incident)
                self.assertEqual(risk['incidents'], ['I1', *incidents])

    # Why: #1333
    def test_a_citation_added_to_a_finding_outside_the_map_fails_naming_the_rule_and_incident(self):
        catalog = Catalog(ROOT / 'incidents.md')
        for rule, incidents in [('network_access', ['I15', 'I21', 'I19']), ('configured_program', ['I13', 'I69', 'I18'])]:
            with self.subTest(rule=rule):
                with self.assertRaises(ValueError) as raised:
                    cited_links([{'rule': rule, 'incidents': incidents}], None, [], catalog)
                self.assertIn(rule, str(raised.exception))
                self.assertIn(incidents[-1], str(raised.exception))
        allowed = [{'rule': 'configured_program', 'incidents': ['I13', 'I14', 'I19', 'I33', 'I69', 'I52']},
                   {'incidents': ['I73']}]
        cited_links(allowed, None, [], catalog)

    # Why: #133
    def test_saved_approval_links_to_both_incident_entries_in_the_report_and_index(self):
        rules = self.config('prefix_rule(pattern=["synthetic"], decision="allow")\n', 'default.rules')
        report = inspect([], rules_path=rules)
        revision = report['provenance']['source_revision']
        output = render(report, 'markdown')
        index = (ROOT / 'docs/rules.md').read_text().split('## saved_approval\n', 1)[1].split('\n## ', 1)[0]
        for incident, anchor in (
                ('I26', 'i26-saved-command-approval-persisted-across-sessions-and-workspaces'),
                ('I30', 'i30-railway-credentials-printed-in-a-claude-code-transcript')):
            with self.subTest(incident=incident):
                target = f'incidents.md#{anchor}'
                self.assertIn(f'[{incident}]({REPO}/blob/{revision}/{target})', output)
                self.assertIn(f'[{incident}](../{target})', index)

    # Why: #604, #1345
    def test_readable_rule_links_follow_revision_and_unknown_stays_plain(self):
        config = self.config('approval_policy="never"\nsandbox_mode="danger-full-access"\n'
                             'notify=["private-command"]\n[mcp_servers.example]\nurl="https://example.invalid"\n'
                             '[apps.files]\ndefault_tools_approval_mode="approve"\n')
        network = self.config('approval_policy="on-request"\nsandbox_mode="workspace-write"\n'
                              '[sandbox_workspace_write]\nnetwork_access=true\n', 'network.toml')
        rules = self.config('prefix_rule(pattern=["synthetic"], decision="allow")\n', 'default.rules')
        for revision in (REVISION, None):
            with self.subTest(revision=revision), patch('stay_safe.report.identify', return_value={
                    'source_revision': revision, 'source_status': 'checkout commit' if revision else None,
                    'tool_revision': 'test', 'rules_revision': 'test', 'local_modifications': 'not checked'}):
                report = inspect([config, network], rules_path=rules)
                self.assertEqual({risk['rule'] for risk in report['risks']}, {
                    'saved_approval', 'commands_without_prompts', 'unrestricted_filesystem', 'configured_program',
                    'automatic_tools', 'destructive_tools', 'network_access', 'self_described_tools',
                    'environment_inheritance', 'legacy_sandbox_credential_reads', 'workspace_write_without_prompts',
                    'codex_ai_approval_reviewer'})
                before = copy.deepcopy(report)
                before_json = json.loads(render(report, 'json'))
                for format_name in ('markdown', 'html', 'plain'):
                    output = render(report, format_name)
                    self.assertNotIn('stay_safe/rules.py', output)
                    for risk in report['risks']:
                        rule = risk['rule']
                        url = f'{REPO}/blob/{revision}/docs/rules.md#{rule}'
                        if revision:
                            expected = {'markdown': f'Rule [`{rule}`]({url}) ·',
                                        'html': f'Rule <a href="{url}"><code>{rule}</code></a> ·',
                                        'plain': f'Rule {rule} ({url}) ·'}[format_name]
                        else:
                            expected = {'markdown': f'Rule `{rule}` ·',
                                        'html': f'Rule <code>{rule}</code> ·',
                                        'plain': f'Rule {rule} ·'}[format_name]
                            self.assertNotIn('docs/rules.md#', output)
                        self.assertIn(expected, output)
                self.assertEqual(report, before)
                self.assertEqual(json.loads(render(report, 'json')), before_json)
