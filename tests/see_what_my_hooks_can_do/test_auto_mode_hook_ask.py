import json
import re

from tests.support import ConfigCase, agent_home, run_home, section


INCIDENT = "hook-2a578a"
WARNING = ("A Claude Desktop Code tab user reported that in auto mode a tool call ran without a prompt "
           "after a `PreToolUse` hook returned `ask`.")
COMMAND = {"type": "command", "command": "uninstalled-test-hook"}
HTTP = {"type": "http", "url": "https://example.invalid/hook"}


def hook_settings(mode, *handlers, event="PreToolUse", **settings):
    return {"permissions": {"defaultMode": mode}, "hooks": {event: [{"hooks": [handler]} for handler in handlers]},
            **settings}


class AutoModeHookAsk(ConfigCase):
    def scan(self, *paths, output_format="markdown", home=None, cwd=None):
        return run_home(home or self.root, "--agent", "claude", "--format", output_format,
                        *(arg for path in paths for arg in ("--config", str(path))), cwd=cwd)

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
        advice = re.findall(r"Set `(permissions\.defaultMode)` to `(default)` in `<([^>]+)>`\.", finding)
        self.assertEqual(advice, [("permissions.defaultMode", "default", "settings-2")])
        setting, value, source = advice[0]
        chosen = {"settings-1": separate, "settings-2": active}[source]
        doc = json.loads(chosen.read_text(encoding="utf-8"))
        group, key = setting.split(".")
        doc[group][key] = value
        chosen.write_text(json.dumps(doc), encoding="utf-8")

        after = self.scan(separate, active)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertNotIn(WARNING, after.stdout)
        self.assertNotIn(INCIDENT, after.stdout)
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

    # Why: #1436
    def test_auto_mode_without_a_pretool_permission_decision_has_no_hook_ask_warning(self):
        cases = [
            hook_settings("auto", {**COMMAND, "async": True}),
            hook_settings("auto", {**COMMAND, "timeout": -1}),
            hook_settings("auto", {"type": "prompt", "prompt": "Inert test prompt"}),
            hook_settings("auto", HTTP, allowedHttpHookUrls=[]),
            hook_settings("auto", COMMAND, disableAllHooks=True),
            hook_settings("auto", COMMAND, event="PermissionRequest"),
            {"permissions": {"defaultMode": "auto", "ask": ["Bash(test-command)"]}},
        ]
        for settings in cases:
            with self.subTest(settings=settings):
                path = self.config(json.dumps(settings), "settings.json")
                self.assertNotIn(INCIDENT, self.scan(path).stdout)
        mode_only = self.config('{"permissions": {"defaultMode": "auto"}}', "auto.json")
        hook_only = self.config(json.dumps(hook_settings("default", COMMAND)), "hook.json")
        self.assertNotIn(INCIDENT, self.scan(mode_only, hook_only).stdout)

    # Why: #1436
    def test_project_hook_inherits_user_auto_mode_and_the_edit_names_user_settings(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "auto"}}')
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps(hook_settings("default", COMMAND)), encoding="utf-8")
        run = self.scan(home=home, cwd=project)
        finding = section(run.stdout, "Claude Code findings")
        self.assertIn(WARNING, finding)
        self.assertIn("Set `permissions.defaultMode` to `default` in `~/.claude/settings.json`.", finding)

        (home / ".claude" / "settings.json").write_text('{"permissions": {"defaultMode": "default"}}', encoding="utf-8")
        settings.write_text(json.dumps(hook_settings("auto", COMMAND)), encoding="utf-8")
        after = self.scan(home=home, cwd=project)
        self.assertNotIn(INCIDENT, after.stdout)
        self.assertIn("can block or change a matching tool call", after.stdout)
