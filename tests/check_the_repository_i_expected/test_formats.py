import json
import os
import subprocess
import sys

from tests.expected_repo_support import DRIVER, GAP, MATCH, MISMATCH, UNKNOWN, ExpectedRepoCase
from tests.support import REPORT_BUNDLE, copy_checkout, fixture_pythonpath, hang_guard

WORKTREE = "the checkout has a worktree configuration file."
TOKENS = {MATCH: "match", MISMATCH: "mismatch", UNKNOWN: "unknown"}


class RepositoryFormatTests(ExpectedRepoCase):
    def setUp(self):
        super().setUp()
        self.unknown = self.checkout("south")
        (self.unknown / ".git" / "config.worktree").write_text("", encoding="utf-8")
        self.cases = ((self.north, MATCH, 0), (self.northh, MISMATCH, 3), (self.unknown, UNKNOWN, 2))

    def status(self, status, agents):
        return status if status == 3 else 2 if status == 2 or len(agents) > 2 else 0

    # Why: #1913
    def test_the_short_screen_with_both_agents_shows_the_result_once_within_24_by_80(self):
        for project, result, status in self.cases:
            with self.subTest(result=result):
                agents = ("--agent", "claude", "--agent", "codex")
                for module in ("", "1"):
                    screen = self.scan(*agents, "--expect-repo", "north/demo", cwd=project,
                                       env={"EXPECT_REPO_TEST_MODULE": module},
                                       status=self.status(status, agents)).stdout
                    self.assert_once(screen, result)
                    self.assertRegex(screen, r"(?m)^1\. Claude: Run a program +the project sets a hook at startup\. See --full\.$")
                    self.assertLessEqual(len(screen.splitlines()), 24, screen)
                    self.assertLessEqual(max(map(len, screen.splitlines())), 80, screen)
                    self.assertTrue(screen.splitlines()[-1].endswith("--full") or screen.splitlines()[-1].endswith(
                        "--full."), screen)
                self.assert_private(screen)

    # Why: #1913
    def test_a_crowded_short_screen_fits_24_by_80_with_three_actions_overflow_and_the_result(self):
        settings = {"permissions": {"defaultMode": "acceptEdits",
                                    "allow": ["Bash(git push:*)", "Bash(rm:*)", "Bash(npm install:*)", "WebFetch",
                                              "Read(~/.ssh/**)", "mcp__seed"]},
                    "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "pwd"}]}]}}
        for gateway in (False, True):
            if gateway:
                settings["env"] = {"ANTHROPIC_BASE_URL": "https://gateway.invalid"}
            for project, result, status in self.cases:
                with self.subTest(gateway=gateway, result=result):
                    (project / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
                    screen = self.scan("--agent", "claude", "--expect-repo", "north/demo", cwd=project,
                                       status=status).stdout
                    rows = screen.splitlines()
                    self.assertLessEqual(len(rows), 24, screen)
                    self.assertLessEqual(max(map(len, rows)), 80, screen)
                    self.assert_once(screen, result)
                    self.assertIn("3. ", screen)
                    self.assertRegex(screen, r"\d+ more like these\.")
                    self.assert_private(screen)

    # Why: #1913
    def test_markdown_json_and_sarif_show_the_result_once_for_one_or_both_agents(self):
        for project, result, status in self.cases:
            for agents in (("--agent", "claude"), ("--agent", "claude", "--agent", "codex")):
                with self.subTest(result=result, agents=len(agents) // 2):
                    expected = self.status(status, agents)
                    markdown = self.scan(*agents, "--format", "markdown", "--expect-repo", "north/demo",
                                         cwd=project, status=expected).stdout
                    self.assert_once(markdown, result)
                    self.assert_private(markdown)
                    document = json.loads(self.scan(*agents, "--format", "json", "--expect-repo", "north/demo",
                                                    cwd=project, status=expected).stdout)
                    reports = document.get("reports", [document])
                    self.assertEqual([report.get("expected_repository") for report in reports],
                                     [TOKENS[result], *[None] * (len(reports) - 1)])
                    gaps = [gap for report in reports for gap in report["inspection_gaps"] if gap.startswith(GAP)]
                    self.assertEqual(gaps, [GAP + WORKTREE] if result == UNKNOWN else [])
                    self.assert_private(json.dumps(document))
                    sarif = json.loads(self.scan(*agents, "--format", "sarif", "--expect-repo", "north/demo",
                                                 cwd=project, status=expected).stdout)
                    runs = sarif["runs"]
                    self.assertEqual([run.get("properties", {}).get("expectedRepository") for run in runs],
                                     [TOKENS[result], *[None] * (len(runs) - 1)])
                    notes = [note["message"]["text"] for run in runs
                             for invocation in run.get("invocations", ())
                             for note in invocation.get("toolExecutionNotifications", ())
                             if note["message"]["text"].startswith(GAP)]
                    self.assertEqual(notes, [GAP + WORKTREE] if result == UNKNOWN else [])
                    self.assert_private(json.dumps(sarif))

    # Why: #1913
    def test_the_saved_html_page_shows_the_result_once(self):
        checkout = copy_checkout(self.root / "scanner")
        for project, result, status in self.cases:
            with self.subTest(result=result):
                run = self.run_scan("--agent", "claude", "--save", "--expect-repo", "north/demo", cwd=project,
                                    env={"PYTHONPATH": fixture_pythonpath(checkout)})
                self.assertEqual(run.returncode, status, run.stderr)
                page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
                self.assertEqual(page.count(f"<p>{result}</p>"), 1, page)
                for other in TOKENS:
                    if other != result:
                        self.assertNotIn(other, page)
                self.assert_private(page)
                body = run.stdout.rsplit("Saved the formatted report.", 1)[0]
                self.assert_once(body, result)
                self.assert_private(body)

    # Why: #1913
    def test_the_full_terminal_report_shows_the_result_once(self):
        try:
            import pty
        except ImportError as error:
            self.skipTest(f"no terminal on this platform: {error}")
        for project, result, status in self.cases:
            with self.subTest(result=result):
                text = self.terminal(pty, project, status)
                self.assertNotIn("# Claude Code", text)
                self.assert_once(text, result)
                self.assertIn("working directory for Claude", text)
                self.assert_private(text)

    def terminal(self, pty, project, status):
        primary, secondary = pty.openpty()
        environment = {"HOME": str(self.home), "PATH": os.defpath, "PYTHONUTF8": "1", "PYTHONPATH": fixture_pythonpath(),
                       "STAY_SAFE_TEST_BUNDLE": REPORT_BUNDLE, "EXPECT_REPO_TEST_SYSTEM": str(self.system)}
        process = subprocess.Popen([sys.executable, "-B", "-c", DRIVER, "--agent", "claude", "--full",
                                    "--expect-repo", "north/demo"], cwd=project, env=environment,
                                   stdout=secondary, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        os.close(secondary)
        chunks = []
        try:
            while chunk := os.read(primary, 65536):
                chunks.append(chunk)
        except OSError:
            pass
        os.close(primary)
        self.assertEqual(process.wait(timeout=hang_guard(30)), status)
        return b"".join(chunks).decode("utf-8").replace("\r\n", "\n")

    # Why: #1913, #1949
    def test_a_settings_file_claude_code_may_skip_still_leads_the_short_screen(self):
        skipped = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "pwd"}]}]},
                   "permissions": {"allow": "Bash"}}
        for project, result, status in self.cases:
            with self.subTest(result=result):
                (project / ".claude" / "settings.json").write_text(json.dumps(skipped), encoding="utf-8")
                plain = self.scan("--agent", "claude", cwd=project, status=2).stdout.splitlines()
                screen = self.scan("--agent", "claude", "--expect-repo", "north/demo", cwd=project,
                                   status=3 if status == 3 else 2).stdout
                rows = screen.splitlines()
                self.assertTrue(plain[0].startswith("Claude Code may skip .claude/settings.json"), plain)
                self.assertEqual(rows[0], plain[0])
                self.assert_once(screen, result)
                lead = plain[:plain.index("Fix or remove `permissions.allow`, then rescan.") + 1]
                self.assertEqual(rows[:len(lead)], lead)
                self.assertEqual(rows[len(lead)], result)
