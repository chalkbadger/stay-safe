import re
import unittest

from stay_safe.report import GROUPS
from stay_safe.rules import RULES
from tests.support import ROOT

INCIDENT = re.compile(r'\[(I\d+|[a-z]+-[0-9a-f]{6})\]\(')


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
            rows.append((rule, INCIDENT.findall(incidents.split(';', 1)[0])))
    return rows


class ReportOrderTableTests(unittest.TestCase):
    maxDiff = None

    def test_order_table_lists_every_rule_in_report_order_with_its_incidents(self):
        rows = table_rows((ROOT / 'docs/report.md').read_text(encoding='utf-8'))
        listed = [rule for rule, _ in rows]
        order = [rule for _, _, rules in GROUPS for rule in rules]
        incidents = dict(rows)
        for rule in RULES:
            with self.subTest(rule=rule.id):
                self.assertEqual(listed.count(rule.id), 1, f'{rule.id} needs exactly one row')
                self.assertEqual(incidents.get(rule.id), list(rule.incidents),
                                 f'{rule.id} row incidents differ from the rule')
        self.assertEqual(listed, order, 'Rows follow the report order')
