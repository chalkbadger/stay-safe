import json

from tests.support import ConfigCase, ROOT, closing_line, remote_mcp_configs, run_checkout

SUPABASE = "https://supabase.com/docs/guides/ai-tools/mcp#configuration-options"
GITHUB = ("https://github.com/github/github-mcp-server/blob/df181e566bda578db905b26aeac2d43dd87a5061/"
          "docs/remote-server.md")
NEON = "https://neon.com/docs/ai/neon-mcp-server#read-only-mode"
AIVEN = ("https://github.com/Aiven-Open/mcp-aiven/blob/368fa25de3f985f22f7b9e20a89427c7c145b956/"
         "src/transport.ts#L172-L182")


class RemoteMcpTests(ConfigCase):
    # Why: #1962
    def test_bracketed_catalog_name_gets_no_tool_or_read_only_result(self):
        hosts = {"plain": "mcp.supabase.com", "bracketed": "[mcp.supabase.com]"}
        servers = {name: (f"https://user@{host}/[path]?read_only=true", {}, "http") for name, host in hosts.items()}
        project, agents, env = remote_mcp_configs(self.root, servers)
        for agent, args in agents.items():
            with self.subTest(agent=agent):
                run = run_checkout(ROOT, *args, "--format", "json", cwd=project, env=env)
                entries = {entry["name"].split(".")[-1]: entry for entry in json.loads(run.stdout)["catalog"]
                           if entry["kind"] == "MCP server"}
                self.assertEqual(entries["plain"]["tool"]["id"], "remote:mcp.supabase.com")
                self.assertEqual(entries["plain"]["read_only"]["status"], "on")
                self.assertIsNone(entries["bracketed"].get("tool"))
                self.assertIsNone(entries["bracketed"].get("read_only"))

    # Why: #1077
    def test_pagerduty_regions_show_their_tool_ids_and_configured_read_only_mode(self):
        source = ("https://web.archive.org/web/20261207075319id_/"
                  "https://docs.pagerduty.com/ai-automation/advance/pagerduty-mcp-server#tool-groups")
        cases = {
            "us_read_only": ("mcp.pagerduty.com", "?tool_groups=read-only-tools", "on"),
            "us_underscore": ("mcp.pagerduty.com", "?tool_groups=read_only_tools", "on"),
            "eu_hyphen": ("mcp.eu.pagerduty.com", "?tool_groups=read-only-tools", "on"),
            "eu_read_only": ("mcp.eu.pagerduty.com", "?tool_groups=read_only_tools", "on"),
            "us_default": ("mcp.pagerduty.com", "", "not_turned_on"),
            "us_full": ("mcp.pagerduty.com", "?tool_groups=full-tools", "not_turned_on"),
            "eu_full": ("mcp.eu.pagerduty.com", "?tool_groups=full-tools", "not_turned_on"),
            "us_unlisted_combination": ("mcp.pagerduty.com", "?tool_groups=read-only-tools,ai-agents", "unknown"),
        }
        messages = {
            "on": "This config turns on read-only mode with `tool_groups`.",
            "not_turned_on": "This server has a read-only mode, and this config doesn't turn it on. "
                             "See the source for how to turn it on with `tool_groups`.",
            "unknown": "Can't tell whether this config turns on read-only mode. "
                       "Stay-safe couldn't determine `tool_groups` from the file.",
        }
        project, agents, env = remote_mcp_configs(
            self.root,
            {name: (f"https://{host}/mcp{query}", {}, "http") for name, (host, query, _) in cases.items()},
        )
        for agent, args in agents.items():
            markdown = run_checkout(ROOT, *args, "--format", "markdown", cwd=project, env=env)
            exported = run_checkout(ROOT, *args, "--format", "json", cwd=project, env=env)
            for run in (markdown, exported):
                expected = 0 if agent == "claude" else 2
                self.assertEqual((run.returncode, run.stderr), (expected, closing_line(run.stdout) if expected else ""))
            entries = {entry["name"].split(".")[-1]: entry for entry in json.loads(exported.stdout)["catalog"]
                       if entry["kind"] == "MCP server"}
            for name, (host, _, status) in cases.items():
                with self.subTest(agent=agent, server=name):
                    tool_id = f"remote:{host}"
                    entry = entries[name]
                    self.assertEqual((entry.get("tool") or {}).get("id"), tool_id)
                    message = messages[status]
                    self.assertEqual(entry.get("read_only"), {"status": status, "message": message, "source": source})
                    line, = [line for line in markdown.stdout.splitlines() if line.startswith(f"- MCP server `{name}`:")]
                    self.assertIn(f"tool ID `{tool_id}`", line)
                    self.assertIn(f"{message} [Source]({source}).", line)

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
            "github_other_header": ("https://api.githubcopilot.com/mcp/", {"X-MCP-Readonly": "yes"}, "http",
                                    "api.githubcopilot.com", "on", "X-MCP-Readonly", GITHUB + "#optional-headers"),
            "github_path": ("https://api.githubcopilot.com/mcp/x/all/readonly", {}, "http",
                            "api.githubcopilot.com", "on", "readonly", GITHUB + "#url-path-parameters"),
            "github_trailing_slash": ("https://api.githubcopilot.com/mcp/readonly/", {}, "http",
                                      "api.githubcopilot.com", "unknown", "readonly", GITHUB + "#url-path-parameters"),
            "github_conflict": ("https://api.githubcopilot.com/mcp/readonly", {"X-MCP-Readonly": "false"}, "http",
                                "api.githubcopilot.com", "unknown", "readonly", GITHUB + "#url-path-parameters"),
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


    # Why: #875
    def test_the_read_only_header_may_come_from_the_runtime(self):
        url = "https://api.githubcopilot.com/mcp/"
        servers = {name: (url, {}, "http") for name in ("helper", "environment", "control")}
        servers["variable"] = (url, {"X-MCP-Readonly": "${FIXTURE_GITHUB_READ_ONLY}"}, "http")
        project, agents, env = remote_mcp_configs(
            self.root, servers,
            claude_fields={"helper": {"headersHelper": "/missing-fixture-program"}},
            codex_fields={
                "helper": {"http_headers_helper": "/missing-fixture-program"},
                "environment": {"env_http_headers": {"X-MCP-Readonly": "FIXTURE_GITHUB_READ_ONLY"}},
            },
        )
        name = "X-MCP-Readonly"
        message = f"Can't tell whether this config turns on read-only mode. Stay-safe couldn't determine `{name}` from the file."
        source = GITHUB + "#optional-headers"
        for agent, args in agents.items():
            expected = {"helper": "unknown", "environment": "unknown" if agent == "codex" else "not_turned_on",
                        "control": "not_turned_on", "variable": "unknown" if agent == "claude" else "on"}
            markdown = run_checkout(ROOT, *args, "--format", "markdown", cwd=project, env=env)
            exported = run_checkout(ROOT, *args, "--format", "json", cwd=project, env=env)
            for run in (markdown, exported):
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            entries = {entry["name"].split(".")[-1]: entry for entry in json.loads(exported.stdout)["catalog"]
                       if entry["kind"] == "MCP server"}
            for server, status in expected.items():
                with self.subTest(agent=agent, server=server):
                    read_only = entries[server]["read_only"]
                    self.assertEqual(read_only["status"], status)
                    if status == "unknown":
                        self.assertEqual((read_only["message"], read_only["source"]), (message, source))
                        line, = [line for line in markdown.stdout.splitlines()
                                 if line.startswith(f"- MCP server `{server}`:")]
                        self.assertIn(f"{message} [Source]({source}).", line)
