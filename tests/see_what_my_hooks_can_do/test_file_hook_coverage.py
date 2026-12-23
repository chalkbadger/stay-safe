import json

from tests.see_what_my_hooks_can_do.test_monitor_hook_coverage import HOOK, HTTP_HOOK, PluginHookCase, hooks
from tests.support import run_home, section


LIMIT = "This hook doesn't see files written by Bash commands."
MARKER = "Bash writes outside hook coverage"
STRICT = {"enabled": True, "allowUnsandboxedCommands": False, "filesystem": {"denyWrite": ["./specs"]}}


class FileHookCoverage(PluginHookCase):
    def selected(self, matcher, handler=HOOK, event="PreToolUse", fmt="json", **settings):
        path = self.config(json.dumps({"hooks": hooks(matcher, handler, event), **settings}), "settings.json")
        return self.report(path, fmt=fmt)

    def report(self, *paths, fmt="json"):
        args = [arg for path in paths for arg in ("--config", str(path))]
        run = run_home(self.root, "--agent", "claude", *args, "--format", fmt)
        self.assertIn(run.returncode, (0, 2), run.stderr or run.stdout)
        return run.stdout if fmt == "markdown" else json.loads(run.stdout)

    def hook_finding(self, report, rule="configured_program"):
        finding, = (risk for risk in report["risks"] if risk["rule"] == rule)
        return finding

    # Why: #953
    def test_hook_279b84_warning_and_sandbox_advice_appear_on_the_hook_in_every_report(self):
        for matcher, handler, rule in (
            ("Edit|Write|NotebookEdit|Skill", HOOK, "configured_program"),
            ("*", {**HTTP_HOOK, "if": "Edit(specs/**)"}, "network_access"),
        ):
            with self.subTest(rule=rule):
                markdown = section(self.selected(matcher, handler, fmt="markdown"), "Claude Code findings")
                finding = self.hook_finding(self.selected(matcher, handler), rule)
                item, = (item for item in self.selected(matcher, handler, fmt="sarif")["runs"][0]["results"]
                         if item["ruleId"] == rule)
                for detail in (markdown, finding["explanation"], item["message"]["text"]):
                    self.assertEqual(detail.count(LIMIT), 1, detail)
                for snippet in ("Add `./<folder>` to `sandbox.filesystem.denyWrite` in the project's "
                                "`.claude/settings.json`", "`sandbox.enabled` to `true`",
                                "`sandbox.allowUnsandboxedCommands` to `false`"):
                    self.assertIn(snippet, markdown)
                self.assertIn(MARKER, " ".join(finding["configured_evidence"]))
                self.assertIn(MARKER, section(self.selected(matcher, handler, fmt="markdown"), "Claude Code setup"))

    # Why: #953
    def test_warning_tracks_which_calls_reach_each_deciding_pre_tool_hook(self):
        cases = (
            ("Edit", HOOK, "PreToolUse", True),
            ("Write", HOOK, "PreToolUse", True),
            ("MultiEdit", HOOK, "PreToolUse", True),
            ("NotebookEdit", HOOK, "PreToolUse", True),
            ("^(Edit|Write)$", HTTP_HOOK, "PreToolUse", True),
            ("Bash|Write", {**HOOK, "if": "Write(specs/**)"}, "PreToolUse", True),
            ("Edit|Write|Bash", HOOK, "PreToolUse", False),
            ("Edit|Write", {**HOOK, "if": "Bash"}, "PreToolUse", False),
            ("Edit", {**HOOK, "if": "Write"}, "PreToolUse", False),
            ("*", HOOK, "PreToolUse", False),
            (None, HOOK, "PreToolUse", False),
            ("Read", HOOK, "PreToolUse", False),
            ("Edit", {**HOOK, "async": True}, "PreToolUse", False),
            ("Edit", HOOK, "PostToolUse", False),
        )
        for matcher, handler, event, warned in cases:
            with self.subTest(matcher=matcher, handler=handler, event=event):
                rule = "network_access" if handler["type"] == "http" else "configured_program"
                finding = self.hook_finding(self.selected(matcher, handler, event), rule)
                self.assertEqual(LIMIT in finding["explanation"], warned, finding)

    # Why: #953
    def test_another_bash_hook_does_not_clear_the_file_hooks_warning(self):
        settings = {"permissions": {"defaultMode": "default"},
                    "hooks": {"PreToolUse": hooks("Edit")["PreToolUse"] + hooks("*")["PreToolUse"]}}
        path = self.config(json.dumps(settings), "settings.json")
        finding = self.hook_finding(self.report(path))
        self.assertEqual(finding["explanation"].count(LIMIT), 1, finding)

    # Why: #953
    def test_only_a_configured_deny_write_with_the_sandbox_enforced_clears_the_warning(self):
        cases = (
            (STRICT, False),
            ({**STRICT, "enabled": False}, True),
            ({**STRICT, "allowUnsandboxedCommands": True}, True),
            ({"enabled": True, "filesystem": STRICT["filesystem"]}, True),
            ({**STRICT, "filesystem": {**STRICT["filesystem"], "disabled": True}}, True),
            ({**STRICT, "filesystem": {"denyWrite": []}}, True),
            ({**STRICT, "filesystem": {"denyWrite": [" "]}}, True),
        )
        for sandbox, warned in cases:
            with self.subTest(sandbox=sandbox):
                report = self.selected("Edit", sandbox=sandbox)
                finding = self.hook_finding(report)
                self.assertEqual(LIMIT in finding["explanation"], warned, finding)
                self.assertEqual(MARKER in " ".join(finding["configured_evidence"]), warned, finding)
        for sandbox, advice in (
            ({"enabled": True, "filesystem": STRICT["filesystem"]},
             "Set `sandbox.allowUnsandboxedCommands` to `false`."),
            ({**STRICT, "filesystem": {**STRICT["filesystem"], "disabled": True}},
             "Remove `sandbox.filesystem.disabled`, which turns off the sandbox's file limits."),
        ):
            with self.subTest(advice=advice):
                markdown = section(self.selected("Edit", fmt="markdown", sandbox=sandbox), "Claude Code findings")
                self.assertIn(f"{LIMIT} {advice}", markdown)

    # Why: #953
    def test_discovery_combines_sandbox_settings_while_selected_files_keep_separate_snapshots(self):
        home, folder, _ = self.case("coverage", user={"enabledPlugins": {}, "hooks": hooks("Edit"),
                                                     "sandbox": {"enabled": True, "allowUnsandboxedCommands": False}})
        project = folder / ".claude"
        project.mkdir()
        project_file = project / "settings.json"
        project_file.write_text(json.dumps({"sandbox": {"filesystem": STRICT["filesystem"]}}), encoding="utf-8")
        user_file = home / ".claude" / "settings.json"
        discovered, report, _ = self.scan(home, folder)
        self.assertIn(discovered.returncode, (0, 2), discovered.stderr)
        self.assertNotIn(LIMIT, self.hook_finding(report)["explanation"])
        selected = self.hook_finding(self.report(user_file, project_file))
        self.assertIn(LIMIT, selected["explanation"])
        project_file.write_text("{}", encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        self.assertIn(LIMIT, self.hook_finding(report)["explanation"])
