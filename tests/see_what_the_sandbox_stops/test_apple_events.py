import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, run_home, section

CAVEAT = (r"- On macOS, sandboxed commands may (?:still )?be able to script other apps through Apple Events, "
          r"even with `sandbox\.allowAppleEvents` set to `false`\.")


class AppleEventsCaveatTests(ConfigCase):
    # Why: #630
    def test_sandbox_on_shows_the_macos_caveat_with_or_without_the_setting(self):
        for apple_events in ({}, {"allowAppleEvents": False}, {"allowAppleEvents": True}):
            with self.subTest(apple_events=apple_events):
                settings = {"sandbox": {"enabled": True, **apple_events}}
                path = self.config(json.dumps(settings), "settings.json")
                report = render(inspect([path]), "markdown")
                self.assertRegex(section(report, "Claude Code setup"), "- Sandbox: on\n" + CAVEAT)
                if apple_events:
                    self.assertIn("**Not checked: other `sandbox` settings.**",
                                  section(report, "Claude Code not checked"))

    # Why: #630
    def test_socket_exceptions_keep_the_status_and_show_the_caveat_in_the_report(self):
        settings = {"permissions": {"defaultMode": "default"},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                "allowUnsandboxedCommands": False, "failIfUnavailable": True,
                                "network": {"allowUnixSockets": ["/tmp/example.sock"]}}}
        path = self.config(json.dumps(settings), "settings.json")
        run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", "markdown")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        setup = section(run.stdout, "Claude Code setup")
        self.assertRegex(setup, r"- Sandbox: on, with exceptions in `sandbox\.network\.allowUnixSockets`\n" + CAVEAT)
        self.assertIn("- Unix sockets sandboxed commands can use on macOS: 1 path (withheld)", setup)

    # Why: #630
    def test_sandbox_off_keeps_the_status_without_an_apple_events_caveat(self):
        for sandbox, status in (({"enabled": False, "allowAppleEvents": False}, "- Sandbox: off"),
                                ({}, "- Sandbox: off (Claude Code's default)")):
            with self.subTest(sandbox=sandbox):
                path = self.config(json.dumps({"sandbox": sandbox}), "settings.json")
                report = render(inspect([path]), "markdown")
                setup = section(report, "Claude Code setup")
                self.assertIn(status, setup.splitlines())
                self.assertNotIn("Apple Events", setup)
