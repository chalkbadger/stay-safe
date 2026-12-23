import json
import re

from stay_safe.report import FIX_FIRST_ORDER, render
from tests.overview_lists_findings_first.test_overview import QUIET, SANDBOX_ONLY, Targets, details
from tests.report_support import OverviewCase
from tests.support import REPORT, ROOT, agent_home, copy_checkout, run_checkout

APP = '\n[apps.files]\ndefault_tools_approval_mode = "prompt"\n'
FIX_FIRST = "**Fix first**"


class FixFirstTests(OverviewCase):
    # Why: #1174
    def test_markdown_and_saved_page_put_three_fixes_before_each_agents_full_list(self):
        codex = SANDBOX_ONLY.replace('"on-request"', '"never"') + APP
        claude = {
            "sandbox": {"enabled": False},
            "permissions": {
                "defaultMode": "auto",
                "allow": ["mcp__github__*"],
                "ask": ["Edit(~/.claude/CLAUDE.md)"],
            },
            "statusLine": {"type": "command", "command": "unused"},
        }
        home = agent_home(self.root, codex=codex, claude=json.dumps(claude))
        checkout = copy_checkout(self.root / "checkout")
        result = run_checkout(checkout, "--agent", "codex", "--agent", "claude", "--format", "markdown", "--save",
                              cwd=self.root, env={"HOME": str(home)})
        self.assertIn(result.returncode, (0, 2), result.stderr)
        markdown = result.stdout
        page = (checkout / REPORT).read_text(encoding="utf-8")
        codex_markdown, claude_markdown = markdown.split("# Claude Code configuration diagnostic")
        codex_page, claude_page = page.split("<h1>Claude Code configuration diagnostic</h1>")
        expected = (
            (codex_markdown, codex_page, "finding", [
                (1, 'sandbox_mode = "workspace-write"'),
                (3, "destructive_enabled = false"),
                (2, 'approval_policy = "on-request"'),
            ], ["unrestricted_filesystem", "commands_without_prompts", "destructive_tools", "automatic_tools"]),
            ("# Claude Code configuration diagnostic" + claude_markdown, claude_page, "claude-code-finding", [
                (1, "sandbox.enabled"),
                (3, "Bash(git push *)"),
                (5, "Move tools that can write or delete data to"),
            ], ["unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes",
                "auto_mode_deletes", "approved_mcp_tools", "configured_program"]),
        )
        for report, html, prefix, fixes, rules in expected:
            with self.subTest(agent=prefix):
                total = len(rules)
                _, counts, heading, first, *_ = report.removeprefix("\n").split("\n\n")
                self.assertTrue(counts.startswith(f"{total} findings,"), counts)
                self.assertEqual(heading, FIX_FIRST)
                bullets = first.splitlines()
                self.assertEqual(len(bullets), 3)
                opening, summary, rest = html.partition("<p><strong>Fix first</strong></p>")
                self.assertTrue(summary)
                self.assertIn(f"{total} findings,", opening)
                html_list = re.match(r"\s*<ul>\n(.*?)\n</ul>", rest, flags=re.S)
                self.assertIsNotNone(html_list)
                html_bullets = html_list[1].splitlines()
                self.assertEqual(len(html_bullets), 3)
                targets = Targets(html)
                for bullet, html_bullet, (number, fix) in zip(bullets, html_bullets, fixes):
                    target = f"{prefix}-{number}"
                    self.assertRegex(bullet, rf"^- \[.+\]\(#{target}\)")
                    self.assertIn(fix, bullet)
                    self.assertIn(f'href="#{target}"', html_bullet)
                    self.assertIn(fix, "".join(Targets(html_bullet).words))
                self.assertEqual(re.findall(rf"(?m)^\d+\. \[.*\]\(#{prefix}-(\d+)\)", report),
                                 [str(number) for number in range(1, total + 1)])
                for number, rule in enumerate(rules, 1):
                    target = f"{prefix}-{number}"
                    self.assertEqual(targets.ids.count(target), 1)
                    self.assertIn(f"Rule {rule} · ", targets.text[target])

    # Why: #1174
    def test_markdown_lists_every_fix_when_there_are_one_to_three_findings(self):
        for config, expected in (
            (QUIET, [1]),
            (QUIET + APP, [1, 2]),
            (SANDBOX_ONLY + APP, [1, 3, 2]),
        ):
            with self.subTest(findings=len(expected)):
                report = render(self.report(config), "markdown")
                self.assertEqual(len(details(report)), len(expected))
                first = report.partition(f"\n\n{FIX_FIRST}\n\n")[2].split("\n\n", 1)[0]
                self.assertEqual([int(number) for number in re.findall(r"(?m)^- \[.*?\]\(#finding-(\d+)\)", first)],
                                 expected)

    # Why: #1174
    def test_no_findings_leave_out_fix_first(self):
        report = self.report(QUIET.replace('sandbox_mode = "read-only"\n', ""))
        markdown = render(report, "markdown")
        self.assertIn("0 findings,", markdown)
        self.assertNotIn(FIX_FIRST, markdown)
        self.assertNotIn("<strong>Fix first</strong>", render(report, "html"))

    # Why: #1174
    def test_every_ranked_rule_has_a_rule_index_entry(self):
        index = (ROOT / "docs/rules.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"^## ([a-z_]+)$", index, re.M))
        ranked = {rule for tier in FIX_FIRST_ORDER for rule in tier}
        self.assertEqual(ranked - documented, set())
