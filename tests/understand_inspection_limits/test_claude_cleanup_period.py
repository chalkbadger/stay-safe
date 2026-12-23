import json

from tests.support import ConfigCase, ReportRuns, closing_line, section, with_claude_finding_titles


GAP = ("Claude Code can skip this configuration file, including its hooks and permission rules, "
       "because cleanupPeriodDays must be a number.")
NOTE = "Claude Code may not load this settings file."


class ClaudeCleanupPeriodTests(ConfigCase, ReportRuns):
    def settings(self, name, event="PreToolUse", **values):
        return self.config(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {event: [{"hooks": [{"type": "command", "command": "true"}]}]},
            **values,
        }), name)

    # Why: #283
    def test_cleanup_period_qualifies_the_hook_in_its_own_file(self):
        other = self.settings("other.json", "SessionEnd", cleanupPeriodDays=30)
        for value, needs_warning in (("wrong", True), (True, True), (None, True), (30, False), (0.5, False)):
            with self.subTest(value=value):
                path = self.settings("settings.json", cleanupPeriodDays=value)
                args = ("--agent", "claude", "--config", str(path), "--config", str(other))
                markdown = self.run_cli(*args, "--format", "markdown")
                structured = self.run_cli(*args, "--format", "json")
                report = json.loads(structured.stdout)
                self.assertEqual(report["inspection_gaps"], [f"settings-1: {GAP}"] if needs_warning else [])
                self.assertEqual([(risk["rule"], risk["entry"], risk.get("state_note")) for risk in report["risks"]],
                                 [("configured_program", "settings-1:hooks", NOTE if needs_warning else None),
                                  ("configured_program", "settings-2:hooks", None)])
                findings = section(with_claude_finding_titles(markdown.stdout), "Claude Code findings")
                first, second = findings.split("### Claude Code finding 2", 1)
                self.assertIn("`hooks.PreToolUse`", first)
                self.assertIn("`SessionEnd`", second)
                self.assertNotIn(NOTE, second)
                if needs_warning:
                    self.assertIn(f"**{NOTE}**", first)
                    self.assertEqual(findings.count(NOTE), 1)
                    gaps = section(markdown.stdout, "Claude Code not checked")
                    self.assertIn(GAP, gaps.replace("`", ""))
                    self.assertIn("*File `settings-1`*", gaps)
                    self.assertNotIn("*File `settings-2`*", gaps)
                else:
                    self.assertNotIn(NOTE, markdown.stdout)
                    self.assertNotIn(GAP, markdown.stdout.replace("`", ""))
                for run in (markdown, structured):
                    self.assertEqual((run.returncode, run.stderr),
                                     (2, closing_line(run.stdout)) if needs_warning else (0, ""))

    # Why: #283
    def test_cleanup_period_leaves_default_based_findings_unqualified(self):
        path = self.settings("settings.json", cleanupPeriodDays="wrong", permissions={})
        args = ("--agent", "claude", "--config", str(path))
        markdown = self.run_cli(*args, "--format", "markdown")
        structured = self.run_cli(*args, "--format", "json")
        risks = {risk["rule"]: risk for risk in json.loads(structured.stdout)["risks"]}
        self.assertEqual(risks["configured_program"]["state_note"], NOTE)
        self.assertEqual(risks["unsandboxed_processes"]["entry"], "settings-1:sandbox.enabled")
        self.assertEqual(risks["unsandboxed_processes"]["configured_evidence"], ["false (default)"])
        self.assertNotIn("state_note", risks["unsandboxed_processes"])
        findings = section(markdown.stdout, "Claude Code findings")
        self.assertEqual(findings.count(NOTE), 1)
        self.assertIn("`hooks.PreToolUse`", next(block for block in findings.split("\n---\n") if NOTE in block))

    # Why: #1254
    def test_cleanup_period_qualifies_the_http_hook_in_its_own_file(self):
        hooks = {"Stop": [{"hooks": [{"type": "http", "url": "https://example.invalid/hook"}]}]}
        other = self.settings("other.json", cleanupPeriodDays=30, hooks=hooks)
        path = self.settings("settings.json", cleanupPeriodDays="wrong", hooks=hooks)
        args = ("--agent", "claude", "--config", str(path), "--config", str(other))
        structured = self.run_cli(*args, "--format", "json")
        markdown = self.run_cli(*args, "--format", "markdown")
        report = json.loads(structured.stdout)
        self.assertEqual([(risk["rule"], risk["entry"], risk.get("state_note")) for risk in report["risks"]],
                         [("network_access", "settings-1:hooks.http", NOTE),
                          ("network_access", "settings-2:hooks.http", None)])
        first, second = section(markdown.stdout, "Claude Code findings").split("### Claude Code finding 2", 1)
        self.assertIn(f"**{NOTE}**", first)
        self.assertNotIn(NOTE, second)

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
