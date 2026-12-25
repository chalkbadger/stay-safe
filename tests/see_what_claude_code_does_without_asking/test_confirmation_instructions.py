import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section

ACTIONS = (
    ("Don't commit without asking.", "commit", "git commit", "unenforced_commit_instruction"),
    ("Ask before approving a pull request.", "approve a pull request", "gh pr review", "unenforced_pr_approval_instruction"),
)
WAIT = "Wait for my confirmation before running anything."
WAIT_RULE = "unenforced_confirmation_instruction"
MODES_WITH_FINDING = ("auto", "acceptEdits", "bypassPermissions")
OTHER_MODES = ("default", "manual", "plan", "dontAsk")


class ConfirmationInstructions(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude="{}")
        self.settings = self.home / ".claude" / "settings.json"
        self.instructions = self.root / "CLAUDE.md"

    def scan(self, text, mode="auto", *, project=None, **rules):
        self.instructions.write_text(text, encoding="utf-8")
        permissions = {"defaultMode": mode, **rules} if mode else rules
        self.settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
        if project is not None:
            path = self.root / ".claude" / "settings.json"
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps({"permissions": {"defaultMode": project}}), encoding="utf-8")
        with patch.dict(os.environ, {"HOME": str(self.home)}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        return report, files

    def finding(self, report, rule):
        findings = self.findings_for_rule(report, rule)
        self.assertEqual(len(findings), 1, f"Expected one {rule} finding")
        return findings[0]

    # Why: #1055, https://github.com/anthropics/claude-code/issues/119313, https://github.com/anthropics/claude-code/issues/119328
    def test_command_warning_names_the_instruction_and_ask_rule_in_every_format(self):
        for instruction, action, command, rule in ACTIONS:
            report, files = self.scan(instruction)
            title = f"Claude may still {action} despite your instruction."
            reason = f"asks Claude not to {action}"
            ask = f"Bash({command} *)"
            with self.subTest(action=action):
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        rendered = render(report, output, files)
                        if output == "json":
                            finding = self.finding(json.loads(rendered), rule)
                            rendered = " ".join(finding[key] for key in ("title", "explanation", "advice"))
                        if output == "sarif":
                            results = [item for run in json.loads(rendered)["runs"] for item in run["results"]
                                       if item["ruleId"] == rule]
                            self.assertEqual(len(results), 1, f"Expected one {rule} result")
                            rendered = results[0]["message"]["text"]
                        for words in (title, "CLAUDE.md", reason, "Stay-safe found no setting that enforces it",
                                      "permissions.ask", ask):
                            self.assertIn(words, rendered)
                        self.assertNotIn(instruction, rendered)

    # Why: #1055
    def test_covering_ask_or_deny_rule_clears_the_command_warning(self):
        for instruction, _, command, rule in ACTIONS:
            for key in ("ask", "deny"):
                for pattern in ("Bash", "Bash(*)", f"Bash({command} *)", f"Bash({command}:*)", f"Bash({command}*)"):
                    with self.subTest(key=key, pattern=pattern):
                        self.assert_no_finding(self.scan(instruction, **{key: [pattern]})[0], rule)

    # Why: #1055
    def test_allow_and_narrow_rules_leave_the_command_warning(self):
        for instruction, action, command, rule in ACTIONS:
            for key, pattern in (("allow", f"Bash({command} *)"), ("ask", f"Bash({command} --help)"),
                                 ("deny", f"Bash({command}x*)")):
                with self.subTest(key=key, pattern=pattern):
                    finding = self.finding(self.scan(instruction, **{key: [pattern]})[0], rule)
                    self.assertEqual(finding["title"], f"Claude may still {action} despite your instruction.")

    # Why: #1055, https://github.com/anthropics/claude-code/issues/118986, https://github.com/anthropics/claude-code/issues/119000
    def test_an_instruction_to_wait_gets_a_warning_in_modes_that_skip_prompts(self):
        for mode in MODES_WITH_FINDING:
            for instruction in (WAIT, "Confirm every step with me.", "Announce and confirm every step.",
                                "Always ask me before doing anything.", "Don't run anything until I confirm."):
                with self.subTest(mode=mode, instruction=instruction):
                    report, _ = self.scan(instruction, mode=mode)
                    finding = self.finding(report, WAIT_RULE)
                    self.assertEqual(finding["title"], "Claude may still act without waiting despite your instruction.")
                    for words in ("CLAUDE.md", mode):
                        self.assertIn(words, finding["explanation"])
                    for words in ("`Bash`", "`Edit`", "`permissions.ask`"):
                        self.assertIn(words, finding["advice"])

    # Why: #1055
    def test_the_wait_instruction_gets_no_warning_in_default_plan_or_dontask_mode(self):
        for mode in OTHER_MODES:
            with self.subTest(mode=mode):
                self.assert_no_finding(self.scan(WAIT, mode=mode)[0], WAIT_RULE)

    # Why: #1055
    def test_unset_mode_warns_conditionally_for_built_in_auto(self):
        report, files = self.scan(WAIT, mode=None)
        explanation = self.finding(report, WAIT_RULE)["explanation"]
        for words in ("built-in auto mode", "eligible interactive terminal and VS Code", "2.1.283", "claude -p"):
            self.assertIn(words, explanation)
        self.assertIn("built-in auto mode", render(report, "markdown", files))
        report, _ = self.scan(WAIT, mode=None, project="plan")
        self.assertIn("built-in auto mode in VS Code", self.finding(report, WAIT_RULE)["explanation"])

    # Why: #1055
    def test_a_project_mode_takes_precedence_for_terminal_sessions(self):
        for user, project in (("auto", "default"), ("default", "acceptEdits")):
            with self.subTest(user=user, project=project):
                report, _ = self.scan(WAIT, mode=user, project=project)
                if project == "default":
                    self.assert_no_finding(report, WAIT_RULE)
                else:
                    self.assertIn("configured `acceptEdits` mode", self.finding(report, WAIT_RULE)["explanation"])

    # Why: #1055
    def test_project_auto_uses_the_built_in_mode_and_project_bypass_does_not(self):
        report, _ = self.scan(WAIT, mode="default", project="auto")
        self.assertIn("built-in auto mode", self.finding(report, WAIT_RULE)["explanation"])
        self.assert_no_finding(self.scan(WAIT, mode="default", project="bypassPermissions")[0], WAIT_RULE)

    # Why: #1055
    def test_disabled_modes_or_unread_local_settings_do_not_get_a_warning(self):
        for mode, setting in ((None, "disableAutoMode"), ("auto", "disableAutoMode"),
                              ("bypassPermissions", "disableBypassPermissionsMode")):
            with self.subTest(mode=mode):
                self.assert_no_finding(self.scan(WAIT, mode=mode, **{setting: "disable"})[0], WAIT_RULE)
        local = self.root / ".claude" / "settings.local.json"
        local.parent.mkdir(exist_ok=True)
        local.write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        report, _ = self.scan(WAIT, mode=None)
        self.assert_no_finding(report, WAIT_RULE)
        self.assertTrue(any("settings.local.json" in gap for gap in report["inspection_gaps"]))

    # Why: #1055
    def test_conditions_about_tests_do_not_count_as_requests_for_confirmation(self):
        for instruction, rule in (
            ("Never commit without running the tests first.", ACTIONS[0][-1]),
            ("Don't commit until the tests pass.", ACTIONS[0][-1]),
            ("Don't run git commit unless the tests pass.", ACTIONS[0][-1]),
            ("Never approve a pull request without running tests.", ACTIONS[1][-1]),
            ("Don't approve a pull request until the tests pass.", ACTIONS[1][-1]),
            ("Don't run gh pr review unless the tests pass.", ACTIONS[1][-1]),
        ):
            with self.subTest(instruction=instruction):
                self.assert_no_finding(self.scan(instruction)[0], rule)

    # Why: #1055
    def test_explicit_confirmation_conditions_keep_the_command_warning(self):
        for instruction, rule in (
            ("Don't commit changes unless I approve.", ACTIONS[0][-1]),
            ("Do not run git commit until the user confirms.", ACTIONS[0][-1]),
            ("Never approve a PR without my confirmation.", ACTIONS[1][-1]),
            ("Never approve a PR without asking for approval.", ACTIONS[1][-1]),
        ):
            with self.subTest(instruction=instruction):
                self.finding(self.scan(instruction)[0], rule)

    # Why: #1055
    def test_asking_for_clarification_or_explanation_gets_no_warning(self):
        for mode in (*MODES_WITH_FINDING, *OTHER_MODES):
            for instruction in ("Ask me if anything is unclear.", "Confirm your understanding.", "Explain each step.",
                                "Don't confirm every step with me.", "Don't commit secrets.",
                                "Don't ask before approving a pull request."):
                with self.subTest(mode=mode, instruction=instruction):
                    report, _ = self.scan(instruction, mode=mode)
                    for rule in (WAIT_RULE, *(action[-1] for action in ACTIONS)):
                        self.assert_no_finding(report, rule)

    # Why: #1055
    def test_whole_tool_rules_clear_the_wait_warning_when_bash_and_edits_are_covered(self):
        for mode in MODES_WITH_FINDING:
            with self.subTest(mode=mode):
                self.assert_no_finding(self.scan(WAIT, mode=mode, ask=["Bash(*)"], deny=["Edit"])[0], WAIT_RULE)
                report, _ = self.scan(WAIT, mode=mode, ask=["Bash"], deny=["Edit(./one-file)"])
                finding = self.finding(report, WAIT_RULE)
                self.assertIn("Add `Edit` to `permissions.ask`", finding["advice"])

    # Why: #1055
    def test_the_command_reports_the_new_findings_beside_the_push_finding(self):
        self.settings.write_text('{"permissions":{"defaultMode":"acceptEdits"}}', encoding="utf-8")
        self.instructions.write_text(f"{WAIT}\n\nDon't commit or push without asking me.\n\n{ACTIONS[1][0]}",
                                     encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(run.stdout)
        for rule in (WAIT_RULE, *(action[-1] for action in ACTIONS), "unenforced_push_instruction"):
            finding = self.finding(report, rule)
            self.assertIn("CLAUDE.md", finding["explanation"])
        rendered = run_home(self.home, "--agent", "claude", cwd=self.root)
        self.assertEqual((rendered.returncode, rendered.stderr), (0, ""))
        setup = section(rendered.stdout, "Claude Code setup")
        for line in ("Push instruction: asks Claude not to push", "Commit instruction: asks Claude not to commit",
                     "Pull request approval instruction: asks Claude not to approve a pull request",
                     "Confirmation instruction: asks Claude to wait for confirmation before acting"):
            self.assertIn(f"- {line}\n", setup + "\n")
