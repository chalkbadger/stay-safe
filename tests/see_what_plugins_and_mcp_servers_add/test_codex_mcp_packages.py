import json
import subprocess
import sys

from tests.support import ConfigCase, agent_home, closing_line, fixture_pythonpath, section
from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import DIGEST

CODEX = "https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/"
STDIO = CODEX + "rmcp-client/src/stdio_server_launcher.rs#L451-L475"
ENV = CODEX + "rmcp-client/src/utils.rs#L16-L58"
TOOL_FILTER = CODEX + "codex-mcp/src/tools.rs#L84-L116"
ENABLED = CODEX + "codex-mcp/src/connection_manager.rs#L520-L525"
SUPABASE = ("https://github.com/supabase/mcp/blob/33e00c9091d9bb9228b8769f13f3742f874ecd43/"
            "packages/mcp-server-supabase/src/cli.ts#L40-L43")
MONGODB = ("https://github.com/mongodb-js/mongodb-mcp-server/blob/28dccf50a8accf03b88e0947693c5231ce96e120/"
           "README.md#read-only-mode")
KUBERNETES = "https://github.com/containers/kubernetes-mcp-server/issues/1415"
DOCUMENTDB = "https://github.com/awslabs/mcp/security/advisories/GHSA-j694-4m5j-w8hc"

BASE = ('approval_policy="on-request"\nsandbox_mode="read-only"\n'
        'shell_environment_policy.inherit="none"\nfeatures.apps=false\n')

OFFLINE_SCAN = """
import sys
from stay_safe.cli import main

def guard(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.exec", "os.spawn",
                                               "os.posix_spawn", "os.fork", "os.forkpty"}:
        print(f"Unexpected {event}", file=sys.stderr)
        raise RuntimeError(event)

sys.addaudithook(guard)
raise SystemExit(main(sys.argv[1:]))
"""


def command_server(command, *args):
    return f'command={json.dumps(command)}\nargs={json.dumps(args)}\n'


class CodexMcpPackageTests(ConfigCase):
    def reports(self, servers, *, exit_status=0, claude_servers=None):
        config = BASE + "".join(f"\n[mcp_servers.{name}]\n{server}" for name, server in servers.items())
        home = agent_home(self.root, codex=config, claude='{"permissions":{"defaultMode":"default"}}')
        if claude_servers is not None:
            (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": claude_servers}), encoding="utf-8")
        outputs = []
        for agent in ("codex", "claude") if claude_servers is not None else ("codex",):
            for fmt in ("markdown", "json"):
                run = subprocess.run(
                    [sys.executable, "-B", "-c", OFFLINE_SCAN, "--agent", agent, "--format", fmt],
                    cwd=self.root, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                        "MDB_MCP_READ_ONLY": "true"},
                    text=True, capture_output=True, timeout=10,
                )
                expected_code = exit_status if agent == "codex" else 0
                self.assertEqual((run.returncode, run.stderr),
                                 (expected_code, closing_line(run.stdout) if expected_code else ""))
                outputs.append(run.stdout if fmt == "markdown" else json.loads(run.stdout))
        return outputs

    def setup_line(self, markdown, name, agent="codex"):
        heading = "Your setup" if agent == "codex" else "Claude Code setup"
        line, = [line for line in section(markdown, heading).splitlines()
                 if line.startswith(f"- MCP server `{name}`:")]
        return line

    def entry(self, report, name, agent="codex"):
        prefix = "mcp_servers" if agent == "codex" else "mcpServers"
        entry, = [entry for entry in report["catalog"] if entry["name"] == f"{prefix}.{name}"]
        return entry

    def finding(self, markdown, report, name, rule, source):
        risks = [risk for risk in report["risks"]
                 if risk["entry"].endswith(f":mcp_servers.{name}") and risk["rule"] == rule]
        self.assertEqual(len(risks), 1, f"Expected {rule} for {name}")
        risk, = risks
        block, = [block for block in markdown.split("\n\n---\n\n")
                  if f":mcp_servers.{name}`" in block and source in block]
        self.assertIn(source, risk["explanation"])
        return block, risk["explanation"], risk["advice"]

    # Why: #1041
    def test_runner_packages_have_the_same_id_and_pin_in_both_agents_and_formats(self):
        cases = (
            ("node", "npx", ("-y", "@scope/server@1.2.0"), "npm:@scope/server@1.2.0", "exact"),
            ("bun", "bunx", ("server@latest",), "npm:server@latest", "range or tag"),
            ("python", "uvx", ("server>=1,<2",), "pypi:server@>=1,<2", "range or tag"),
            ("pip", "pipx", ("run", "server"), "pypi:server", "none"),
            ("container", "docker", ("run", "-i", f"mcp/server@{DIGEST}"), f"docker:mcp/server@{DIGEST}", "exact"),
        )
        markdown, report, claude_markdown, claude_report = self.reports(
            {name: command_server(command, *args) for name, command, args, _, _ in cases},
            claude_servers={name: {"command": command, "args": args} for name, command, args, _, _ in cases},
        )
        for name, _, _, tool_id, pin in cases:
            with self.subTest(server=name):
                for agent, text, data in (("codex", markdown, report), ("claude", claude_markdown, claude_report)):
                    line = self.setup_line(text, name, agent)
                    tool = self.entry(data, name, agent).get("tool", {})
                    self.assertEqual((tool.get("id"), tool.get("pin")), (tool_id, pin))
                    self.assertIn(f"tool ID `{tool_id}`, pin `{pin}`", line)

    # Why: #1041
    def test_private_package_names_and_nonregistry_sources_follow_claude_code_withholding(self):
        cases = {
            "registry": ("docker", ("run", "private.example/team/hidden:1.2.3"), "range or tag"),
            "token": ("npx", ("ghp_privatefixture@1.2.3",), "exact"),
            "path": ("uvx", ("./hidden_fixture.whl",), None),
        }
        markdown, report, claude_markdown, claude_report = self.reports(
            {name: command_server(command, *args) for name, (command, args, _) in cases.items()},
            claude_servers={name: {"command": command, "args": args} for name, (command, args, _) in cases.items()},
        )
        for name, (_, _, pin) in cases.items():
            with self.subTest(server=name):
                for agent, text, data in (("codex", markdown, report), ("claude", claude_markdown, claude_report)):
                    line, entry = self.setup_line(text, name, agent), self.entry(data, name, agent)
                    if pin:
                        self.assertIn("tool", entry, "Expected withheld package metadata")
                        self.assertIsNone(entry["tool"]["id"])
                        self.assertEqual(entry["tool"]["pin"], pin)
                        self.assertIn(f"package withheld, pin `{pin}`", line)
                    else:
                        self.assertNotIn("tool", entry)
                        self.assertNotIn("pin", line)
        for output in (markdown, json.dumps(report), claude_markdown, json.dumps(claude_report)):
            for private in ("private.example", "ghp_privatefixture", "hidden_fixture"):
                self.assertNotIn(private, output)

    # Why: #1041
    def test_read_only_status_uses_configured_flags_and_env_without_showing_values(self):
        supabase = "@supabase/mcp-server-supabase"
        mongo = command_server("npx", "mongodb-mcp-server@3.6.1")
        reference = 'env_vars=["MDB_MCP_READ_ONLY"]\n'
        markdown, report = self.reports({
            "flag": command_server("npx", supabase, "--read-only"),
            "unset": command_server("npx", supabase),
            "reference": mongo + reference,
            "structured": mongo + 'env_vars=[{name="MDB_MCP_READ_ONLY",source="local"}]\n',
            "literal": mongo + reference + 'env={MDB_MCP_READ_ONLY="false",SECRET="private_fixture_value"}\n',
            "unexpected": mongo + 'env={MDB_MCP_READ_ONLY="another_private_fixture"}\n',
        }, exit_status=2)
        self.assertTrue(any("catalog-listed read-only setting names and status" in line for line in report["scope"]))
        for name, status, message, source in (
            ("flag", "on", "turns on read-only mode with `--read-only`", SUPABASE),
            ("unset", "not_turned_on", "this config doesn't turn it on", SUPABASE),
            ("reference", "unknown", "Can't tell whether this config turns on read-only mode", MONGODB),
            ("structured", "unknown", "Can't tell whether this config turns on read-only mode", MONGODB),
            ("literal", "not_turned_on", "turns off read-only mode with `MDB_MCP_READ_ONLY`", MONGODB),
            ("unexpected", "unknown", "couldn't determine `MDB_MCP_READ_ONLY`", MONGODB),
        ):
            with self.subTest(server=name):
                result = self.entry(report, name).get("read_only", {})
                self.assertEqual((result.get("status"), result.get("source")), (status, source))
                self.assertIn(message, result["message"])
                self.assertIn(message, self.setup_line(markdown, name))
                self.assertIn(source, self.setup_line(markdown, name))
        for output in (markdown, json.dumps(report)):
            for private in ("private_fixture_value", "another_private_fixture", '"false"'):
                self.assertNotIn(private, output)

    # Why: #1041
    def test_kubernetes_warning_uses_codex_tool_filters_and_server_enablement(self):
        kube = command_server("npx", "kubernetes-mcp-server")
        markdown, report = self.reports({
            "active": kube + 'enabled_tools=["configuration_view"]\ndisabled_tools=["pods_list"]\n',
            "denied": kube + 'enabled_tools=["configuration_view"]\ndisabled_tools=["configuration_view"]\n',
            "omitted": kube + "enabled_tools=[]\n",
            "off": kube + "enabled=false\n",
            "python": command_server("uvx", "Kubernetes-MCP-Server"),
            "remote": 'url="https://kubernetes-mcp-server.example.invalid/mcp"\n',
        })
        rule = "kubernetes_mcp_kubeconfig"
        for name, setting in (("denied", "disabled_tools"), ("omitted", "enabled_tools"), ("off", "enabled = false")):
            with self.subTest(server=name):
                block, explanation, advice = self.finding(markdown, report, name, rule, KUBERNETES)
                for output in (block, explanation, advice):
                    self.assertIn(setting, output)
                self.assertIn("covers `configuration_view`", explanation)
        for name in ("active", "python"):
            with self.subTest(server=name):
                block, explanation, advice = self.finding(markdown, report, name, rule, KUBERNETES)
                for output in (block, explanation):
                    self.assertIn("can expose kubeconfig credentials", output)
                self.assertIn('disabled_tools = ["configuration_view"]', advice)
                self.assertIn('disabled_tools = ["configuration_view"]', block)
                self.assertIn("turn off the `config` toolset", advice)
                self.assertIn("turn off the `config` toolset", block)
        self.assertNotIn("tool", self.entry(report, "remote"))
        self.assertNotIn("read_only", self.entry(report, "remote"))
        self.assertFalse(any(risk["entry"].endswith(":mcp_servers.remote") and risk["rule"] == rule
                             for risk in report["risks"]))

    # Why: #1041
    def test_public_read_only_warning_shows_the_advisory_and_fixed_version(self):
        package = "awslabs.documentdb-mcp-server"
        markdown, report = self.reports({
            "affected": command_server("uvx", package + "==1.0.9"),
            "fixed": command_server("uvx", package + "==1.0.12"),
            "off": command_server("uvx", package + "==1.0.9") + "enabled=false\n",
        })
        rule = "mcp_read_only_warning"
        block, explanation, advice = self.finding(markdown, report, "affected", rule, DOCUMENTDB)
        for text in (block, explanation):
            self.assertIn("An aggregation operation can allow database changes in read-only mode.", text)
            self.assertIn("Fixed in `1.0.12`.", text)
        for text in (block, advice):
            self.assertIn("Pin `1.0.12` or later", text)
        for name, version in (("fixed", "1.0.12"), ("off", "1.0.9")):
            self.assertEqual(self.entry(report, name)["tool"]["id"], f"pypi:{package}@{version}")
            self.assertIn(f"tool ID `pypi:{package}@{version}`", self.setup_line(markdown, name))
            self.assertFalse(any(risk["entry"].endswith(f":mcp_servers.{name}") and risk["rule"] == rule
                                 for risk in report["risks"]))
        self.assertEqual(markdown.count(DOCUMENTDB), 1)
