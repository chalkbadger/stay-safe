import re

from stay_safe.report import FIX_FIRST_ORDER, render
from tests.overview_lists_findings_first.test_overview import QUIET, SANDBOX_ONLY, Targets, details
from tests.report_support import OverviewCase
from tests.support import REPORT, ROOT, agent_home, copy_checkout, run_checkout, section, without_rule_links

APP = '\n[apps.files]\ndefault_tools_approval_mode = "prompt"\n'
FIX_FIRST = "**Fix first**"


class FixFirstTests(OverviewCase):
    # Why: #1174, #1249, #1273, #1383
    def test_codex_markdown_and_saved_page_put_three_fixes_before_the_full_list(self):
        codex = SANDBOX_ONLY.replace('"on-request"', '"never"') + APP
        home = agent_home(self.root, codex=codex)
        checkout = copy_checkout(self.root / "checkout")
        result = run_checkout(checkout, "--agent", "codex", "--format", "markdown", "--save",
                              cwd=self.root, env={"HOME": str(home)})
        self.assertIn(result.returncode, (0, 2), result.stderr)
        report = result.stdout
        html = (checkout / REPORT).read_text(encoding="utf-8")
        fixes = [(1, 'sandbox_mode = "workspace-write"'), (3, "destructive_enabled = false"),
                 (2, 'approval_policy = "on-request"')]
        rules = ["unrestricted_filesystem", "commands_without_prompts", "destructive_tools", "automatic_tools"]
        _, counts, heading, first, *_ = report.removeprefix("\n").split("\n\n")
        self.assertTrue(counts.startswith("4 findings,"), counts)
        self.assertEqual(heading, FIX_FIRST)
        bullets = first.splitlines()
        self.assertEqual(len(bullets), 3)
        opening, summary, rest = html.partition("<p><strong>Fix first</strong></p>")
        self.assertTrue(summary)
        self.assertRegex(opening, r"<p>4 findings,")
        html_list = re.match(r"\s*<ul>\n(.*?)\n</ul>", rest, flags=re.S)
        self.assertIsNotNone(html_list)
        html_bullets = html_list[1].splitlines()
        self.assertEqual(len(html_bullets), 3)
        targets = Targets(html)
        for bullet, html_bullet, (number, fix) in zip(bullets, html_bullets, fixes):
            target = f"finding-{number}"
            with self.subTest(format="markdown", number=number):
                self.assertTrue(bullet.startswith(f"- [Finding {number}](#{target}) — "), bullet)
                self.assertIn(fix, bullet)
            with self.subTest(format="saved page", number=number):
                self.assertTrue(html_bullet.startswith(f'<li><a href="#{target}">Finding {number}</a> — '),
                                html_bullet)
                self.assertIn(fix, "".join(Targets(html_bullet).words))
        self.assertEqual(re.findall(r"(?m)^\d+\. \[.*\]\(#finding-(\d+)\)", report), ["1", "2", "3", "4"])
        for number, rule in enumerate(rules, 1):
            target = f"finding-{number}"
            self.assertEqual(targets.ids.count(target), 1)
            self.assertIn(f"Rule {rule} · ", targets.text[target])

        settings = self.config("{}", "settings.json")
        result = run_checkout(checkout, "--agent", "claude", "--config", str(settings), "--format", "markdown",
                              "--save", cwd=self.root, env={"HOME": str(home)})
        self.assertEqual(result.returncode, 0, result.stderr)
        markdown = result.stdout
        html = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertRegex(markdown, r"(?m)^6 findings,")
        self.assertRegex(html, r"<p>6 findings,")
        rules = ["unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes", "auto_mode_deletes",
                 "auto_mode_plugin_installs", "global_instructions_writable"]
        opening = section(markdown, "What Claude can do without asking you")
        self.assertEqual(re.findall(r"(?m)^(\d+)\. \[.*\]\(#claude-code-finding-(\d+)\)", opening),
                         [(str(number), str(number)) for number in range(1, 7)])
        blocks = without_rule_links(section(markdown, "Claude Code findings"))
        self.assertEqual(re.findall(r"(?m)^\*Rule `([a-z_]+)` · ", blocks), rules)
        targets = Targets(html)
        for number, rule in enumerate(rules, 1):
            target = f"claude-code-finding-{number}"
            self.assertEqual(targets.ids.count(target), 1)
            self.assertIn(f"Rule {rule} · ", targets.text[target])

    # Why: #1383
    def test_numbered_fixes_keep_configuration_labels(self):
        report = render(self.report(SANDBOX_ONLY, SANDBOX_ONLY), "markdown")
        first = report.partition(f"\n\n{FIX_FIRST}\n\n")[2].split("\n\n", 1)[0]
        self.assertEqual(re.findall(r"(?m)^- \[Finding (\d+)\]\(#finding-(\d+)\) \(`(config-\d+)`\) — ", first),
                         [("1", "1", "config-1"), ("2", "2", "config-2"), ("3", "3", "config-1")])

    # Why: #1174
    def test_markdown_lists_every_fix_when_there_are_one_to_three_findings(self):
        for config, expected in (
            (QUIET, [1]),
            (QUIET + APP, [1, 2]),
            (SANDBOX_ONLY + APP, [1, 3, 2]),
        ):
            with self.subTest(findings=len(expected)):
                report = render(self.report(config), "markdown")
                first = report.partition(f"\n\n{FIX_FIRST}\n\n")[2].split("\n\n", 1)[0]
                fixes = [int(number) for number in re.findall(r"(?m)^- \[.*?\]\(#finding-(\d+)\)", first)]
                self.assertCountEqual(fixes, [number for number, *_ in details(report)])
                self.assertEqual(fixes, expected)

    # Why: #1174
    def test_no_findings_leave_out_fix_first(self):
        report = self.report(QUIET.replace('sandbox_mode = "read-only"\n', ""))
        markdown = render(report, "markdown")
        self.assertEqual(report["risks"], [])
        self.assertNotIn(FIX_FIRST, markdown)
        self.assertNotIn("<strong>Fix first</strong>", render(report, "html"))

    # Why: #1174
    def test_every_ranked_rule_has_a_rule_index_entry(self):
        index = (ROOT / "docs/rules.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"^## ([a-z_]+)$", index, re.M))
        ranked = {rule for tier in FIX_FIRST_ORDER for rule in tier}
        self.assertEqual(ranked - documented, set())
