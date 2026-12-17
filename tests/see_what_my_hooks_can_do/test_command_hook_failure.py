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
