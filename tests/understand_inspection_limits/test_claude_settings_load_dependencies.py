import json

from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import PluginHookCase
from tests.support import run_home, section


NOTE = "Claude Code may not load this settings file."


class SettingsLoadDependencyTests(PluginHookCase):
    # Why: #1496
    def test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired(self):
        hook = {"type": "command", "command": "offline-fixture-command"}
        user = {"permissions": {"defaultMode": "auto"}, "env": {"ANTHROPIC_API_KEY": "inert-fixture"},
                "sandbox": {"network": {"httpProxyPort": None}}}
        home, project, install = self.case("dependencies", user=user)
        user_path = home / ".claude" / "settings.json"
        user = json.loads(user_path.read_text(encoding="utf-8"))
        (install / ".mcp.json").write_text(
            '{"mcpServers":{"db":{"command":"offline-fixture-server"}}}', encoding="utf-8")
        (project / ".mcp.json").write_text(
            '{"mcpServers":{"independent":{"command":"offline-fixture-server"}}}', encoding="utf-8")
        project_path = project / ".claude" / "settings.json"
        project_path.parent.mkdir()
        project_settings = {"sandbox": {"enabled": True, "network": {"socksProxyPort": None},
                                        "filesystem": {"denyRead": ["~/.ssh"]}},
                            "hooks": {"PreToolUse": [{"hooks": [hook]}]}}
        (project / "Makefile").write_text("check:\n\tclaude --dangerously-skip-permissions -p fixture\n",
                                          encoding="utf-8")

        for broken in (True, False):
            if not broken:
                del user["sandbox"]["network"]["httpProxyPort"]
                del project_settings["sandbox"]["network"]["socksProxyPort"]
            user_path.write_text(json.dumps(user), encoding="utf-8")
            project_path.write_text(json.dumps(project_settings), encoding="utf-8")
            views = {output: run_home(home, "--agent", "claude", "--format", output, cwd=project,
                                      STAY_SAFE_TEST_NO_NETWORK="1") for output in ("markdown", "json")}
            report = json.loads(views["json"].stdout)
            markdown = views["markdown"].stdout
            opening = markdown.split("## Claude Code finding 1", 1)[0]
            with self.subTest(broken=broken, surface="shared note"):
                self.assertEqual(markdown.count(NOTE), 2 if broken else 0)
            with self.subTest(broken=broken, surface="opening"):
                if broken:
                    self.assertNotIn("The Bash sandbox is on", opening)
                    self.assertNotIn("turn the Bash sandbox on,", opening)
                    self.assertEqual(views["markdown"].returncode, 2)
                else:
                    self.assertFalse(any("may ignore this entire settings file" in gap
                                         for gap in report["inspection_gaps"]))
            for rule, entry in (("environment_credentials", "settings-1:env"),
                                ("configured_program", "plugin-1-mcp:mcpServers.db"),
                                ("sandbox_fallback", "settings-2:sandbox.enabled"),
                                ("configured_program", "settings-2:hooks")):
                with self.subTest(broken=broken, rule=rule, entry=entry):
                    finding = self.assert_finding(report, rule, entry)
                    self.assertEqual(NOTE in finding.get("state_note", ""), broken)
                    if entry.endswith(":hooks"):
                        self.assertIn("Set `permissions.defaultMode` to `default` in `~/.claude/settings.json`.",
                                      finding["advice"])
            with self.subTest(broken=broken, surface="mode and independent findings"):
                mode_findings = [finding for finding in report["risks"]
                                 if finding["entry"] == "settings-1:permissions.defaultMode"]
                self.assertTrue(mode_findings)
                for finding in mode_findings:
                    self.assertEqual(NOTE in finding.get("state_note", ""), broken)
                independent = [finding for finding in report["risks"]
                               if "independent" in finding["entry"] or finding["rule"] == "project_checks_off_launch"]
                self.assertEqual(len(independent), 2)
                for finding in independent:
                    self.assertNotIn(NOTE, finding.get("state_note", ""))

    # Why: #1496
    def test_default_only_sandbox_warning_stays_unqualified(self):
        home, project, _ = self.case("defaults")
        path = self.config('{"permissions":{},"sandbox":{"network":{"httpProxyPort":null}}}', "defaults.json")
        run = run_home(home, "--agent", "claude", "--format", "json", "--config", str(path), cwd=project,
                       STAY_SAFE_TEST_NO_NETWORK="1")
        report = json.loads(run.stdout)
        finding = self.assert_finding(report, "unsandboxed_processes", "settings-1:sandbox.enabled",
                                      configured_evidence=["false (default)"])
        self.assertNotIn("state_note", finding)
