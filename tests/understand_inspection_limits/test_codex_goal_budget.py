import json
import re
from unittest.mock import patch

from stay_safe.codex import open_input
from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, agent_home, section


SETTING = "`goals.max_goal_token_budget`"
PREFIX = f"Codex Goal token budget ({SETTING})"
ACCOUNT_LIMIT = "Stay-safe can't see whether your account has a spend limit."
UNSET = "unset in the inspected settings"
UNREAD = "unavailable because no settings were inspected"
INVALID = "invalid in the inspected settings"
QUIET = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n'


class CodexGoalBudgetTests(ConfigCase, ReportRuns):
    def assert_spending_line(self, markdown, data, result):
        expected = f"{PREFIX}: {result}. {ACCOUNT_LIMIT}"
        limits = section(markdown, "What this report can't see")
        with self.subTest(format="markdown"):
            self.assertEqual([line for line in limits.splitlines() if PREFIX in line], ["- " + expected])
        report = json.loads(data)
        with self.subTest(format="json"):
            self.assertEqual([line for line in report["scope"] if PREFIX in line], [expected])
        return report

    # Why: #958
    def test_both_reports_show_the_configured_goal_token_budget_without_adding_a_finding(self):
        path = self.config(QUIET)
        baseline = json.loads(self.run_cli("--config", str(path), "--format", "json").stdout)
        for value in (1, 250000, 9223372036854775807):
            with self.subTest(value=value):
                path = self.config(QUIET + f"goals.max_goal_token_budget = {value}\n")
                args = ("--config", str(path), "--format")
                markdown = self.run_cli(*args, "markdown")
                data = self.run_cli(*args, "json")
                report = self.assert_spending_line(markdown.stdout, data.stdout, f"{value:,} tokens configured")
                self.assertEqual((markdown.returncode, markdown.stderr, data.returncode, data.stderr), (0, "", 0, ""))
                self.assertEqual(report["risks"], baseline["risks"])
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(report["top_level_settings"], {
                    "config-1": {"interpreted": 4, "not_checked": 0, "not_recognized": 0},
                })

    # Why: #958
    def test_both_reports_say_unset_for_readable_settings_without_a_goal_token_budget(self):
        for contents in ("", QUIET, QUIET + "[goals]\n"):
            with self.subTest(contents=contents):
                report = inspect([self.config(contents)])
                self.assert_spending_line(render(report), render(report, "json"), UNSET)

    # Why: #958
    def test_both_reports_withhold_invalid_goal_budget_values(self):
        for contents in (
            'goals.max_goal_token_budget = "private-budget-marker"',
            "goals.max_goal_token_budget = true",
            "goals.max_goal_token_budget = 0",
            "goals.max_goal_token_budget = -876543",
            "goals.max_goal_token_budget = 12.345",
            "goals.max_goal_token_budget = 9223372036854775808",
            'goals = "private-budget-marker"',
        ):
            with self.subTest(contents=contents):
                report = inspect([self.config(QUIET + contents)])
                markdown, data = render(report), render(report, "json")
                self.assert_spending_line(markdown, data, INVALID)
                for output in (markdown, data):
                    for private_value in ("private-budget-marker", "-876543", "12.345", "9223372036854775808"):
                        self.assertNotIn(private_value, output)
                self.assertEqual(report["top_level_settings"], {
                    "config-1": {"interpreted": 3, "not_checked": 1, "not_recognized": 0},
                })

    # Why: #958
    def test_the_goal_budget_edit_in_the_report_clears_the_gap(self):
        for invalid in ("goals = false", "[goals]\nmax_goal_token_budget = 0"):
            with self.subTest(invalid=invalid):
                original = inspect([self.config(QUIET + invalid)])
                unchecked = section(render(original), "Not checked")
                self.assertIn("**Not checked: the Codex Goal token budget.**", unchecked)
                advice, = re.findall(r"^\*What to do:\* (.+)$", unchecked, re.MULTILINE)
                self.assertIn("from 1 to 9,223,372,036,854,775,807", advice)
                table, entry = re.findall(r"`([^`]+)`", advice)
                repaired = inspect([self.config(f"{QUIET}{table}\n{entry}\n")])
                self.assertEqual(repaired["inspection_gaps"], [])
                self.assert_spending_line(render(repaired), render(repaired, "json"), "250,000 tokens configured")

    # Why: #958
    def test_both_reports_distinguish_unavailable_files_from_readable_snapshots(self):
        good = self.config(QUIET + "[goals]\nmax_goal_token_budget = 193000\nprivate-budget-marker = true\n")
        unset = self.config(QUIET, "other.toml")
        invalid_toml = self.config('goals.max_goal_token_budget = "private-budget-marker', "broken.toml")
        denied = self.config(QUIET, "private-path.toml")
        missing = self.root / "missing.toml"
        hooks = self.config("{}", "hooks.json")
        excluded = self.root / ".credentials.json"

        def deny_selected_file(path):
            if path == denied:
                raise PermissionError
            if path == excluded:
                self.fail("An excluded input must not be opened.")
            return open_input(path)

        with patch("stay_safe.codex.open_input", side_effect=deny_selected_file):
            for paths in ([], [missing], [invalid_toml], [denied], [hooks]):
                with self.subTest(paths=paths):
                    report = inspect(paths)
                    self.assert_spending_line(render(report), render(report, "json"), UNREAD)
            report = inspect([good, unset, denied, hooks, excluded])
        markdown, data = render(report), render(report, "json")
        self.assert_spending_line(markdown, data, "`config-1` has 193,000 tokens configured, "
                                  "`config-2` is unset in the inspected settings, `config-3` was not inspected, "
                                  "`config-5` was not inspected")
        for output in (markdown, data):
            self.assertNotIn("private-path.toml", output)
            self.assertNotIn("private-budget-marker", output)

    # Why: #958
    def test_discovery_only_reports_unset_after_reading_codex_settings(self):
        home = agent_home(self.root)
        config = home / ".codex" / "config.toml"
        for exists, expected in ((False, UNREAD), (True, UNSET)):
            with self.subTest(exists=exists):
                if exists:
                    config.parent.mkdir(exist_ok=True)
                    config.write_text(QUIET, encoding="utf-8")
                report = inspect([config], discovered=True, instruction_home=home / ".codex")
                self.assert_spending_line(render(report), render(report, "json"), expected)
