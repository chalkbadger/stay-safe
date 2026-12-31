import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render_all
from stay_safe.short_report import short_lines

from tests.skill_command_support import SkillCase
from tests.support import run_home


class SkillGrants(SkillCase):
    # Why: #466
    def test_unknown_grant_or_unreadable_skill_prevents_a_clean_scan(self):
        self.configure(defaultMode="default")
        for value in ("{Bash: private-value}", "Bash(private-value", "\n  - [private-value]", "Bash( )",
                      "WebFetch PowerShell(node *)", None):
            with self.subTest(value=value):
                self.skill.write_bytes(f"---\nallowed-tools: {value}\n---\n".encode() if value else b"\xff")
                result = run_home(self.home, "--agent", "claude", cwd=self.project)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Not checked", result.stdout)
                self.assertIn("SKILL.md", result.stdout)
                self.assertNotIn("We didn't find anything risky", result.stdout)
                for raw in self.reports().values():
                    self.assertIn("SKILL.md", raw)
                    self.assertNotIn("private-value", raw)

    def scan_skill(self, skill, rule):
        skill.write_text(f"---\nallowed-tools: {rule}\n---\nPlain text.\n", encoding="utf-8")
        return self.scan_reports()

    def scan_reports(self):
        with patch.dict(os.environ, {"HOME": str(self.home)}, clear=True):
            args = SimpleNamespace(workspace=None, config=None, rules=None, check_header_credentials=False)
            runs = discover_runs(args, ["claude"], check_launcher=False)
        return ("\n".join(short_lines(runs)[0]), render_all(runs, "markdown"),
                render_all(runs, "json"), render_all(runs, "sarif"))

    # Why: #466
    def test_file_grants_outside_settings_coverage_show_a_private_gap(self):
        self.configure(defaultMode="default")
        personal = self.settings.parent / "skills" / "sk-private-canary" / "SKILL.md"
        personal.parent.mkdir(parents=True)
        for skill in (personal, self.skill):
            for rule in ("Read", "Read(~/.ssh/*)", "Read(~/.npmrc)", "Read(//home/private-value/.aws/*)",
                         "Write(./x/*)", "Edit(./src/*)", "Edit", "Write(*)"):
                with self.subTest(scope=skill.parent.name, rule=rule):
                    short, full, data, sarif = self.scan_skill(skill, rule)
                    for marker in ("private-value", "sk-private-canary", ".npmrc", ".ssh/*", "./x/*", "./src/*"):
                        self.assertNotIn(marker, short + full + data + sarif)
                    self.assertIn("Not checked: 1.", short)
                    self.assertNotIn("We didn't find anything risky", short)
                    self.assertIn("Not checked", full)
                    self.assertNotIn("0 things not checked", full)
                    gap, = json.loads(data)["inspection_gaps"]
                    for phrase in ("allowed-tools", "SKILL.md", rule.partition("(")[0]):
                        self.assertIn(phrase, gap)
                        self.assertIn(phrase, full)
                    invocation, = json.loads(sarif)["runs"][0]["invocations"]
                    self.assertFalse(invocation["executionSuccessful"])
                    warning, = invocation["toolExecutionNotifications"]
                    self.assertEqual(warning["level"], "warning")
                    self.assertIn("SKILL.md", warning["message"]["text"])
            skill.unlink()
        for rule, action in (("Read(~/.ssh/id_rsa)", "Read your SSH keys"),
                             ("Read(~/.aws/credentials)", "Read credential files"),
                             ("Read(./.env)", "Read credential files"),
                             ("Edit(./.env)", "Edit files"), ("Write", "Edit files")):
            with self.subTest(rule=rule):
                short, full, data, sarif = self.scan_skill(self.skill, rule)
                self.assertIn(action, short)
                self.assertIn(action, full)
                self.assertEqual(json.loads(data)["inspection_gaps"], [])
                self.assertTrue(json.loads(sarif)["runs"][0]["invocations"][0]["executionSuccessful"])
        self.skill.write_text("---\nallowed-tools: Read Bash(git push *)\n---\n", encoding="utf-8")
        result = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Not checked", result.stdout)
        self.assertIn("Publish code", result.stdout)

    # Why: #466
    def test_settings_and_skill_grants_agree_on_unchecked_rules(self):
        personal = self.settings.parent / "skills" / "sk-private-canary" / "SKILL.md"
        personal.parent.mkdir(parents=True)
        tools = ("Bash", "Edit", "Write", "WebFetch", "Read", "Glob", "Grep", "WebSearch", "Agent",
                 "Task", "NotebookEdit", "Skill", "TodoWrite", "AskUserQuestion", "EnterPlanMode",
                 "ExitPlanMode", "PowerShell", "Monitor", "mcp__demo", "mcp__demo__sample")
        rules = [rule for tool in tools for rule in (tool, f"{tool}(private-value)")]
        rules.extend(("NotebookEdit(~/x/**)", "Grep(~/.ssh/**)", "Read(~/.ssh/**)", "Bash(git push *)",
                      "Skill(x)", "Agent(x)", "WebFetch(domain:example.invalid)", "mcp__demo__*"))
        for rule in rules:
            self.configure(defaultMode="default", allow=[rule])
            settings = json.loads(self.scan_reports()[2])
            self.configure(defaultMode="default")
            for skill, value in ((self.skill, rule), (self.skill, "\n  - " + rule), (personal, "\n- " + rule)):
                with self.subTest(rule=rule, location=skill.parent.name, form=value):
                    short, full, data, sarif = self.scan_skill(skill, value)
                    skill.unlink()
                    for marker in ("private-value", "sk-private-canary", "~/x/**", ".ssh/**", "example.invalid"):
                        self.assertNotIn(marker, short + full + data + sarif)
                    self.assertNotIn("We didn't find anything risky", short)
                    self.assertNotIn("0 findings, 0 things not checked", full)
                    report = json.loads(data)
                    run, = json.loads(sarif)["runs"]
                    invocation, = run["invocations"]
                    if settings["inspection_gaps"]:
                        self.assertIn("Not checked:", short)
                        self.assertIn("Not checked", full)
                        self.assertIn("allowed-tools", str(report["inspection_gaps"]))
                        self.assertFalse(invocation["executionSuccessful"])
                        self.assertTrue(any(note["level"] == "warning" and "SKILL.md" in note["message"]["text"]
                                            for note in invocation["toolExecutionNotifications"]))
                    else:
                        self.assertFalse(report["inspection_gaps"])
                        self.assertIn("a skill approves it while in use", short)
                        self.assertIn("SKILL.md", full)
                        self.assertIn("SKILL.md", data)
                        self.assertIn("SKILL.md", sarif)
