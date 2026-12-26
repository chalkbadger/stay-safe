import json
import subprocess
import sys

from tests.chalkbadger_signature_support import signed_data
from stay_safe import report as codex_report
from tests.support import (ROOT, ConfigCase, agent_home, closing_line, fixture_pythonpath, section,
                           with_claude_finding_titles, hang_guard)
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
GIT_ADVISORY = "https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-6hqx-gqrx-c5r2"
GIT_PACKAGE = "mcp-server-git"
GIT_SECURITY_MODEL = ("https://github.com/modelcontextprotocol/servers/blob/"
                      "27190e142ff46b7795382ebdb54bff916d751726/src/git/README.md#security-model")
GIT_ADVICE = "Point the server only at repositories you trust."
GIT_DOCKER_MODEL = ("the maintainers document that the `mcp/git` image treats every repository "
                    "you mount into it as trusted.")
GIT_DOCKER_SOURCE = f"[Upstream security model]({GIT_SECURITY_MODEL})."
GIT_DOCKER_ADVICE = "Remove this MCP server's entry from the configuration file to clear this warning."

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
    def reports(self, servers, *, exit_status=0, claude_servers=None, claude_disabled=(), options=()):
        config = BASE + "".join(f"\n[mcp_servers.{name}]\n{server}" for name, server in servers.items())
        settings = {"permissions": {"defaultMode": "default"}}
        if claude_disabled:
            settings["disabledMcpjsonServers"] = claude_disabled
        home = agent_home(self.root, codex=config, claude=json.dumps(settings))
        if claude_servers is not None:
            (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": claude_servers}), encoding="utf-8")
        return self.scan_reports(home, both_agents=claude_servers is not None, exit_status=exit_status, options=options)

    def scan_reports(self, home, *, both_agents, exit_status=0, options=(), formats=("markdown", "json")):
        outputs = []
        for agent in ("codex", "claude") if both_agents else ("codex",):
            for fmt in formats:
                run = subprocess.run(
                    [sys.executable, "-B", "-c", OFFLINE_SCAN, "--agent", agent, "--format", fmt, *options],
                    cwd=self.root, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                        "MDB_MCP_READ_ONLY": "true",
                                        "STAY_SAFE_TEST_SIGNED_CATALOG": "1"},
                    text=True, capture_output=True, timeout=hang_guard(),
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

    # Why: #1077
    def test_new_command_servers_show_their_tool_ids_and_read_only_settings(self):
        (self.root / ".env").write_text("READ_ONLY_MODE=false\n", encoding="utf-8")
        azure = ("https://github.com/microsoft/mcp/blob/82336c7877bf8b37cf6c56c1ffedf788240a372e/"
                 "core/Microsoft.Mcp.Core/src/Areas/Server/Options/ServerStartOptions.cs#L42-L47")
        atlassian = "https://github.com/sooperset/mcp-atlassian/blob/5828ae3da63644a42a8fb619aec197e8842b10e3/"
        atlassian_flag = atlassian + "src/mcp_atlassian/__init__.py#L321-L325"
        pagerduty = ("https://github.com/PagerDuty/pagerduty-mcp-server/blob/dcfbdb82e1a63584bf5c37b43007561498b06dc7/"
                     "docs/configuration/write-tools.md")
        azure_image = "mcr.microsoft.com/azure-sdk/azure-mcp:latest"
        atlassian_image = "ghcr.io/sooperset/mcp-atlassian:latest"
        pagerduty_image = "ghcr.io/pagerduty/pagerduty-mcp:latest"
        enabled = "This config turns on read-only mode with `--read-only`."
        unset = ("This server has a read-only mode, and this config doesn't turn it on. "
                 "Turn it on with `--read-only`.")
        unknown = "Can't tell whether this config turns on read-only mode."
        default = "Read-only mode is on by default."
        disabled = ("This config turns off read-only mode with `--enable-write-tools`. "
                    "Remove `--enable-write-tools` to use the read-only default.")
        cases = {
            "azure_package": ("npx", ["-y", "@azure/mcp@latest", "server", "start", "--read-only"],
                              "npm:@azure/mcp@latest", "on", enabled, azure),
            "azure_package_unset": ("npx", ["-y", "@azure/mcp@latest", "server", "start"],
                                    "npm:@azure/mcp@latest", "not_turned_on", unset, azure),
            "azure_image": ("docker", ["run", "-i", "--rm", "--env-file", "fixture.env", azure_image, "--read-only"],
                            "docker:mcr.microsoft.com/azure-sdk/azure-mcp@latest", "on", enabled, azure),
            "azure_image_unset": ("docker", ["run", "-i", "--rm", "--read-only", azure_image],
                                  "docker:mcr.microsoft.com/azure-sdk/azure-mcp@latest", "not_turned_on", unset, azure),
            "atlassian_package": ("uvx", ["mcp-atlassian", "--read-only"],
                                  "pypi:mcp-atlassian", "on", enabled, atlassian_flag),
            "atlassian_package_unset": ("uvx", ["mcp-atlassian"], "pypi:mcp-atlassian", "unknown", unknown,
                                        atlassian + "docs/installation.mdx#L8-L18"),
            "atlassian_package_env_file": ("uvx", ["mcp-atlassian", "--env-file", ".env", "--read-only"],
                                           "pypi:mcp-atlassian", "on", enabled, atlassian_flag),
            "atlassian_image": ("docker", ["run", "--rm", "-i", atlassian_image, "--read-only"],
                                "docker:ghcr.io/sooperset/mcp-atlassian@latest", "on", enabled, atlassian_flag),
            "atlassian_image_unset": ("docker", ["run", "--rm", "-i", atlassian_image],
                                      "docker:ghcr.io/sooperset/mcp-atlassian@latest", "unknown", unknown,
                                      atlassian + "docs/installation.mdx#L90-L104"),
            "pagerduty_package": ("uvx", ["pagerduty-mcp"], "pypi:pagerduty-mcp", "on", default, pagerduty),
            "pagerduty_package_write": ("uvx", ["pagerduty-mcp", "--enable-write-tools"],
                                        "pypi:pagerduty-mcp", "not_turned_on", disabled, pagerduty),
            "pagerduty_image": ("docker", ["run", "--rm", "-i", pagerduty_image],
                                "docker:ghcr.io/pagerduty/pagerduty-mcp@latest", "on", default, pagerduty),
            "pagerduty_image_write": ("docker", ["run", "--rm", "-i", pagerduty_image, "--enable-write-tools"],
                                      "docker:ghcr.io/pagerduty/pagerduty-mcp@latest", "not_turned_on", disabled, pagerduty),
        }
        markdown, report, claude_markdown, claude_report = self.reports(
            {name: command_server(command, *args) for name, (command, args, *_) in cases.items()},
            claude_servers={name: {"command": command, "args": args} for name, (command, args, *_) in cases.items()},
        )
        for agent, output, data in (("codex", markdown, report), ("claude", claude_markdown, claude_report)):
            for name, (_, _, tool_id, status, message, source) in cases.items():
                with self.subTest(agent=agent, server=name):
                    entry = self.entry(data, name, agent)
                    self.assertEqual(entry.get("tool", {}).get("id"), tool_id)
                    self.assertEqual(entry.get("read_only"), {"status": status, "message": message, "source": source})
                    line = self.setup_line(output, name, agent)
                    self.assertIn(f"tool ID `{tool_id}`", line)
                    self.assertIn(f"{message} [Source]({source}).", line)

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

    # Why: #1095
    def test_uvx_from_and_python_show_the_package_pin_and_read_only_setting(self):
        uv = "https://github.com/astral-sh/uv/blob/ee4f0036283a350681a618176484df6bcde27507/crates/"
        uv_from = uv + "uv/src/commands/tool/mod.rs#L37-L62"
        uv_python = uv + "uv-cli/src/lib.rs#L5333-L5347"
        azure = ("https://github.com/microsoft/mcp/blob/82336c7877bf8b37cf6c56c1ffedf788240a372e/"
                 "core/Microsoft.Mcp.Core/src/Areas/Server/Options/ServerStartOptions.cs#L42-L47")
        atlassian = ("https://github.com/sooperset/mcp-atlassian/blob/5828ae3da63644a42a8fb619aec197e8842b10e3/"
                     "src/mcp_atlassian/__init__.py#L321-L325")
        enabled = "This config turns on read-only mode with `--read-only`."
        unset = ("This server has a read-only mode, and this config doesn't turn it on. "
                 "Turn it on with `--read-only`.")
        cases = {
            "azure": (["--from", "msmcp-azure@1.0.0", "azmcp", "server", "start", "--read-only"],
                      "pypi:msmcp-azure@1.0.0", "exact", "on", enabled, azure),
            "azure_default": (["--from=msmcp-azure", "azmcp", "server", "start"],
                              "pypi:msmcp-azure", "none", "not_turned_on", unset, azure),
            "atlassian": (["--python=3.12", "mcp-atlassian", "--read-only"],
                          "pypi:mcp-atlassian", "none", "on", enabled, atlassian),
            "atlassian_pinned": (["--quiet", "--python", "3.12", "mcp-atlassian==0.14.0", "--read-only"],
                                 "pypi:mcp-atlassian@0.14.0", "exact", "on", enabled, atlassian),
            "atlassian_short": (["-p", "3.12", "mcp-atlassian", "--read-only"],
                                "pypi:mcp-atlassian", "none", "on", enabled, atlassian),
            "atlassian_attached": (["-p3.12", "mcp-atlassian", "--read-only"],
                                   "pypi:mcp-atlassian", "none", "on", enabled, atlassian),
            "azure_python": (["--python", "3.12", "--from", "msmcp-azure", "azmcp", "server", "start"],
                             "pypi:msmcp-azure", "none", "not_turned_on", unset, azure),
        }
        markdown, report, claude_markdown, claude_report = self.reports(
            {name: command_server("uvx", *args) for name, (args, *_) in cases.items()},
            claude_servers={name: {"command": "uvx", "args": args} for name, (args, *_) in cases.items()},
        )
        for agent, output, data in (("codex", markdown, report), ("claude", claude_markdown, claude_report)):
            for name, (_, tool_id, pin, status, message, source) in cases.items():
                with self.subTest(agent=agent, server=name):
                    entry = self.entry(data, name, agent)
                    tool = entry.get("tool", {})
                    self.assertEqual((tool.get("id"), tool.get("pin")), (tool_id, pin),
                                     f"uv package selection: {uv_from}; interpreter option: {uv_python}")
                    self.assertEqual(entry.get("read_only"), {"status": status, "message": message, "source": source})
                    line = self.setup_line(output, name, agent)
                    self.assertIn(f"tool ID `{tool_id}`, pin `{pin}`", line)
                    self.assertIn(f"{message} [Source]({source}).", line)

    # Why: #1095
    def test_uvx_options_preserve_private_package_and_nonregistry_source_withholding(self):
        withheld = {"id": None, "ecosystem": "pypi", "package": None, "version": None, "pin": "exact"}
        cases = {
            "path": (["--from", "./fixture-private.whl", "fixture-command"], None),
            "url": (["--from", "https://fixture.example/fixture-private.whl", "fixture-command"], None),
            "git": (["--from", "git+https://fixture.example/fixture-private", "fixture-command"], None),
            "token": (["--from", "ghp_privatefixture@1.0.0", "fixture-command"], withheld),
            "python_token": (["--python", "3.12", "ghp_privatefixture==1.0.0"], withheld),
            "missing_value": (["--python", "--quiet", "mcp-atlassian"], None),
            "missing_command": (["--from", "msmcp-azure"], None),
        }
        markdown, report, claude_markdown, claude_report = self.reports(
            {name: command_server("uvx", *args) for name, (args, _) in cases.items()},
            claude_servers={name: {"command": "uvx", "args": args} for name, (args, _) in cases.items()},
        )
        for agent, output, data in (("codex", markdown, report), ("claude", claude_markdown, claude_report)):
            for name, (_, tool) in cases.items():
                with self.subTest(agent=agent, server=name):
                    entry = self.entry(data, name, agent)
                    self.assertEqual(entry.get("tool"), tool)
                    self.assertNotIn("read_only", entry)
                    line = self.setup_line(output, name, agent)
                    self.assertNotIn("tool ID", line)
                    if tool:
                        self.assertIn("package withheld, pin `exact`", line)
                    else:
                        self.assertNotIn("pin", line)
            for private in ("fixture-private", "fixture.example", "fixture-command", "ghp_privatefixture"):
                self.assertNotIn(private, output)
                self.assertNotIn(private, json.dumps(data))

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

    # Why: #1042
    def test_catalog_kubernetes_images_show_the_tool_id_and_kubeconfig_warning_in_codex(self):
        images = {
            "ghcr": "ghcr.io/containers/kubernetes-mcp-server",
            "quay": "quay.io/containers/kubernetes_mcp_server",
            "unlisted": "ghcr.io/containers/kubernetes-mcp-server-private",
        }
        markdown, report = self.reports({
            name: command_server("docker", "run", f"{image}:latest") for name, image in images.items()
        })
        rule = "kubernetes_mcp_kubeconfig"
        for name in ("ghcr", "quay"):
            with self.subTest(server=name):
                tool_id = f"docker:{images[name]}@latest"
                tool = self.entry(report, name)["tool"]
                self.assertEqual((tool["id"], tool["pin"]), (tool_id, "range or tag"))
                self.assertIn(f"tool ID `{tool_id}`, pin `range or tag`", self.setup_line(markdown, name))
                block, explanation, _ = self.finding(markdown, report, name, rule, KUBERNETES)
                for output in (block, explanation):
                    self.assertIn("can expose kubeconfig credentials", output)
        self.assertIsNone(self.entry(report, "unlisted")["tool"]["id"])
        self.assertIn("Docker package withheld", self.setup_line(markdown, "unlisted"))
        self.assertNotIn(images["unlisted"], markdown + json.dumps(report))
        self.assertFalse(any(risk["entry"].endswith(":mcp_servers.unlisted") and risk["rule"] == rule
                             for risk in report["risks"]))

    # Why: #1042
    def test_codex_docker_read_only_status_uses_the_environment_passed_to_the_container(self):
        image = "ghcr.io/github/github-mcp-server:v2.1.0"
        env = 'env={GITHUB_READ_ONLY="yes"}\n'
        markdown, report = self.reports({
            "forwarded": command_server("docker", "run", "-e", "GITHUB_READ_ONLY", image) + env,
            "not_forwarded": command_server("docker", "run", image) + env,
            "entrypoint": command_server("docker", "run", "-e", "GITHUB_READ_ONLY=1", "--entrypoint", "/bin/sh", image),
        }, exit_status=2)
        issue = "https://github.com/github/github-mcp-server/issues/3747"
        for name, status, message in (
            ("forwarded", "ignored", "leaving read-only mode off"),
            ("not_forwarded", "not_turned_on", "doesn't turn it on"),
            ("entrypoint", "unknown", "Can't tell whether this config turns on read-only mode"),
        ):
            with self.subTest(server=name):
                result = self.entry(report, name).get("read_only", {})
                self.assertEqual(result.get("status"), status)
                self.assertIn(message, result["message"])
                self.assertIn(message, self.setup_line(markdown, name))
                if name == "forwarded":
                    self.assertEqual(result["source"], issue)
                    self.assertIn(issue, self.setup_line(markdown, name))

    # Why: #1091
    def test_github_docker_read_only_values_are_reported_in_both_agents_and_formats(self):
        image = "ghcr.io/github/github-mcp-server:v2.1.0"
        issue = "https://github.com/github/github-mcp-server/issues/3747"
        flag_source = ("https://github.com/spf13/pflag/blob/0491e5702ad2bb108bc519a5221bcc0f52aa9564/"
                       "bool.go#L20-L24")
        flag_docs = ("https://github.com/github/github-mcp-server/blob/"
                     "4bcdcdf8d7beee98c9448e73e257308280924cc4/README.md#L1685-L1691")
        spelling_source = ("https://github.com/github/github-mcp-server/blob/"
                           "4bcdcdf8d7beee98c9448e73e257308280924cc4/cmd/github-mcp-server/main.go#L368-L375")
        off = {
            "status": "not_turned_on", "source": flag_source,
            "message": "This config turns off read-only mode with `--read-only`. Omit the value to turn it on.",
        }
        on = {
            "status": "on", "source": flag_docs,
            "message": "This config turns on read-only mode with `--read-only`.",
        }
        ignored = {
            "status": "ignored", "source": issue,
            "message": "The server ignores this value of `GITHUB_READ_ONLY`, leaving read-only mode off. "
                       "See the source for how to turn it on.",
        }
        env_docs = flag_docs.replace("#L1685-L1691", "#L1685-L1700")
        env_unknown = {
            "status": "unknown", "source": env_docs,
            "message": "Can't tell whether this config turns on read-only mode. "
                       "Stay-safe couldn't determine `GITHUB_READ_ONLY` from the file.",
        }
        spelling_unknown = {
            "status": "unknown", "source": spelling_source,
            "message": "Can't tell whether this config turns on read-only mode. "
                       "Stay-safe couldn't determine `--read_only` from the file.",
        }
        cases = {
            "upper_yes": (["-e", "GITHUB_READ_ONLY=YES", image, "stdio"], ignored),
            "mixed_yes": (["-e", "GITHUB_READ_ONLY=Yes", image, "stdio"], ignored),
            "upper_on": (["-e", "GITHUB_READ_ONLY=ON", image, "stdio"], ignored),
            "enabled": (["-e", "GITHUB_READ_ONLY=enabled", image, "stdio"], ignored),
            "mixed_true": (["-e", "GITHUB_READ_ONLY=tRUE", image, "stdio"], ignored),
            "upper_true": (["-e", "GITHUB_READ_ONLY=TRUE", image, "stdio"], {
                "status": "on", "source": env_docs,
                "message": "This config turns on read-only mode with `GITHUB_READ_ONLY`.",
            }),
            "forwarded_runtime_value": (["-e", "GITHUB_READ_ONLY", image, "stdio"], env_unknown),
            "interpolated_value": (["-e", "GITHUB_READ_ONLY=${READ_ONLY_VALUE}", image, "stdio"], env_unknown),
            "flag_false": ([image, "stdio", "--read-only=false"], off),
            "flag_false_as_two_words": ([image, "stdio", "--read-only", "false"], on),
            "flag_false_over_env": (["-e", "GITHUB_READ_ONLY=1", image, "stdio", "--read-only=false"], off),
            "last_flag_enables": ([image, "stdio", "--read-only=false", "--read-only"], on),
            "last_flag_disables": ([image, "stdio", "--read-only", "--read-only=false"], off),
            "underscore_flag": ([image, "stdio", "--read_only"], spelling_unknown),
            "last_flag_uses_underscore": (
                [image, "stdio", "--read-only=false", "--read-only", "--read_only=false"], spelling_unknown),
            "invalid_flag_value": ([image, "stdio", "--read-only=YES"], {
                "status": "unknown", "source": flag_docs,
                "message": "Can't tell whether this config turns on read-only mode. "
                           "Stay-safe couldn't determine `--read-only` from the file.",
            }),
        }
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server("docker", "run", *args) for name, (args, _) in cases.items()},
            claude_servers={name: {"command": "docker", "args": ["run", *args]}
                            for name, (args, _) in cases.items()},
        )
        for agent, markdown, report in (("codex", codex_md, codex_json), ("claude", claude_md, claude_json)):
            for name, (_, expected) in cases.items():
                with self.subTest(agent=agent, server=name, output="JSON"):
                    self.assertEqual(self.entry(report, name, agent)["read_only"], expected)
                with self.subTest(agent=agent, server=name, output="Markdown"):
                    self.assertIn(f"{expected['message']} [Source]({expected['source']})",
                                  self.setup_line(markdown, name, agent))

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

    # Why: #1168
    def test_read_only_report_headlines_name_each_server_with_the_same_pin(self):
        names = ("documents-east", "documents-west", "documents.archive")
        package = "awslabs.documentdb-mcp-server"
        pin = package + "==1.0.9"
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {json.dumps(name): command_server("uvx", pin) for name in names},
            claude_servers={name: {"command": "uvx", "args": [pin]} for name in names},
        )
        for prefix, markdown, report in (("mcp_servers", codex_md, codex_json),
                                         ("mcpServers", claude_md, claude_json)):
            risks = [risk for risk in report["risks"] if risk["rule"] == "mcp_read_only_warning"]
            self.assertEqual(len(risks), len(names))
            for name in names:
                key = json.dumps(name) if prefix == "mcp_servers" and "." in name else name
                setting = f":{prefix}.{key}"
                risk, = [risk for risk in risks if risk["entry"].endswith(setting)]
                block, = [block for block in with_claude_finding_titles(markdown).split("\n\n---\n\n")
                          if f"{setting}`" in block and DOCUMENTDB in block]
                headline = f"For the `{name}` MCP server, `{package}` `1.0.9` has a public read-only report."
                with self.subTest(agent=prefix, server=name, format="Markdown"):
                    self.assertIn(f"\n\n**{headline}**", block)
                with self.subTest(agent=prefix, server=name, format="JSON"):
                    self.assertEqual(risk["explanation"].partition(". ")[0] + ".", headline)

    # Why: #1110, #1168
    def test_git_warnings_show_the_advisory_and_trust_guidance_by_pin(self):
        pins = {"affected": GIT_PACKAGE + "==2026.11.4", "unpinned": GIT_PACKAGE,
                "range": GIT_PACKAGE + ">=2026.11.4",
                "december_first": GIT_PACKAGE + "==2026.12.11", "december_later": GIT_PACKAGE + "==2026.12.18"}
        selection = "The version that runs is the one the runner picks at start."
        unpinned = ("Affected versions: `<2026.11.11`.", selection)
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server("uvx", package) for name, package in pins.items()},
            claude_servers={name: {"command": "uvx", "args": [package]} for name, package in pins.items()},
        )
        for prefix, markdown, report in (("mcp_servers", codex_md, codex_json),
                                         ("mcpServers", claude_md, claude_json)):
            for name, version_text in {
                "affected": ("`2026.11.4`",),
                "unpinned": unpinned,
                "range": unpinned,
                "december_first": ("`2026.12.11`", "The maintainers expect the server to work with trusted repositories."),
                "december_later": ("`2026.12.18`", "The maintainers expect the server to work with trusted repositories."),
            }.items():
                entry = f":{prefix}.{name}"
                markdown_findings = [item for item in with_claude_finding_titles(markdown).split("\n\n---\n\n")
                                     if f"{entry}`" in item and "mcp_read_only_warning" in item]
                json_findings = [risk["explanation"] + " " + risk["advice"] for risk in report["risks"]
                                 if risk["entry"].endswith(entry) and risk["rule"] == "mcp_read_only_warning"]
                for format_name, findings in (("Markdown", markdown_findings), ("JSON", json_findings)):
                    with self.subTest(agent=prefix, server=name, format=format_name):
                        self.assertEqual(len(findings), 1, f"Expected one MCP Git warning for {entry}")
                        warning, = findings
                        headline = f"For the `{name}` MCP server, `{GIT_PACKAGE}`"
                        if name in ("unpinned", "range"):
                            headline += " has a public read-only report for some versions."
                        if name in ("december_first", "december_later"):
                            headline += f" {version_text[0]} has upstream security guidance."
                        if name != "affected":
                            if format_name == "Markdown":
                                self.assertIn(f"\n\n**{headline}**", warning)
                            else:
                                self.assertTrue(warning.startswith(headline + " "), warning)
                        for expected in (GIT_PACKAGE, GIT_SECURITY_MODEL, GIT_ADVICE, *version_text):
                            self.assertIn(expected, warning)
                        if name in ("affected", "unpinned", "range"):
                            self.assertIn(f"[GHSA-6hqx-gqrx-c5r2]({GIT_ADVISORY})", warning)
                            self.assertIn("A repository can cause the server to run commands during read-only Git operations.",
                                          warning)
                            self.assertIn("First patched release for this advisory: `2026.11.11`.", warning)
                        else:
                            self.assertNotIn("GHSA-6hqx-gqrx-c5r2", warning)
                        if name not in ("unpinned", "range"):
                            self.assertNotIn(selection, warning)
                        self.assertNotRegex(warning, r"`2026\.11\.11` or later")

    # Why: #1151
    def test_git_docker_trust_guidance_matches_only_recognized_enabled_images(self):
        images = {f"{registry}_{pin}": (f"{host}mcp/git", suffix)
                  for registry, host in (("hub", ""), ("docker_io", "docker.io/"))
                  for pin, suffix in (("bare", ""), ("tag", ":latest"), ("digest", f"@{DIGEST}"))}
        commands = {name: ["run", "--rm", image + suffix] for name, (image, suffix) in images.items()}
        commands.update({
            "off": ["run", "mcp/git"],
            "lookalike": ["run", "mcp/git-extra"],
            "suffix_lookalike": ["run", "acmemcp/git"],
            "qualified_lookalike": ["run", "docker.io/mcp/git-extra"],
            "other_registry": ["run", "example.invalid/mcp/git"],
            "other_command": ["inspect", "mcp/git"],
        })
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server("docker", *args) + ("enabled=false\n" if name == "off" else "")
             for name, args in commands.items()},
            claude_servers={name: {"command": "docker", "args": args} for name, args in commands.items()},
            claude_disabled=("off",),
        )
        for agent, prefix, markdown, report, off in (
            ("codex", "mcp_servers", codex_md, codex_json, ": off,"),
            ("claude", "mcpServers", claude_md, claude_json, "disabledMcpjsonServers"),
        ):
            blocks = with_claude_finding_titles(markdown).split("\n\n---\n\n")
            self.assertIn(off, self.setup_line(markdown, "off", agent))
            self.assertEqual(self.entry(report, "suffix_lookalike", agent)["tool"]["id"], "docker:acmemcp/git")
            for name in commands:
                entry = f":{prefix}.{name}"
                self.entry(report, name, agent)
                warning_blocks = [block for block in blocks if f"{entry}`" in block and "mcp_read_only_warning" in block]
                risks = [risk for risk in report["risks"]
                         if risk["entry"].endswith(entry) and risk["rule"] == "mcp_read_only_warning"]
                with self.subTest(agent=agent, server=name):
                    if name not in images:
                        self.assertEqual((warning_blocks, risks), ([], []))
                        continue
                    self.assertEqual((len(warning_blocks), len(risks)), (1, 1), "Expected one Docker trust warning")
                    image, suffix = images[name]
                    id_suffix = "@" + suffix[1:] if suffix.startswith(":") else suffix
                    configured_id = f"docker:{image}{id_suffix}"
                    self.assertEqual(self.entry(report, name, agent)["tool"]["id"], configured_id)
                    self.assertIn(f"tool ID `{configured_id}`", self.setup_line(markdown, name, agent))
                    explanation = f"For the `{name}` MCP server, {GIT_DOCKER_MODEL}"
                    self.assertEqual(risks[0]["explanation"], f"{explanation} {GIT_DOCKER_SOURCE}")
                    self.assertEqual(risks[0]["advice"], GIT_DOCKER_ADVICE)
                    self.assertIn(explanation, warning_blocks[0])
                    self.assertIn(GIT_DOCKER_SOURCE, warning_blocks[0])
                    action = "`enabled = false`" if agent == "codex" else "`disabledMcpjsonServers`"
                    self.assertRegex(warning_blocks[0], rf"\*What to do:\* [^\n]+{action}")
                    self.assertNotIn(GIT_DOCKER_ADVICE, warning_blocks[0])

    # Why: #1151
    def test_removing_the_reported_git_docker_server_entry_clears_its_warning(self):
        target = {"command": "docker", "args": ["run", "mcp/git"]}
        keep = {"command": "docker", "args": ["run", "mcp/git:latest"]}
        codex = {name: command_server(server["command"], *server["args"])
                 for name, server in (("remove", target), ("keep", keep))}
        claude = {"mcpServers": {"remove": target, "keep": keep}}
        before = self.reports(codex, claude_servers=claude["mcpServers"])
        for prefix, report in (("mcp_servers", before[1]), ("mcpServers", before[3])):
            advice = [risk["advice"] for risk in report["risks"]
                      if risk["entry"].endswith(f":{prefix}.remove") and risk["rule"] == "mcp_read_only_warning"]
            self.assertEqual(advice, [GIT_DOCKER_ADVICE])
        del codex["remove"]
        del claude["mcpServers"]["remove"]
        home = self.root / "home"
        config = BASE + "".join(f"\n[mcp_servers.{name}]\n{server}" for name, server in codex.items())
        (home / ".codex" / "config.toml").write_text(config, encoding="utf-8")
        (self.root / ".mcp.json").write_text(json.dumps(claude), encoding="utf-8")
        codex_md, codex_json, claude_md, claude_json = self.scan_reports(home, both_agents=True)
        for prefix, markdown, report in (("mcp_servers", codex_md, codex_json), ("mcpServers", claude_md, claude_json)):
            with self.subTest(agent=prefix):
                entries = [risk["entry"].split(":")[-1] for risk in report["risks"]
                           if risk["rule"] == "mcp_read_only_warning"]
                self.assertEqual(entries, [f"{prefix}.keep"])
                self.assertNotIn(f":{prefix}.remove`", markdown)
                self.assertIn(GIT_DOCKER_MODEL, markdown)

    # Why: #1110
    def test_fixed_and_disabled_git_servers_keep_their_usual_reports(self):
        versions = {"fixed": "2026.11.11", "off": "2026.11.4"}
        packages = {name: f"{GIT_PACKAGE}=={version}" for name, version in versions.items()}
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {"fixed": command_server("uvx", packages["fixed"]),
             "off": command_server("uvx", packages["off"]) + "enabled=false\n"},
            claude_servers={name: {"command": "uvx", "args": [package]} for name, package in packages.items()},
            claude_disabled=("off",),
        )
        for agent, prefix, markdown, report, off_line, off_observation in (
            ("codex", "mcp_servers", codex_md, codex_json, ": off,", "disabled"),
            ("claude", "mcpServers", claude_md, claude_json, "disabledMcpjsonServers", "disabledMcpjsonServers"),
        ):
            with self.subTest(agent=agent):
                for name, version in versions.items():
                    tool_id = f"pypi:{GIT_PACKAGE}@{version}"
                    self.assertIn(f"tool ID `{tool_id}`, pin `exact`", self.setup_line(markdown, name, agent))
                    self.assertEqual(self.entry(report, name, agent)["tool"]["id"], tool_id)
                    self.assertEqual(self.entry(report, name, agent)["tool"]["pin"], "exact")
                self.assertIn(off_line, self.setup_line(markdown, "off", agent))
                self.assertIn(off_observation, " ".join(self.entry(report, "off", agent)["observations"]))
                self.assertTrue(any(f":{prefix}.fixed`" in block and "configured_program" in block
                                    for block in markdown.split("\n\n---\n\n")))
                self.assertTrue(any(risk["rule"] == "configured_program" and risk["entry"].endswith(f":{prefix}.fixed")
                                    for risk in report["risks"]))
                self.assertNotIn(GIT_ADVISORY, markdown)
                self.assertNotIn(GIT_SECURITY_MODEL, markdown)
                self.assertFalse(any(risk["rule"] == "mcp_read_only_warning" for risk in report["risks"]))

    # Why: #1155
    def test_git_lower_bounds_keep_guidance_and_filter_the_advisory_in_both_reports(self):
        cases = {
            "fixed": (">=2026.11.11", "guidance"),
            "exclusive": (">2026.11.11", "guidance"),
            "overlap": (">=2026.11.1", "advisory"),
            "compound": (">=2026.11.11,<2027", "advisory"),
            "compatible": ("~=2026.11.11", "advisory"),
            "exact": ("==2026.11.11", None),
        }
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server("uvx", GIT_PACKAGE + spec) for name, (spec, _) in cases.items()},
            claude_servers={name: {"command": "uvx", "args": [GIT_PACKAGE + spec]}
                            for name, (spec, _) in cases.items()},
        )
        for prefix, markdown, report in (("mcp_servers", codex_md, codex_json),
                                         ("mcpServers", claude_md, claude_json)):
            blocks = with_claude_finding_titles(markdown).split("\n\n---\n\n")
            for name, (spec, expected) in cases.items():
                with self.subTest(agent=prefix, server=name):
                    entry = f":{prefix}.{name}"
                    self.assertTrue(any(f"{entry}`" in block and "configured_program" in block for block in blocks))
                    self.assertTrue(any(risk["entry"].endswith(entry) and risk["rule"] == "configured_program"
                                        for risk in report["risks"]))
                    markdown_warnings = [block for block in blocks
                                         if f"{entry}`" in block and "mcp_read_only_warning" in block]
                    json_warnings = [risk["explanation"] + " " + risk["advice"] for risk in report["risks"]
                                     if risk["entry"].endswith(entry) and risk["rule"] == "mcp_read_only_warning"]
                for fmt, warnings in (("Markdown", markdown_warnings), ("JSON", json_warnings)):
                    with self.subTest(agent=prefix, server=name, format=fmt):
                        if expected is None:
                            self.assertEqual(warnings, [])
                            continue
                        warning, = warnings
                        self.assertIn(GIT_SECURITY_MODEL, warning)
                        self.assertIn(GIT_ADVICE, warning)
                        if expected == "guidance":
                            self.assertNotIn(GIT_ADVISORY, warning)
                            self.assertIn(f"`{GIT_PACKAGE}` `{spec}` has upstream security guidance.", warning)
                            self.assertIn("The maintainers expect the server to work with trusted repositories.", warning)
                        else:
                            self.assertIn(GIT_ADVISORY, warning)
                            self.assertIn("The version that runs is the one the runner picks at start.", warning)

    # Why: #1155
    def test_chalkbadger_lower_bounds_and_exact_pins_report_warning_states_in_both_reports(self):
        mysql = "awslabs.mysql-mcp-server"
        toolbox = "@toolbox-sdk/server"
        cases = {
            "fixed": ("uvx", f"{mysql}>=1.1.8", "CBW-2026-0009", "not affected"),
            "overlap": ("uvx", f"{mysql}>=1.1.7", "CBW-2026-0009", "unknown"),
            "compound": ("uvx", f"{mysql}>=1.1.8,<2.0", "CBW-2026-0009", "unknown"),
            "exact": ("uvx", f"{mysql}==1.1.8", "CBW-2026-0009", "not affected"),
            "npm_fixed": ("npx", f"{toolbox}@>=1.20.0", "CBW-2026-0007", "not affected"),
            "npm_exclusive": ("npx", f"{toolbox}@>1.20.0", "CBW-2026-0007", "unknown"),
            "npm_caret": ("npx", f"{toolbox}@^1.20.0", "CBW-2026-0007", "unknown"),
            "npm_compound": ("npx", f"{toolbox}@>=1.20.0 <2.0.0", "CBW-2026-0007", "unknown"),
        }
        self.check_chalkbadger_states(cases)

    # Why: #1155
    def test_chalkbadger_lower_bounds_exclude_the_range_and_each_listed_release(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        warning = next(row for row in data["warnings"] if row["id"] == "CBW-2026-0009")
        warning.update(affected="<=1.1.7", fixed=None, versions=["1.1.6"])
        for warning_id, affected, versions in (
            ("CBW-2026-0996", "<=1.1.7", ["1.1.6"]),
            ("CBW-2026-0997", "==1.1.7", ["1.1.6"]),
            ("CBW-2026-0998", "<1.1.7", ["1.1.6"]),
            ("CBW-2026-0999", "==1.1.7", ["1.1.7", "1.1.9"]),
        ):
            data["warnings"].append({**warning, "id": warning_id, "affected": affected, "versions": versions,
                                     "complete": True, "url": f"https://chalkbadger.com/#warnings/{warning_id}"})
        path = self.root / "lower-bound-data.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        mysql = "awslabs.mysql-mcp-server"
        cases = {
            "incomplete": ("uvx", f"{mysql}>1.1.7", "CBW-2026-0009", "unknown"),
            "closed_inclusive": ("uvx", f"{mysql}>=1.1.7", "CBW-2026-0996", "unknown"),
            "closed_exclusive": ("uvx", f"{mysql}>1.1.7", "CBW-2026-0996", "not affected"),
            "exact_inclusive": ("uvx", f"{mysql}>=1.1.7", "CBW-2026-0997", "unknown"),
            "exact_exclusive": ("uvx", f"{mysql}>1.1.7", "CBW-2026-0997", "not affected"),
            "open_inclusive": ("uvx", f"{mysql}>=1.1.7", "CBW-2026-0998", "not affected"),
            "listed": ("uvx", f"{mysql}>=1.1.9", "CBW-2026-0999", "unknown"),
            "beyond_list": ("uvx", f"{mysql}>1.1.9", "CBW-2026-0999", "not affected"),
        }
        self.check_chalkbadger_states(cases, options=("--data", str(path)))

    def check_chalkbadger_states(self, cases, *, options=()):
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server(command, package) for name, (command, package, _, _) in cases.items()},
            claude_servers={name: {"command": command, "args": [package]}
                            for name, (command, package, _, _) in cases.items()},
            options=options,
        )
        for agent, markdown, report in (("codex", codex_md, codex_json), ("claude", claude_md, claude_json)):
            for name, (_, _, warning_id, state) in cases.items():
                with self.subTest(agent=agent, server=name, format="JSON"):
                    warning, = [warning for warning in self.entry(report, name, agent)["chalkbadger"]["warnings"]
                                if warning["id"] == warning_id]
                    self.assertEqual(warning["state"], state)
                with self.subTest(agent=agent, server=name, format="Markdown"):
                    block = markdown.split(f"- MCP server `{name}`:", 1)[1].split("\n- ", 1)[0]
                    line, = [line for line in block.splitlines() if warning_id in line]
                    sentence = "Not affected." if state == "not affected" else "Can't tell because the version isn't pinned."
                    self.assertIn(sentence, line)

    # Why: #1497
    def test_bundled_git_evidence_and_actions_appear_with_each_servers_startup_finding(self):
        servers = {
            "image": {"command": "docker", "args": ["run", "mcp/git"]},
            "package": {"command": "uvx", "args": [GIT_PACKAGE + "==2026.11.4"]},
        }
        codex_md, codex_json, claude_md, claude_json = self.reports(
            {name: command_server(server["command"], *server["args"]) for name, server in servers.items()},
            claude_servers=servers,
        )
        codex_sarif, claude_sarif = self.scan_reports(self.root / "home", both_agents=True, formats=("sarif",))
        for prefix, markdown, report, sarif in (
            ("mcp_servers", codex_md, codex_json, codex_sarif),
            ("mcpServers", claude_md, claude_json, claude_sarif),
        ):
            for name in servers:
                with self.subTest(agent=prefix, server=name):
                    entry = f":{prefix}.{name}"
                    expected = (GIT_DOCKER_MODEL, GIT_SECURITY_MODEL) if name == "image" else (
                        GIT_ADVISORY, "First patched release for this advisory: `2026.11.11`.", GIT_ADVICE)
                    matching = [risk for risk in report["risks"] if risk["entry"].endswith(entry)]
                    warning, = [risk for risk in matching if risk["rule"] == "mcp_read_only_warning"]
                    exported, = [result["message"]["text"] for result in sarif["runs"][0]["results"]
                                 if result["ruleId"] == warning["rule"] and
                                 result["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == warning["entry"]]
                    for value in expected:
                        self.assertIn(value, warning["explanation"] + " " + warning["advice"])
                        self.assertIn(value, exported)
                    block, = [block for block in markdown.split("\n\n---\n\n")
                              if f"{entry}`" in block and "configured_program" in block]
                    for value in expected:
                        self.assertIn(value, block)
                    self.assertIn("mcp_read_only_warning", block)
                    self.assertNotIn(GIT_DOCKER_ADVICE, markdown)

    # Why: #1497
    def test_git_guidance_stays_visible_when_the_report_has_no_startup_finding_for_it(self):
        image = command_server("docker", "run", "mcp/git")
        package = command_server("uvx", GIT_PACKAGE + "==2026.11.4")
        path = self.config(BASE + f"\n[mcp_servers.image]\n{image}\n[mcp_servers.package]\n{package}", "config.toml")
        report = codex_report.inspect([path])
        self.assertEqual(sum(risk["rule"] == "configured_program" for risk in report["risks"]), 2)
        report["risks"] = [risk for risk in report["risks"] if risk["rule"] != "configured_program"]
        markdown = codex_report.render(report)
        self.assertIn(GIT_DOCKER_SOURCE, markdown)
        self.assertIn(GIT_DOCKER_ADVICE, markdown)
        self.assertIn(GIT_ADVISORY, markdown)
        self.assertIn("First patched release for this advisory: `2026.11.11`.", markdown)
        self.assertIn(GIT_ADVICE, markdown)
