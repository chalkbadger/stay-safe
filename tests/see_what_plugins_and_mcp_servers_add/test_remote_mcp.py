import json

from tests.support import ConfigCase, ROOT, closing_line, remote_mcp_configs, run_checkout

SUPABASE = "https://supabase.com/docs/guides/ai-tools/mcp#configuration-options"
GITHUB = ("https://github.com/github/github-mcp-server/blob/df181e566bda578db905b26aeac2d43dd87a5061/"
          "docs/remote-server.md")
NEON = "https://neon.com/docs/ai/neon-mcp-server#read-only-mode"
AIVEN = ("https://github.com/Aiven-Open/mcp-aiven/blob/368fa25de3f985f22f7b9e20a89427c7c145b956/"
         "src/transport.ts#L172-L182")


class RemoteMcpTests(ConfigCase):
    # Why: #875
    def test_catalog_hosts_show_their_id_and_configured_read_only_mode(self):
        cases = {
            "supabase_on": ("https://mcp.supabase.com/mcp?read_only=true", {}, "http",
                            "mcp.supabase.com", "on", "read_only", SUPABASE),
            "supabase_unset": ("https://mcp.supabase.com/mcp?private_flag=true", {}, "http",
                               "mcp.supabase.com", "not_turned_on", "read_only", SUPABASE),
            "supabase_duplicate": ("https://mcp.supabase.com/mcp?read_only=true&read_only=fixture", {}, "http",
                                   "mcp.supabase.com", "unknown", "read_only", SUPABASE),
            "github_header": ("https://api.githubcopilot.com/mcp/", {"x-mcp-readonly": "true"}, "http",
                              "api.githubcopilot.com", "on", "X-MCP-Readonly", GITHUB + "#optional-headers"),
            "github_path": ("https://api.githubcopilot.com/mcp/x/all/readonly", {}, "http",
                            "api.githubcopilot.com", "on", "readonly", GITHUB + "#url-path-parameters"),
            "github_unset": ("https://api.githubcopilot.com/mcp/x/readonly", {}, "http",
                             "api.githubcopilot.com", "not_turned_on", "X-MCP-Readonly", GITHUB + "#optional-headers"),
            "github_false": ("https://api.githubcopilot.com/mcp/", {"X-MCP-Readonly": " OFF "}, "http",
                             "api.githubcopilot.com", "not_turned_on", "X-MCP-Readonly", GITHUB + "#optional-headers"),
            "neon": ("https://mcp.neon.tech/mcp?readonly=true", {}, "sse",
                     "mcp.neon.tech", "on", "readonly", NEON),
            "aiven": ("https://mcp.aiven.live/mcp?read_only=true", {}, "http",
                      "mcp.aiven.live", "on", "read_only", AIVEN),
            "aiven_false": ("https://mcp.aiven.live/mcp?read_only=false", {}, "http",
                            "mcp.aiven.live", "not_turned_on", "read_only", AIVEN),
        }
        project, agents, env = remote_mcp_configs(self.root, {name: case[:3] for name, case in cases.items()})
        for agent, args in agents.items():
            markdown = run_checkout(ROOT, *args, "--format", "markdown", cwd=project, env=env)
            exported = run_checkout(ROOT, *args, "--format", "json", cwd=project, env=env)
            for run in (markdown, exported):
                # Codex's independent inline credential check still reports its inspection gap.
                expected = 0 if agent == "claude" else 2
                self.assertEqual((run.returncode, run.stderr), (expected, closing_line(run.stdout) if expected else ""))
            entries = {entry["name"].split(".")[-1]: entry for entry in json.loads(exported.stdout)["catalog"]
                       if entry["kind"] == "MCP server"}
            for name, (_, _, _, host, status, setting, source) in cases.items():
                with self.subTest(agent=agent, server=name):
                    entry = entries[name]
                    self.assertEqual(entry.get("tool", {}).get("id"), f"remote:{host}")
                    read_only = entry["read_only"]
                    self.assertEqual((read_only["status"], read_only["source"]), (status, source))
                    message = {
                        "on": f"This config turns on read-only mode with `{setting}`.",
                        "not_turned_on": "This server has a read-only mode, and this config doesn't turn it on. "
                                         f"See the source for how to turn it on with `{setting}`.",
                        "unknown": "Can't tell whether this config turns on read-only mode. "
                                   f"Stay-safe couldn't determine `{setting}` from the file.",
                    }[status]
                    self.assertEqual(read_only["message"], message)
                    line, = [line for line in markdown.stdout.splitlines() if line.startswith(f"- MCP server `{name}`:")]
                    self.assertIn(f"tool ID `remote:{host}`", line)
                    self.assertIn(f"{message} [Source]({source}).", line)
