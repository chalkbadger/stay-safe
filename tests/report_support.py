import re
import subprocess
import sys

from stay_safe.report import inspect
from tests.support import closing_line, ROOT, ConfigCase, hang_guard

GROUP_1 = "**Command approvals and file access**"
LEAD_IN = "Here are the findings for you to review, with actionable advice."


def overview(report):
    head, found, _ = report.partition("\n\n## Findings (")
    if not found:
        raise AssertionError("The report has no Findings section.")
    return head.split("\n\n")[1:]


def listed(report):
    lines, heading = [], None
    for paragraph in overview(report):
        if paragraph.startswith("**"):
            heading = paragraph
            continue
        for line in paragraph.split("\n"):
            found = re.fullmatch(r"(\d+)\. (.+)", line)
            if found:
                lines.append((heading, int(found[1]), found[2]))
    return lines


class OverviewCase(ConfigCase):
    def report(self, *texts, rules=None):
        paths = [self.config(text, f"config-{index}.toml") for index, text in enumerate(texts, 1)]
        return inspect(paths, rules_path=self.config(rules, "selected.rules") if rules is not None else None)


class ReportLayoutCase(ConfigCase):
    def run_cli(self, text, format_name="markdown", filename="config.toml"):
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(self.config(text, filename)),
                              "--format", format_name], cwd=ROOT, env={}, text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual(run.stderr, closing_line(run.stdout) if run.returncode == 2 else "")
        return run
