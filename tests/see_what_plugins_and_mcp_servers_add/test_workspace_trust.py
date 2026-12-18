import json

from tests.workspace_trust_support import DEFAULT, DIALOG, DOCS, MARKED, MCP, UNKNOWN, UNMARKED, WorkspaceTrustCase


class ProjectMcpTrust(WorkspaceTrustCase):
    # Why: #924
    def test_project_server_approval_and_header_helper_have_different_trust_conditions(self):
        self.write_settings(enableAllProjectMcpServers=True)
        servers = {"project": {"command": "./fixture-program"},
                   "remote": {"type": "http", "url": "https://fixture.invalid",
                              "headers": {"Authorization": "fixture-value"}, "headersHelper": "./fixture-helper"}}
        (self.project / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        for value, parent in ((True, False), (True, True), (None, False)):
            with self.subTest(docs=DOCS, value=value, parent=parent):
                if value is None:
                    self.account.unlink()
                else:
                    self.mark(value, parent=parent)
                markdown, report = self.reports(status=2)
                with self.subTest(row="server"):
                    for text in self.finding(markdown, report, MCP):
                        for phrase in ("start the servers in `.mcp.json` without asking", "`settingSources`",
                                       "includes project settings"):
                            self.assertIn(phrase, text)
                        if parent:
                            self.assertIn(UNMARKED, text)
                            self.assertIn("The repository's own approval does not count", text)
                        elif value:
                            self.assertIn(MARKED, text)
                            self.assertIn("repository's approval", text)
                        else:
                            self.assertIn(UNKNOWN, text)
                            self.assertIn("without exact-folder trust", text)
                with self.subTest(row="helper"):
                    gap, = [gap for gap in report["inspection_gaps"] if "Server remote sets headersHelper" in gap]
                    helper = report.get("gap_notes", {}).get(gap, "")
                    self.assertIn(helper, markdown)
                    if value and not parent:
                        self.assertIn(MARKED, helper)
                        self.assertIn("`headersHelper`", helper)
                    else:
                        for phrase in (DIALOG, "`claude -p` and SDK sessions skip", "static `headers`"):
                            self.assertIn(phrase, helper)

    # Why: #924
    def test_project_false_only_overrides_user_server_approval_when_the_workspace_is_trusted(self):
        (self.home / ".claude" / "settings.json").write_text(
            json.dumps({**DEFAULT, "enableAllProjectMcpServers": True}), encoding="utf-8")
        self.write_settings(enableAllProjectMcpServers=False)
        (self.project / ".mcp.json").write_text(
            '{"mcpServers":{"project":{"command":"./fixture-program"}}}', encoding="utf-8")
        for value in (True, False):
            with self.subTest(value=value):
                self.mark(value)
                markdown, report = self.reports()
                for text in self.finding(markdown, report, MCP):
                    self.assertIn("an interactive session asks you before starting it", text)
                    if value:
                        self.assertIn(MARKED + " for the project's override of the user approval", text)
                    else:
                        self.assertIn(UNMARKED, text)
                        self.assertIn("the user approval still applies", text)
