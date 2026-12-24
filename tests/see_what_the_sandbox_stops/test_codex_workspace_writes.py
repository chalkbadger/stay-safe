import json
import re

from tests.support import ConfigCase, ReportRuns, closing_line, finding_items


RULE = "workspace_write_without_prompts"
TITLE = ("Commands Codex runs without asking can delete or change files in your workspace and its writable "
         "folders, including files other programs run later.")
BACKUPS = "Keep backups and anything you can't lose outside the workspace and `writable_roots`."
PLAN_MODE_TIP = "Start Codex with `--sandbox read-only` to limit writes during planning."
INCIDENT = "deletion-d80592"


class CodexWorkspaceWritesTests(ConfigCase, ReportRuns):
    # Why: #1237, #1300
    def test_workspace_write_finding_names_the_risk_advice_and_incidents(self):
        for approval in ('approval_policy = "on-request"', 'approval_policy = "never"', ""):
            path = self.config(f'{approval}\nsandbox_mode = "workspace-write"\n')
            args = ("--agent", "codex", "--config", str(path))
            status = 0 if approval else 2
            with self.subTest(approval=approval, output="markdown"):
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertEqual((markdown.returncode, markdown.stderr),
                                 (status, "" if approval else closing_line(markdown.stdout)))
                findings = [item for item in finding_items(markdown.stdout) if f"Rule `{RULE}`" in item]
                self.assertEqual(len(findings), 1, f"Expected one {RULE} finding")
                finding, = findings
                self.assertIn(f"**{TITLE}**", finding)
                self.assertIn(f"*What to do:* {BACKUPS}\n\n", finding)
                self.assertEqual(re.findall(r"\[([\w-]+)\]\([^)]*/incidents/[^)]*\.md\)", finding),
                                 [INCIDENT])
                self.assertIn(f"/incidents/{INCIDENT}.md", finding)
                self.assertEqual(markdown.stdout.count("Start Codex with `--sandbox read-only`"), 1)
                self.assertIn(PLAN_MODE_TIP, markdown.stdout)
                group = markdown.stdout.partition("**Command approvals and file access**")[2].split("\n\n**", 1)[0]
                self.assertIn(f"[{TITLE}](#finding-", group)
            with self.subTest(approval=approval, output="json"):
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((result.returncode, result.stderr),
                                 (status, "" if approval else closing_line(result.stdout)))
                risks = [item for item in json.loads(result.stdout)["risks"] if item["rule"] == RULE]
                self.assertEqual(len(risks), 1, f"Expected one {RULE} finding")
                risk, = risks
                self.assertEqual(risk["entry"], "config-1:sandbox_mode")
                self.assertEqual(risk["explanation"], TITLE)
                self.assertEqual(risk["advice"], BACKUPS)
                self.assertEqual(risk["incidents"], [INCIDENT])

    # Why: #1300
    def test_unhandled_or_invalid_approval_policies_omit_the_finding(self):
        for approval in ('approval_policy = "untrusted"', 'approval_policy = "on-failure"',
                         '[approval_policy.granular]\nrules = false', 'approval_policy = "invalid"'):
            with self.subTest(approval=approval):
                path = self.config(f'sandbox_mode = "workspace-write"\n{approval}\n')
                args = ("--agent", "codex", "--config", str(path))
                markdown = self.run_cli(*args, "--format", "markdown")
                result = self.run_cli(*args, "--format", "json")
                self.assertEqual((markdown.returncode, markdown.stderr),
                                 (2, closing_line(markdown.stdout)))
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
                self.assertNotIn(RULE, markdown.stdout)
                self.assertNotIn(RULE, [risk["rule"] for risk in json.loads(result.stdout)["risks"]])

    # Why: #1237
    def test_other_sandbox_modes_and_selected_permission_profiles_omit_the_finding(self):
        for mode, profile in (("read-only", ""), ("danger-full-access", ""),
                              ("workspace-write", 'default_permissions = ":workspace"'),
                              ("workspace-write", 'default_permissions = "named"')):
            with self.subTest(mode=mode, profile=profile):
                path = self.config(f'approval_policy = "on-request"\nsandbox_mode = "{mode}"\n{profile}\n')
                args = ("--agent", "codex", "--config", str(path))
                markdown = self.run_cli(*args, "--format", "markdown")
                self.assertIn("Codex configuration diagnostic", markdown.stdout)
                self.assertNotIn(RULE, markdown.stdout)
                report = json.loads(self.run_cli(*args, "--format", "json").stdout)
                self.assertNotIn(RULE, [item["rule"] for item in report["risks"]])
