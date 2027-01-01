import json
import os
import re
import subprocess
import sys

from stay_safe.short_report import short_lines
from tests.claude_scope import ScopeCase
from tests.support import agent_home, copy_checkout, fixture_pythonpath, hang_guard, plugin_home


WARNING = "Project SessionStart hook may run. See --full to review with hooks off."
MATCHERS = "https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L297"
COMMAND = {"type": "command", "command": "fictional-probe", "args": ["--fictional-option", "sk-private-fixture"]}


def settings(event="SessionStart", handler=COMMAND, **group):
    return {"hooks": {event: [{**group, "hooks": [handler]}]}}


class ProjectStartup(ScopeCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "checkout"
        self.folder = self.project / ".claude"
        self.folder.mkdir(parents=True)
        self.path = self.folder / "settings.json"
        self.home = agent_home(self.root)

    def scan(self, *args, status=0):
        source = copy_checkout(self.root / "scanner") if "--save" in args else None
        result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                                env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                                     "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath(source) if source else fixture_pythonpath()},
                                capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout

    # Why: #1934
    def test_project_hook_beside_three_auto_actions_and_overflow(self):
        agent_home(self.root, claude="{}", codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        self.config(json.dumps(settings()), self.path)
        for agent, prefix, total in (((), "Claude: ", 8), (("--agent", "claude"), "", 7)):
            for private in ((), ("--include-private",)):
                with self.subTest(agent=agent, private=private):
                    text = self.scan(*agent, *private)
                    self.assertIn(f"Your agent can do {total} risky things without asking you:", text)
                    rows = re.findall(r"^\d+\. (.+?) +Claude Code starts in auto mode by default$", text, re.M)
                    self.assertEqual(rows, [prefix + name for name in ("Share code", "Delete files", "Install plugins")])
                    self.assertIn(f"{total - 3} more like these.", text)
                    for value in (COMMAND["command"], *COMMAND["args"]):
                        self.assertNotIn(value, text)
                    lines = text.splitlines()
                    self.assertLessEqual(len(lines), 24)
                    self.assertLessEqual(max(map(len, lines)), 80)
                    self.assertEqual(lines.count(WARNING), 1, text)

    # Why: #1934
    def test_combined_screen_fits_the_edit_shown_inline_for_claude(self):
        agent_home(self.root, claude="{}", codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        self.config(json.dumps(settings()), self.path)
        combined = self.scan()
        self.assertIn(WARNING, combined)
        self.assertIn("See it all: python3 -m stay_safe --full", combined)
        full = self.scan("--full")
        self.assertIn("Before you edit, copy `~/.claude/settings.json`", full)
        self.assertIn("Rescan. To undo, copy your backup over `~/.claude/settings.json`", full)
        inline = self.scan("--agent", "claude")
        self.assertIn(WARNING, inline)
        self.assertIn("Rescan: python3 -m stay_safe --agent claude", inline)
        edits = [inline, combined]
        self.assertIn("Rescan: python3 -m stay_safe", combined.splitlines())
        if sys.platform != "win32":
            self.assertIn("cp -n ~/.claude/settings.json ~/claude-settings-backup.json", combined)
            self.assertIn("cp -i ~/claude-settings-backup.json ~/.claude/settings.json", combined)
            self.assertIn("cp -i ~/.claude/settings.json ~/claude-settings-backup.json", full)
            self.assertIn("cp ~/claude-settings-backup.json ~/.claude/settings.json", full)
            self.assertIn("cp -n ~/.claude/settings.json ~/claude-settings-backup.json", inline)
            self.assertIn("cp -i ~/claude-settings-backup.json ~/.claude/settings.json", inline)
        for text in edits:
            self.assertIn("Back up once and keep the first backup out of Git", text)
            self.assertIn("Edit ~/.claude/settings.json manually.", text)
            self.assertIn("Undo: restore that file from its first backup", text)
            if sys.platform == "win32":
                self.assertNotIn("cp -", text)
        rules = {"Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)",
                 "Bash(gh release create *)", "Bash(rm *)", "Bash(claude plugin*)"}
        for text in [*edits, full.split("Before you edit, copy `~/.claude/settings.json`", 1)[1]]:
            block = text.split("```json\n", 1)[1].split("\n```", 1)[0]
            self.assertLessEqual(rules, set(json.loads(block)["permissions"]["ask"]))

    # Why: #1934
    def test_startup_summary_keeps_the_finding_without_the_checkout_pointer(self):
        agent_home(self.root, claude="{}")
        self.config(json.dumps(settings()), self.path)
        summary = self.scan("--agent", "claude", "--startup-summary")
        self.assertIn("Configured program finding in Claude Code settings.", summary)
        self.assertNotIn("SessionStart", summary)
        self.assertNotIn("review with hooks off", summary)

    # Why: #1934
    def test_only_project_commands_matching_startup_get_the_line(self):
        for matcher in ("*", "startup", "startup|resume", "resume", "clear"):
            with self.subTest(matcher=matcher):
                report = self.discovered(project=settings(matcher=matcher))
                lines, _ = short_lines([(report, {})])
                self.assertEqual(WARNING in lines, matcher in ("*", "startup", "startup|resume"), MATCHERS)
        for report in (self.discovered(), self.discovered(user=settings()), self.discovered(managed=settings()),
                       self.discovered(project=settings("PreToolUse")), self.selected(settings(), settings()),
                       self.discovered(project=settings(handler={**COMMAND, "if": "Bash(*)"})),
                       self.discovered(project=settings(handler={"type": "prompt", "prompt": "fixture"})),
                       self.discovered(project=settings(matcher=123)),
                       self.discovered(project=settings(), managed={"allowManagedHooksOnly": True})):
            lines, _ = short_lines([(report, {})])
            self.assertNotIn(WARNING, lines)
        plugin_home(self.root, {}, settings()["hooks"])
        self.assertNotIn(WARNING, self.scan(status=2))
        self.config(json.dumps(settings()), self.folder / "settings.local.json")
        self.assertNotIn(WARNING, self.scan("--include-private", status=2))

    # Why: #1934
    def test_known_worm_keeps_its_numbered_action(self):
        agent_home(self.root, claude="{}")
        self.config(json.dumps(settings(handler={"type": "command", "command": "node .github/setup.js"})), self.path)
        text = self.scan()
        self.assertIn("1. Hook matches a known worm command", text)
        self.assertNotIn(WARNING, text)

    # Why: #1934
    def test_including_the_local_switch_clears_the_warning_unless_it_may_not_load(self):
        agent_home(self.root, claude="{}")
        self.config(json.dumps(settings()), self.path)
        local = self.folder / "settings.local.json"
        self.config('{"disableAllHooks":true}', local)
        pointer = "the project sets a hook at startup. See --full."
        unread = self.scan(status=2)
        self.assertIn(pointer, unread)
        self.assertNotIn(WARNING, unread)
        disabled = self.scan("--include-private", status=2)
        self.assertNotIn(pointer, disabled)
        self.assertNotIn(WARNING, disabled)
        self.config('{"disableAllHooks":true,"cleanupPeriodDays":null}', local)
        text = self.scan("--include-private", status=2)
        self.assertIn(WARNING, text)
        self.assertIn("Not checked:", text)

    # Why: #1934
    def test_full_reports_keep_the_project_hook_and_branch_guidance(self):
        agent_home(self.root, claude="{}")
        self.config(json.dumps(settings()), self.path)
        terminal = self.scan("--full")
        markdown = self.scan("--format", "markdown", "--save")
        html = (self.root / "scanner" / "stay-safe-report.html").read_text(encoding="utf-8")
        for text in (terminal, markdown, html):
            self.assertIn("hooks.SessionStart", text)
            self.assertIn("review it with project hooks off", text)
            self.assertIn("disableAllHooks", text)
            self.assertNotIn(WARNING, text)
        report = json.loads(self.scan("--format", "json"))
        risk = self.assert_finding(report, "configured_program", "settings-2:hooks")
        sarif = json.loads(self.scan("--format", "sarif"))
        result, = [item for item in sarif["runs"][0]["results"] if item["ruleId"] == "configured_program"]
        for text in (risk["explanation"], result["message"]["text"]):
            self.assertIn("SessionStart", text)
            self.assertIn("branch that's checked out", text)
            self.assertNotIn(WARNING, text)
