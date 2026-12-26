import os
import re
from unittest.mock import patch

from stay_safe import claude_report
from tests.support import ConfigCase, section


SESSION = "This session's start-up flags"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"


class SessionTests(ConfigCase):
    def scan(self, *flags, live=None):
        settings = self.config('{"permissions":{"defaultMode":"default","allow":["Bash(*)"]}}', "settings.json")
        with patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                patch("stay_safe.claude_startup.running_options", return_value=[flag.encode() for flag in flags]), \
                patch("stay_safe.claude_startup.live_mode", return_value=live):
            return claude_report.markdown(claude_report.inspect([settings], discovered=True))

    # Why: #1511
    def test_session_counts_flags_once_and_file_links_start_at_one(self):
        text = self.scan(OFF, ALLOW, "private-argument-1511")
        self.assertNotIn("private-argument-1511", text)
        self.assertEqual(text.count(f"## {SESSION} (2)"), 1)
        session = section(text, SESSION)
        for flag in (OFF, ALLOW):
            for phrase in (f"Started with `{flag}`.", f"Restart Claude Code without `{flag}`."):
                self.assertIn(phrase, session)
                self.assertEqual(text.count(phrase), 1)
        self.assertEqual(session.count("The launch options of this Claude Code session."), 1)
        self.assertIn("1 file finding, 0 things not checked.", text)
        opening = section(text, "What Claude can do without asking you")
        self.assertEqual(re.findall(r"(?m)^\d+\. .*", opening),
                         ["1. [Any Bash command can run without asking when allow rule 1 applies.](#claude-code-finding-1)"])
        self.assertEqual(re.findall(r"(?m)^### Claude Code finding .*", text), ["### Claude Code finding 1"])
        self.assertNotIn("#claude-code-finding-2", text)
        self.assertNotIn("claude_startup_permission_flag", section(text, "Claude Code findings"))

    # Why: #1511
    def test_live_bypass_stays_numbered_with_or_without_a_launch_flag(self):
        for flags in ((), (OFF,)):
            with self.subTest(flags=flags):
                text = self.scan(*flags, live="bypassPermissions")
                self.assertIn("1. [Claude Code reported bypass mode before this scan](#claude-code-finding-1)",
                              section(text, "What Claude can do without asking you"))
                self.assertIn("Leave bypass mode (in the CLI, Shift+Tab cycles modes).",
                              section(text, "Claude Code findings"))
                if flags:
                    self.assertIn(f"## {SESSION} (1)", text)
                    self.assertNotIn("Leave bypass mode", section(text, SESSION))
                else:
                    self.assertNotIn(SESSION, text)
