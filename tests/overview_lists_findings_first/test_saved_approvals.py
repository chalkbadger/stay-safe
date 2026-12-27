import json
import re
from html import unescape

from stay_safe import claude_report
from stay_safe.report import render, render_all
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.report_support import OverviewCase
from tests.support import agent_home, run_home, section


def settings(*rules):
    return json.dumps({"permissions": {"defaultMode": "default", "allow": list(rules)}})


class SavedApprovals(OverviewCase):
    # Why: #1704
    def test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials(self):
        first = self.config(settings("Bash(git status)", "Bash(curl:*)", "Bash(mysql -pprivatevalue)",
                                     "Bash(python *)", "Bash", "Bash(*)", "Bash( * )",
                                     "Bash(APP_TOKEN=privatevalue ./client)"), "first.json")
        second = self.config(settings("Bash(make *)", "Bash(npm test:*)"), "second.json")
        report = claude_report.inspect([first, second])
        for output in ("markdown", "plain", "html"):
            with self.subTest(output=output):
                raw = render(report, output)
                self.assertNotIn("privatevalue", raw)
                text = unescape(re.sub("<[^>]+>", "", raw)) if output == "html" else raw.replace("`", "")
                opening, details = text.split("Claude Code findings", 1)
                self.assertIn("4 findings,", opening)
                abilities, changes = opening.split("What to change", 1)
                self.assertIn("What Claude can do without asking you", abilities)
                self.assertIn("6 saved approvals in settings-1. 2 cover every use of a program (curl and python). "
                              "2 cover every Bash command. 1 narrower rule (git). 1 unclear scope.", abilities)
                self.assertIn("2 saved approvals in settings-2. 1 covers every use of a program (make). "
                              "1 narrower rule (npm).", abilities)
                blocks = re.split(r"Claude Code finding (\d+)", details.split("Claude Code not checked", 1)[0])
                self.assertEqual(blocks[1::2], ["1", "2", "3", "4"])
                for number, (source, positions) in enumerate(((1, [1, 2, 4, 5, 6, 7]), (1, [3]), (1, [8]), (2, [1, 2])), 1):
                    block = blocks[2 * number]
                    self.assertEqual(re.findall(r"settings-(\d+):permissions.allow\.(\d+)", block),
                                     [(str(source), str(position)) for position in positions])
                    self.assertEqual("may contain a credential" in block, number in (2, 3))
                    if output != "plain":
                        target = f"claude-code-finding-{number}"
                        for area in raw.split("Claude Code findings", 1)[0].split("What to change", 1):
                            self.assertEqual(area.count("#" + target), 1)
                        if output == "html":
                            self.assertEqual(raw.count(f'id="{target}"'), 1)

    # Why: #1704
    def test_combined_discovery_warns_before_the_group_count_and_keeps_project_rules_separate(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=QUIET, claude=settings("Bash(curl *)", "Bash(git status)"))
        project = home / "project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text(settings("Bash(python:*)", "Bash(make test)"))
        (folder / "settings.local.json").write_text("{}")
        run = run_home(home, cwd=project)
        self.assertEqual(run.returncode, 2, run.stderr)
        summary = run.stdout.split("# Codex configuration diagnostic")[0]
        self.assertIn("2 findings,", summary)
        self.assertLess(summary.index("saved approvals"), summary.index("2 findings,"))
        self.assertIn("[Claude Code](#claude-code-configuration-diagnostic) — 2 findings,", summary)
        self.assertIn("2 findings,", run.stdout.split("# Claude Code configuration diagnostic")[1])
        abilities = section(run.stdout, "What Claude can do without asking you")
        self.assertRegex(abilities, r"2 saved approvals in `[^\n]+`.*`curl`.*\(#claude-code-finding-1\)")
        self.assertIn("2 saved approvals in `.claude/settings.json`", abilities)
        self.assertRegex(abilities, r"`python`.*\(#claude-code-finding-2\)")

    # Why: #1704
    def test_exports_keep_the_entry_for_each_approval_after_rendering_a_group(self):
        report = claude_report.inspect([self.config(settings("Bash", "Bash(curl *)", "Bash(mysql -pprivatevalue)"),
                                                     "settings.json")])
        combined = [(self.report(QUIET), {}), (report, {})]
        for output in ("markdown", "plain", "html"):
            with self.subTest(output=output):
                opening = render_all(combined, output).split("Codex configuration diagnostic")[0]
                self.assertIn("2 findings.", opening)
        expected = [f"settings-1:permissions.allow.{position}" for position in (1, 2, 3)]
        risks = json.loads(render(report, "json"))["risks"]
        self.assertEqual([risk["entry"] for risk in risks if risk["rule"] == "saved_approval"], expected)
        results = json.loads(render(report, "sarif"))["runs"][0]["results"]
        self.assertEqual([row["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                          for row in results if row["ruleId"] == "saved_approval"], expected)
