import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.see_what_the_sandbox_stops.test_sockets import ALL, DOCKER, FORMATS, LIST, RULE, sandbox
from tests.support import ConfigCase, section


SOCKET_RULE = "sandbox_unix_socket"
SOCKET = "/tmp/withheld-test-socket"
COMMAND = "withheld-test-program"
HOST = "withheld-test-host.invalid"
URL = f"https://{HOST}/withheld-test-endpoint"
SERVERS = {
    "local-fixture": {"command": COMMAND, "args": [HOST]},
    "team.remote": {"type": "http", "url": URL},
    "disabled-fixture": {"type": "http", "url": URL},
}


class ClaudeNetworkScope(ConfigCase):
    def selected(self, *snapshots):
        return inspect([self.config(json.dumps(settings), f"settings-{i}.json")
                        for i, settings in enumerate(snapshots)])

    def with_servers(self, enabled=True, servers=SERVERS):
        settings = sandbox()
        settings["sandbox"].pop("network")
        settings["sandbox"]["enabled"] = enabled
        settings["disabledMcpjsonServers"] = ["disabled-fixture"]
        path = self.config(json.dumps(settings), "settings.json")
        mcp = self.config(json.dumps({"mcpServers": servers}), ".mcp.json")
        return inspect([path], discovered=True, discovered_files={"settings-1": "~/.claude/settings.json"},
                       scopes=["user"], plugin_home=(self.root, "~/.claude"), mcp_files=[(".mcp.json", mcp)])

    def sandbox_line(self, report):
        line, = [line for line in section(render(report), "Claude Code setup").splitlines()
                 if line.startswith("- Sandbox:")]
        return line

    # Why: #1060
    def test_sandbox_on_names_configured_and_unknown_servers_and_omits_off_servers(self):
        report = self.with_servers()
        line = self.sandbox_line(report)
        self.assertTrue(line.startswith("- Sandbox: on"))
        for expected in ("covers shell commands only", "`local-fixture`", "`team.remote`"):
            self.assertIn(expected, line)
        self.assertNotIn("disabled-fixture", line)
        self.assertFalse(any("sandbox" in risk["rule"] and "mcp" in risk["rule"] for risk in report["risks"]))

    # Why: #1060
    def test_sandbox_line_is_unchanged_when_off_or_no_servers_apply(self):
        self.assertEqual(self.sandbox_line(self.with_servers(False)), "- Sandbox: off")
        self.assertEqual(self.sandbox_line(self.with_servers(servers={})), "- Sandbox: on")
        self.assertEqual(self.sandbox_line(self.with_servers(servers={"disabled-fixture": SERVERS["disabled-fixture"]})),
                         "- Sandbox: on")

    # Why: #1060
    def test_non_docker_socket_warns_about_the_listening_program_on_macos(self):
        report = self.selected(sandbox(allowUnixSockets=[SOCKET]))
        risks = [risk for risk in report["risks"] if risk["rule"] == SOCKET_RULE]
        self.assertEqual([risk["entry"] for risk in risks], [f"settings-1:{LIST}"])
        risk, = risks
        self.assertEqual(risk["incidents"], ["sandbox-faadcd"])
        for word in ("On macOS", "sandboxed commands", "listening program", "outside the sandbox", "Linux and WSL2"):
            self.assertIn(word, risk["explanation"])
        self.assertIn(f"Remove entries you don't need from `{LIST}`", risk["advice"])
        finding = section(render(report), "Claude Code findings")
        for word in ("On macOS", "listening program", "outside the sandbox", "sandbox-faadcd"):
            self.assertIn(word, finding)

    # Why: #1060
    def test_socket_warning_stays_out_when_sandbox_is_off_or_docker_warning_applies(self):
        off = sandbox(allowUnixSockets=[SOCKET])
        off["sandbox"]["enabled"] = False
        report = self.selected(off, sandbox(allowUnixSockets=[DOCKER, SOCKET]),
                               sandbox(allowAllUnixSockets=True, allowUnixSockets=[SOCKET]), sandbox(allowUnixSockets=[]))
        self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"] if r["rule"] in (RULE, SOCKET_RULE)],
                         [(RULE, f"settings-2:{LIST}"), (RULE, f"settings-3:{ALL}")])

    # Why: #1060
    def test_server_values_and_socket_paths_stay_out_of_report_formats(self):
        for report in (self.with_servers(), self.selected(sandbox(allowUnixSockets=[SOCKET]))):
            for output in FORMATS:
                with self.subTest(output=output):
                    text = render(report, output)
                    for hidden in (COMMAND, HOST, URL, "withheld-test-endpoint", SOCKET, "withheld-test-socket"):
                        self.assertNotIn(hidden, text)
