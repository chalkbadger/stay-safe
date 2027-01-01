import json
import sys
from unittest.mock import patch

from stay_safe import claude, claude_report
from stay_safe.report import render
from tests.support import ConfigCase


READ = "Bash(security find-generic-password:*)"


def settings(*rules, **permissions):
    return {"permissions": {"allow": list(rules), **permissions}}


class KeychainTests(ConfigCase):
    def scan(self, *configs, managed=None):
        paths = [self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(configs)]
        if managed is None:
            report = claude_report.inspect(paths)
        else:
            document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed)
            with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                    claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                    claude, "read_managed_documents", return_value=[document]):
                report = claude_report.inspect(paths, discovered=True, scopes=["user", "project"],
                                               discovered_files={"settings-1": "user", "settings-2": "project"})
        return report

    def warnings(self, *configs, managed=None):
        report = self.scan(*configs, managed=managed)
        return [risk["entry"] for risk in report["risks"] if "Keychain" in risk["explanation"]]

    # Why: #1591
    def test_direct_reads_and_wider_approvals_warn_at_their_positions(self):
        for rule in (READ, "Bash(security find-internet-password *)", "Bash(/usr/bin/security dump-keychain)",
                     "Bash(security find-generic-password -s private-example)", "Bash(security:*)",
                     "Bash(/usr/bin/security *)", "Bash(security find-*)", "Bash(sec*)", "Bash", "Bash(*)"):
            with self.subTest(rule=rule):
                self.assertEqual(self.warnings(settings("Bash(npm test)", rule, "Bash(security help)",
                                                        "Bash(echo security dump-keychain)", "Bash(securityx *)")),
                                 ["settings-1:permissions.allow.2"])

    # Why: #1591
    def test_ask_and_deny_leave_only_uncovered_reads(self):
        for key in ("ask", "deny"):
            for rule, block in ((READ, "Bash(security *)"), (READ, READ), ("Bash", "Bash(*)"),
                                ("Bash(security dump-keychain)", "Bash(security dump-keychain)"),
                                ("Bash(security find-*)", "Bash(security find*)")):
                with self.subTest(key=key, rule=rule):
                    self.assertEqual(self.warnings(settings(rule, **{key: [block]})), [])
            self.assertEqual(self.warnings(settings("Bash(security *)", **{key: [READ]})),
                             ["settings-1:permissions.allow.1"])

    # Why: #1591
    def test_discovery_combines_rules_and_managed_policy_but_selected_files_stand_alone(self):
        user, project = settings(READ), settings(READ, ask=["Bash(security *)"])
        self.assertEqual(self.warnings(user, project), ["settings-1:permissions.allow.1"])
        self.assertEqual(self.warnings(user, project, managed={}), [])
        self.assertEqual(self.warnings(user, settings(READ), managed=settings(deny=["Bash"])), [])
        self.assertCountEqual(self.warnings(user, settings(READ), managed={}),
                              ["settings-1:permissions.allow.1", "settings-2:permissions.allow.1"])
        self.assertEqual(self.warnings(user, project, managed=dict(settings("Bash(make)", READ),
                                                                  allowManagedPermissionRulesOnly=True)),
                         ["managed-policy-1:permissions.allow.2"])

    # Why: #1591
    def test_managed_keychain_changes_go_to_the_administrator(self):
        for rule in (READ, "Bash(*)"):
            with self.subTest(rule=rule):
                report = self.scan(settings("Bash(npm test)"), {}, managed=settings("Bash(make)", rule))
                entry = "managed-policy-1:permissions.allow.2"
                risk, = [r for r in report["risks"] if r["entry"] == entry]
                block, = [b for b in render(report).split("### Claude Code finding ") if entry in b]
                if rule == "Bash(*)":
                    self.assertTrue(block.startswith("1\n"))
                self.assertIn("Keychain", block)
                self.assertIn("rule 2", block)
                self.assertNotIn("ask Claude Code", block)
                for text in (block, risk["advice"]):
                    self.assertIn("Ask your administrator to remove the approval or move it to `permissions.ask`", text)
                    self.assertNotIn("Remove this rule", text)

    # Why: #1989
    def test_github_token_approval_names_the_risk_at_the_rule_without_its_arguments(self):
        for rule in ("Bash(gh auth token)", "Bash(gh auth token --user private-example)", "Bash(gh auth token:*)",
                     "Bash(gh auth *)", "Bash(gh:*)", "Bash(*)", "Bash"):
            with self.subTest(rule=rule):
                report = self.scan(settings("Bash(gh auth status)", rule, "Bash(echo gh auth token)",
                                            "Bash(gh auth tokens)", "Bash(gh api *)"))
                self.assertEqual([r["entry"] for r in report["risks"] if "gh auth token" in r["explanation"]],
                                 ["settings-1:permissions.allow.2"])
                for fmt in ("markdown", "json", "sarif"):
                    text = render(report, fmt)
                    self.assertIn("gh auth token", text)
                    self.assertIn("GitHub token", text)
                    self.assertNotIn("private-example", text)

    # Why: #1989
    def test_github_token_approval_respects_competing_rules_and_separate_snapshots(self):
        rule = "Bash(gh auth token)"
        for key in ("ask", "deny"):
            for block in (rule, "Bash(gh auth:*)", "Bash(gh *)", "Bash"):
                other = settings(**{key: [block]})
                self.assertNotIn("gh auth token", render(self.scan(settings(rule), other, managed={})))
                self.assertIn("gh auth token", render(self.scan(settings(rule), other)))
        managed = dict(settings(rule), allowManagedPermissionRulesOnly=True)
        report = self.scan(settings(rule), {}, managed=managed)
        self.assertEqual([r["entry"] for r in report["risks"] if "gh auth token" in r["explanation"]],
                         ["managed-policy-1:permissions.allow.1"])

    # Why: #1989
    def test_one_token_note_identifies_both_exact_and_overlapping_approvals(self):
        exact = "Bash(gh auth token)"
        for other in (exact, "Bash(gh *)"):
            report = self.scan(settings(exact, other))
            text = render(report)
            self.assertEqual(text.count("gh auth token"), 1)
            self.assertIn("Allow rules 1 and 2 cover `gh auth token`", text)
            self.assertCountEqual([r["entry"] for r in json.loads(render(report, "json"))["risks"]
                                   if "gh auth token" in r.get("credential_warning", "")],
                                  ["settings-1:permissions.allow.1", "settings-1:permissions.allow.2"])
            self.assertIn("gh auth token", render(self.scan(settings(exact))))

    # Why: #1989
    def test_managed_token_approval_directs_the_edit_to_the_administrator(self):
        report = self.scan(settings(), {}, managed=settings("Bash(gh auth token)"))
        risk, = [r for r in report["risks"] if r["entry"] == "managed-policy-1:permissions.allow.1"]
        for text in (risk["advice"], render(report), render(report, "json"), render(report, "sarif")):
            self.assertIn("Ask your administrator to remove the approval or move it to `permissions.ask`", text)
