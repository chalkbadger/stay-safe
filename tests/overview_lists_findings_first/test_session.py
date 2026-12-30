import os
import re
from unittest.mock import patch

from stay_safe import claude_report
from tests.support import ConfigCase, section


SESSION = "This session's start-up flags"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"


class SessionTests(ConfigCase):
    def scan(self, *flags, live=None, version=None):
        settings = self.config('{"permissions":{"defaultMode":"default","allow":["Bash(*)"]}}', "settings.json")
        with patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                patch("stay_safe.claude_startup.running_options", return_value=[flag.encode() for flag in flags]), \
                patch("stay_safe.claude_startup.live_mode", return_value=live), \
                patch("stay_safe.claude_launcher.native_version", return_value=version):
            return claude_report.markdown(claude_report.inspect([settings], discovered=True, check_launcher=version is not None))

    # Why: #1511
    def test_session_counts_flags_once_and_file_links_start_at_one(self):
        for flags in ((OFF, ALLOW), (OFF, ALLOW, "--permission-mode=bypassPermissions")):
            with self.subTest(flags=flags):
                self.check_mixed_report(flags)

    def check_mixed_report(self, flags):
        text = self.scan(*flags, "private-argument-1511")
        self.assertNotIn("private-argument-1511", text)
        self.assertEqual(text.count(f"## {SESSION} ({len(flags)})"), 1)
        session = section(text, SESSION)
        for option in flags:
            flag = option.replace("=", " ")
            for phrase in (f"Started with `{flag}`.", f"Restart Claude Code without `{flag}`."):
                self.assertIn(phrase, session)
                self.assertEqual(text.count(phrase), 1)
        self.assertEqual(session.count("The launch options of this Claude Code session."), 1)
        self.assertEqual(text.count("Claude Code requested permission prompts off at start-up."), 1)
        self.assertIn("1 finding, 0 things not checked.", text)
        opening = section(text, "What Claude can do without asking you")
        self.assertEqual(re.findall(r"(?m)^\d+\. .*", opening),
                         ["1. [A hijacked agent could reach other people through your account.](#claude-code-finding-1)"])
        self.assertIn("### Claude Code finding 1\n\n**A hijacked agent could reach other people through your account.**", text)
        self.assertEqual(re.findall(r"(?m)^### Claude Code finding .*", text), ["### Claude Code finding 1"])
        self.assertNotIn("#claude-code-finding-2", text)
        self.assertNotIn("claude_startup_permission_flag", section(text, "Claude Code findings"))

    # Why: #1511
    def test_launcher_advisory_stays_in_the_numbered_count(self):
        for flags in ((), (OFF,)):
            with self.subTest(flags=flags):
                text = self.scan(*flags, version="2.1.100")
                self.assertIn("2 findings, 0 things not checked.", text)
                self.assertIn("2. [Launcher points to an affected release](#claude-code-finding-2)",
                              section(text, "What Claude can do without asking you"))
                self.assertIn("### Claude Code finding 2\n\n**The Claude Code launcher points to an affected release.**", text)
                self.assertEqual(text.count(f"## {SESSION}"), len(flags))

    # Why: #1511
    def test_live_bypass_stays_numbered_with_or_without_a_launch_flag(self):
        for flags in ((), (OFF,)):
            with self.subTest(flags=flags):
                text = self.scan(*flags, live="bypassPermissions")
                self.assertIn("2. [Bypass mode reported before the scan](#claude-code-finding-2)",
                              section(text, "What Claude can do without asking you"))
                self.assertIn("1. [A hijacked agent could reach other people through your account.](#claude-code-finding-1)", text)
                self.assertIn("### Claude Code finding 2\n\n**Claude Code reported bypass mode before this scan**", text)
                self.assertIn("Leave bypass mode (in the CLI, Shift+Tab cycles modes).",
                              section(text, "Claude Code findings"))
                if flags:
                    self.assertIn(f"## {SESSION} (1)", text)
                    self.assertNotIn("Leave bypass mode", section(text, SESSION))
                else:
                    self.assertNotIn(SESSION, text)
