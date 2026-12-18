from tests.workspace_trust_support import (
    ALLOW, DIALOG, DIRECTORIES, DOCS, HEADLESS, MARKED, UNMARKED, WorkspaceTrustCase,
)


class ProjectPermissionTrust(WorkspaceTrustCase):
    # Why: #924
    def test_project_allowances_explain_exact_trust_and_which_sessions_use_them(self):
        self.write_settings(permissions={"defaultMode": "default", "allow": ["Bash(git status)", "mcp__vault__*"],
                                         "additionalDirectories": ["~"]},
                            sandbox={"enabled": True, "allowUnsandboxedCommands": False,
                                     "autoAllowBashIfSandboxed": False, "failIfUnavailable": True})
        (self.project / ".mcp.json").write_text(
            '{"mcpServers":{"vault":{"type":"http","url":"https://fixture.invalid"}}}', encoding="utf-8")
        for value, parent in ((True, False), (False, False), (True, True)):
            with self.subTest(docs=DOCS, value=value, parent=parent):
                self.mark(value, parent=parent)
                markdown, report = self.reports(status=2)
                for entry, setting in ((ALLOW, "allow rule"), ("settings-2:permissions.allow.2", "allow rule"),
                                       (DIRECTORIES, "additionalDirectories")):
                    with self.subTest(entry=entry):
                        for text in self.finding(markdown, report, entry):
                            if entry == DIRECTORIES:
                                self.assertIn("Sandbox deny rules and protected paths can still limit writes", text)
                            if value and not parent:
                                self.assertIn(MARKED, text)
                                self.assertIn(setting, text)
                                self.assertNotIn(UNMARKED, text)
                            else:
                                for phrase in (UNMARKED, DIALOG, HEADLESS, "Trusting a parent folder does not count"):
                                    self.assertIn(phrase, text)
                                self.assertNotIn(MARKED, text)
