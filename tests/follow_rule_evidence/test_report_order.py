import re
import unittest

from stay_safe.report import GROUPS
from stay_safe.rules import RULES
from tests.support import ROOT


class ReportOrderTableTests(unittest.TestCase):
    maxDiff = None

    # Why: #1333
    def test_order_table_lists_every_rule_in_report_order_and_links_the_index(self):
        text = (ROOT / 'docs/report.md').read_text(encoding='utf-8')
        section = text.split('\n## The order of findings\n', 1)[1].split('\n## ', 1)[0]
        lines = [line for line in section.splitlines() if line.startswith('| ')]
        self.assertEqual(lines[:2], ['| Group | Heading in the report | Rule |', '| --- | --- | --- |'])
        self.assertIn('[rule index](rules.md)', section)
        rows = [tuple(cell.strip() for cell in line.strip('|').split(' | ')) for line in lines[2:]]
        expected = [(str(group), heading, f'`{rule}`')
                    for group, (heading, _, rules) in enumerate(GROUPS[:-1], 1) for rule in rules]
        heading, _, rules = GROUPS[-1]
        expected.append(('Not ranked', heading, '<br>'.join(f'`{rule}`' for rule in rules)))
        self.assertEqual(rows, expected)
        listed = [rule for _, _, cell in rows for rule in re.findall(r'`([a-z_]+)`', cell)]
        self.assertCountEqual(listed, [rule.id for rule in RULES])
