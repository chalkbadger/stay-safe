import json

from tests.workspace_trust_support import (
    ALLOW, DEFAULT, DIALOG, HEADLESS, MARKED, UNKNOWN, UNMARKED, WorkspaceTrustCase,
)


class ProjectTrustLimits(WorkspaceTrustCase):
    # Why: #924
    def test_missing_or_invalid_trust_stays_unknown_in_the_project_allow_finding(self):
        self.write_settings(permissions={**DEFAULT["permissions"], "allow": ["Bash(git status)"]})
        for value in (None, "invalid"):
            with self.subTest(value=value):
                if value:
                    self.mark(value)
                markdown, report = self.reports(status=2 if value else 0)
                for text in self.finding(markdown, report, ALLOW):
                    for phrase in (UNKNOWN, DIALOG, HEADLESS, "Without exact-folder trust"):
                        self.assertIn(phrase, text)
                    for phrase in (MARKED, UNMARKED):
                        self.assertNotIn(phrase, text)

    # Why: #924
    def test_changing_the_mark_does_not_change_other_findings_or_selected_snapshots(self):
        user_file = self.home / ".claude" / "settings.json"
        user_file.write_text(json.dumps({
            "permissions": {"defaultMode": "default", "allow": ["WebFetch"]},
            "sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "autoAllowBashIfSandboxed": False,
                        "failIfUnavailable": True, "filesystem": {"allowWrite": ["~"]}},
        }), encoding="utf-8")
        self.write_settings(hooks={"SessionStart": [{"hooks": [{"type": "command", "command": "fixture-hook"}]}]},
                            env={"GITHUB_TOKEN": "fixture-token"}, apiKeyHelper="fixture-helper")
        skill = self.project / ".claude" / "skills" / "demo"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: demo\nallowed-tools: Bash\nhooks:\n  PreToolUse: []\n---\nFixture.\n", encoding="utf-8")
        selected = self.project / "selected.json"
        selected.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": ["Bash"]}}),
                            encoding="utf-8")
        reports = []
        for value in (False, True):
            self.mark(value)
            markdown, report = self.reports(status=2)
            risks = {risk["entry"]: risk for risk in report["risks"]}
            user_write = risks["settings-1:sandbox.filesystem.allowWrite"]
            self.assertEqual(user_write["rule"], "sandbox_broad_writes")
            self.assertNotIn("workspace_trust", user_write)
            self.assertNotIn("additionalDirectories", markdown)
            for entry in ("settings-1:permissions.allow.1", "settings-2:hooks",
                          "settings-2:env", "settings-2:apiKeyHelper"):
                self.assertIn(entry, risks)
            reports.append((risks, report["inspection_gaps"], self.reports("--config", str(selected))))
        self.assertEqual(reports[0], reports[1])
