import json
import os
from unittest.mock import patch

from stay_safe.report import inspect, render
from tests.claude_scope import ScopeCase


class ConfiguredLimits(ScopeCase):
    # Why: #1989
    def test_only_bare_croncreate_names_scheduling_under_unchecked_approvals(self):
        for mode in ("default", "plan", "acceptEdits", "dontAsk", "auto", "bypassPermissions"):
            data = {"permissions": {"defaultMode": mode, "allow": ["private-marker", "CronCreate", "CronCreate"]}}
            for report in (self.selected(data), self.discovered(data), self.discovered(project=data)):
                self.check_scope(report, "CronCreate", "schedule prompts", "permissions.allow")
                self.assertTrue(any("not evaluated" in gap for gap in report["inspection_gaps"]))
        for rule in ("CronCreate(private-marker)", "CronCreateExtra", "croncreate"):
            self.absent(self.selected({"permissions": {"allow": [rule]}}), "schedule prompts")

    # Why: #1989
    def test_only_documented_preferences_clear_the_gap_and_session_links_stay_unchecked(self):
        for channel in ("auto", "terminal_bell", "iterm2", "iterm2_with_bell", "kitty", "ghostty", "notifications_disabled"):
            for attribution in ({"commit": "", "pr": "private-marker", "sessionUrl": False}, {"sessionUrl": False}):
                data = {"includeCoAuthoredBy": True, "preferredNotifChannel": channel, "attribution": attribution}
                self.assertEqual(self.selected(data)["inspection_gaps"], self.selected({})["inspection_gaps"])
        for data in ({"includeCoAuthoredBy": 1}, {"preferredNotifChannel": "private-marker"},
                     {"preferredNotifChannel": []}, {"attribution": True}, {"attribution": False}, {"attribution": {"commit": False}},
                     {"attribution": {"pr": 2}}, {"attribution": {"private-marker": False}},
                     {"attribution": {"sessionUrl": 0}}, {"includeCoAuthoredBy": False, "private-marker": 1}):
            report = self.selected(data)
            self.assertNotEqual(report["inspection_gaps"], self.selected({})["inspection_gaps"])
            self.absent(report, "private-marker")
        for attribution in ({}, {"commit": "", "pr": "private-marker"}, {"sessionUrl": True, "commit": "private-marker"}):
            self.check_scope(self.selected({"attribution": attribution}), "attribution.sessionUrl")

    # Why: #1989
    def test_only_trust_for_this_homes_downloads_is_named_and_project_settings_stay_unchecked(self):
        home = self.root / "private-marker"
        with patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home)):
            for folder, trust in ((home / "Downloads", "trusted"), (home / "Downloads" / "child", "trusted"),
                                  (self.root / "Downloads", "trusted"), (home / "Downloads", "untrusted")):
                key = json.dumps(str(folder))
                for config in (f'projects.{key}.trust_level="{trust}"', f'[projects.{key}]\ntrust_level="{trust}"'):
                    report = inspect([self.config(config)])
                    if folder == home / "Downloads" and trust == "trusted":
                        self.check_scope(report, "Downloads is marked trusted", "projects", "not inspected")
                    else:
                        self.absent(report, "Downloads")
                    self.absent(report, "private-marker")

    # Why: #1989
    def test_configured_gaps_explain_the_edit_without_promising_a_prompt(self):
        cron = self.selected({"permissions": {"allow": ["CronCreate"], "defaultMode": "bypassPermissions"}})
        home = self.root / "private-marker"
        with patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home)):
            config = inspect([self.config(f'projects.{json.dumps(str(home / "Downloads"))}.trust_level="trusted"\n'
                                         'shell_environment_policy.set={PRIVATE_NAME="private-marker"}')])
        for fmt in ("markdown", "json", "sarif"):
            scheduling = render(cron, fmt)
            self.assertIn("without asking", scheduling)
            self.assertIn("Remove it from permissions.allow", scheduling)
            self.assertNotIn("to be asked", scheduling)
            text = render(config, fmt)
            self.assertIn("Keep logins out of it.", text)
            self.assertIn("Remove that entry from projects", text)
            self.assertNotIn("private-marker", text)
