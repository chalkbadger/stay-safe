import json

from tests.support import ConfigCase, ReportRuns, section


NOTE = "Claude Code may not load this settings file."


class ClaudeMalformedRuleTests(ConfigCase, ReportRuns):
    def settings(self, name, event="PreToolUse", **values):
        return self.config(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {event: [{"hooks": [{"type": "command", "command": "true"}]}]},
            **values,
        }), name)

    # Why: #283
    def test_malformed_permission_entry_leaves_the_hook_unqualified(self):
        path = self.settings("settings.json", permissions={"defaultMode": "default", "allow": ["Read("]})
        args = ("--agent", "claude", "--config", str(path))
        markdown = self.run_cli(*args, "--format", "markdown")
        structured = self.run_cli(*args, "--format", "json")
        report = json.loads(structured.stdout)
        self.assertEqual(report["inspection_gaps"],
                         ["settings-1: Rule 1 in permissions.allow must use Tool or Tool(specifier)."])
        self.assertEqual([(risk["rule"], risk["entry"], risk.get("state_note")) for risk in report["risks"]],
                         [("configured_program", "settings-1:hooks", None)])
        self.assertIn("`hooks.PreToolUse`", section(markdown.stdout, "Claude Code findings"))
        self.assertIn("invalid rules in `permissions.allow`", section(markdown.stdout, "Claude Code not checked"))
        self.assertNotIn(NOTE, markdown.stdout)
        self.assertNotIn("Claude Code can skip this configuration file", markdown.stdout)
