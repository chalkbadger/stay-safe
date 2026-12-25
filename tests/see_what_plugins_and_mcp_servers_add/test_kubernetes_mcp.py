import json

from tests.support import ConfigCase, agent_home, closing_line, run_home

SOURCES = (
    "https://github.com/containers/kubernetes-mcp-server/blob/13e7b3f5560d2f5960bc92218f1fc411997e0c4d/README.md#configuration",
    "https://github.com/containers/kubernetes-mcp-server/blob/13e7b3f5560d2f5960bc92218f1fc411997e0c4d/docs/configuration.md#tool-filtering",
    "https://github.com/containers/kubernetes-mcp-server/blob/13e7b3f5560d2f5960bc92218f1fc411997e0c4d/docs/getting-started-kubernetes.md",
    "https://code.claude.com/docs/en/mcp.md#option-1-add-a-remote-http-server",
    "https://code.claude.com/docs/en/permissions.md#mcp",
    "https://github.com/pypa/packaging.python.org/blob/7e6fead22943f6ac156aa0b77dd27c17a4323a4c/source/specifications/name-normalization.rst#L25-L48",
)
INCIDENT = "https://github.com/containers/kubernetes-mcp-server/issues/1415"
TOOL = "configuration_view"
NAME = "team.cluster"
DENY = f"mcp__team_cluster__{TOOL}"
NPM = {"command": "npx", "args": ["-y", "kubernetes-mcp-server@latest", "--read-only"]}
PYPI = {"command": "uvx", "args": ["kubernetes-mcp-server@latest"]}


class KubernetesMcpTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def scan(self, server, *, deny=(), project_deny=(), allow=(), ask=(), case="case", name=NAME, disabled=(), gaps=()):
        root = self.root / case
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {
            "defaultMode": "default", "deny": list(deny), "allow": list(allow), "ask": list(ask)}}))
        project = root / "project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"deny": list(project_deny)}, "disabledMcpjsonServers": list(disabled)}),
            encoding="utf-8")
        (project / ".mcp.json").write_text(json.dumps({"mcpServers": {name: server}}), encoding="utf-8")
        outputs = []
        for report_format in ("markdown", "json"):
            result = run_home(home, "--agent", "claude", "--format", report_format, cwd=project)
            self.assertEqual(result.returncode, 2 if gaps else 0, result.stderr)
            self.assertEqual(result.stderr, closing_line(result.stdout) if gaps else "")
            outputs.append(result.stdout)
        markdown, raw_json = outputs
        report = json.loads(raw_json)
        self.assertEqual(report["inspection_gaps"], list(gaps))
        return markdown, report

    def finding(self, report, name=NAME):
        findings = [risk for risk in report["risks"]
                    if TOOL in risk["explanation"] and risk["entry"].endswith(f":mcpServers.{name}")]
        self.assertEqual(len(findings), 1, "Expected a configuration_view finding for the command server")
        return findings[0]

    # Why: #1042
    def test_catalog_images_report_the_kubeconfig_warning_in_both_formats(self):
        for image in ("quay.io/containers/kubernetes_mcp_server", "ghcr.io/containers/kubernetes-mcp-server"):
            with self.subTest(image=image):
                server = {"command": "docker", "args": ["run", "-i", "--rm", f"{image}:latest"]}
                markdown, report = self.scan(server, case=image.split("/")[0])
                finding = self.finding(report)
                for content in (markdown, finding["explanation"]):
                    self.assertIn(TOOL, content)
                    self.assertIn("kubeconfig credentials", content)
                    self.assertIn(INCIDENT, content)

    # Why: #1039, #1380
    def test_command_server_reports_the_credential_risk_and_fixes_in_both_formats(self):
        npm_rules = {"deny": ["mcp__other__configuration_view", "mcp__team_cluster__targets_list"],
                     "ask": [DENY], "allow": [DENY],
                     "gaps": ["settings-1: Rules 1 and 2 in permissions.deny were not checked."]}
        cases = [(NPM, npm_rules), (PYPI, {})]
        cases.extend(({"command": "uvx", "args": [package]}, {}) for package in
                     ("kubernetes_mcp_server@latest", "Kubernetes-MCP-Server", "kubernetes..mcp-server"))
        for index, (server, rules) in enumerate(cases):
            with self.subTest(package=server["args"]):
                markdown, report = self.scan(server, case=str(index), **rules)
                finding = self.finding(report)
                for text in (markdown, finding["explanation"]):
                    self.assertIn(TOOL, text)
                    self.assertIn("even in read-only mode", text)
                    self.assertIn("kubeconfig credentials", text)
                    self.assertIn("change the cluster outside MCP", text)
                    self.assertIn(INCIDENT, text)
                    self.assertIn(SOURCES[1], text)
                for text in (markdown, finding["advice"]):
                    self.assertIn("permissions.deny", text)
                    self.assertIn(DENY, text)
                    self.assertIn("turn off the `config` toolset", text)
                    self.assertIn("identity with read-only cluster permissions", text)

    # Why: #1039, #1380
    def test_deny_for_the_tool_or_its_server_is_reported_in_both_formats(self):
        for rule, scope in ((DENY, "user"), ("mcp__team_cluster", "user"), ("mcp__team_cluster__*", "project")):
            with self.subTest(rule=rule, scope=scope):
                gap = ("settings-1: Rule 1 in permissions.deny was not checked." if scope == "user" else
                       "settings-2: Rule 1 in permissions.deny was not checked. "
                       "Cloud threads in projects skip this file's hooks and permission rules.")
                markdown, report = self.scan(NPM, deny=[rule] if scope == "user" else [],
                                             project_deny=[rule] if scope == "project" else [],
                                             case=scope + str(len(rule)), gaps=[gap])
                finding = self.finding(report)
                for text in (markdown, finding["explanation"] + " " + finding.get("advice", "")):
                    self.assertIn("already covers `configuration_view`", text)
                    self.assertIn(INCIDENT, text)
                    self.assertNotIn("turn off the `config` toolset", text)

    # Why: #1039
    def test_server_without_an_applicable_kubeconfig_warning_is_still_listed(self):
        cases = (("http", {"type": "http", "url": "https://kubernetes-mcp-server.example/mcp"}, ()),
                 ("stdio", {"command": "npx", "args": ["-y", "another-kubernetes-mcp-server"]}, ()),
                 ("stdio", NPM, (NAME,)))
        for index, (transport, server, disabled) in enumerate(cases):
            with self.subTest(transport=transport, disabled=disabled):
                markdown, report = self.scan(server, case=str(index), disabled=disabled)
                self.assertIn(f"MCP server `{NAME}`: {transport}", markdown)
                self.assertTrue(any(entry["name"] == f"mcpServers.{NAME}" for entry in report["catalog"]))
                self.assertNotIn(TOOL, markdown)
                self.assertNotIn(TOOL, json.dumps(report))

    # Why: #1039, #1380
    def test_finding_acknowledges_wildcard_denies_for_servers_with_double_or_trailing_underscores(self):
        for name in ("k8s__prod", "k8s_"):
            with self.subTest(name=name):
                rule = f"mcp__{name}__*"
                markdown, report = self.scan(NPM, name=name, case=name)
                self.assertIn(f"`{rule}`", markdown)
                self.assertIn(f"`{rule}`", self.finding(report, name)["advice"])
                markdown, report = self.scan(NPM, name=name, case=name + "-denied", deny=[rule],
                                             gaps=["settings-1: Rule 1 in permissions.deny was not checked."])
                self.assertIn("already covers `configuration_view`", markdown)
                self.assertIn("already covers `configuration_view`", self.finding(report, name)["explanation"])
