import json
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home


class AcceptEdits(ConfigCase):
    # Why: #1675
    def test_only_accept_edits_warns_about_edits_after_a_reply_and_names_manual_review(self):
        paths = [self.config(json.dumps({"permissions": {"defaultMode": mode}}), f"{i}.json")
                 for i, mode in enumerate(("default", "plan", "manual", "acceptEdits"))]
        report = inspect(paths)
        self.assertEqual([risk["entry"] for risk in report["risks"] if risk["rule"] == "accept_edits"],
                         ["settings-4:permissions.defaultMode"])
        for output in ("markdown", "plain", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output).replace("`", "")
                for part in ("If Accept Edits applies", "reply", "working directory", "without asking",
                             "Manual", "permissions.defaultMode", "Yes, manually approve edits", "CLI"):
                    self.assertIn(part, text)

    # Why: #1675
    def test_project_accept_edits_is_qualified_for_vs_code(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        (self.root / ".claude").mkdir()
        self.config('{"permissions":{"defaultMode":"acceptEdits"}}', ".claude/settings.json")
        result = run_home(home, "--agent", "claude", "--format", "json", "--fail-on-findings", cwd=self.root)
        self.assertEqual(result.returncode, 3, result.stderr)
        risk = self.assert_finding(json.loads(result.stdout), "accept_edits", "settings-2:permissions.defaultMode")
        self.assertIn("VS Code", risk["explanation"])

    # Why: #1675
    def test_managed_accept_edits_points_to_the_administrator(self):
        path = self.config('{"permissions":{"defaultMode":"default"}}')
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"permissions": {"defaultMode": "acceptEdits"}})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        finding, = self.findings_for_rule(report, "accept_edits")
        self.assertIn("administrator", finding["advice"])
        self.assertEqual(finding["configured_evidence"], ["acceptEdits"])
        self.assertIn("managed-settings.json", render(report))

    # Why: #1675
    def test_cloud_keeps_configured_accept_edits_without_the_desktop_fix(self):
        path = self.config('{"permissions":{"defaultMode":"acceptEdits"}}')
        project = {"discovered": True, "scopes": ["project"], "discovered_files": {"settings-1": ".claude/settings.json"}}
        for options in ({**project, "cloud": True}, {"hosted": True}, project):
            with self.subTest(options=options):
                report = inspect([path], **options)
                desktop = options is project
                self.assertEqual(len(self.findings_for_rule(report, "accept_edits")), int(desktop))
                for output in ("markdown", "plain", "json", "sarif"):
                    text = render(report, output)
                    self.assertEqual("Yes, manually approve edits" in text, desktop)
                    self.assertEqual("Choose Manual" in text, desktop)
                    if output != "sarif":
                        self.assertIn("acceptEdits", text)
