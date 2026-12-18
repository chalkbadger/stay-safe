import re
import unittest

from stay_safe.report import GROUPS, cited_links
from stay_safe.incidents import Catalog
from stay_safe.rules import CONDITIONAL_INCIDENTS, RULES, cite
from tests.support import ROOT

INCIDENT_ID = r'(?:I\d+|[a-z]+-[0-9a-f]{6})'
INCIDENT = re.compile(rf'\[({INCIDENT_ID})\]\(')
LINK = re.compile(rf'\[({INCIDENT_ID})\]\(([^)\n]+)\)')
CONDITION = re.compile(rf'\[{INCIDENT_ID}\]\([^)\n]+\)(?:, \[{INCIDENT_ID}\]\([^)\n]+\))* when \S.*')


def table_rows(text):
    section = text.split('\n## The order of findings\n', 1)[1].split('\n## ', 1)[0]
    lines = [line for line in section.splitlines() if line.startswith('| ')][2:]
    rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip('|').split(' | ')]
        rules = [re.fullmatch(r'`([a-z_]+)`', part).group(1) for part in cells[2].split('<br>')]
        lists = cells[3].split('<br>')
        if len(lists) != len(rules):
            raise AssertionError(f'Row for {", ".join(rules)} has {len(lists)} incident lists')
        for rule, incidents in zip(rules, lists):
            always, _, conditional = incidents.partition(';')
            rows.append((rule, INCIDENT.findall(always), LINK.findall(incidents), conditional))
    return rows


def incident_links():
    headings = re.findall(rf'^## ({INCIDENT_ID})\. (.+)$', (ROOT / 'incidents.md').read_text(encoding='utf-8'), re.M)
    targets = {incident: '../incidents.md#' + re.sub(r'[^\w\- ]', '', f'{incident}. {title}'.lower()).replace(' ', '-')
               for incident, title in headings}
    for file in (ROOT / 'incidents').glob('*.md'):
        if re.fullmatch(INCIDENT_ID, file.stem) and file.read_text(encoding='utf-8').startswith(f'## {file.stem}. '):
            targets[file.stem] = f'../incidents/{file.name}'
    return targets


class ReportOrderTableTests(unittest.TestCase):
    maxDiff = None

    def test_order_table_lists_every_rule_in_report_order_with_its_incidents(self):
        rows = table_rows((ROOT / 'docs/report.md').read_text(encoding='utf-8'))
        listed = [rule for rule, *_ in rows]
        order = [rule for _, _, rules in GROUPS for rule in rules]
        incidents = {rule: cited for rule, cited, *_ in rows}
        for rule in RULES:
            with self.subTest(rule=rule.id):
                self.assertEqual(listed.count(rule.id), 1, f'{rule.id} needs exactly one row')
                self.assertEqual(incidents.get(rule.id), list(rule.incidents),
                                 f'{rule.id} row incidents differ from the rule')
        self.assertEqual(listed, order, 'Rows follow the report order')

    def test_order_table_links_each_incident_to_its_own_entry(self):
        rows = table_rows((ROOT / 'docs/report.md').read_text(encoding='utf-8'))
        targets = incident_links()
        for rule, _, links, _ in rows:
            with self.subTest(rule=rule):
                self.assertTrue(links, f'{rule} row links no incidents')
                for incident, link in links:
                    self.assertEqual(link, targets.get(incident), f'{rule} row links {incident} elsewhere')

    def test_order_table_lists_each_conditional_incident_after_a_semicolon_with_its_condition(self):
        text = (ROOT / 'docs/report.md').read_text(encoding='utf-8')
        rows = {rule: conditional for rule, _, _, conditional in table_rows(text)}
        self.assertLessEqual(set(CONDITIONAL_INCIDENTS), {rule.id for rule in RULES})
        for rule in RULES:
            with self.subTest(rule=rule.id):
                conditional = rows.get(rule.id, '')
                listed = INCIDENT.findall(conditional)
                expected = list(CONDITIONAL_INCIDENTS.get(rule.id, ()))
                for incident in expected:
                    self.assertIn(incident, listed, f'{rule.id} row lacks {incident} after its semicolon')
                for incident in listed:
                    self.assertIn(incident, expected, f'{rule.id} row lists {incident} after its semicolon, '
                                                      'but stay-safe never cites it for that rule')
                self.assertEqual(listed, expected, f'{rule.id} row lists its conditional incidents out of order')
                for part in filter(None, (part.strip() for part in conditional.split(';'))):
                    self.assertTrue(CONDITION.fullmatch(part), f'{rule.id} row gives no condition for {part}')

    def test_rule_index_and_order_table_list_each_rules_incidents_in_the_same_order(self):
        rows = {rule: cited for rule, cited, *_ in table_rows((ROOT / 'docs/report.md').read_text(encoding='utf-8'))}
        index = (ROOT / 'docs/rules.md').read_text(encoding='utf-8')
        sections = dict(zip(*[iter(re.split(r'^## (.+)\n', index, flags=re.M)[1:])] * 2))
        for rule in RULES:
            with self.subTest(rule=rule.id):
                line = next(line for line in sections[rule.id].splitlines() if line.startswith('- Incidents:'))
                self.assertEqual(INCIDENT.findall(line), rows[rule.id],
                                 f'{rule.id} lists its incidents in another order')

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
