from stay_safe.report import inspect, render
from tests.support import ConfigCase, section


TOP = 'approval_policy="on-request"\nsandbox_mode="workspace-write"\nshell_environment_policy.inherit="none"\n'


class ReservedAppsTests(ConfigCase):
    # Why: #322
    def test_disabled_reserved_name_turns_off_only_its_own_files_apps(self):
        def case(name):
            return TOP + f'[mcp_servers.{name}]\nurl="https://private.invalid"\nenabled=false\n' + (
                '[apps._default]\ndefault_tools_approval_mode="approve"\n'
                '[apps.alpha]\n[apps.alpha.tools.edit]\nenabled=true\napproval_mode="approve"\n')

        off = self.config(case("codex_apps"), "off.toml")
        control = self.config(case("helper"), "control.toml")
        report = inspect([off, control])
        self.assertEqual(report["inspection_gaps"], [])
        entries = {e["id"]: " ".join(e["observations"]) for e in report["catalog"]}
        for entry in ("features.apps", "apps._default", "apps.alpha", "apps.alpha.tools.edit"):
            self.assertIn("disabled by mcp_servers.codex_apps.enabled = false", entries["config-1:" + entry])
        self.assertEqual({(r["rule"], r["entry"]) for r in report["risks"]}, {
            ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
            ("codex_ai_approval_reviewer", "config-2:approvals_reviewer"),
            ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
            ("legacy_sandbox_credential_reads", "config-2:sandbox_mode"),
            ("workspace_write_without_prompts", "config-1:sandbox_mode"),
            ("workspace_write_without_prompts", "config-2:sandbox_mode"),
            ("automatic_tools", "config-2:apps._default"),
            ("automatic_tools", "config-2:apps.alpha"), ("destructive_tools", "config-2:apps.alpha"),
            ("automatic_tools", "config-2:apps.alpha.tools.edit"), ("destructive_tools", "config-2:apps.alpha.tools.edit")})
        setup = section(render(report), "Your setup")
        self.assertIn("off (`mcp_servers.codex_apps.enabled = false`)", setup)
        invalid = self.config(case("codex_apps").replace("[apps._default]", '[apps._default]\nenabled="no"'))
        self.assertIn("config-1: apps has an invalid boolean; its behavior is unknown.",
                      inspect([invalid])["inspection_gaps"])

    # Why: #322
    def test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings(self):
        app = "config-1:apps.alpha"
        for name, server_mode, app_mode, expected in (
            ("codex_apps", "approve", "prompt", set()),
            ("codex_apps", "prompt", "approve", {app}),
            ("helper", "approve", "approve", {app, "config-1:mcp_servers.helper", "config-1:mcp_servers.helper.tools.edit"}),
        ):
            with self.subTest(name=name, server_mode=server_mode, app_mode=app_mode):
                path = self.config(TOP + f'[mcp_servers.{name}]\nurl="https://private.invalid"\n'
                                   f'default_tools_approval_mode="{server_mode}"\ntools.edit.approval_mode="{server_mode}"\n'
                                   f'[apps.alpha]\ndefault_tools_approval_mode="{app_mode}"\n')
                report = inspect([path])
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual({r["entry"] for r in report["risks"] if r["rule"] == "automatic_tools"}, expected)
                rows = {e["id"]: e["observations"] for e in report["catalog"]}
                self.assertEqual([v for v in rows[app] if v.startswith("tool approval: ")], [f"tool approval: {app_mode}"])
                if name == "codex_apps":
                    setup = section(render(report), "Your setup")
                    line = next((s for s in setup.splitlines() if s.startswith("- MCP server `codex_apps`:")), "")
                    self.assertIn("app tool approval comes from `[apps]`", line)
                    self.assertNotIn(f"approval `{server_mode}`", line)

    # Why: #322
    def test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection(self):
        shared = TOP.replace("on-request", "never").replace("workspace-write", "danger-full-access")
        shared += '[mcp_servers.codex_apps]\nurl="https://private.invalid"\nenabled=false\n'
        for sibling, expected in (("", False), ('[mcp_servers.other]\nurl="https://other.invalid"\n', True)):
            report = inspect([self.config(shared + sibling)])
            risks = {(r["rule"], r["entry"]) for r in report["risks"]}
            self.assertEqual(("automatic_tools", "config-1:approval_policy") in risks, expected)

    # Why: #322
    def test_sessions_ignore_tool_filters_only_on_the_reserved_server(self):
        for server in ("codex_apps", "helper"):
            path = self.config(TOP + f'[mcp_servers.{server}]\nurl="https://example.invalid"\n'
                               'enabled_tools=["read"]\ndisabled_tools=["write"]')
            report = inspect([path])
            filters = [e for e in report["catalog"] if e["kind"] == "tool filter"]
            self.assertEqual(len(filters), 2)
            for entry in filters:
                self.assertEqual("Codex sessions ignore this server table's tool filter" in entry["observations"],
                                 server == "codex_apps")
