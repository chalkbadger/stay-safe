import json
import re
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section


INCIDENT = "hook-2a578a"
WARNING = ("A Claude Desktop Code tab user reported that in auto mode a tool call ran without a prompt "
           "after a `PreToolUse` hook returned `ask`.")
MODE_EDIT = r"Set `(permissions\.defaultMode)` to `(default)` in ((?:`[^`]+`)(?: and `[^`]+`)?)\."
COMMAND = {"type": "command", "command": "uninstalled-test-hook"}
HTTP = {"type": "http", "url": "https://example.invalid/hook"}


def hook_settings(mode, *handlers, event="PreToolUse", **settings):
    return {"permissions": {"defaultMode": mode}, "hooks": {event: [{"hooks": [handler]} for handler in handlers]},
            **settings}


class AutoModeHookAsk(ConfigCase):
    def scan(self, *paths, output_format="markdown", home=None, cwd=None):
        return run_home(home or self.root, "--agent", "claude", "--format", output_format,
                        *(arg for path in paths for arg in ("--config", str(path))), cwd=cwd)

    def apply_mode_edit(self, report, files, expected):
        edits = re.findall(MODE_EDIT, report)
        self.assertEqual(len(edits), 1)
        self.assertNotIn("set `permissions.defaultMode` to `default` to stop requesting auto mode", report)
        self.assertNotIn("set `permissions.defaultMode` to the mode you want", report)
        (setting, value, locations), = edits
        labels = re.findall(r"`([^`]+)`", locations)
        self.assertEqual(labels, expected)
        group, key = setting.split(".")
        for label in labels:
            chosen = files[label]
            doc = json.loads(chosen.read_text(encoding="utf-8")) if chosen.exists() else {}
            doc.setdefault(group, {})[key] = value
            chosen.write_text(json.dumps(doc), encoding="utf-8")

    def assert_cleared(self, run, status=0):
        self.assertEqual(run.returncode, status, run.stderr)
        self.assertIn("can block or change a matching tool call", run.stdout)
        self.assertNotIn(INCIDENT, run.stdout)

    # Why: #1436
    def test_grouped_pretool_hooks_report_one_skipped_prompt_and_the_advised_edit_clears_it(self):
        active = self.config(json.dumps(hook_settings("auto", COMMAND, COMMAND, HTTP)), "active.json")
        separate = self.config(json.dumps(hook_settings("default", COMMAND)), "separate.json")
        run = self.scan(separate, active)
        finding = section(run.stdout, "Claude Code findings")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(finding.count(WARNING), 1, finding)
        self.assertRegex(finding, rf"\[{INCIDENT}\]\(https://github\.com/chalkbadger/stay-safe/blob/"
                                  rf"[0-9a-f]+/incidents/{INCIDENT}\.md\)")
        self.assertEqual(finding.count(f"[{INCIDENT}]("), 1)
        self.apply_mode_edit(run.stdout, {"<settings-1>": separate, "<settings-2>": active}, ["<settings-2>"])

        after = self.scan(separate, active)
        self.assert_cleared(after)
        for position in ("group 1, hook 1", "group 2, hook 1", "group 3, hook 1"):
            self.assertIn(position, section(after.stdout, "Claude Code findings"))
        self.assertIn("3 findings", after.stdout)

    # Why: #1436
    def test_auto_mode_hook_warning_and_source_are_in_json_and_sarif(self):
        path = self.config(json.dumps(hook_settings("auto", HTTP)), "settings.json")
        report = json.loads(self.scan(path, output_format="json").stdout)
        finding = self.assert_finding(report, "network_access", "settings-1:hooks.http")
        self.assertIn(WARNING, finding["explanation"])
        self.assertIn("Set `permissions.defaultMode` to `default` in `<settings-1>`.", finding["advice"])
        self.assertIn(INCIDENT, finding["incidents"])
        self.assertTrue(report["incident_links"][INCIDENT].endswith(f"/incidents/{INCIDENT}.md"))
        sarif = json.loads(self.scan(path, output_format="sarif").stdout)
        result, = (result for result in sarif["runs"][0]["results"] if result["ruleId"] == "network_access")
        self.assertIn(WARNING, result["message"]["text"])
        self.assertIn(INCIDENT, result["properties"]["incidents"])
        self.assertIn("Set `permissions.defaultMode` to `default` in `<settings-1>`.", result["message"]["text"])

    # Why: #1436
    def test_auto_mode_without_a_pretool_permission_decision_has_no_hook_ask_warning(self):
        cases = [
            (hook_settings("auto", {**COMMAND, "async": True}), "runs in the background"),
            (hook_settings("auto", {**COMMAND, "timeout": -1}), "has an invalid `timeout`"),
            (hook_settings("auto", {"type": "prompt", "prompt": "Inert test prompt"}), "can block the call or let it continue"),
            (hook_settings("auto", HTTP, allowedHttpHookUrls=[]), "blocked by `allowedHttpHookUrls`"),
            (hook_settings("auto", COMMAND, disableAllHooks=True), "turned off by disableAllHooks"),
            (hook_settings("auto", COMMAND, event="PermissionRequest"), "PermissionRequest"),
            ({"permissions": {"defaultMode": "auto", "ask": ["Bash(test-command)"]}}, "Rule 1 in permissions.ask was not checked"),
            (hook_settings("auto", COMMAND, disableAutoMode="disable"), "When it applies, sessions start in default mode instead of auto"),
        ]
        for settings, observation in cases:
            with self.subTest(observation=observation):
                path = self.config(json.dumps(settings), "settings.json")
                run = self.scan(path)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("## Claude Code setup", run.stdout)
                self.assertIn(observation, run.stdout)
                self.assertNotIn(INCIDENT, run.stdout)
        mode_only = self.config('{"permissions": {"defaultMode": "auto"}}', "auto.json")
        hook_only = self.config(json.dumps(hook_settings("default", COMMAND)), "hook.json")
        self.assert_cleared(self.scan(mode_only, hook_only), status=2)

        managed = claude.ManagedDocument("file", self.root / "managed-settings.json", {"allowManagedHooksOnly": True})
        path = self.config(json.dumps(hook_settings("auto", COMMAND)), "managed-user.json")
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[managed]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user settings"})
        output = render(report)
        self.assertIn("## Claude Code setup", output)
        self.assertIn("Blocked by `allowManagedHooksOnly`", output)
        self.assertNotIn(INCIDENT, output)

    # Why: #1436
    def test_project_hook_uses_the_applied_auto_mode_and_the_advised_edit_clears_it(self):
        home = agent_home(self.root, claude='{}')
        user = home / ".claude" / "settings.json"
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        user_label = "~/.claude/settings.json"
        project_label = ".claude/settings.json"
        cases = [
            ("auto", "default", [user_label]),
            (None, None, [user_label]),
            (None, "default", [user_label]),
            ("missing", None, [user_label]),
            ("default", "auto", [project_label]),
            (None, "auto", [user_label, project_label]),
            ("auto", "auto", [user_label, project_label]),
        ]
        for user_mode, project_mode, targets in cases:
            with self.subTest(user_mode=user_mode, project_mode=project_mode):
                if user_mode == "missing":
                    user.unlink()
                else:
                    permissions = {"permissions": {"defaultMode": user_mode}} if user_mode else {}
                    user.write_text(json.dumps(permissions), encoding="utf-8")
                content = hook_settings(project_mode, COMMAND)
                if project_mode is None:
                    del content["permissions"]
                settings.write_text(json.dumps(content), encoding="utf-8")
                run = self.scan(home=home, cwd=project)
                self.assertEqual(run.returncode, 2 if "auto" in (user_mode, project_mode) or user_mode == "missing"
                                 else 0, run.stderr)
                self.assertEqual(run.stdout.count(WARNING), 1)
                self.assertEqual(run.stdout.count(f"[{INCIDENT}]("), 1)
                self.apply_mode_edit(run.stdout, {user_label: user, project_label: settings}, targets)
                self.assert_cleared(self.scan(home=home, cwd=project))

    # Why: #1436
    def test_hook_in_a_selected_file_with_built_in_auto_loses_the_warning_after_the_advised_edit(self):
        path = self.config(json.dumps({"hooks": hook_settings("default", COMMAND)["hooks"]}), "settings.json")
        run = self.scan(path)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("built-in auto mode", run.stdout)
        self.assertEqual(run.stdout.count(WARNING), 1)
        self.apply_mode_edit(run.stdout, {"<settings-1>": path}, ["<settings-1>"])
        self.assert_cleared(self.scan(path))

    # Why: #1436
    def test_unread_local_settings_leave_the_hook_listed_without_the_auto_mode_warning(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "auto"}}')
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps(hook_settings("default", COMMAND)), encoding="utf-8")
        settings.with_name("settings.local.json").write_text("{}", encoding="utf-8")
        run = self.scan(home=home, cwd=project)
        self.assertIn("Stay-safe left the copy", run.stdout)
        self.assert_cleared(run, status=2)
