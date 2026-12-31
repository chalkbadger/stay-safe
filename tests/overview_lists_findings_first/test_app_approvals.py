from stay_safe.report import inspect
from stay_safe.short_report import short_lines
from tests.support import ConfigCase


# Codex policy and precedence: harnesses/codex.md, apps.*.tools.*.approval_mode
# and "Tool approval by version".
CALENDAR = """approval_policy = "on-request"
sandbox_mode = "read-only"
approvals_reviewer = "user"
shell_environment_policy = { inherit = "none" }
[apps._default]
enabled = false
[apps.calendar]
enabled = true
default_tools_enabled = false
[apps.calendar.tools.lookup]
enabled = true
"""
GITHUB = """
[apps.github]
enabled = true
default_tools_enabled = false
[apps.github.tools.create_issue]
approval_mode = "approve"
enabled = true
"""


class AppApprovals(ConfigCase):
    # Why: #1904
    def test_enabled_tool_needs_approval_to_join_the_numbered_actions(self):
        inherited = CALENDAR.replace("[apps.calendar]", '[apps.calendar]\ndefault_tools_approval_mode = "approve"')
        for config, action in (
            (CALENDAR + 'approval_mode = "prompt"', None),
            (CALENDAR + 'approval_mode = "auto"', None),
            (CALENDAR + 'approval_mode = "approve"', "the lookup tool of your calendar app"),
            (inherited, "tools of your calendar app"),
            (inherited + 'approval_mode = "prompt"', None),
        ):
            for github in ("", GITHUB):
                with self.subTest(config=config, github=bool(github)):
                    report = inspect([self.config(config + github)])
                    self.assert_finding(report, "destructive_tools", "config-1:apps.calendar.tools.lookup")
                    lines, _ = short_lines([(report, {})])
                    text = "\n".join(lines)
                    count = bool(github) + bool(action)
                    if count:
                        noun = "thing" if count == 1 else "things"
                        self.assertIn(f"Your agent can do {count} risky {noun} without asking you:", lines)
                    else:
                        self.assertIn("We didn't find anything risky that your agent can do without asking.", lines)
                    if github:
                        self.assertIn("1. Open a GitHub issue", text)
                        self.assertEqual(text.count("Open a GitHub issue"), 1)
                    if action:
                        self.assertIn(f"{count}. Codex can use {action} without asking", text)
