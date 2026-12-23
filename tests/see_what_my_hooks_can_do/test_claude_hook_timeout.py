import html
import json
import re

from tests.support import ConfigCase, copy_checkout, items, run_checkout, run_home, section

ADDRESS = "https://private-gate.example/check"
HOOKS_REFERENCE = ("https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/"
                   "hooks.md#L981-L990 and #L1075-L1086")
FAILURES = "When this hook's service is down, returns an error, or is too slow, "
SCOPE = "Outside Code Mode, Claude Code 2.1.295 or later follows the pre-tool failure behavior described in this report."
BLOCK = FAILURES + "Claude Code blocks the call."
CONTINUE = (FAILURES + "the call goes ahead to your normal permission checks. "
            'To block it instead, set `"onFailure": "block"`.')


def settings(event="PreToolUse", *more, **fields):
    hook = {"type": "http", "url": ADDRESS, "timeout": 5, **fields}
    return json.dumps({"permissions": {"defaultMode": "default"},
                       "hooks": {event: [{"matcher": "Bash", "hooks": [hook, *more]}]}})


class HttpHookTimeoutTests(ConfigCase):
    def scan(self, text, *args):
        path = self.config(text, "settings.json")
        return run_home(self.root, "--agent", "claude", "--config", str(path), *args)

    # Why: #645
    def test_a_pretooluse_http_hook_says_what_happens_when_it_fails(self):
        for value, sentence, other in (("block", BLOCK, CONTINUE), ("continue", CONTINUE, BLOCK),
                                       (None, CONTINUE, BLOCK)):
            fields = {} if value is None else {"onFailure": value}
            with self.subTest(onFailure=value):
                run = self.scan(settings(**fields))
                self.assertEqual(run.returncode, 0, run.stderr)
                finding, = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
                entry = next(part for part in finding.split("\n\n") if part.startswith("**Hook 1"))
                self.assertEqual(entry, (
                    "**Hook 1 can run before Claude uses a tool.** A hook in this position can block or change a "
                    f"matching tool call, or approve it without asking you. {sentence} "
                    "To stop this hook from running, delete hook 1."))
                self.assertIn(SCOPE, finding.split("*Check:*", 1)[1])
                self.assertEqual(run.stdout.count(SCOPE), 1)
                self.assertNotIn(other, run.stdout)
                self.assertNotIn("private-gate", run.stdout + run.stderr)
                for args in (("--format", "json"), ("--format", "sarif")):
                    other_run = self.scan(settings(**fields), *args)
                    self.assertEqual(other_run.returncode, 0, other_run.stderr)
                    self.assertNotIn("private-gate", other_run.stdout + other_run.stderr)
                checkout = copy_checkout(self.root / f"checkout-{value}")
                path = self.config(settings(**fields), "settings.json")
                saved = run_checkout(checkout, "--agent", "claude", "--config", str(path), "--save", cwd=self.root)
                self.assertEqual(saved.returncode, 0, saved.stderr)
                page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
                text = " ".join(html.unescape(re.sub("<[^>]+>", "", page.replace("<code>", "`")
                                                    .replace("</code>", "`"))).split())
                self.assertIn(sentence, text)
                self.assertIn(SCOPE, text)
                self.assertNotIn("private-gate", page + saved.stdout + saved.stderr)

    # Why: #645
    def test_an_invalid_turned_off_or_other_event_http_hook_says_nothing_about_failure(self):
        for name, text, status in (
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
                self.assertNotIn("service is down", run.stdout)
                self.assertNotIn(SCOPE, run.stdout)

    def test_a_command_hook_does_not_get_the_http_failure_sentence(self):
        hook = {"type": "command", "command": "private-check", "onFailure": "block"}
        run = self.scan(json.dumps({"permissions": {"defaultMode": "default"},
                                    "hooks": {"PreToolUse": [{"hooks": [hook]}]}}))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", run.stdout)
        self.assertNotIn(BLOCK, run.stdout)
        self.assertNotIn("service is down", run.stdout)

    # Why: #645
    def test_each_http_hook_says_what_its_own_failure_does(self):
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
        self.assertIn(SCOPE, finding.split("*Check:*", 1)[1])
        self.assertEqual(run.stdout.count(SCOPE), 1)
