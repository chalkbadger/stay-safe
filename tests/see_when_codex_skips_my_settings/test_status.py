import json

from stay_safe.report import inspect
from tests.support import ConfigCase, copy_checkout, run_checkout, section
from tests.split_parts_support import COMPLETE


class StatusTests(ConfigCase):
    # Why: #172
    def test_stdio_rejects_http_authentication_settings_by_presence(self):
        checkout = copy_checkout(self.root / "checkout")
        config = COMPLETE + 'shell_environment_policy.inherit="none"\n[mcp_servers.demo]\n'
        command = 'command="fixture-server"\n'
        url = 'url="https://example.invalid/mcp"\n'
        cases = (
            ("env_http_headers", '{ Authorization = "PRIVATE_FIXTURE" }'),
            ("env_http_headers", "{}"),
            ("bearer_token_env_var", '"PRIVATE_FIXTURE"'),
            ("bearer_token_env_var", '""'),
            ("oauth", '{ client_id = "PRIVATE_FIXTURE" }'),
            ("oauth", "{}"),
            ("oauth_resource", '"PRIVATE_FIXTURE"'),
            ("oauth_resource", '""'),
            ("auth", '"oauth"'),
        )
        for key, value in cases:
            for transport in (command, url):
                with self.subTest(key=key, value=value, transport=transport):
                    path = str(self.config(config + transport + f"{key} = {value}\n"))
                    args = ("--agent", "codex", "--config", path, "--format")
                    run = run_checkout(checkout, *args, "json", cwd=self.root)
                    report = json.loads(run.stdout)
                    if transport == command:
                        self.assertEqual(report["inspection_gaps"], [
                            f"config-1: Codex cannot load this configuration because stdio MCP server demo sets {key}."])
                        self.assertEqual(report["risks"], [])
                        self.assertEqual(run.returncode, 2)
                        human = run_checkout(checkout, *args, "markdown", cwd=self.root)
                        self.assertIn(f"remove `{key}`", section(human.stdout, "Problems in your config file").lower())
                        self.assertNotIn("PRIVATE_FIXTURE", human.stdout)
                    else:
                        self.assertEqual(report["inspection_gaps"], [])
                        self.assertEqual([risk["rule"] for risk in report["risks"]], ["self_described_tools", "legacy_sandbox_credential_reads"])
                        self.assertEqual(run.returncode, 0)
                    self.assertNotIn("PRIVATE_FIXTURE", run.stdout)

        path = str(self.config(config + command + 'enabled=false\noauth={}\nauth="oauth"\n'
                               '[mcp_servers.sibling]\ncommand="fixture-server"\nscopes=["read"]\n'))
        run = run_checkout(checkout, "--agent", "codex", "--config", path, "--format", "json", cwd=self.root)
        report = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        self.assertCountEqual(report["inspection_gaps"], [
            "config-1: Codex cannot load this configuration because stdio MCP server demo sets oauth.",
            "config-1: Codex cannot load this configuration because stdio MCP server demo sets auth."])
        self.assertEqual(report["risks"], [])
        corrected = self.config(config + command + 'enabled=false\n[mcp_servers.sibling]\ncommand="fixture-server"\nscopes=["read"]\n')
        report = inspect([corrected])
        self.assertCountEqual([(risk["entry"], risk["rule"]) for risk in report["risks"]], [
            ("config-1:mcp_servers.sibling", "configured_program"),
            ("config-1:mcp_servers.sibling", "self_described_tools"),
            ("config-1:sandbox_mode", "legacy_sandbox_credential_reads")])

    # Why: #186, #1252
    def test_http_rejects_stdio_settings_by_presence(self):
        checkout = copy_checkout(self.root / "checkout")
        config = COMPLETE + 'shell_environment_policy.inherit="none"\n[mcp_servers.demo]\n'
        url = 'url="https://example.invalid/mcp"\n'
        command = 'command="fixture-server"\n'
        sibling = '[mcp_servers.sibling]\n' + command
        cases = (
            ("args", "[]", '["PRIVATE_FIXTURE"]'),
            ("env", "{}", '{ FIXTURE = "PRIVATE_FIXTURE" }'),
            ("env_vars", "[]", '["PRIVATE_FIXTURE"]'),
            ("cwd", '""', '"PRIVATE_FIXTURE"'),
        )

        path = str(self.config(config + url + sibling))
        args = ("--agent", "codex", "--config", path, "--format")
        control = run_checkout(checkout, *args, "json", cwd=self.root)
        self.assertEqual(control.returncode, 0)
        baseline = json.loads(control.stdout)
        self.assertEqual(baseline["inspection_gaps"], [])
        demo = "config-1:mcp_servers.demo"
        sibling_id = "config-1:mcp_servers.sibling"
        self.assertIn((demo, "self_described_tools"), [(risk["entry"], risk["rule"]) for risk in baseline["risks"]])
        self.assertCountEqual(
            [risk["rule"] for risk in baseline["risks"] if risk["entry"] == sibling_id],
            ["configured_program", "self_described_tools"],
        )
        sibling_entry, = (entry for entry in baseline["catalog"] if entry["id"] == sibling_id)
        self.assertIn("stdio; command withheld", sibling_entry["observations"])

        for key, empty, populated in cases:
            for value in (empty, populated):
                setting = f"{key} = {value}\n"
                with self.subTest(key=key, value=value):
                    self.config(config + url + setting + sibling)
                    run = run_checkout(checkout, *args, "json", cwd=self.root)
                    report = json.loads(run.stdout)
                    self.assertEqual(report["inspection_gaps"], [
                        f"config-1: Codex cannot load this configuration because HTTP MCP server demo sets {key}."
                    ])
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(report["risks"], [])
                    self.assertEqual([entry for entry in report["catalog"] if entry["id"] == sibling_id], [sibling_entry])
                    human = run_checkout(checkout, *args, "markdown", cwd=self.root)
                    self.assertEqual(human.returncode, 2)
                    gap = section(human.stdout, "Problems in your config file")
                    self.assertIn("**Codex can't load your config file.**", gap)
                    self.assertIn("The `demo` server uses `url` (HTTP).", gap)
                    self.assertIn(f"The `{key}` setting applies to stdio servers.", gap)
                    self.assertIn(f"To keep using HTTP, remove `{key}`", gap)
                    self.assertIn("1 config problem, 0 findings, 0 things not checked.", human.stdout)
                    self.assertNotIn("PRIVATE_FIXTURE", run.stdout + human.stdout)

                with self.subTest(key=key, value=value, transport="stdio"):
                    self.config(config + command + setting + sibling)
                    run = run_checkout(checkout, *args, "json", cwd=self.root)
                    report = json.loads(run.stdout)
                    self.assertNotIn("Codex cannot load this configuration", " ".join(report["inspection_gaps"]))
                    self.assertIn((demo, "configured_program"), [(risk["entry"], risk["rule"]) for risk in report["risks"]])

    # Why: #172
    def test_literal_mcp_bearer_token_is_rejected_on_both_transports(self):
        checkout = copy_checkout(self.root / "checkout")
        config = COMPLETE + 'shell_environment_policy.inherit="none"\n[mcp_servers.demo]\n'
        for transport in ('command="fixture-server"', 'url="https://example.invalid/mcp"',
                          'command="fixture-server"\nenabled=false', 'url="https://example.invalid/mcp"\nenabled=false'):
            with self.subTest(transport=transport):
                path = str(self.config(config + transport + '\nbearer_token="PRIVATE_FIXTURE"\n'))
                args = ("--agent", "codex", "--config", path, "--format")
                run = run_checkout(checkout, *args, "json", cwd=self.root)
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], [
                    "config-1: Codex cannot load this configuration because MCP server demo sets bearer_token."])
                self.assertEqual(run.returncode, 2)
                self.assertEqual(report["risks"], [])
                human = run_checkout(checkout, *args, "markdown", cwd=self.root)
                self.assertIn("remove `bearer_token`", section(human.stdout, "Problems in your config file").lower())
                self.assertNotIn("PRIVATE_FIXTURE", run.stdout + human.stdout)
                fixed = inspect([self.config(config + transport)])
                self.assertIn("legacy_sandbox_credential_reads", [r["rule"] for r in fixed["risks"]])

    # Why: #172
    def test_static_http_headers_require_an_http_server(self):
        checkout = copy_checkout(self.root / "checkout")
        config = COMPLETE + 'shell_environment_policy.inherit="none"\n[mcp_servers.demo]\n'
        command = 'command="fixture-server"\n'
        url = 'url="https://example.invalid/mcp"\n'
        headers = 'http_headers = { Accept = "private-header-value" }\n'
        reason = "config-1: Codex cannot load this configuration because stdio MCP server demo sets http_headers."
        cases = (
            (command + headers, [reason], []),
            (command + headers + 'enabled=false\n', [reason], []),
            (command + 'http_headers = {}\n', [reason], []),
            (command, [], ["configured_program", "self_described_tools"]),
            (url + headers, ["config-1: mcp_servers.demo.http_headers contains inline values. "
                             "Run the same command with --check-header-credentials to check these entries "
                             "on your computer."], ["self_described_tools"]),
            (url + 'http_headers = {}\n', [], ["self_described_tools"]),
        )
        for settings, gaps, rules in cases:
            with self.subTest(settings=settings):
                path = str(self.config(config + settings))
                args = ("--agent", "codex", "--config", path, "--format")
                run = run_checkout(checkout, *args, "json", cwd=self.root)
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertCountEqual([r["rule"] for r in report["risks"]], [] if gaps == [reason] else rules + ["legacy_sandbox_credential_reads"])
                self.assertEqual(run.returncode, 2 if gaps else 0)
                self.assertNotIn("private-header-value", run.stdout)
                if settings == command + headers:
                    human = run_checkout(checkout, *args, "markdown", cwd=self.root)
                    explanation = section(human.stdout, "Problems in your config file")
                    self.assertIn("the `demo` server", explanation.lower())
                    self.assertIn("remove `http_headers`", explanation.lower())
                    self.assertNotIn("private-header-value", human.stdout)

    # Why: #155
    def test_stdio_header_helper_names_the_rejected_setting(self):
        checkout = copy_checkout(self.root / "checkout")
        config = COMPLETE + 'shell_environment_policy.inherit="core"\n[mcp_servers."docs.local"]\n'
        command = 'command="private-server"\n'
        url = 'url="https://example.invalid/mcp"\n'
        helper = 'http_headers_helper="private-helper"\n'
        reason = ("config-1: Codex cannot load this configuration because stdio MCP server "
                  "docs.local sets http_headers_helper.")
        for settings, gaps, program in ((command + helper, [reason], False), ('command=""\n' + helper, [reason], False),
                                        (command + helper + 'enabled=false\n', [reason], False), (command, [], True),
                                        (url + helper, [], True), (url, [], False)):
            with self.subTest(settings=settings):
                path = str(self.config(config + settings))
                run = run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root)
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertEqual(run.returncode, 2 if gaps else 0)
                programs = [risk["entry"] for risk in report["risks"] if risk["rule"] == "configured_program"]
                self.assertEqual(programs, ['config-1:mcp_servers."docs.local"'] if program else [])
                if gaps:
                    human = run_checkout(checkout, "--config", path, "--format", "markdown", cwd=self.root)
                    explanation = section(human.stdout, "Problems in your config file")
                    self.assertIn("**Codex can't load your config file.**", explanation)
                    self.assertIn("the `docs.local` server", explanation.lower())
                    self.assertIn("remove `http_headers_helper`", explanation.lower())
                    self.assertNotIn("starts a program on your computer", section(human.stdout, "Your setup"))
                    for private in ("private-server", "private-helper"):
                        self.assertNotIn(private, run.stdout + human.stdout)
