import json

from tests.support import ConfigCase, run_home, section


class CommandHookFailure(ConfigCase):
    def scan(self, handlers, event="PreToolUse", **other):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default"}, **other,
                                       "hooks": {event: [{"hooks": [{"type": "command", "command": "private-guard",
                                                                     **fields} for fields in handlers]}]}}), "test.json")
        run = run_home(self.root, "--agent", "claude", "--config", str(path))
        self.assertNotIn("private-guard", run.stdout + run.stderr)
        return run

    def test_each_command_hook_explains_its_own_failure_policy(self):
        run = self.scan([{}, {"onFailure": "block"}, {"onFailure": "continue"}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = [p for p in section(run.stdout, "Claude Code findings").split("\n\n")
                 if p.startswith("**Hook ") and "before Claude uses a tool." in p]
        self.assertEqual(len(parts), 3)
        omitted, blocked, continued = parts
        self.assertIn("usually continues", omitted)
        self.assertIn("Windows", omitted)
        self.assertIn("blocks the matching call if this hook fails or times out", blocked)
        self.assertNotIn("continues", blocked)
        self.assertIn("continues to its normal permission checks if this hook fails or times out", continued)
        for part in (omitted, continued):
            self.assertIn('`"onFailure": "block"` stops the call instead.', part)
        self.assertNotIn('"onFailure": "block"', blocked)
        for part in parts:
            self.assertIn("Code Mode", part)
            self.assertIn("2.1.295", part)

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
                self.assertNotIn("if this hook fails or times out", run.stdout)
                self.assertNotIn("usually continues", run.stdout)

    # Why: #587
    def test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice(self):
        run = self.scan([{}, {"async": True, "onFailure": "block"}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = section(run.stdout, "Claude Code findings").split("\n\n")
        foreground = [p for p in parts if p.startswith("**Hook 1 can run before Claude uses a tool.**")]
        background = [p for p in parts if p.startswith("**Hook 2 runs in the background on `PreToolUse`.**")]
        self.assertEqual((len(foreground), len(background)), (1, 1))
        self.assertIn("usually continues", foreground[0])
        self.assertNotIn("if this hook fails or times out", background[0])

    # Why: #587
    def test_an_exec_form_hook_gets_no_windows_shell_exception(self):
        run = self.scan([{"args": ["private-arg"]}, {}])
        self.assertEqual(run.returncode, 0, run.stderr)
        parts = [p for p in section(run.stdout, "Claude Code findings").split("\n\n")
                 if p.startswith("**Hook ") and "before Claude uses a tool." in p]
        self.assertEqual(len(parts), 2)
        exec_form, shell_form = parts
        for part in parts:
            self.assertIn("usually continues to its normal permission checks if this hook fails or times out", part)
            self.assertIn('`"onFailure": "block"` stops the call instead.', part)
        self.assertNotIn("Git Bash", exec_form)
        self.assertIn("Git Bash", shell_form)
        self.assertNotIn("private-arg", run.stdout + run.stderr)

    def test_a_blocking_hook_says_unread_local_settings_can_turn_hooks_off(self):
        failures = "When this hook's service is down, returns an error, or is too slow, "
        scope = " Outside Code Mode, Claude Code 2.1.295 or later works this way."
        local = " `.claude/settings.local.json`, which stay-safe didn't read, can turn them off with `disableAllHooks`."
        command = "Outside Code Mode, Claude Code 2.1.295 or later blocks the matching call if this hook fails or times out"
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
                (True, command + ", as long as hooks stay on." + local, http + ", as long as hooks stay on." + scope + local),
                (False, command + ".", http + "." + scope)):
            with self.subTest(unread=unread):
                if unread:
                    (folder / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
                run = run_home(home, "--agent", "claude", cwd=folder)
                self.assertNotIn("private-guard", run.stdout + run.stderr)
                parts = section(run.stdout, "Claude Code findings").split("\n\n")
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
