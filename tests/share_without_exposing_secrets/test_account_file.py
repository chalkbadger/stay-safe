import json

from tests.support import REPORT, ConfigCase, agent_home, copy_checkout, run_checkout, run_home

ACCOUNT = {
    "oauthAccount": {"accountUuid": "seed-account-uuid", "emailAddress": "seed-person@seed-mail.example",
                     "organizationUuid": "seed-org-uuid", "organizationName": "Seed Org Name"},
    "userID": "seed-user-id-0123456789abcdef",
    "primaryApiKey": "sk-ant-seed-api-key",
    "customApiKeyResponses": {"approved": ["seed-approved-key"]},
    "email": "seed-other@seed-mail.example",
    "projects": {"/seed-project-path": {"allowedTools": ["seed-tool"], "lastSessionId": "seed-session",
                                        "enabledMcpServers": ["seed-other-enabled"],
                                        "disabledMcpServers": ["seed-other-disabled"],
                                        "mcpServers": {"seed-other-server": {
                                            "command": "npx", "env": {"API_TOKEN": "seed-other-token"}}}}},
    "mcpServers": {"github": {"command": "npx", "args": ["-y", "./seed-package"],
                              "env": {"GITHUB_TOKEN": "seed-mcp-token"}}},
}
VALUES = ("seed-account-uuid", "seed-person@seed-mail.example", "seed-org-uuid", "Seed Org Name",
          "seed-user-id-0123456789abcdef", "sk-ant-seed-api-key", "seed-approved-key", "seed-other@seed-mail.example",
          "seed-project-path", "seed-session", "seed-mcp-token", "seed-package", "seed-mail", "seed-tool",
          "seed-other-server", "seed-other-token", "seed-this-session", "seed-this-account@seed-mail.example",
          "seed-local-host", "seed-local-token", "seed-history-prompt", "seed-other-enabled", "seed-other-disabled",
          "seed-this-disabled")
THIS_PROJECT = {"allowedTools": ["seed-tool"], "lastSessionId": "seed-this-session",
                "history": [{"display": "seed-history-prompt"}],
                "oauthAccount": {"emailAddress": "seed-this-account@seed-mail.example"},
                "enabledMcpServers": ["computer-use"], "disabledMcpServers": ["seed-this-disabled"],
                "mcpServers": {"local": {"type": "http", "url": "https://seed-local-host.example/mcp",
                                         "headers": {"Authorization": "Bearer seed-local-token"}}}}


class AccountFileTests(ConfigCase):
    def test_account_values_in_claude_json_stay_out_of_every_format_and_the_saved_page(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default"}}))
        folder = self.root / "work"
        folder.mkdir()
        account = {**ACCOUNT, "projects": {**ACCOUNT["projects"], str(folder.resolve()): THIS_PROJECT}}
        (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
        outputs = []
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            run = run_home(home, "--agent", "claude", *arguments, cwd=folder)
            outputs.append(run.stdout + run.stderr)
        report = json.loads(outputs[2])
        self.assertEqual([entry["name"] for entry in report["catalog"] if entry["source"] == "user-mcp"
                          and entry["kind"] == "MCP server"], ["mcpServers.github"])
        self.assertEqual([entry["name"] for entry in report["catalog"] if entry["source"] == "local-mcp"
                          and entry["kind"] == "MCP server"], ["mcpServers.local"])
        self.assertIn("local-mcp:computer-use", [risk["entry"] for risk in report["risks"]])
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertIn("MCP server <code>github</code>", page)
        outputs += [saved.stdout + saved.stderr, page]
        for output in outputs:
            for value in (*VALUES, str(folder.resolve())):
                self.assertNotIn(value, output)

    # Why: #481
    def test_trust_marks_show_without_project_keys_or_adjacent_account_values(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        folder = self.root / "seed-current-trust-path"
        folder.mkdir()
        other = self.root / "seed-other-trust-path"
        invalid = self.root / "seed-invalid-trust-path"
        account = {**ACCOUNT, "projects": {
            str(folder.resolve()): {**THIS_PROJECT, "hasTrustDialogAccepted": True},
            str(other.resolve()): {"hasTrustDialogAccepted": True, "email": "seed-other-trust-email"},
            str(invalid.resolve()): {"hasTrustDialogAccepted": {"token": "seed-invalid-trust-token"}},
        }}
        (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
        outputs = []
        for format_name in ("markdown", "json", "sarif"):
            run = run_home(home, "--agent", "claude", "--format", format_name, cwd=folder)
            self.assertTrue(run.stdout)
            outputs.append(run.stdout + run.stderr)
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / REPORT).read_text(encoding="utf-8")
        outputs.extend((saved.stdout + saved.stderr, page))
        for output in (outputs[0], outputs[1], page):
            self.assertIn("records 2 folders marked as trusted in total", output)
        for output in outputs:
            for value in (*VALUES, folder.name, other.name, invalid.name,
                          "seed-other-trust-email", "seed-invalid-trust-token"):
                self.assertNotIn(value, output)

    # Why: #923
    def test_broad_trust_findings_and_unchecked_paths_keep_account_data_private(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}').resolve()
        folder = self.root.resolve() / "workspace"
        folder.mkdir()
        unsafe = str(folder / "seed-unchecked-trust-path") + "\x00"
        projects = {str(home): {"hasTrustDialogAccepted": True, "email": "seed-broad-trust-email"},
                    unsafe: {"hasTrustDialogAccepted": True, "token": "seed-unchecked-trust-token"}}
        (home / ".claude.json").write_text(json.dumps({**ACCOUNT, "projects": projects}), encoding="utf-8")
        outputs = []
        for format_name in ("markdown", "json", "sarif"):
            run = run_home(home, "--agent", "claude", "--format", format_name, cwd=folder)
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertIn("your home folder", run.stdout)
            self.assertIn("1 marked path could not be checked", run.stdout)
            outputs.append(run.stdout + run.stderr)
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        self.assertEqual(saved.returncode, 2, saved.stderr)
        page = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertIn("your home folder", page)
        self.assertIn("1 marked path could not be checked", page)
        for output in (*outputs, saved.stderr, page):
            for private in (*VALUES, str(home), "seed-unchecked-trust-path", "seed-broad-trust-email",
                            "seed-unchecked-trust-token"):
                self.assertNotIn(private, output)
