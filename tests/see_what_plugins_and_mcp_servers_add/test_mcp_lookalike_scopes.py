from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import McpPackageCase
from tests.support import section

SCOPE_WARNING = "may belong to someone else"
CREDENTIAL_WARNING = "Check before running"
PIN_ADVICE = "pin a reviewed version to limit future changes"


class McpLookalikeScopeTests(McpPackageCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def risk(self, report, name):
        found, = [risk for risk in report["risks"] if risk["entry"].endswith(f":mcpServers.{name}")]
        return found

    # Why: #922
    def test_unpinned_lookalike_scopes_show_the_package_warning_and_vendor_advice(self):
        servers = {
            "unrelated-nickname": {"command": "npx", "args": ["-y", "@anthropic/mcp-github"]},
            "docs": {"command": "bunx", "args": ["@context7/mcp-server"]},
            "range": {"command": "npx", "args": ["@anthropic/other@^1.2"]},
            "tag": {"command": "bunx", "args": ["@context7/other@latest"]},
        }
        home, folder = self.project(servers)
        report = self.report(home, folder)
        for name, package, vendor, scope in (
            ("unrelated-nickname", "@anthropic/mcp-github", "Anthropic", "@anthropic-ai"),
            ("docs", "@context7/mcp-server", "Context7", "@upstash"),
            ("range", "@anthropic/other", "Anthropic", "@anthropic-ai"),
            ("tag", "@context7/other", "Context7", "@upstash"),
        ):
            with self.subTest(server=name):
                risk = self.risk(report, name)
                self.assertIn(f"`{package}`", risk["explanation"])
                self.assertIn(SCOPE_WARNING, risk["explanation"])
                self.assertIn(f"{vendor}’s documented package", risk["advice"])
                self.assertIn(f"`{scope}`", risk["advice"])
                self.assertIn(PIN_ADVICE, risk["advice"])
        findings = section(self.scan(home, folder).stdout, "Claude Code findings")
        self.assertEqual(findings.count(SCOPE_WARNING), len(servers))
        self.assertEqual(findings.count(PIN_ADVICE), len(servers))

    # Why: #922
    def test_only_configured_credentials_raise_the_warning_urgency(self):
        configs = {
            "github": {"env": {"GITHUB_TOKEN": "seed-github"}},
            "slack": {"env": {"slack_bot_token": "seed-slack"}},
            "authorization": {"headers": {"aUtHoRiZaTiOn": "Bearer seed-header"}},
            "key-header": {"headers": {"X-API-KEY": "seed-key"}},
            "ordinary": {"env": {"LOG_LEVEL": "debug"}, "headers": {"Accept": "application/json"}},
            "empty": {"env": {"GITHUB_TOKEN": ""}, "headers": {"Authorization": " "}},
            "nonstring": {"env": {"SLACK_BOT_TOKEN": True}, "headers": {"Authorization": ["seed"]}},
            "no-settings": {},
        }
        servers = {name: {"command": "npx", "args": ["-y", "@anthropic/mcp-github"], **config}
                   for name, config in configs.items()}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        for name in configs:
            with self.subTest(server=name):
                explanation = self.risk(report, name)["explanation"]
                self.assertIn(SCOPE_WARNING, explanation)
                if name in ("github", "slack", "authorization", "key-header"):
                    self.assertIn(CREDENTIAL_WARNING, explanation)
                    self.assertIn("This server has a credential configured", explanation)
                else:
                    self.assertNotIn(CREDENTIAL_WARNING, explanation)
                    self.assertNotIn("credential configured", explanation)

    # Why: #922
    def test_exact_pins_and_other_scopes_keep_the_usual_finding(self):
        packages = {
            "exact-anthropic": "@anthropic/mcp-github@1.2.3",
            "exact-context": "@context7/mcp-server@1.2.3",
            "anthropic-docs": "@anthropic-ai/mcp-server",
            "context-docs": "@upstash/context7-mcp",
            "other-scope": "@microsoft/mcp-server",
            "similar-prefix": "@context7-tools/mcp-server",
            "unscoped": "anthropic",
        }
        servers = {name: {"command": "npx", "args": [package], "env": {"GITHUB_TOKEN": "seed-github"}}
                   for name, package in packages.items()}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        for name, package in packages.items():
            with self.subTest(server=name):
                risk = self.risk(report, name)
                self.assertIn(f"tool ID is `npm:{package}`", risk["explanation"])
                self.assertNotIn(SCOPE_WARNING, risk["explanation"])
                self.assertNotIn(CREDENTIAL_WARNING, risk["explanation"])
                self.assertNotIn(PIN_ADVICE, risk["advice"])
