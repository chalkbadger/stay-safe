import json
import os
import re
from unittest.mock import patch

from stay_safe import claude_report
from stay_safe.report import render_all
from tests.findings_say_what_to_do.test_plain_findings import HOW
from tests.overview_lists_findings_first.test_overview import QUIET, SANDBOX_OFF, SANDBOX_ONLY
from tests.report_support import OverviewCase
from tests.support import ROOT, agent_home, run_home


class CombinedSummaryTests(OverviewCase):
    # Why: #1510, #1620, #1703
    def test_mixed_project_opens_with_counts_and_top_risks_linked_to_complete_reports(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=SANDBOX_ONLY + 'profile = "work"\n',
                          claude='{"permissions":{"defaultMode":"bypassPermissions"},"sandbox":{"enabled":false}}')
        project = home / "project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude/settings.local.json").write_text("{}")
        run = run_home(home, "--fail-on-findings", cwd=project)
        self.assertEqual(run.returncode, 3)
        self.assertEqual(run.stderr, "2 things not checked. See Not checked and Claude Code not checked in the report.\n")
        bodies = "\n".join(run_home(home, "--agent", agent, cwd=project).stdout for agent in ("codex", "claude"))
        story = HOW["commands_without_prompts"]
        reference = "See [Codex finding 2](#finding-2)."
        self.assertEqual(bodies.count(story), 2)
        self.assertEqual(run.stdout.count(story), 1)
        self.assertIn(story, run.stdout.split("### Finding 2\n")[1].split("# Claude Code configuration diagnostic")[0])
        self.assertIn(reference, run.stdout.split("### Claude Code finding 1\n")[1])
        resolved = run.stdout.replace(reference, story, 1)
        notice, summary, _ = resolved.partition("- [Codex](#codex-configuration-diagnostic)")
        self.assertTrue(summary)
        self.assertIn("saved approvals", notice)
        self.assertEqual(notice.count("--include-private"), 1)
        single_notice = notice.replace("--fail-on-findings", "--agent claude")
        self.assertEqual(bodies.count(single_notice), 1)
        bodies = bodies.replace(single_notice, "", 1)
        resolved = resolved.removeprefix(notice)
        self.assertTrue(resolved.endswith(bodies))
        opening = resolved.removesuffix(bodies)
        self.assertLessEqual(len(opening), 350)
        expected = []
        for agent, count, risk in (("Codex", "2 findings", SANDBOX_OFF),
                                   ("Claude Code", "1 finding", "Claude can skip permission prompts.")):
            heading = f"{agent} configuration diagnostic"
            self.assertEqual(run.stdout.splitlines().count(f"# {heading}"), 1)
            target = heading.lower().replace(" ", "-")
            expected.append(f"- [{agent}](#{target}) — {count}, 1 thing not checked. {risk}")
        self.assertEqual(opening.strip().splitlines(), expected)

    # Why: #1510
    def test_saved_page_links_land_on_the_two_report_headings(self):
        settings = self.config('{"permissions":{"defaultMode":"default"}}', "settings.json")
        html = render_all([(self.report(QUIET), {}), (claude_report.inspect([settings]), {})], "html")
        opening = html.partition("<h1")[0]
        for agent in ("Codex", "Claude Code"):
            with self.subTest(agent=agent):
                targets = re.findall(fr'<a href="#([^"]+)">{agent}</a>', opening)
                self.assertEqual(len(targets), 1)
                self.assertEqual(html.count(f'id="{targets[0]}"'), 1)
                self.assertIn(f'<h1 id="{targets[0]}">{agent} configuration diagnostic</h1>', html)

    # Why: #1510
    def test_terminal_separates_startup_flags_from_numbered_findings_and_clears_on_rescan(self):
        settings = self.config('{"permissions":{"defaultMode":"default","allow":["Bash(*)"]}}', "settings.json")
        codex = self.report(QUIET.replace('sandbox_mode = "read-only"\n', ""))
        flags = [b"--dangerously-skip-permissions", b"--allow-dangerously-skip-permissions", b"private-argument-1510"]
        for options in (flags, []):
            with self.subTest(startup=bool(options)), patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                    patch("stay_safe.claude_startup.running_options", return_value=options), \
                    patch("stay_safe.claude_startup.live_mode", return_value=None):
                claude = claude_report.inspect([settings], discovered=True)
                text = render_all([(codex, {}), (claude, {})], "plain")
                self.assertNotIn("private-argument-1510", text)
                opening = text.partition("Codex configuration diagnostic")[0]
                session = ", 2 start-up flags" if options else ""
                self.assertEqual(opening.strip().splitlines(), [
                    "• Codex — 0 findings, 1 thing not checked.",
                    f"• Claude Code — 1 finding{session}. A hijacked agent could reach other people through your account.",
                ])

    # Why: #1510
    def test_unassessed_claude_links_to_its_gap_beside_the_codex_credential_warning(self):
        claude = claude_report.inspect([], discovered=True, gaps=["Settings unavailable."])
        html = render_all([(self.report(QUIET), {}), (claude, {})], "html")
        opening = html.partition("<h1")[0]
        self.assertIn("1 finding. Your configured sandbox mode allows reads of credential files.", opening)
        self.assertIn('<a href="#claude-code-not-assessed">Claude Code</a> — not assessed.', opening)
        self.assertIn('<h1 id="claude-code-not-assessed">Claude Code: not assessed.</h1>', html)

    # Why: #1510
    def test_hook_locations_stay_in_the_body_and_both_risks_fit(self):
        events = ("PreToolUse", "PostToolUse", "UserPromptSubmit", "Stop", "SessionStart", "Notification")
        hook = {"type": "http", "url": "https://example.invalid/x"}
        settings = {"permissions": {"defaultMode": "default"},
                    "hooks": {event: [{"hooks": [hook]}] for event in events}}
        fixtures = ROOT / "tests/report_size_fixtures"
        for config, data in (((fixtures / "codex-default.toml").read_text(encoding="utf-8"),
                              (fixtures / "cc-http-hook-allowlist.json").read_text(encoding="utf-8")),
                             ('sandbox_mode = "read-only"', json.dumps(settings))):
            with self.subTest(multiple_events="PostToolUse" in data):
                claude = claude_report.inspect([self.config(data, "settings.json")])
                text = render_all([(self.report(config), {}), (claude, {})])
                opening, _, body = text.partition("# Codex configuration diagnostic")
                self.assertLessEqual(len(opening), 350)
                self.assertIn("HTTP hooks set to send hook data to a web address", opening)
                self.assertNotIn("matcher group", opening)
                self.assertIn("matcher group", body)
                self.assertRegex(opening, "environment variables|credential files")

    # Why: #1510
    def test_invalid_codex_input_shows_a_gap_and_repair_clears_it(self):
        claude = claude_report.inspect([self.config('{"permissions":{"defaultMode":"bypassPermissions"}}', "settings.json")])
        for config, expected in (("sandbox_mode = ", "0 findings, 1 thing not checked."),
                                 (QUIET, "1 finding. Your configured sandbox mode allows reads of credential files.")):
            opening = render_all([(self.report(config), {}), (claude, {})]).splitlines()[0]
            self.assertEqual(opening, f"- [Codex](#codex-configuration-diagnostic) — {expected}")

    # Why: #1510
    def test_claude_leads_with_the_first_of_multiple_overview_risks(self):
        fixtures = ROOT / "tests/report_size_fixtures"
        codex = self.report((fixtures / "codex-ww.toml").read_text(encoding="utf-8"))
        claude = claude_report.inspect([fixtures / "cc-auto.json"])
        text = render_all([(codex, {}), (claude, {})])
        opening, _, body = text.partition("# Codex configuration diagnostic")
        titles = re.findall(r"(?m)^### Claude Code finding \d+\n\n\*\*(.+?)\*\*", body)
        links = re.findall(r"(?m)^(\d+)\. \[.*?\]\(#claude-code-finding-\1\)", body)
        self.assertEqual(list(map(int, links)), list(range(1, len(titles) + 1)))
        self.assertGreater(len(set(titles)), 1)
        self.assertNotEqual(titles[0], titles[-1])
        self.assertTrue(opening.splitlines()[1].endswith(titles[0]))
        self.assertNotIn(titles[-1], opening)

    # Why: #1647
    def test_combined_launch_guidance_links_to_the_shared_repairs_and_evidence(self):
        home = agent_home(self.root, codex='model = "gpt-5"', claude="{}")
        project = home / "project"
        package = project / "node_modules/demo"
        package.mkdir(parents=True)
        (package / "package.json").write_text('{"scripts":{"postinstall":"claude --dangerously-skip-permissions"}}')
        (project / "Makefile").write_text("check:\n\tclaude --dangerously-skip-permissions\n\tcodex --yolo\n")
        run = run_home(home, "--format", "markdown", cwd=project)
        codex, claude = run.stdout.split("# Claude Code configuration diagnostic")
        self.assertIn("### Finding 1\n", codex)
        first = codex.split("### Finding 1\n")[1].split("### Finding 2")[0]
        for text in ("monitor-1b7b58", "Remove the listed options and rescan.", "node_modules/demo/package.json"):
            self.assertIn(text, first)
            self.assertNotIn(text, claude)
        self.assertIn("[Codex finding 1](#finding-1)", claude)
        for body in (codex, claude):
            self.assertIn("Line 2 of `Makefile`", body)
            self.assertIn("Line 3 of `Makefile`", body)
