import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, run_home, section, without_rule_links

RULE = "sandbox_docker_socket"
LIST = "sandbox.network.allowUnixSockets"
ALL = "sandbox.network.allowAllUnixSockets"
OUTSIDE = "sandbox contains fields outside reader coverage; their values were withheld."
DOCKER = "/var/run/docker.sock"
PERSONAL = "/Users/alice-example/.docker/run/docker.sock"
SSH = "~/.ssh/agent-socket"
FORMATS = ("markdown", "plain", "html", "json", "sarif")


def sandbox(**network):
    return {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "autoAllowBashIfSandboxed": False,
                        "network": network}}


class DockerSocket(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def sockets(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def setup(self, report):
        return section(render(report, "markdown"), "Claude Code setup")

    # Why: #728
    def test_a_docker_socket_entry_gives_the_finding_and_names_the_exception(self):
        report = self.selected(sandbox(allowUnixSockets=[SSH, DOCKER]))
        risk, = self.sockets(report)
        self.assertEqual(risk["entry"], f"settings-1:{LIST}")
        self.assertEqual(risk["incidents"], ["I16"])
        for words in ("Docker daemon", "whole machine", f"`{LIST}`", "macOS"):
            self.assertIn(words, risk["explanation"])
        self.assertIn("- Sandbox: on, with exceptions in `sandbox.network.allowUnixSockets`", self.setup(report))
        markdown = without_rule_links(render(report, "markdown"))
        self.assertIn(f"Rule `{RULE}` · setting `settings-1:{LIST}`", markdown)
        self.assertIn("I16", markdown)
        self.assertNotIn("fields outside reader coverage", json.dumps(report["inspection_gaps"]))

    # Why: #728
    def test_socket_paths_stay_out_of_every_format(self):
        for path in (DOCKER, PERSONAL, "docker.sock"):
            with self.subTest(path=path):
                report = self.selected(sandbox(allowUnixSockets=[SSH, path]))
                self.assertEqual(len(self.sockets(report)), 1)
                for output in FORMATS:
                    text = render(report, output)
                    for hidden in (path, SSH, "alice-example", "agent-socket"):
                        self.assertNotIn(hidden, text, output)

    # Why: #728
    def test_every_unix_socket_gives_the_finding(self):
        report = self.selected(sandbox(allowAllUnixSockets=True))
        risk, = self.sockets(report)
        self.assertEqual(risk["entry"], f"settings-1:{ALL}")
        self.assertEqual(risk["incidents"], ["I16"])
        for words in ("Docker daemon", "whole machine", f"`{ALL}`", "every Unix socket"):
            self.assertIn(words, risk["explanation"])
        self.assertIn(f"- Sandbox: on, with exceptions in `{ALL}`", self.setup(report))
        self.assertNotIn("with exceptions in `", render(report, "markdown").split("## Claude Code setup")[0])

    # Why: #728
    def test_both_settings_give_one_finding_on_the_broader_setting(self):
        report = self.selected(sandbox(allowAllUnixSockets=True, allowUnixSockets=[DOCKER]))
        risk, = self.sockets(report)
        self.assertEqual(risk["entry"], f"settings-1:{ALL}")

    # Why: #728
    def test_another_socket_gives_no_finding_but_names_the_exception(self):
        for network in ({"allowUnixSockets": [SSH]}, {"allowUnixSockets": [SSH, "/tmp/docker.sock.bak"]},
                        {"allowUnixSockets": ["/tmp/notdocker.sock"]}):
            with self.subTest(network=network):
                report = self.selected(sandbox(**network))
                self.assertEqual(self.sockets(report), [])
                self.assertIn(f"- Sandbox: on, with exceptions in `{LIST}`", self.setup(report))

    # Why: #728
    def test_closed_sockets_leave_the_sandbox_line_plain(self):
        for network in ({"allowUnixSockets": []}, {"allowAllUnixSockets": False}):
            with self.subTest(network=network):
                report = self.selected(sandbox(**network))
                self.assertEqual(self.sockets(report), [])
                self.assertIn("- Sandbox: on\n", self.setup(report) + "\n")
                self.assertNotIn("with exceptions", self.setup(report))

    # Why: #728
    def test_sandbox_off_or_absent_gives_no_finding(self):
        network = {"allowUnixSockets": [DOCKER], "allowAllUnixSockets": True}
        for enabled in (False, None, "yes"):
            with self.subTest(enabled=enabled):
                data = sandbox(**network)
                if enabled is None:
                    del data["sandbox"]["enabled"]
                else:
                    data["sandbox"]["enabled"] = enabled
                report = self.selected(data)
                self.assertEqual(self.sockets(report), [])
                self.assertNotIn("with exceptions", self.setup(report))

    # Why: #728
    def test_removing_the_entry_clears_the_finding(self):
        self.assertEqual(len(self.sockets(self.selected(sandbox(allowUnixSockets=[DOCKER])))), 1)
        self.assertEqual(self.sockets(self.selected(sandbox(allowUnixSockets=[]))), [])

    # Why: #728
    def test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap(self):
        for data in ({"sandbox": {"enabled": True, "excludedCommands": ["docker"]}},
                     sandbox(allowedDomains=["example.com"], allowUnixSockets=[DOCKER]),
                     {"sandbox": {"enabled": True, "network": "open"}}):
            with self.subTest(data=data):
                report = self.selected(data)
                self.assertIn(f"settings-1: {OUTSIDE}", report["inspection_gaps"])

    # Why: #728
    def test_invalid_socket_settings_are_not_checked(self):
        for network, field in (({"allowUnixSockets": DOCKER}, LIST), ({"allowUnixSockets": [1]}, LIST),
                               ({"allowAllUnixSockets": "yes"}, ALL)):
            with self.subTest(network=network):
                report = self.selected(sandbox(**network))
                self.assertEqual(self.sockets(report), [])
                gaps = [gap for gap in report["inspection_gaps"] if field in gap]
                self.assertEqual(len(gaps), 1, report["inspection_gaps"])
                self.assertIn(f"`{field}`", section(render(report, "markdown"), "Claude Code not checked"))
                self.assertNotIn(DOCKER, render(report, "markdown"))

    # Why: #728
    def test_discovery_combines_the_socket_settings_across_files(self):
        home = self.root / "home"
        project = self.root / "project"
        for folder in (home, project):
            (folder / ".claude").mkdir(parents=True)

        def scan(user, shared):
            (home / ".claude" / "settings.json").write_text(json.dumps(user), encoding="utf-8")
            (project / ".claude" / "settings.json").write_text(json.dumps(shared), encoding="utf-8")
            run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
            return [risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == RULE]

        risk, = scan({"sandbox": {"enabled": True}}, {"sandbox": {"network": {"allowUnixSockets": [DOCKER]}}})
        self.assertEqual(risk["entry"], f"settings-2:{LIST}")
        risk, = scan({"sandbox": {"enabled": True, "network": {"allowUnixSockets": [DOCKER]}}}, {"model": "sonnet"})
        self.assertEqual(risk["entry"], f"settings-1:{LIST}")
        risk, = scan({"sandbox": {"enabled": True, "network": {"allowAllUnixSockets": True}}}, {})
        self.assertEqual(risk["entry"], f"settings-1:{ALL}")
        self.assertEqual(scan({"sandbox": {"enabled": True, "network": {"allowAllUnixSockets": True}}},
                              {"sandbox": {"network": {"allowAllUnixSockets": False}}}), [])
        self.assertEqual(scan({"sandbox": {"enabled": True}},
                              {"sandbox": {"enabled": False, "network": {"allowUnixSockets": [DOCKER]}}}), [])

    # Why: #728
    def test_the_discovered_finding_reads_in_the_markdown_report(self):
        home = self.root / "home"
        (home / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(json.dumps(sandbox(allowUnixSockets=[DOCKER])),
                                                       encoding="utf-8")
        run = run_home(home, "--agent", "claude", cwd=home)
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("Docker daemon", "I16", "Docker socket", LIST):
            self.assertIn(words, block)
        self.assertNotIn(DOCKER, run.stdout)
