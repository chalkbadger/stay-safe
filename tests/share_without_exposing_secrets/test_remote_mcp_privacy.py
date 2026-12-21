import html
import json
import re

from tests.support import ConfigCase, REPORT, closing_line, copy_checkout, remote_mcp_configs, run_checkout


class RemoteMcpPrivacyTests(ConfigCase):
    # Why: #875
    def test_only_catalog_hosts_and_setting_names_can_appear_in_reports(self):
        hidden = {
            "subdomain": "https://seed.mcp.supabase.com/seed-subdomain?read_only=true",
            "suffix": "https://mcp.supabase.com.seed.example/seed-suffix?read_only=true",
            "loopback": "http://127.0.0.1/seed-loopback",
            "private_ip": "http://192.168.123.49/seed-private-ip",
            "unknown": "https://seed.example/seed-unknown?readonly=true",
            "userinfo": "https://mcp.supabase.com@seed.example/seed-userinfo",
            "trailing_dot": "https://mcp.supabase.com./seed-trailing-dot",
            "malformed": "https://mcp.supabase.com:seed-port/seed-malformed",
        }
        servers = {name: (url, {}, "http") for name, url in hidden.items()}
        servers["matched"] = ("https://seed-user:seed-password@mcp.supabase.com:9876/seed-path?"
                              "seed-query-key=seed-query-value&read_only=true#seed-fragment",
                              {"Authorization": "Bearer seed-secret", "X-Seed-Header": "seed-header-value"}, "http")
        servers["matched_header"] = ("https://api.githubcopilot.com/mcp/seed-header-path",
                                     {"X-Seed-Header": "seed-header-runtime"}, "http")
        servers["matched_literal"] = ("https://api.githubcopilot.com/mcp/", {"X-MCP-Readonly": "seed-literal-on"}, "http")
        project, agents, env = remote_mcp_configs(
            self.root, servers,
            claude_fields={"matched_header": {"headersHelper": "/seed-header-helper"}},
            codex_fields={"matched_header": {"env_http_headers": {"X-MCP-Readonly": "SEED_HEADER_ENV"}}},
        )
        checkout = copy_checkout(self.root / "checkout")
        for agent, args in agents.items():
            for mode, flags in (("markdown", ("--format", "markdown")), ("json", ("--format", "json")),
                                ("sarif", ("--format", "sarif")), ("saved", ("--save",))):
                with self.subTest(agent=agent, output=mode):
                    run = run_checkout(checkout, *args, *flags, cwd=project, env=env)
                    expected = 2
                    self.assertEqual((run.returncode, run.stderr), (expected, closing_line(run.stdout) if expected else ""))
                    output = (checkout / REPORT).read_text(encoding="utf-8") if mode == "saved" else run.stdout
                    for text in (output, run.stdout, run.stderr):
                        self.assertNotIn("seed", text.lower())
                        self.assertNotIn("127.0.0.1", text)
                        self.assertNotIn("192.168.123.49", text)
                        self.assertNotIn("mcp.supabase.com.", text)
                        self.assertNotIn(":9876", text)
                        plain = re.sub(r"</?code>|\x60", "", html.unescape(text))
                        self.assertNotRegex(plain, r"(?i)(read_only|X-MCP-Readonly)\s*[:=]\s*['\"]?(true|false)\b")
                    if mode == "json":
                        entries = {entry["name"].split(".")[-1]: entry for entry in json.loads(output)["catalog"]
                                   if entry["kind"] == "MCP server"}
                        self.assertEqual(entries["matched"].get("tool", {}).get("id"), "remote:mcp.supabase.com")
                        self.assertEqual(entries["matched_header"]["read_only"]["status"], "unknown")
                        self.assertEqual(entries["matched_literal"]["read_only"]["status"], "on")
                        for name in hidden:
                            entry = entries[name]
                            self.assertNotIn("tool", entry)
                            self.assertNotIn("read_only", entry)
                            self.assertTrue(any("withheld" in note for note in entry["observations"]))
                    if mode in ("markdown", "saved"):
                        self.assertIn("remote:mcp.supabase.com", output)
                        self.assertIn("X-MCP-Readonly", output)
                        self.assertIn("Can't tell whether this config turns on read-only mode.", output)
