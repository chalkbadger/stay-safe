import re

from stay_safe.report import FIX_FIRST_ORDER, render
from tests.overview_lists_findings_first.test_overview import QUIET, SANDBOX_ONLY, Targets, details
from tests.report_support import OverviewCase
from tests.support import REPORT, ROOT, agent_home, copy_checkout, run_checkout, section, without_rule_links

APP = '\n[apps.files]\ndefault_tools_approval_mode = "prompt"\n'
CHANGES = "**What to change**"


class FixFirstTests(OverviewCase):
    # Why: #1174, #1249, #1273, #1383, #1508
    def test_codex_markdown_and_saved_page_link_all_fixes_before_the_full_list(self):
        codex = SANDBOX_ONLY.replace('"on-request"', '"never"') + APP
        home = agent_home(self.root, codex=codex)
        checkout = copy_checkout(self.root / "checkout")
        result = run_checkout(checkout, "--agent", "codex", "--format", "markdown", "--save",
                              cwd=self.root, env={"HOME": str(home)})
        self.assertIn(result.returncode, (0, 2), result.stderr)
        report = result.stdout
        html = (checkout / REPORT).read_text(encoding="utf-8")
        fixes = [(1, 'sandbox_mode = "workspace-write"'), (2, 'approval_policy = "on-request"'),
                 (3, "destructive_enabled = false"), (4, 'approval_policy = "on-request"')]
        rules = ["unrestricted_filesystem", "commands_without_prompts", "destructive_tools", "automatic_tools"]
        _, counts, heading, first, *_ = report.removeprefix("\n").split("\n\n")
        self.assertTrue(counts.startswith("4 findings,"), counts)
        self.assertEqual(heading, CHANGES)
        bullets = first.splitlines()
        self.assertEqual(len(bullets), 4)
        opening, summary, rest = html.partition("<p><strong>What to change</strong></p>")
        self.assertTrue(summary)
        self.assertRegex(opening, r"<p>4 findings,")
        html_list = re.match(r"\s*<ul>\n(.*?)\n</ul>", rest, flags=re.S)
        self.assertIsNotNone(html_list)
        html_bullets = html_list[1].splitlines()
        self.assertEqual(len(html_bullets), 4)
        targets = Targets(html)
        for bullet, html_bullet, (number, fix) in zip(bullets, html_bullets, fixes):
            target = f"finding-{number}"
            with self.subTest(format="markdown", number=number):
                self.assertTrue(bullet.startswith(f"- [Finding {number}](#{target}) — "), bullet)
                self.assertNotIn(fix, bullet)
                self.assertIn(fix, report.split(f"### Finding {number}\n\n")[1].split("\n---")[0])
            with self.subTest(format="saved page", number=number):
                self.assertTrue(html_bullet.startswith(f'<li><a href="#{target}">Finding {number}</a> — '),
                                html_bullet)
                self.assertNotIn(fix, "".join(Targets(html_bullet).words))
                self.assertIn(fix, targets.text[target])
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
        first = report.partition(f"\n\n{CHANGES}\n\n")[2].split("\n\n", 1)[0]
        self.assertEqual(first.splitlines(), [
            "- [Finding 1](#finding-1), [Finding 3](#finding-3) (`config-1`) — Restrict `sandbox_mode`.",
            "- [Finding 2](#finding-2), [Finding 4](#finding-4) (`config-2`) — Restrict `sandbox_mode`.",
        ])
        self.assertEqual(report.count('Set `sandbox_mode = "workspace-write"`'), 2)
        for n in (1, 2):
            self.assertIn(f"[Finding {n + 2}](#finding-{n + 2})", report.split(f"### Finding {n}\n\n")[1].split("---")[0])

    # Why: #1174
    def test_markdown_lists_every_fix_when_there_are_one_to_three_findings(self):
        for config, expected in (
            (QUIET, [1]),
            (QUIET + APP, [1, 2]),
            (SANDBOX_ONLY + APP, [1, 2, 3]),
        ):
            with self.subTest(findings=len(expected)):
                report = render(self.report(config), "markdown")
                first = report.partition(f"\n\n{CHANGES}\n\n")[2].split("\n\n", 1)[0]
                fixes = [int(number) for number in re.findall(r"\[Finding \d+\]\(#finding-(\d+)\)", first)]
                self.assertCountEqual(fixes, [number for number, *_ in details(report)])
                self.assertEqual(fixes, expected)

    # Why: #1174
    def test_no_findings_leave_out_fix_first(self):
        report = self.report(QUIET.replace('sandbox_mode = "read-only"\n', ""))
        markdown = render(report, "markdown")
        self.assertEqual(report["risks"], [])
        self.assertNotIn(CHANGES, markdown)
        self.assertNotIn("<strong>What to change</strong>", render(report, "html"))

    # Why: #1174
    def test_every_ranked_rule_has_a_rule_index_entry(self):
        index = (ROOT / "docs/rules.md").read_text(encoding="utf-8")
        documented = set(re.findall(r"^## ([a-z_]+)$", index, re.M))
        ranked = {rule for tier in FIX_FIRST_ORDER for rule in tier}
        self.assertEqual(ranked - documented, set())

    # Why: #1508
    def test_shared_sandbox_change_links_to_both_findings_and_clears_them(self):
        scan = self.report(SANDBOX_ONLY)
        report = render(scan, "markdown")
        change = "- [Finding 1](#finding-1), [Finding 2](#finding-2) — Restrict `sandbox_mode`."
        self.assertEqual(report.split(CHANGES + "\n\n")[1].split("\n\n")[0], change)
        html = render(scan, "html")
        opening = html.split("<strong>What to change</strong>")[1].split("</ul>")[0]
        targets = Targets(html)
        for number, rule in enumerate(("unrestricted_filesystem", "commands_without_prompts"), 1):
            target = f"finding-{number}"
            self.assertIn(f'<a href="#{target}">Finding {number}</a>', opening)
            self.assertEqual(targets.ids.count(target), 1)
            self.assertIn(f"Rule {rule} · ", targets.text[target])
        edit, = re.findall(r'Set `(sandbox_mode = "workspace-write")`', report)
        repaired = self.report(SANDBOX_ONLY.replace('sandbox_mode = "danger-full-access"', edit))
        self.assertFalse({"unrestricted_filesystem", "commands_without_prompts"} &
                         {risk["rule"] for risk in repaired["risks"]})

    # Why: #1508
    def test_full_access_distinguishes_command_and_tool_approval_changes(self):
        report = render(self.report(SANDBOX_ONLY.replace('"on-request"', '"never"')))
        opening = report.split(CHANGES + "\n\n")[1].split("\n\n")[0]
        self.assertIn('[Finding 2](#finding-2) — `approval_policy` and `sandbox_mode`', opening)
        self.assertIn('[Finding 3](#finding-3) — `approval_policy` for tool requests', opening)
        command, tool = report.split("### Finding 2\n\n")[1].split("### Finding 3\n\n")
        self.assertIn('set `approval_policy = "on-request"` and `sandbox_mode = "workspace-write"`', command)
        self.assertIn('set `approval_policy = "on-request"` without changing `sandbox_mode`', tool)

    # Why: #1508
    def test_workspace_and_server_changes_name_the_action_for_each_finding(self):
        fixture = ROOT / "tests/report_size_fixtures/codex-ww.toml"
        scan = self.report(fixture.read_text(encoding="utf-8"))
        markdown = render(scan)
        opening = markdown.split(CHANGES + "\n\n")[1].split("\n\n")[0].splitlines()
        self.assertEqual(len(opening), 7)
        for number, action, repair in (
            (1, "Restrict credential reads", "filesystem deny entries"),
            (2, "Keep backups outside writable folders", "outside the workspace and `writable_roots`"),
            (6, "Review startup of `mcp_servers.github`", "`enabled = false`"),
            (7, "Request approval for tools in `mcp_servers.github`", '`default_tools_approval_mode = "prompt"`'),
        ):
            self.assertEqual(opening[number - 1], f"- [Finding {number}](#finding-{number}) — {action}")
            detail = markdown.split(f"### Finding {number}\n\n")[1].split("\n---")[0]
            self.assertIn(repair, detail)
