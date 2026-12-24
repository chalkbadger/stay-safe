import json

from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import PluginHookCase
from tests.support import agent_home, run_home, section


HOOK = {"type": "command", "command": "guard-command"}
HTTP_HOOK = {"type": "http", "url": "https://hooks.example/guard"}
LIMIT = "Claude Code ignores this hook's changes and approvals for `Monitor` commands"
CHANGE_MATCHER = "Include `Monitor` in the matcher"
CHANGE_IF = "a second handler with a `Monitor(...)` `if` rule beside the existing Bash handler"
DENY = "add `Monitor` to `permissions.deny`"


def hooks(matcher, handler=HOOK, event="PreToolUse"):
    group = {"hooks": [handler]}
    if matcher is not None:
        group["matcher"] = matcher
    return {event: [group]}


class MonitorHookCoverage(PluginHookCase):
    def selected(self, matcher, permissions, handler=HOOK, event="PreToolUse", **settings):
        return self.config(json.dumps({"hooks": hooks(matcher, handler, event), "permissions": permissions,
                                       **settings}), "settings.json")

    # Why: #1260
    def test_monitor_notes_only_describe_working_hooks_in_auto_mode(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        script = home / "cover.sh"
        (home / "bash.sh").touch()
        for matcher, present, notes in (("Bash", False, (False, True)),
                                        ("Bash|Monitor", False, (False, True)),
                                        ("Bash|Monitor", True, (False, False))):
            with self.subTest(matcher=matcher, present=present):
                if present:
                    script.touch()
                groups = [{"matcher": name, "hooks": [{**HOOK, "command": command}]}
                          for name, command in ((matcher, "~/cover.sh"), ("Bash", "~/bash.sh"))]
                path.write_text(json.dumps({"permissions": {"defaultMode": "auto"},
                                            "hooks": {"PreToolUse": groups}}), encoding="utf-8")
                result = run_home(home, "--agent", "claude", "--format", "json",
                                  USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(result.returncode, 2, result.stderr)
                finding, = [item for item in json.loads(result.stdout)["risks"]
                            if item["rule"] == "configured_program"]
                first, second = finding["configured_evidence"][1:]
                for group, evidence, warned in zip((1, 2), (first, second), notes):
                    with self.subTest(group=group):
                        self.assertTrue(evidence.startswith(f"PreToolUse: matcher group {group}, hook 1"), evidence)
                        self.assertEqual("Monitor changes and approvals ignored" in evidence, warned, evidence)
                if not present:
                    self.assertEqual(first, "PreToolUse: matcher group 1, hook 1")

    # Why: #848
    def test_matcher_limit_and_permission_appear_on_the_hook_in_every_report(self):
        for handler, rule in ((HOOK, "configured_program"), (HTTP_HOOK, "network_access")):
            with self.subTest(rule):
                path = self.selected("Bash", {"allow": ["Bash", "Monitor"], "defaultMode": "default"}, handler)
                reports = {}
                for fmt in ("markdown", "json", "sarif"):
                    run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", fmt)
                    self.assertIn(run.returncode, (0, 2), run.stderr)
                    reports[fmt] = run.stdout
                markdown = section(reports["markdown"], "Claude Code findings")
                risk, = [item for item in json.loads(reports["json"])["risks"] if item["rule"] == rule]
                sarif, = [item for item in json.loads(reports["sarif"])["runs"][0]["results"]
                          if item["ruleId"] == rule]
                for finding in (markdown, risk["explanation"], sarif["message"]["text"]):
                    self.assertEqual(finding.count(LIMIT), 1, finding)
                    self.assertIn("matcher includes `Bash`", finding)
                    self.assertIn("allow rule", finding)
                    self.assertIn("can still deny them", finding)
                    self.assertIn("runs without the hook's sandbox wrapping", finding)
                self.assertIn(CHANGE_MATCHER, markdown)
                self.assertIn(DENY, markdown)
                self.assertIn("Monitor", " ".join(risk["configured_evidence"]))

    # Why: #848
    def test_bash_matchers_and_bash_if_rules_limit_rewriting_in_different_ways(self):
        cases = ((("^Bash$", "Bash.*", "Bash, PowerShell", "ash.*"), HOOK, CHANGE_MATCHER),
                 (("Bash|Monitor", ".*", None), {**HOOK, "if": "Bash(printf *)"}, CHANGE_IF),
                 (("Bash",), {**HOOK, "if": "Bash"}, CHANGE_MATCHER))
        for matchers, handler, fix in cases:
            for matcher in matchers:
                with self.subTest(matcher=matcher, handler=handler):
                    path = self.selected(matcher, {"allow": ["Bash(printf *)"]}, handler)
                    result = run_home(self.root, "--agent", "claude", "--config", str(path))
                    self.assertIn(LIMIT, result.stdout)
                    self.assertIn(fix, result.stdout)
                    if "if" in handler:
                        self.assertIn(CHANGE_IF, result.stdout)

    # Why: #848
    def test_other_matchers_hooks_and_permissions_keep_their_original_findings(self):
        cases = ((matcher, HOOK, "PreToolUse", {"allow": ["Monitor"]}, {})
                 for matcher in ("Bash|Monitor", "Bash, Monitor", ".*", None, "*", "[Bash", "PowerShell", "Bashful"))
        extra = (("Bash", {**HOOK, "if": "Monitor(printf *)"}, "PreToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash|Monitor", {**HOOK, "if": "Monitor(printf *)"}, "PreToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash", HOOK, "PostToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash", {**HOOK, "async": True}, "PreToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash", {"type": "prompt", "prompt": "Check"}, "PreToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash", {"type": "agent", "prompt": "Check"}, "PreToolUse", {"allow": ["Monitor"]}, {}),
                 ("Bash", HOOK, "PreToolUse", {"allow": ["Monitor"]}, {"disableAllHooks": True}),
                 ("Bash", HOOK, "PreToolUse", {"defaultMode": "default", "allow": ["Read"]}, {}),
                 ("Bash", HOOK, "PreToolUse", {"allow": ["Bash"], "ask": ["Bash"]}, {}),
                 ("Bash", HOOK, "PreToolUse", {"allow": ["Bash"], "deny": ["Monitor"]}, {}))
        for matcher, handler, event, permissions, settings in (*cases, *extra):
            with self.subTest(matcher=matcher, handler=handler, event=event, permissions=permissions, **settings):
                path = self.selected(matcher, permissions, handler, event, **settings)
                result = run_home(self.root, "--agent", "claude", "--config", str(path))
                self.assertIn(result.returncode, (0, 2), result.stderr)
                self.assertNotIn(LIMIT, result.stdout)

    # Why: #848
    def test_an_allow_rule_or_mode_can_trigger_the_note_in_its_own_snapshot(self):
        for permissions, reason in (({"allow": ["Monitor"]}, "`Monitor` allow rule"),
                                    ({"allow": ["Bash"]}, "`Bash` allow rule"),
                                    ({}, "built-in auto mode"),
                                    ({"defaultMode": "auto"}, "auto mode"),
                                    ({"defaultMode": "bypassPermissions"}, "bypass mode")):
            with self.subTest(permissions=permissions):
                path = self.selected("Bash", permissions)
                result = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", "json")
                report = json.loads(result.stdout)
                finding, = [item for item in report["risks"] if item["rule"] == "configured_program"]
                self.assertIn(LIMIT, finding["explanation"])
                self.assertIn(reason, finding["explanation"])
                if reason == "bypass mode":
                    self.assertIn("commands_without_prompts", {item["rule"] for item in report["risks"]})

    # Why: #848
    def test_the_note_clears_when_another_handler_in_the_file_can_rewrite_monitor_calls(self):
        bash = {**HOOK, "if": "Bash(git *)"}
        monitor = {**HOOK, "if": "Monitor(git *)"}
        cases = (
            ([{"matcher": "Bash|Monitor", "hooks": [bash, monitor]}], False),
            ([{"matcher": "Bash", "hooks": [bash]}, {"matcher": "Monitor", "hooks": [monitor]}], False),
            ([{"matcher": "Bash", "hooks": [bash]}, {"matcher": "Monitor", "hooks": [HTTP_HOOK]}], False),
            ([{"matcher": "Bash|Monitor", "hooks": [bash, {**monitor, "async": True}]}], True),
            ([{"matcher": "Bash|Monitor", "hooks": [bash, {**monitor, "if": "Read"}]}], True),
        )
        for groups, warned in cases:
            with self.subTest(groups=groups):
                path = self.config(json.dumps({"permissions": {"allow": ["Bash"]},
                                               "hooks": {"PreToolUse": groups}}), "settings.json")
                result = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", "json")
                report = json.loads(result.stdout)
                finding, = [item for item in report["risks"] if item["rule"] == "configured_program"]
                self.assertEqual(LIMIT in finding["explanation"], warned, finding)
                self.assertEqual("Monitor changes and approvals ignored" in " ".join(finding["configured_evidence"]),
                                 warned, finding)

    # Why: #848
    def test_monitor_coverage_combines_discovered_settings_and_keeps_selected_files_separate(self):
        settings = {"permissions": {"allow": ["Bash"]}, "hooks": hooks("Bash")}
        home, folder, _ = self.case("coverage", user={"enabledPlugins": {}, **settings})
        project = folder / ".claude"
        project.mkdir()
        user_file = home / ".claude" / "settings.json"
        project_file = project / "settings.json"
        project_file.write_text(json.dumps({"hooks": hooks("Monitor", HTTP_HOOK)}), encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        finding, = [item for item in report["risks"] if item["rule"] == "configured_program"]
        self.assertNotIn(LIMIT, finding["explanation"])
        selected = run_home(home, "--agent", "claude", "--config", str(user_file), "--config", str(project_file),
                            "--format", "json", cwd=folder)
        finding, = [item for item in json.loads(selected.stdout)["risks"] if item["rule"] == "configured_program"]
        self.assertIn(LIMIT, finding["explanation"])

    # Why: #848
    def test_selected_files_do_not_share_permissions_but_discovered_hooks_do(self):
        path = self.selected("Bash", {"defaultMode": "default"})
        rules = self.config(json.dumps({"permissions": {"allow": ["Monitor"]}}), "rules.json")
        selected = run_home(self.root, "--agent", "claude", "--config", str(path), "--config", str(rules))
        self.assertIn(selected.returncode, (0, 2), selected.stderr)
        self.assertNotIn(LIMIT, selected.stdout)
        home, folder, _ = self.case("mixed", hooks={"hooks": hooks("Bash")},
                                    user={"permissions": {"allow": ["Monitor"]}, "hooks": hooks("Bash")})
        project = folder / ".claude"
        project.mkdir()
        (project / "settings.json").write_text(json.dumps({"hooks": hooks("Bash")}), encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        entries = ("settings-1:hooks", "settings-2:hooks", "plugin-1:hooks")
        self.assertCountEqual([finding["entry"] for finding in self.findings_for_rule(report, "configured_program")],
                              entries)
        for entry in entries:
            finding = self.assert_finding(report, "configured_program", entry)
            self.assertIn(LIMIT, finding["explanation"])

        user_settings = home / ".claude" / "settings.json"
        settings = json.loads(user_settings.read_text(encoding="utf-8"))
        settings.pop("permissions")
        user_settings.write_text(json.dumps(settings), encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        findings = self.findings_for_rule(report, "configured_program")
        self.assertEqual(len(findings), 3)
        for finding in findings:
            self.assertIn(LIMIT, finding["explanation"])
            self.assertIn("built-in auto mode", finding["explanation"])
