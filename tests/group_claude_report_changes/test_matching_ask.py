from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from stay_safe import claude, claude_startup, cli
from tests.fix_support import FixCase
from tests.support import ROOT


PYTHON = "Bash(python3 *)"
PAIR = {"defaultMode": "default", "allow": [PYTHON], "ask": [PYTHON]}
HOOK = {"PermissionRequest": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "example-check"}]}]}


class MatchingAsk(FixCase):
    def scan(self, *args):
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()):
            code = cli.main(["--agent", "claude", "--format", "json", *map(str, args)])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 2 if report["inspection_gaps"] else 0)
        return report

    def check_pair(self, covered, *args, source="settings-1"):
        report = self.scan(*args)
        self.assertEqual([r["entry"] for r in self.findings_for_rule(report, "saved_approval")],
                         [] if covered else [source + ":permissions.allow.1"])
        self.assertEqual(any("Rule 1 in permissions.ask" in gap for gap in report["inspection_gaps"]), not covered)

    # Why: #1973
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_project_python_fix_clears_only_the_used_rule_gap(self):
        for program in (".venv/bin/python", "./venv/bin/python3", "venv/Scripts/python.exe"):
            rule = f"Bash({program} *)"
            self.write(self.settings, rule)
            code, text = self.command("yes\n")
            self.assertEqual(json.loads(self.settings.read_text())["permissions"]["ask"], [rule])
            with self.subTest(program=program, stage="fix"):
                self.assertIn("Now:    0 of those 1", text)
                self.assertNotIn("Not checked:", text)
                self.assertEqual(code, 0)
            with self.subTest(program=program, stage="rescan"):
                report = self.scan()
                grant, = self.findings_for_rule(report, "saved_approval")
                self.assertEqual(grant["decision"], "You decide.")
                self.assertEqual(report["inspection_gaps"], [])
                self.assertNotIn("Run any code", self.command(args=[])[1])
            for key in ("ask", "deny"):
                with self.subTest(program=program, key=key):
                    other = "Bash(./venv/Scripts/python *)"
                    self.settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule],
                                                                          key: [rule, other]}}))
                    report = self.scan()
                    self.assertEqual(report["inspection_gaps"], [f"settings-1: Rule 2 in permissions.{key} was not checked."])
                    grant, = self.findings_for_rule(report, "saved_approval")
                    self.assertEqual(grant["decision"], "You decide." if key == "ask" else "Blocked.")
                    self.assertNotIn("Run any code", self.command(args=[])[1])
            with self.subTest(program=program, stage="deny takes precedence"):
                self.settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule],
                                                                      "ask": [rule], "deny": [rule]}}))
                self.assertEqual(self.scan()["inspection_gaps"], ["settings-1: Rule 1 in permissions.ask was not checked."])

    # Why: #1859
    def test_equal_prefixes_clear_only_their_warning_and_gap(self):
        for mode in ("default", "manual", "acceptEdits", "plan", "auto", "bypassPermissions"):
            with self.subTest(mode=mode):
                self.settings.write_text(json.dumps({"permissions": {**PAIR, "defaultMode": mode}}))
                self.check_pair(True)
        self.write(self.settings, PYTHON, "Bash(other *)", ask=["Bash(python3:*)", "Bash(other *)"])
        report = self.scan()
        self.assertEqual([r["entry"] for r in self.findings_for_rule(report, "saved_approval")],
                         ["settings-1:permissions.allow.2"])
        self.assertEqual(report["inspection_gaps"], ["settings-1: Rule 2 in permissions.ask was not checked."])
        self.settings.write_text(json.dumps({"permissions": {**PAIR, "deny": ["Bash(python3:*)"]}}))
        self.check_pair(False)
        for different in ("Bash(python3 -m *)", "Bash(python*)", "Bash(env python3 *)"):
            self.write(self.settings, PYTHON, ask=[different])
            self.check_pair(False)

    # Why: #1859
    def test_discovered_files_share_asks_but_selected_and_private_files_do_not(self):
        self.write(self.shared, ask=["Bash(python3:*)"])
        self.check_pair(True)
        self.check_pair(False, "--config", self.settings, "--config", self.shared)
        self.shared.replace(self.local)
        private = self.scan()
        self.assertEqual([r["entry"] for r in self.findings_for_rule(private, "saved_approval")],
                         ["settings-1:permissions.allow.1"])
        self.assertIn("settings.local.json", str(private["inspection_gaps"]))
        self.assertNotIn("permissions.ask", str(private["inspection_gaps"]))
        self.write(self.settings, PYTHON, ask=[PYTHON])
        self.check_pair(True, "--config", self.settings)

    # Why: #1859
    def test_launch_and_policy_exclusions_keep_the_approval(self):
        self.write(self.settings, ask=[PYTHON])
        self.write(self.shared, PYTHON)
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"allowManagedPermissionRulesOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            self.check_pair(False, source="settings-2")
            self.write(self.settings, ask=["Bash(curl *)"])
            self.write(self.shared)
            policy.data = {"permissions": {"allow": ["Bash(curl:*)"]}}
            self.check_pair(True)
            policy.data["allowManagedPermissionRulesOnly"] = True
            self.check_pair(False, source="managed-policy-1")
        self.write(self.settings, ask=[PYTHON])
        self.write(self.shared, PYTHON)
        for options, covered in (([b"--setting-sources", b"project"], False),
                                 ([b"--setting-sources=user,project"], True),
                                 ([b"--permission-mode=dontAsk"], False), ([b"-p"], False),
                                 ([b"--permission-prompts", b"none"], False),
                                 ([b"--permission-prompts=none"], False)):
            with self.subTest(options=options), patch.dict(os.environ, CLAUDECODE="1"), patch.object(
                    claude_startup, "running_options", return_value=options):
                self.check_pair(covered, source="settings-2")
        self.write(self.shared, PYTHON, ask=[PYTHON])
        with patch.dict(os.environ, CLAUDE_CODE_REMOTE="true"):
            self.check_pair(False)

    # Why: #1859
    def test_no_prompt_settings_hooks_and_mods_keep_the_approval(self):
        for permissions, extra in (({"defaultMode": "dontAsk"}, {}), ({"denyInsteadOfPrompting": True}, {}),
                                   ({}, {"hooks": HOOK})):
            with self.subTest(permissions=permissions, extra=extra):
                self.settings.write_text(json.dumps({"permissions": {**PAIR, **permissions}, **extra}))
                self.check_pair(False)
        self.settings.write_text(json.dumps({"permissions": PAIR, "hooks": HOOK, "disableAllHooks": True}))
        self.check_pair(True)
        self.settings.write_text(json.dumps({"permissions": PAIR, "hooks": {
            "PermissionRequest": [{**HOOK["PermissionRequest"][0], "matcher": "Read"}]}}))
        self.check_pair(True)
        plugin = "example@market"
        cache = self.settings.parent / "plugins"
        folder = cache / "cache/market/example/1"
        (folder / "hooks").mkdir(parents=True)
        (folder / "hooks/hooks.json").write_text('{"modules":["./example.js"]}')
        record = {"scope": "user", "installPath": str(folder)}
        (cache / "installed_plugins.json").write_text(json.dumps({"plugins": {plugin: [record]}}))
        self.settings.write_text(json.dumps({"permissions": PAIR, "enabledPlugins": {plugin: True}}))
        self.assertIn("modules", str(self.scan()["inspection_gaps"]))
        self.check_pair(False)

    # Why: #1859
    def test_permission_request_needs_a_known_non_bash_matcher(self):
        mcp = {"type": "mcp_tool", "server": "example", "tool": "decide"}
        command = {"type": "command", "command": "example-check"}
        for matcher, handler, covered in (
                ("Bash", mcp, False), ("Bash", command, False), ("Read", mcp, True),
                ("Bash", {"type": "prompt", "prompt": "example"}, False),
                ("Bash", {"type": "agent", "prompt": "example"}, False),
                ("[", command, False), (42, command, False), ("^Read$", command, True)):
            with self.subTest(matcher=matcher, kind=handler["type"]):
                hooks = {"PermissionRequest": [{"matcher": matcher, "hooks": [handler]}]}
                self.settings.write_text(json.dumps({"permissions": PAIR, "hooks": hooks}))
                self.check_pair(covered)
                self.check_pair(covered, "--config", self.settings)
        self.settings.write_text(json.dumps({"permissions": PAIR}))
        self.check_pair(True)

    # Why: #1859
    def test_unknown_handler_or_unread_source_keeps_the_warning_until_checked(self):
        plugin = "example@market"
        cache = self.settings.parent / "plugins"
        folder = cache / "cache/market/example/1"
        hooks = folder / "hooks/hooks.json"
        hooks.parent.mkdir(parents=True)
        installs = cache / "installed_plugins.json"
        record = {"scope": "user", "installPath": str(folder)}
        installs.write_text(json.dumps({"plugins": {plugin: [record]}}))
        self.settings.write_text(json.dumps({"permissions": PAIR, "enabledPlugins": {plugin: True}}))
        hooks.write_text('{"modules":["./example.js"]}')
        self.check_pair(False)
        with self.subTest(case="custom cache"), patch.dict(os.environ, CLAUDE_CODE_PLUGIN_CACHE_DIR=str(self.root)):
            self.assertIn("CLAUDE_CODE_PLUGIN_CACHE_DIR", str(self.scan()["inspection_gaps"]))
            self.check_pair(False)
        hooks.write_text("{")
        with self.subTest(case="malformed hooks"):
            self.assertIn("cached hooks file", str(self.scan()["inspection_gaps"]))
            self.check_pair(False)
        unknown = {"PermissionRequest": [{"matcher": "Bash", "hooks": [{"type": "future_handler"}]}]}
        hooks.write_text(json.dumps({"hooks": unknown}))
        with self.subTest(case="unknown plugin handler"):
            self.assertIn("not a valid hook", str(self.scan()["inspection_gaps"]))
            self.check_pair(False)
        hooks.write_text('{"hooks":{}}')
        self.check_pair(True)
        hooks.write_text('{"modules":["./example.js"]}')
        installs.unlink()
        with self.subTest(case="absent install records"):
            self.assertIn("installed_plugins.json", str(self.scan()["inspection_gaps"]))
            self.check_pair(False)
        self.settings.write_text(json.dumps({"permissions": PAIR}))
        self.shared.write_text(json.dumps({"hooks": unknown}))
        with self.subTest(case="unknown project handler"):
            self.check_pair(False)
        self.shared.write_text("{")
        with self.subTest(case="unread project settings"):
            self.check_pair(False)
        self.shared.write_text("{}")
        self.check_pair(True)

    # Why: #1859
    def test_sandbox_auto_approval_only_prevents_whole_tool_coverage(self):
        for rule, auto, covered in (("Bash", True, False), ("Bash(*)", False, True), (PYTHON, True, True)):
            with self.subTest(rule=rule, auto=auto):
                data = {"permissions": {**PAIR, "ask": [rule], "allow": [rule]},
                        "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": auto}}
                self.settings.write_text(json.dumps(data))
                report = self.scan()
                self.assertEqual([r["entry"] for r in self.findings_for_rule(report, "saved_approval")],
                                 [] if covered else ["settings-1:permissions.allow.1"])

    # Why: #1859
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_sample_fix_and_undo_agree_across_reports(self):
        sample = ROOT / "tests/overview_lists_findings_first/sample"
        for name, path in (("user", self.settings), ("project", self.shared), ("local", self.local),
                           ("mcp", self.project / ".mcp.json")):
            path.write_bytes((sample / (name + ".json")).read_bytes())
        before = self.scan()
        code, ending = self.command(*["yes\n"] * 3)
        self.assertEqual(code, 0)
        self.assertIn("Now:    0 of those 3", ending)
        self.assertIn("fetch any web page", ending)
        self.assertIn("2 other findings", ending)
        after = self.scan()
        self.assertCountEqual([r["rule"] for r in after["risks"]],
                              ["configured_program", "configured_program", "network_access"])
        self.assertEqual(after["inspection_gaps"], before["inspection_gaps"])
        self.assertIn("settings.local.json", str(after["inspection_gaps"]))
        for args in ([], ["--full"], ["--format", "sarif"]):
            code, text = self.command(args=args)
            self.assertEqual(code, 2)
            self.assertNotIn("saved_approval", text)
            self.assertNotIn("in permissions.ask was not checked", text)
            if not args:
                self.assertIn("Fetch web pages", text)
                self.assertNotIn("Run any code", text)
                self.assertIn("Also found: 2 more", text)
            else:
                self.assertIn("configured_program", text)
        self.assertIn("Removed", self.command("yes\n", undo=True)[1])
        self.assertEqual(self.scan()["risks"], before["risks"])
        self.assertIn("saved_approval", self.command(args=["--full"])[1])
