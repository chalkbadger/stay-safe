import json

from tests.support import ConfigCase, copy_checkout, items, run_checkout, run_home, section

ADDRESS = "https://private-gate.example/check"
BLOCK = "If this hook times out, Claude Code blocks the matching tool call."
CONTINUE = ("If this hook times out, Claude Code continues through its normal permission checks. "
            "Another check can still stop the call.")


def settings(event="PreToolUse", *more, **fields):
    hook = {"type": "http", "url": ADDRESS, "timeout": 5, **fields}
    return json.dumps({"permissions": {"defaultMode": "default"},
                       "hooks": {event: [{"matcher": "Bash", "hooks": [hook, *more]}]}})


class HttpHookTimeoutTests(ConfigCase):
    def scan(self, text, *args):
        path = self.config(text, "settings.json")
        return run_home(self.root, "--agent", "claude", "--config", str(path), *args)

    def test_a_pretooluse_http_hook_says_what_happens_when_it_times_out(self):
        for value, sentence, other in (("block", BLOCK, CONTINUE), ("continue", CONTINUE, BLOCK)):
            with self.subTest(onFailure=value):
                run = self.scan(settings(onFailure=value))
                self.assertEqual(run.returncode, 0, run.stderr)
                finding, = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
                entry = next(part for part in finding.split("\n\n") if part.startswith("**Hook 1"))
                self.assertEqual(entry, (
                    "**Hook 1 can run before Claude uses a tool.** A command in this position can approve the tool "
                    f"call without asking you and change what it does. {sentence} "
                    "To stop this hook from running, delete hook 1."))
                self.assertNotIn(other, run.stdout)
                self.assertNotIn("private-gate", run.stdout + run.stderr)
                for args in (("--format", "json"), ("--format", "sarif")):
                    other_run = self.scan(settings(onFailure=value), *args)
                    self.assertEqual(other_run.returncode, 0, other_run.stderr)
                    self.assertNotIn("private-gate", other_run.stdout + other_run.stderr)
                checkout = copy_checkout(self.root / f"checkout-{value}")
                path = self.config(settings(onFailure=value), "settings.json")
                saved = run_checkout(checkout, "--agent", "claude", "--config", str(path), "--save", cwd=self.root)
                self.assertEqual(saved.returncode, 0, saved.stderr)
                page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
                self.assertIn(sentence, " ".join(page.split()))
                self.assertNotIn("private-gate", page + saved.stdout + saved.stderr)

    def test_an_http_hook_without_a_valid_on_failure_on_pretooluse_says_nothing_about_timeouts(self):
        for name, text, status in (
            ("omitted", settings(), 0),
            ("invalid", settings(onFailure="stop"), 2),
            ("PostToolUse", settings("PostToolUse", onFailure="block"), 0),
            ("PermissionRequest", settings("PermissionRequest", onFailure="block"), 0),
            ("turned off", json.dumps({**json.loads(settings(onFailure="block")), "disableAllHooks": True}), 0),
        ):
            with self.subTest(case=name):
                run = self.scan(text)
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertIn("HTTP hook", run.stdout)
                self.assertNotIn("times out", run.stdout)

    def test_a_command_hook_with_on_failure_gets_no_timeout_sentence(self):
        hook = {"type": "command", "command": "private-check", "onFailure": "block"}
        run = self.scan(json.dumps({"permissions": {"defaultMode": "default"},
                                    "hooks": {"PreToolUse": [{"hooks": [hook]}]}}))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", run.stdout)
        self.assertNotIn("times out", run.stdout)

    def test_each_http_hook_says_what_its_own_timeout_does(self):
        second = {"type": "http", "url": ADDRESS, "onFailure": "continue"}
        run = self.scan(settings("PreToolUse", second, onFailure="block"))
        self.assertEqual(run.returncode, 0, run.stderr)
        finding, = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
        entries = [part for part in finding.split("\n\n") if part.startswith("**Hook ")]
        self.assertEqual([entry.split("**", 2)[1] for entry in entries],
                         ["Hook 1 can run before Claude uses a tool.", "Hook 2 can run before Claude uses a tool."])
        self.assertIn(BLOCK, entries[0])
        self.assertNotIn(CONTINUE, entries[0])
        self.assertIn(CONTINUE, entries[1])
        self.assertNotIn(BLOCK, entries[1])
