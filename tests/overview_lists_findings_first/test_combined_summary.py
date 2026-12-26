import os
import re
from unittest.mock import patch

from stay_safe import claude_report
from stay_safe.report import render_all
from tests.overview_lists_findings_first.test_overview import QUIET, SANDBOX_OFF, SANDBOX_ONLY
from tests.report_support import OverviewCase
from tests.support import agent_home, run_home


class CombinedSummaryTests(OverviewCase):
    # Why: #1510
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
        self.assertTrue(run.stdout.endswith(bodies))
        opening = run.stdout.removesuffix(bodies)
        self.assertLessEqual(len(opening), 350)
        expected = []
        for agent, count, risk in (("Codex", "2 findings", SANDBOX_OFF),
                                   ("Claude Code", "1 finding", "Claude can skip permission prompts.")):
            heading = f"{agent} configuration diagnostic"
            self.assertEqual(run.stdout.splitlines().count(f"# {heading}"), 1)
            target = heading.lower().replace(" ", "-")
            expected.append(f"- [{agent}](#{target}) — {count}. {risk}")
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
                    "• Codex — 0 findings.",
                    f"• Claude Code — 1 finding{session}. Any Bash command can run without asking when allow rule 1 applies.",
                ])

    # Why: #1510
    def test_unassessed_claude_links_to_its_gap_beside_the_codex_credential_warning(self):
        claude = claude_report.inspect([], discovered=True, gaps=["Settings unavailable."])
        html = render_all([(self.report(QUIET), {}), (claude, {})], "html")
        opening = html.partition("<h1")[0]
        self.assertIn("1 finding. Your configured sandbox mode allows reads of credential files.", opening)
        self.assertIn('<a href="#claude-code-not-assessed">Claude Code</a> — not assessed.', opening)
        self.assertIn('<h1 id="claude-code-not-assessed">Claude Code: not assessed.</h1>', html)
