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
    # Why: #1706
    def test_one_shortcut_after_a_bash_web_finding_keeps_its_short_scope(self):
        for web in (["Bash(curl *)"], ["Bash(wget *)"], ["Bash(curl *)", "Bash(wget *)"]):
            for count in (1, 2, 40, 120):
                rules = [f"Bash(tool{i} run *)" for i in range(1, count + 1)]
                path = self.config(settings(*web, *rules), "settings.json")
                report = claude_report.inspect([path])
                for output in ("markdown", "plain", "html"):
                    with self.subTest(web=web, count=count, output=output):
                        raw = render(report, output)
                        text = unescape(re.sub("<[^>]+>", "", raw)) if output == "html" else raw.replace("**", "")
                        first = f"Matching Bash commands can skip prompts when allow rule {len(web) + 1} applies."
                        scope = "Check its scope." if count == 1 else "An allow rule can cover more than the command you remember."
                        self.assertIn(f"{first} {scope}", text)
                        self.assertEqual(text.count("Check its scope."), int(count == 1))
                        self.assertEqual(text.count("An allow rule can cover more"), int(count > 1))
                        self.assertEqual(text.count("Keep this shortcut for commands"), 1)

    # Why: #1706
    def test_many_bash_approvals_share_scope_and_advice_but_keep_their_edits(self):
        scope = ("An allow rule can cover more than the command you remember. A rule for a program you use to "
                 "download a file can cover uploads too. Sandbox restrictions still apply when the command runs sandboxed.")
        advice = ("Keep this shortcut for commands you want Claude Code to run without asking. Remove it to withdraw "
                  "this allowance. Your other rules can still allow matching commands.")
        for count in (1, 40, 120):
            positions = [str(i) for i in range(1, count + 1)]
            path = self.config(settings(*(f"Bash(tool{i} run *)" for i in positions)), "settings.json")
            report = claude_report.inspect([path])
            for output in ("markdown", "plain", "html"):
                with self.subTest(count=count, output=output):
                    raw = render(report, output)
                    text = unescape(re.sub("<[^>]+>", "", raw)) if output == "html" else raw.replace("`", "")
                    self.assertEqual(re.findall(r"Matching Bash commands can skip prompts when allow rule (\d+) applies\.",
                                                text), positions)
                    self.assertEqual(re.findall(r"settings-1:permissions.allow\.(\d+)", text), positions)
                    self.assertEqual(re.findall(r"Show me rule (\d+) of permissions\.allow in <settings-1> and remove it",
                                                text), positions)
                    self.assertEqual((text.count(scope), text.count(advice)), (1, 1))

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
                self.assertIn("5 findings,", opening)
                abilities, changes = opening.split("What to change", 1)
                self.assertIn("What Claude can do without asking you", abilities)
                self.assertIn("3 saved approvals in settings-1. 1 covers every use of a program (python). "
                              "1 narrower rule. 1 unclear scope.", abilities)
                self.assertIn("2 saved approvals in settings-2. 1 covers every use of a program (make). "
                              "1 narrower rule.", abilities)
                blocks = re.split(r"Claude Code finding (\d+)", details.split("Claude Code not checked", 1)[0])
                self.assertEqual(blocks[1::2], ["1", "2", "3", "4", "5"])
                for number, (source, positions) in enumerate(((1, [2, 5, 6]), (1, [1, 4, 7]), (1, [3]), (1, [8]), (2, [1, 2])), 1):
                    block = blocks[2 * number]
                    self.assertEqual(re.findall(r"settings-(\d+):permissions.allow\.(\d+)", block),
                                     [(str(source), str(position)) for position in positions])
                    self.assertEqual("may contain a credential" in block, number in (3, 4))
                    if output != "plain":
                        target = f"claude-code-finding-{number}"
                        for area in raw.split("Claude Code findings", 1)[0].split("What to change", 1):
                            self.assertEqual(area.count("#" + target), 1)
                        if output == "html":
                            self.assertEqual(raw.count(f'id="{target}"'), 1)

    # Why: #1704
    def test_combined_discovery_warns_before_the_group_count_and_keeps_project_rules_separate(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=QUIET, claude=settings("Bash(make *)", "Bash(git status)"))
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
        self.assertRegex(abilities, r"2 saved approvals in `[^\n]+`.*`make`.*\(#claude-code-finding-1\)")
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

    # Why: #1704
    def test_unclassified_patterns_do_not_count_as_narrower_commands(self):
        for program, broad, other in (("git", "git *", "git*"), ("make", "make:*", ":*"),
                                      ("git", "git *", "* *"), ("git", "git *", "*:*"),
                                      ("make", "make:*", "make*")):
            with self.subTest(pattern=other):
                path = self.config(settings(f"Bash({broad})", f"Bash({other})"), "settings.json")
                markdown = render(claude_report.inspect([path]))
                opening = section(markdown, "What Claude can do without asking you")
                self.assertIn(f"2 saved approvals. 1 covers every use of a program (`{program}`). "
                              "1 unclear scope.](#claude-code-finding-1)", opening)
                self.assertNotIn("narrower", opening)
                self.assertIn("Matching Bash commands can skip prompts when allow rule 2 applies.", markdown)

    # Why: #1704
    def test_many_rules_add_counts_but_only_known_broad_program_names_to_the_opening(self):
        rules = ["Bash(make:*)", "Bash(make *)", "Bash(python *)"]
        for index in range(30):
            rules.extend([f"Bash(private-{index} *)", f"Bash(git status {index})", f"Bash(make build-{index})"])
        path = self.config(settings(*rules), "settings.json")
        markdown = render(claude_report.inspect([path]))
        opening = section(markdown, "What Claude can do without asking you")
        self.assertEqual([line for line in opening.splitlines() if line.startswith("1. ")], [
            "1. [93 saved approvals. 33 cover every use of a program (including `make` and `python`). "
            "60 narrower rules.](#claude-code-finding-1)"])
        self.assertNotIn("private-", markdown)
        details = section(markdown, "Claude Code findings")
        self.assertEqual(re.findall(r"setting `settings-1:permissions.allow\.(\d+)`", details),
                         [str(number) for number in range(1, 94)])
        self.assertEqual(details.count("*What to do:*"), 1)
