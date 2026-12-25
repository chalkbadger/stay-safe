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

        for user_affected, project_affected in ((True, True), (True, False), (False, True), (False, False)):
            user["sandbox"]["network"] = {"httpProxyPort": None} if user_affected else {}
            project_settings["sandbox"]["network"] = {"socksProxyPort": None} if project_affected else {}
            user_path.write_text(json.dumps(user), encoding="utf-8")
            project_path.write_text(json.dumps(project_settings), encoding="utf-8")
            views = {output: run_home(home, "--agent", "claude", "--format", output, cwd=project,
                                      STAY_SAFE_TEST_NO_NETWORK="1") for output in ("markdown", "json", "sarif")}
            report = json.loads(views["json"].stdout)
            markdown = views["markdown"].stdout
            sarif = json.loads(views["sarif"].stdout)["runs"][0]["results"]
            exported = {(result["ruleId"], result["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]):
                        result["message"]["text"] for result in sarif}
            opening = markdown.split("## Claude Code finding 1", 1)[0]
            with self.subTest(user_affected=user_affected, project_affected=project_affected):
                self.assertEqual(markdown.count(NOTE), user_affected + project_affected)
                mode_opening = next(line for line in opening.splitlines() if "selects auto mode" in line)
                self.assertEqual(mode_opening.startswith("If Claude Code loads these settings, "), user_affected)
                if project_affected:
                    self.assertIn("If Claude Code loads these settings, the Bash sandbox is on", opening)
                    self.assertNotIn("The Bash sandbox is on", opening)
                    self.assertNotIn("turn the Bash sandbox on,", opening)
                else:
                    self.assertIn("The Bash sandbox is on", opening)
                if user_affected or project_affected:
                    self.assertEqual(views["markdown"].returncode, 2)
                else:
                    self.assertFalse(any("may ignore this entire settings file" in gap
                                         for gap in report["inspection_gaps"]))
                mode_findings = [finding for finding in report["risks"]
                                 if finding["entry"] == "settings-1:permissions.defaultMode"]
                self.assertTrue(mode_findings)
                for finding in mode_findings:
                    affected = user_affected or (project_affected and finding["rule"] in
                                                 {"unsandboxed_reads", "unsandboxed_processes",
                                                  "auto_mode_sandbox_hosts", "auto_mode_plugin_installs"})
                    self.assertEqual(NOTE in finding.get("state_note", ""), affected, finding["rule"])
                    self.assertEqual(NOTE in exported[(finding["rule"], finding["entry"])], affected, finding["rule"])
                independent = [finding for finding in report["risks"]
                               if "independent" in finding["entry"] or finding["rule"] == "project_checks_off_launch"]
                self.assertEqual(len(independent), 2)
                for finding in independent:
                    self.assertNotIn(NOTE, finding.get("state_note", ""))
            for rule, entry, affected in (
                ("environment_credentials", "settings-1:env", user_affected),
                ("configured_program", "plugin-1-mcp:mcpServers.db", user_affected),
                ("sandbox_fallback", "settings-2:sandbox.enabled", project_affected),
                ("configured_program", "settings-2:hooks", user_affected or project_affected),
            ):
                with self.subTest(user_affected=user_affected, project_affected=project_affected, rule=rule, entry=entry):
                    finding = self.assert_finding(report, rule, entry)
                    self.assertEqual(NOTE in finding.get("state_note", ""), affected)
                    if entry.endswith(":hooks"):
                        self.assertIn("Set `permissions.defaultMode` to `default` in `~/.claude/settings.json`.",
                                      finding["advice"])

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
        markdown = run_home(home, "--agent", "claude", "--config", str(path), cwd=project,
                            STAY_SAFE_TEST_NO_NETWORK="1").stdout
        self.assertIn("- Sandbox: off (Claude Code's default)", section(markdown, "Claude Code setup"))

    # Why: #1496
    def test_hook_finding_stays_visible_when_the_disabling_switch_may_not_load(self):
        home, project, _ = self.case("hook-switch", user={"enabledPlugins": {}})
        settings = {"permissions": {"defaultMode": "default"}, "disableAllHooks": True}
        user_path = home / ".claude" / "settings.json"
        project_path = project / ".claude" / "settings.json"
        project_path.parent.mkdir()
        project_path.write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [
            {"type": "command", "command": "offline-fixture-hook"}]}]}}), encoding="utf-8")
        for uncertain in (True, False):
            if uncertain:
                settings["sandbox"] = {"network": {"httpProxyPort": None}}
            else:
                del settings["sandbox"]
            user_path.write_text(json.dumps(settings), encoding="utf-8")
            result = run_home(home, "--agent", "claude", "--format", "json", cwd=project,
                              STAY_SAFE_TEST_NO_NETWORK="1")
            markdown = run_home(home, "--agent", "claude", cwd=project, STAY_SAFE_TEST_NO_NETWORK="1").stdout
            report = json.loads(result.stdout)
            setup = section(markdown, "Claude Code setup")
            with self.subTest(uncertain=uncertain):
                if uncertain:
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("`disableAllHooks`: configured on", setup)
                    self.assertNotIn("is turned off by disableAllHooks", setup)
                    finding = self.assert_finding(report, "configured_program", "settings-2:hooks")
                    self.assertIn(NOTE, finding["state_note"])
                    self.assertIn("the file setting disableAllHooks may not load", finding["state_note"])
                else:
                    self.assertNotIn(NOTE, markdown)
                    self.assertIn("is turned off by disableAllHooks", setup)
                    self.assert_no_finding(report, "configured_program")

    # Why: #1496
    def test_project_mcp_approval_is_qualified_when_the_approving_file_may_not_load(self):
        home, project, _ = self.case("mcp-approval", user={"enabledPlugins": {}})
        path = home / ".claude" / "settings.json"
        (project / ".mcp.json").write_text('{"mcpServers":{"srv":{"command":"offline-fixture-server"}}}',
                                           encoding="utf-8")
        for approval in (True, False):
            settings = {"permissions": {"defaultMode": "default"}, "sandbox": {"network": {"httpProxyPort": None}}}
            if approval:
                settings["enableAllProjectMcpServers"] = True
            path.write_text(json.dumps(settings), encoding="utf-8")
            result = run_home(home, "--agent", "claude", "--format", "json", cwd=project,
                              STAY_SAFE_TEST_NO_NETWORK="1")
            report = json.loads(result.stdout)
            markdown = run_home(home, "--agent", "claude", cwd=project, STAY_SAFE_TEST_NO_NETWORK="1").stdout
            setup = section(markdown, "Claude Code setup")
            with self.subTest(approval=approval):
                finding = self.assert_finding(report, "configured_program", "mcp-1:mcpServers.srv")
                self.assertEqual(NOTE in finding.get("state_note", ""), approval)
                status = "approved by enableAllProjectMcpServers" if approval else "asks first"
                self.assertTrue(any(status in line for line in finding["configured_evidence"]))
                if approval:
                    self.assertIn("configured approval by `enableAllProjectMcpServers`", setup)
                else:
                    self.assertIn("asks first", setup)
