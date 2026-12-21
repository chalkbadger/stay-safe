from stay_safe.report import inspect, render
from tests.support import ConfigCase, run_home, section


FORMATS = ("markdown", "plain", "html", "json", "sarif")
COMMAND = "withheld-test-program"
HOST = "withheld-test-host.invalid"
URL = f"https://{HOST}/withheld-test-endpoint"
SERVERS = f'''[mcp_servers.local-fixture]
command = "{COMMAND}"
args = ["{HOST}"]
[mcp_servers."team.remote"]
url = "{URL}"
[mcp_servers.disabled-fixture]
enabled = false
url = "{URL}"
[mcp_servers.unknown-fixture]
enabled = "true"
url = "{URL}"
[mcp_servers.codex_apps]
url = "{URL}"
'''
NETWORK = "- Network access for commands: off (applies in `workspace-write` mode)"


def config(mode="workspace-write", network="false", servers=""):
    return (f'sandbox_mode = "{mode}"\napproval_policy = "on-request"\n'
            f"[sandbox_workspace_write]\nnetwork_access = {network}\n" + servers)


def network_lines(markdown):
    return [line for line in section(markdown, "Your setup").splitlines()
            if line.startswith("- Network access for commands:")]


class McpNetworkScope(ConfigCase):
    # Why: #1060
    def test_network_off_names_stdio_http_and_unknown_servers_in_its_snapshot(self):
        path = self.config(config(servers=SERVERS), "active.toml")
        other = self.config(config(), "separate.toml")
        run = run_home(self.root, "--config", str(path), "--config", str(other))
        self.assertEqual(run.returncode, 2)
        annotated, unchanged = network_lines(run.stdout)
        self.assertTrue(annotated.startswith(NETWORK))
        for expected in ("covers commands only", "`local-fixture`", "`team.remote`", "`unknown-fixture`"):
            self.assertIn(expected, annotated)
        for excluded in ("disabled-fixture", "codex_apps"):
            self.assertNotIn(excluded, annotated)
        self.assertEqual(unchanged, NETWORK)

    # Why: #1060
    def test_network_line_with_no_applicable_servers_or_network_limit_stays_unchanged(self):
        disabled = '[mcp_servers.disabled-fixture]\nenabled = false\nurl = "https://example.invalid"\n'
        paths = [self.config(text, f"config-{i}.toml") for i, text in enumerate((
            config(), config(servers=disabled), config(network="true", servers=SERVERS),
            config(mode="read-only", servers=SERVERS),
        ))]
        self.assertEqual(network_lines(render(inspect(paths))), [
            NETWORK, NETWORK,
            "- Network access for commands: on (applies in `workspace-write` mode)",
            "- Network access for commands: off (applies only in `workspace-write` mode, which isn't selected or is unknown)",
        ])

    # Why: #1060
    def test_server_commands_hosts_and_urls_stay_out_of_report_formats(self):
        report = inspect([self.config(config(servers=SERVERS))])
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output)
                for hidden in (COMMAND, HOST, URL, "withheld-test-endpoint"):
                    self.assertNotIn(hidden, text)
