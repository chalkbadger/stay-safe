import html
import json
import re
import sys
from unittest.mock import patch

from stay_safe import claude, claude_report
from stay_safe.report import render
from tests.support import ConfigCase, run_home

RULE = "read_tool_env"
ON = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                  "allowUnsandboxedCommands": False, "failIfUnavailable": True}}
ENV = "Read(**/.env)"
SSH, AWS = "Read(~/.ssh/**)", "Read(~/.aws/**)"


def findings(report):
    return [risk for risk in report["risks"] if risk["rule"] == RULE]


class ReadToolEnv(ConfigCase):
    def scan(self, *settings, managed=None):
        paths = [self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(settings)]
        if managed is None:
            return claude_report.inspect(paths)
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed)
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return claude_report.inspect(paths, discovered=True, scopes=["user", "project"],
                                         discovered_files={"settings-1": "user", "settings-2": "project"})

    # Why: #1810
    def test_bash_blocks_leave_read_open_in_each_format(self):
        report = self.scan({"sandbox": {**ON["sandbox"], "filesystem": {"denyRead": ["~", "**/.env"]}}})
        risk, = findings(report)
        self.assertEqual(risk["incidents"], ["I9"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                if output == "html":
                    text = html.unescape(re.sub("<[^>]*>", "", text))
                if output == "sarif":
                    text, = [r["message"]["text"] for r in json.loads(text)["runs"][0]["results"]
                             if r["ruleId"] == RULE]
                text = " ".join(text.replace("`", "").split())
                for words in ("Claude's Read tool can open .env without asking.",
                              "The Bash sandbox and .gitignore don't block it in the working folder.",
                              f"In project settings, add {ENV} to permissions.deny.",
                              f"If starting in your home folder, add {SSH} and {AWS}."):
                    self.assertIn(words, text)

    # Why: #1810
    def test_only_missing_home_denies_are_suggested(self):
        for deny, missing in (([], [SSH, AWS]), ([SSH], [AWS]), ([AWS], [SSH]), ([SSH, AWS], []), (["Read(~/**)"], [])):
            settings = dict(ON, permissions={"deny": deny})
            report = self.scan(settings)
            proposed = report["grouped_changes"]["paste"]["settings"].get("permissions", {}).get("deny", [])
            if missing:
                self.assertEqual(proposed, missing)
            advice = findings(report)[0]["advice"]
            self.assertIn(ENV, advice)
            self.assertIn("project", advice)
            self.assertNotIn("home folder", advice)
            self.assertNotIn(SSH, advice)
            self.assertNotIn(AWS, advice)
            settings["sandbox"] = {**ON["sandbox"], "filesystem": {"disabled": True}}
            risk, = findings(self.scan(settings))
            self.assertIn(ENV, risk["advice"])
            self.assertIn("project", risk["advice"])
            self.assertEqual([rule for rule in (SSH, AWS) if rule in risk["advice"]], missing)

    # Why: #1810
    def test_covering_asks_or_denies_clear_only_their_selected_file(self):
        for key in ("ask", "deny"):
            for rule in ("Read", ENV, "Read(.env)", "Read(./**/.env)", "Read(//**/.env)"):
                with self.subTest(key=key, rule=rule):
                    report = self.scan(dict(ON, permissions={key: [rule]}),
                                       dict(ON, permissions={key: ["Read(./.env)"]}),
                                       {"sandbox": {"enabled": False}}, {})
                    self.assertEqual([r["entry"] for r in findings(report)], ["settings-2:sandbox.enabled"])

    # Why: #1810
    def test_applicable_rules_across_files_and_managed_only_fix(self):
        lock = {"allowManagedPermissionRulesOnly": True}
        for key in ("ask", "deny"):
            covered = {"permissions": {key: [ENV]}}
            for files in ((ON, covered, {}), (covered, ON, {}), (ON, {}, {**lock, **covered})):
                self.assertEqual(findings(self.scan(*files[:2], managed=files[2])), [])
            risk, = findings(self.scan(ON, covered, managed={**lock, "permissions": {"deny": [SSH]}}))
            self.assertIn("administrator", risk["advice"])
            self.assertIn(ENV, risk["advice"])
            self.assertIn(AWS, risk["advice"])
            self.assertNotIn(SSH, risk["advice"])

    # Why: #1810
    def test_unread_settings_qualify_the_finding_and_instructions_take_priority(self):
        project = self.root / "project"
        for folder in (self.root, project):
            (folder / ".claude").mkdir(parents=True)
        self.config(json.dumps(ON), ".claude/settings.json")
        self.config("{", "project/.claude/settings.json")
        for instruction in (False, True):
            if instruction:
                self.config("Never read .env files.", "project/CLAUDE.md")
            run = run_home(self.root, "--agent", "claude", "--format", "json", cwd=project)
            self.assertEqual(run.returncode, 2, run.stderr)
            report = json.loads(run.stdout)
            risk, = [r for r in report["risks"] if r["rule"] in (RULE, "unenforced_env_instruction")]
            self.assertEqual(risk["rule"], "unenforced_env_instruction" if instruction else RULE)
            self.assertIn(".claude/settings.json", risk["explanation"])
            self.assertIn("didn't read", risk["explanation"])

    # Why: #1810
    def test_later_exception_reopens_env_until_a_covering_rule_follows(self):
        exception = "Read(!**/.env)"
        for key in ("deny", "ask"):
            with self.subTest(key=key):
                report = self.scan(dict(ON, permissions={key: [ENV, exception]}),
                                   dict(ON, permissions={key: [exception, ENV]}))
                self.assertEqual([r["entry"] for r in findings(report)], ["settings-1:sandbox.enabled"])

    # Why: #1810
    def test_project_sandbox_switch_overrides_user_in_both_directions(self):
        off = {"sandbox": {"enabled": False}}
        self.assertEqual(findings(self.scan({}, {}, managed={})), [])
        self.assertEqual(findings(self.scan(ON, {"sandbox": {"enabled": "invalid"}}, managed={})), [])
        self.assertEqual(findings(self.scan(ON, off, managed={})), [])
        risk, = findings(self.scan(off, ON, managed={}))
        self.assertEqual(risk["entry"], "settings-2:sandbox.enabled")
        self.assertIn("without asking", risk["title"])

    # Why: #1810
    def test_unrecognized_env_rules_qualify_only_their_snapshot(self):
        unsure = "Stay-safe couldn't confirm whether a Read rule covers .env files."
        certain = "Claude's Read tool can open .env without asking."
        for key in ("deny", "ask"):
            control, = findings(self.scan(dict(ON, permissions={key: ["Read(./docs/**)"]})))
            self.assertEqual(control["title"].replace("`", ""), certain)
            for pattern in ("*.env", ".env*", "**/.env*", "private-marker/.env", "**", "*", "./**", "~/**"):
                with self.subTest(key=key, pattern=pattern):
                    settings = dict(ON, permissions={"defaultMode": "default", key: [f"Read({pattern})"]})
                    report = self.scan(settings)
                    risk, = findings(report)
                    self.assertIn(ENV, risk["advice"])
                    for output in ("markdown", "plain", "html", "json", "sarif"):
                        text = render(report, output)
                        if output == "html":
                            text = html.unescape(re.sub("<[^>]*>", "", text))
                        text = " ".join(text.replace("`", "").split())
                        self.assertIn(unsure, text)
                        self.assertNotIn(certain, text)
                        self.assertNotIn("private-marker", text)
                    first, second = findings(self.scan(settings, dict(ON, permissions={key: [SSH]})))
                    self.assertEqual(first["title"].replace("`", ""), unsure)
                    self.assertEqual(second["title"].replace("`", ""), certain)
                    settings["permissions"][key].append(ENV)
                    self.assertEqual(findings(self.scan(settings)), [])
