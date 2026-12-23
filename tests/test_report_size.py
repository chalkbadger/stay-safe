from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReportSizeTests(unittest.TestCase):
    # Why: #1234
    def test_reports_all_fixture_metrics_and_totals_with_optional_base_differences(self):
        script = ROOT / "scripts" / "report_size.py"
        self.assertTrue(script.is_file(), "The report-size command is missing")
        fixtures = [
            "cc-auto.json", "cc-bypass.json", "cc-default.json", "cc-hooks-mcp.json",
            "codex-default.toml", "codex-ww.toml",
        ]
        columns = [
            "Characters", "Findings", "Not checked items", "Repeated sentences",
            "Near-duplicate sentence pairs",
        ]
        for compare in (False, True):
            with self.subTest(compare=compare):
                args = ["--base", "HEAD"] if compare else []
                result = subprocess.run(
                    [sys.executable, str(script), *args], cwd=ROOT,
                    capture_output=True, encoding="utf-8", timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                rows = [
                    [cell.strip() for cell in line.strip("|").split("|")]
                    for line in result.stdout.splitlines() if line.startswith("|")
                ]
                headings = [heading for name in columns for heading in (name, f"Change in {name}")] if compare else columns
                self.assertEqual(rows[0], ["Fixture", *headings])
                self.assertEqual([row[0] for row in rows[2:]], [*fixtures, "Total"])
                for row in rows[2:]:
                    self.assertEqual(len(row), len(headings) + 1, row)
                values = [[int(cell) for cell in row[1:]] for row in rows[2:]]
                self.assertEqual(values[-1], [sum(metric) for metric in zip(*values[:-1])])
                if compare:
                    self.assertEqual([row[1::2] for row in values], [[0] * len(columns)] * len(values))
                else:
                    self.assertTrue(all(row[0] > 0 for row in values))
                    self.assertGreater(values[0][1], 0)
