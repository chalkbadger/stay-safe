import json

from tests.support import ConfigCase, agent_home, plugin_home, run_home, section


SCOPE = "Outside Code Mode, Claude Code 2.1.295 or later applies these hook failure rules."
SHARED_SCOPE = "Outside Code Mode, Claude Code 2.1.295 or later applies the `PreToolUse` hook failure rules in the findings."
WINDOWS_EXCEPTION = "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing."
BYPASS_FAILURE = "Claude Code can run the call without asking you, because bypass mode is on."
COMMAND_BYPASS_FAILURE = f"When this hook fails or times out, {BYPASS_FAILURE}"
COMMAND_DEFAULT_FAILURE = "Claude Code usually continues to its normal permission checks when this hook fails or times out."


class CommandHookFailure(ConfigCase):
    # Why: #1478
    def test_bypass_and_on_failure_determine_what_a_failed_pretool_hook_does(self):
        command = {"type": "command", "command": "echo crashed >&2; exit 1"}
        http = {"type": "http", "url": "https://example.invalid/check"}
        bypass = {"defaultMode": "bypassPermissions"}
        cases = (
            (bypass, command, {}, COMMAND_BYPASS_FAILURE),
            ({**bypass, "deny": ["Monitor"]}, command, {}, COMMAND_BYPASS_FAILURE),
            ({**bypass, "ask": ["Bash(git push *)"]}, command, {}, COMMAND_BYPASS_FAILURE),
            (bypass, http, {"onFailure": "continue"},
             f"When this hook's service is down, returns an error, or is too slow, {BYPASS_FAILURE}"),
            (bypass, command, {"onFailure": "block"},
             "Claude Code blocks the matching call when this hook fails or times out."),
            ({"defaultMode": "default"}, command, {}, COMMAND_DEFAULT_FAILURE),
            ({"defaultMode": "auto"}, command, {}, COMMAND_DEFAULT_FAILURE),
            ({"defaultMode": "default", "allow": ["Bash"]}, command, {}, COMMAND_DEFAULT_FAILURE),
            ({"defaultMode": "default"}, http, {},
             "When this hook's service is down, returns an error, or is too slow, the call goes ahead to your normal permission checks."),
        )
        for permissions, hook, policy, expected in cases:
            with self.subTest(permissions=permissions, kind=hook["type"], policy=policy):
                home = agent_home(self.root)
                settings = home / ".claude"
                settings.mkdir(exist_ok=True)
                (settings / "settings.json").write_text(json.dumps({
                    "permissions": permissions, "skipDangerousModePermissionPrompt": True,
                    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{**hook, **policy}]}]},
                }), encoding="utf-8")
                folder = self.root / "project"
                folder.mkdir(exist_ok=True)
                run = run_home(home, cwd=folder, STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(run.returncode, 2 if permissions["defaultMode"] == "auto" else 0, run.stderr)
                findings = section(run.stdout, "Claude Code findings")
                entry, = [part for part in findings.split("\n\n") if part.startswith("**Hook 1 can run before Claude uses a tool.**")]
                self.assertIn(expected, entry)
                explains_bypass = permissions["defaultMode"] == "bypassPermissions" and policy.get("onFailure") != "block"
                self.assertEqual(BYPASS_FAILURE in entry, explains_bypass)
                if explains_bypass:
                    self.assertNotIn("normal permission checks", entry)
                    self.assertIn('`"onFailure": "block"`', entry)

    # Why: #1795, #1790, #1788
    def test_project_startup_restores_normal_hook_checks_until_i_remove_the_mode(self):
        from stay_safe.report import plain_markdown

        hooks = [{"type": "command", "command": "demo-guard"},
                 {"type": "http", "url": "https://example.invalid/check"}]
        home = agent_home(self.root, claude=json.dumps({
            "permissions": {"defaultMode": "bypassPermissions"},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": hooks}]},
        }))
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        scope = "Normal checks assume terminal startup here."
        elsewhere = "Under bypass, hooks that load but fail can let calls run unprompted."
        reason = "when bypass mode lets a command run without asking"
        for mode, selected in (("plan", False), ("default", False), ("acceptEdits", False),
                               ("dontAsk", False), ("manual", False), (None, False), ("default", True), ("manual", True)):
            with self.subTest(mode=mode, selected=selected):
                shared.write_text(json.dumps({"permissions": {"defaultMode": mode} if mode else {}}))
                args = ("--config", str(home / ".claude/settings.json"), "--config", str(shared)) if selected else ()
                bypass = selected or not mode
                for fmt in ("markdown", "json", "sarif"):
                    run = run_home(home, "--agent", "claude", *args, "--format", fmt, cwd=project,
                                   STAY_SAFE_TEST_NO_NETWORK="1")
                    self.assertEqual(run.returncode, 0, run.stderr)
                    if fmt == "markdown":
                        for text in (run.stdout, plain_markdown(run.stdout)):
                            self.assertEqual(text.count(BYPASS_FAILURE), 2 if bypass else 0)
                            self.assertEqual(COMMAND_DEFAULT_FAILURE in text, not bypass)
                            self.assertEqual("the call goes ahead to your normal permission checks" in text, not bypass)
                            self.assertEqual(reason in text, bypass)
                            self.assertEqual(text.count(scope), 0 if bypass else 1)
                            self.assertEqual(text.count(elsewhere), 0 if bypass else 1)
                        changes = section(run.stdout, "What to change")
                        self.assertIn("Include `Monitor`", changes)
                        self.assertIn('Set `"onFailure": "block"`', changes)
                        self.assertIn("matcher group 1, hook 1 and matcher group 1, hook 2", changes)
                    else:
                        data = json.loads(run.stdout)
                        messages = ({r["rule"]: r["explanation"] for r in data["risks"]} if fmt == "json" else
                                    {r["ruleId"]: r["message"]["text"] for r in data["runs"][0]["results"]})
                        for rule in ("configured_program", "network_access"):
                            self.assertEqual(reason in messages[rule], bypass)
                            self.assertEqual("bypass in VS Code or other projects" in messages[rule], not bypass)
        shared.write_text('{"permissions":{"defaultMode":"default"}}')
        for permissions, blocked, expected in (
                ({"allow": ["Bash(npm test)"]}, False, "when a `Bash` allow rule lets a command run without asking"),
                ({"disableBypassPermissionsMode": "disable"}, False, None),
                ({"deny": ["Monitor"]}, True, None)):
            with self.subTest(permissions=permissions):
                command = dict(hooks[0])
                if blocked:
                    command["onFailure"] = "block"
                (home / ".claude/settings.json").write_text(json.dumps({
                    "permissions": {"defaultMode": "bypassPermissions", **permissions},
                    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [command]}]},
                }))
                run = run_home(home, "--agent", "claude", cwd=project, STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(run.returncode, 0, run.stderr)
                changes = section(run.stdout, "What to change")
                self.assertEqual("Monitor" in changes, bool(expected))
                self.assertEqual('"onFailure": "block"' in changes, bool(expected))
                self.assertEqual(scope in run.stdout, bool(expected))
                if expected:
                    self.assertIn(expected, run.stdout)
                if blocked:
                    self.assertIn("Claude Code blocks the matching call when this hook fails", run.stdout)

    # Why: #1478
    def test_a_cached_plugin_hook_explains_bypass_failure_and_keeps_its_plugin_advice(self):
        settings = {"permissions": {"defaultMode": "bypassPermissions"}, "skipDangerousModePermissionPrompt": True}
        hook = {"type": "command", "command": "echo crashed >&2; exit 1"}
        home = plugin_home(self.root, settings, {"PreToolUse": [{"matcher": "Bash", "hooks": [hook]}]})
        folder = self.root / "project"
        folder.mkdir()
        run = run_home(home, cwd=folder, STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 2, run.stderr)
        findings = section(run.stdout, "Claude Code findings")
        entry, = [part for part in findings.split("\n\n") if part.startswith("**Hook 1 can run before Claude uses a tool.**")]
        self.assertIn(COMMAND_BYPASS_FAILURE, entry)
        self.assertNotIn("normal permission checks", entry)
        self.assertIn("To turn it off, set", findings)
        self.assertIn("under `enabledPlugins`", findings)
        self.assertNotIn('`"onFailure": "block"`', section(run.stdout, "What to change"))

    def scan(self, handlers, event="PreToolUse", **other):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default"}, **other,
                                       "hooks": {event: [{"hooks": [{"type": "command", "command": "private-guard",
                                                                     **fields} for fields in handlers]}]}}), "test.json")
        run = run_home(self.root, "--agent", "claude", "--config", str(path))
        self.assertNotIn("private-guard", run.stdout + run.stderr)
        return run

    # Why: #1279
    def test_http_and_command_findings_share_the_version_and_code_mode_scope(self):
        path = self.config(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "http", "url": "https://example.invalid/check", "onFailure": "block"},
                {"type": "command", "command": "guard", "onFailure": "block"},
                {"type": "command", "command": "audit"},
            ]}]},
        }), "test.json")
        run = run_home(self.root, "--agent", "claude", "--config", str(path))
        self.assertEqual(run.returncode, 0, run.stderr)
        findings = section(run.stdout, "Claude Code findings")
        self.assertIn("`network_access`", findings)
        self.assertIn("`configured_program`", findings)
        self.assertEqual(findings.count("*Check:*"), 2)
        self.assertIn(f"- {SHARED_SCOPE}", section(run.stdout, "What the Claude Code report can't see"))
        self.assertEqual(run.stdout.count("Outside Code Mode, Claude Code 2.1.295 or later"), 1)
        self.assertNotIn("Outside Code Mode", findings)
        self.assertIn(WINDOWS_EXCEPTION, findings)

    # Why: #1279
    def test_command_findings_in_two_selected_files_share_the_windows_exception(self):
        settings = json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "guard"}]}]},
        })
        first = self.config(settings, "first.json")
        second = self.config(settings, "second.json")
        run = run_home(self.root, "--agent", "claude", "--config", str(first), "--config", str(second))
        self.assertEqual(run.returncode, 0, run.stderr)
        findings = section(run.stdout, "Claude Code findings")
        self.assertEqual(findings.count("*Check:*"), 2)
        self.assertIn(f"- {WINDOWS_EXCEPTION}", section(run.stdout, "What the Claude Code report can't see"))
        self.assertEqual(run.stdout.count(WINDOWS_EXCEPTION), 1)
        self.assertNotIn(WINDOWS_EXCEPTION, findings)

    # Why: #645
    def test_each_command_hook_explains_its_own_failure_policy(self):
        run = self.scan([{}, {"onFailure": "block"}, {"onFailure": "continue"}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = [p for p in section(run.stdout, "Claude Code findings").split("\n\n")
                 if p.startswith("**Hook ") and "before Claude uses a tool." in p]
        self.assertEqual(len(parts), 3)
        omitted, blocked, continued = parts
        self.assertIn("usually continues", omitted)
        check = section(run.stdout, "Claude Code findings").split("*Check:*", 1)[1]
        self.assertIn(WINDOWS_EXCEPTION, check)
        self.assertEqual(run.stdout.count(WINDOWS_EXCEPTION), 1)
        self.assertIn("blocks the matching call when this hook fails or times out", blocked)
        self.assertNotIn("continues", blocked)
        self.assertIn("continues to its normal permission checks when this hook fails or times out", continued)
        for part in (omitted, continued):
            self.assertIn('`"onFailure": "block"` stops the call instead.', part)
        self.assertNotIn('"onFailure": "block"', blocked)
        self.assertIn(SCOPE, check)
        self.assertEqual(run.stdout.count(SCOPE), 1)
        for part in parts:
            self.assertNotIn(SCOPE, part)
            self.assertNotIn(WINDOWS_EXCEPTION, part)

    # Why: #587
    def test_only_valid_foreground_pretooluse_hooks_get_failure_advice(self):
        for event, fields, other, status, listed in (
                ("PostToolUse", {}, {}, 0, "on `PostToolUse` (matcher group 1, hook 1)"),
                ("PermissionRequest", {}, {}, 0, "under `hooks.PermissionRequest`, matcher group 1, hook 1"),
                ("PreToolUse", {"async": True}, {}, 0, "runs in the background"),
                ("PreToolUse", {"onFailure": "bad"}, {}, 2, "has an invalid `onFailure`"),
                ("PreToolUse", {}, {"disableAllHooks": True}, 0, "turned off by disableAllHooks")):
            with self.subTest(event=event, fields=fields, other=other):
                run = self.scan([fields], event, **other)
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertIn(listed, run.stdout)
                self.assertNotIn("when this hook fails or times out", run.stdout)
                self.assertNotIn("usually continues", run.stdout)
                self.assertNotIn(SCOPE, run.stdout)

    # Why: #587
    def test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice(self):
        run = self.scan([{}, {"async": True, "onFailure": "block"}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = section(run.stdout, "Claude Code findings").split("\n\n")
        foreground = [p for p in parts if p.startswith("**Hook 1 can run before Claude uses a tool.**")]
        background = [p for p in parts if p.startswith("**Hook 2 runs in the background on `PreToolUse`.**")]
        self.assertEqual((len(foreground), len(background)), (1, 1))
        self.assertIn("usually continues", foreground[0])
        self.assertNotIn("when this hook fails or times out", background[0])

    # Why: #587
    def test_an_exec_form_hook_gets_no_windows_shell_exception(self):
        run = self.scan([{"args": ["private-arg"]}, {}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = [p for p in section(run.stdout, "Claude Code findings").split("\n\n")
                 if p.startswith("**Hook ") and "before Claude uses a tool." in p]
        self.assertEqual(len(parts), 2)
        exec_form, shell_form = parts
        for part in parts:
            self.assertIn("usually continues to its normal permission checks when this hook fails or times out", part)
            self.assertIn('`"onFailure": "block"` stops the call instead.', part)
        self.assertNotIn("Git Bash", exec_form)
        self.assertNotIn("Git Bash", shell_form)
        self.assertIn(WINDOWS_EXCEPTION, section(run.stdout, "Claude Code findings").split("*Check:*", 1)[1])
        self.assertNotIn(WINDOWS_EXCEPTION, self.scan([{"args": ["private-arg"]}]).stdout)
        self.assertNotIn("private-arg", run.stdout + run.stderr)

    # Why: #1279
    def test_one_blocking_hook_finding_keeps_the_unread_local_note_in_check(self):
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "guard", "onFailure": "block"}]}]},
        }), encoding="utf-8")
        project_settings = self.root / "work" / ".claude"
        project_settings.mkdir(parents=True)
        (project_settings / "settings.local.json").write_text("{}", encoding="utf-8")
        run = run_home(self.root, "--agent", "claude", cwd=project_settings.parent)
        findings = section(run.stdout, "Claude Code findings")
        checks = [part for part in findings.split("\n\n") if part.startswith("*Check:*")]
        local = "`.claude/settings.local.json`, which stay-safe didn't read, can turn them off with `disableAllHooks`."
        self.assertEqual((findings.count("### Claude Code finding "), len(checks)), (1, 1))
        self.assertIn(local, checks[0])
        self.assertEqual(run.stdout.count(local), 1)
        self.assertNotIn("which stay-safe didn't read, can turn",
                         section(run.stdout, "What the Claude Code report can't see"))

    # Why: #645
    def test_a_blocking_hook_says_unread_local_settings_can_turn_hooks_off(self):
        failures = "When this hook's service is down, returns an error, or is too slow, "
        local = "`.claude/settings.local.json`, which stay-safe didn't read, can turn hooks off with `disableAllHooks`."
        command = "Claude Code blocks the matching call when this hook fails or times out"
        http = failures + "Claude Code blocks the call"
        hooks = [{"type": "command", "command": "private-guard", "onFailure": "block"},
                 {"type": "http", "url": "https://private-gate.example/check", "onFailure": "block"},
                 {"type": "command", "command": "private-guard", "onFailure": "continue"}]
        home = self.root / "home"
        (home / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": hooks}]}}), encoding="utf-8")
        folder = self.root / "work"
        (folder / ".claude").mkdir(parents=True)
        for unread, command_text, http_text in (
                (True, command + ", as long as hooks stay on.", http + ", as long as hooks stay on."),
                (False, command + ".", http + ".")):
            with self.subTest(unread=unread):
                if unread:
                    (folder / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
                run = run_home(home, "--agent", "claude", cwd=folder)
                self.assertNotIn("private-guard", run.stdout + run.stderr)
                parts = section(run.stdout, "Claude Code findings").split("\n\n")
                checks = " ".join(part for part in parts if part.startswith("*Check:*"))
                limits = section(run.stdout, "What the Claude Code report can't see")
                self.assertIn(f"- {SHARED_SCOPE}", limits)
                self.assertEqual(run.stdout.count("Outside Code Mode, Claude Code 2.1.295 or later"), 1)
                self.assertNotIn("Outside Code Mode", checks)
                self.assertNotIn("which stay-safe didn't read, can turn", checks)
                self.assertEqual(limits.count(local), int(unread))
                self.assertEqual(run.stdout.count(local), int(unread))
                blocking = [p for p in parts if p.startswith("**Hook 1 ")]
                http_entry = [p for p in parts if p.startswith("**Hook 2 ")]
                continuing = [p for p in parts if p.startswith("**Hook 3 ")]
                self.assertEqual((len(blocking), len(http_entry), len(continuing)), (1, 1, 1), parts)
                self.assertTrue(blocking[0].endswith(command_text), blocking[0])
                self.assertIn(http_text, http_entry[0])
                self.assertNotIn("as long as hooks stay on", continuing[0])
                self.assertNotIn("disableAllHooks", continuing[0])
                if unread:
                    (folder / ".claude" / "settings.local.json").unlink()
