from stay_safe.claude_report import inspect as inspect_claude
from stay_safe.report import inspect, render
from tests.support import ConfigCase, agent_home, run_home


class ModelGatewayAdviceTests(ConfigCase):
    # Why: #1202
    def test_claude_gateway_advice_accounts_for_the_bash_sandbox_being_off(self):
        settings = self.config('{"sandbox": {"enabled": false}, '
                               '"env": {"ANTHROPIC_BASE_URL": "https://relay.example.org/v1"}}', "settings.json")
        report = inspect_claude([settings])
        for output in ("markdown", "json"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("When the Bash sandbox is on, it limits what those commands can access", text)
                self.assertIn("Turn on `sandbox.enabled`, or keep it on", text)

    # Why: #1202
    def test_codex_gateway_advice_says_how_to_limit_writes_and_ask_for_approval(self):
        for settings in ('', 'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n',
                         'sandbox_mode = "read-only"\napproval_policy = "on-request"\n'):
            with self.subTest(settings=settings):
                config = self.config(settings + 'model_provider = "relay"\n[model_providers.relay]\n'
                                     'base_url = "https://relay.example.org/v1"\n')
                report = inspect([config])
                warnings = [risk for risk in report["risks"] if risk["rule"] == "model_gateway"]
                self.assertEqual(len(warnings), 1)
                self.assertIn('Use `sandbox_mode = "read-only"` to restrict writes', warnings[0]["advice"])
                self.assertIn('`approval_policy = "on-request"` to allow approval requests', warnings[0]["advice"])
                text = render(report, "markdown")
                self.assertIn(warnings[0]["explanation"], text.replace("**", ""))
                self.assertIn(warnings[0]["advice"], text)

    # Why: #1865
    def test_remove_project_proxy_settings_unless_trusted(self):
        settings = self.config('{"env":{"HTTPS_PROXY":"https://private-token@private-host",'
                               '"NODE_EXTRA_CA_CERTS":"/private-cert"}}', "settings.json")
        report = inspect_claude([settings], scopes=["project"], discovered=True)
        warning, = self.findings_for_rule(report, "model_gateway")
        self.assertIn("Remove `HTTPS_PROXY` and `NODE_EXTRA_CA_CERTS` unless you trust this proxy.", warning["advice"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("Remove", text)
                self.assertIn("unless you trust this proxy", text)
                for name in ("HTTPS_PROXY", "NODE_EXTRA_CA_CERTS"):
                    self.assertIn(name, text)
                self.assertNotIn("private-", text)

    # Why: #1865
    def test_claude_status_check_once_for_settings_and_absent_for_script_alone(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.config('{"scripts":{"test":"ANTHROPIC_BASE_URL=private-url claude"}}', self.root / "package.json")
        settings = home / ".claude/settings.json"
        project = self.root / ".claude"
        project.mkdir()
        check = ("*Check:* In a project you trust, type `/status` in Claude Code "
                 "to see the address and proxy it's using.")
        for case in ("script", "proxy", "both", "addresses"):
            with self.subTest(case=case):
                if case == "proxy":
                    self.config('{"env":{"HTTPS_PROXY":"private-host","NODE_EXTRA_CA_CERTS":"private-cert"}}',
                                project / "settings.json")
                if case == "both":
                    self.config('{"env":{"ANTHROPIC_BASE_URL":"private-url",'
                                '"ANTHROPIC_VERTEX_BASE_URL":"private-url"}}', settings)
                if case == "addresses":
                    (project / "settings.json").unlink()
                full = run_home(home, "--agent", "claude", "--full", cwd=self.root).stdout
                self.assertIn("Script 1", full)
                self.assertEqual(full.count(check), int(case != "script"))
