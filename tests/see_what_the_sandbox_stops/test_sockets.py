import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, run_home, section, without_rule_links, with_claude_finding_titles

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

    # Why: #728, #1345
    def test_a_docker_socket_entry_gives_the_finding_and_names_the_exception(self):
        report = self.selected(sandbox(allowUnixSockets=[SSH, DOCKER]))
        risk, = self.sockets(report)
        self.assertEqual(risk["entry"], f"settings-1:{LIST}")
        self.assertEqual(risk["incidents"], ["I16"])
        for words in ("Docker daemon", "whole machine", f"`{LIST}`", "macOS"):
            self.assertIn(words, f"{risk['title']} {risk['explanation']}")
        self.assertIn("Claude Code's docs warn that a socket like this can lead to sandbox bypasses.", risk["explanation"])
        self.assertNotIn("effectively grants access to the host system", risk["explanation"])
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

    # Why: #728, #1345
    def test_every_unix_socket_gives_the_finding(self):
        report = self.selected(sandbox(allowAllUnixSockets=True))
        risk, = self.sockets(report)
        self.assertEqual(risk["entry"], f"settings-1:{ALL}")
        self.assertEqual(risk["incidents"], ["I16"])
        for words in ("Docker daemon", "whole machine", f"`{ALL}`", "every Unix socket"):
            self.assertIn(words, f"{risk['title']} {risk['explanation']}")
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

    # Why: #728, #935
    def test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap(self):
        matching = ("sandbox.excludedCommands has configured patterns. "
                    "Which commands match these patterns remains unchecked.")
        for data, expected in (({"sandbox": {"enabled": True, "excludedCommands": ["docker"]}}, matching),
                               (sandbox(deniedDomains=["unchecked.invalid"], allowUnixSockets=[DOCKER]), OUTSIDE),
                               ({"sandbox": {"enabled": True, "network": "open"}}, OUTSIDE)):
            with self.subTest(data=data):
                report = self.selected(data)
                self.assertIn(f"settings-1: {expected}", report["inspection_gaps"])
                other = OUTSIDE if expected == matching else matching
                self.assertNotIn(f"settings-1: {other}", report["inspection_gaps"])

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
        blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("Docker daemon", "I16", "Docker socket", LIST):
            self.assertIn(words, block)
        self.assertNotIn(DOCKER, run.stdout)

    # Why: #754, #1345
    def test_a_trailing_slash_keeps_the_docker_warning_and_the_path_private(self):
        for path in (DOCKER + "/", PERSONAL + "///"):
            with self.subTest(path=path):
                report = self.selected(sandbox(allowUnixSockets=[path]))
                risks = self.sockets(report)
                self.assertEqual([risk["entry"] for risk in risks], [f"settings-1:{LIST}"])
                risk, = risks
                for words in ("macOS", "Docker daemon", f"`{LIST}`"):
                    self.assertIn(words, f"{risk['title']} {risk['explanation']}")
                setup = self.setup(report)
                self.assertIn(f"Sandbox: on, with exceptions in `{LIST}`", setup)
                self.assertIn("including a Docker socket", setup)
                for output in FORMATS:
                    rendered = render(report, output)
                    self.assertNotIn(path.rstrip("/"), rendered, output)
                    self.assertNotIn("alice-example", rendered, output)

    # Why: #754
    def test_trailing_slashes_do_not_match_other_names_or_glob_spellings(self):
        for path in ("/tmp/notdocker.sock/", "/tmp/Docker.sock//", "/tmp/*/docker.sock/",
                     "/tmp/?/docker.sock/", "/tmp/[ab]/docker.sock/", "/tmp/]/docker.sock/"):
            with self.subTest(path=path):
                report = self.selected(sandbox(allowUnixSockets=[path]))
                self.assertEqual(self.sockets(report), [])
                self.assertNotIn("including a Docker socket", self.setup(report))

    # Why: #754
    def test_discovery_qualifies_the_repository_socket_grant_in_the_markdown_finding(self):
        home = self.root / "home"
        project = self.root / "project"
        for folder in (home, project):
            (folder / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(
            json.dumps(sandbox()), encoding="utf-8")
        (project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        project_file = project / ".claude" / "settings.json"
        for field, value, ignored in (
            ("allowUnixSockets", [DOCKER], "ignores the listed sockets"),
            ("allowAllUnixSockets", True, "ignores the grant of all sockets"),
        ):
            with self.subTest(field=field):
                project_file.write_text(json.dumps({"sandbox": {"network": {field: value}}}), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project)
                self.assertEqual(run.returncode, 2, run.stderr)
                blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
                block, = [block for block in blocks if f"Rule `{RULE}`" in block]
                for words in (
                    f"`sandbox.network.{field}`", "`.claude/settings.json`", "v2.1.285 or later",
                    f"{ignored} from this file when the sandbox is admin-required", "can let sandboxed commands",
                ):
                    self.assertIn(words, block)
                self.assertNotIn(DOCKER, run.stdout)

    # Why: #754
    def test_only_a_discovered_repository_source_gets_the_admin_required_caveat(self):
        for field, value in (("allowUnixSockets", [DOCKER]), ("allowAllUnixSockets", True)):
            for label in (".claude/settings.local.json", "~/.claude/settings.json", None):
                with self.subTest(field=field, label=label):
                    path = self.config(json.dumps(sandbox(**{field: value})), "settings.local.json")
                    if label is None:
                        report = inspect([path])
                    else:
                        report = inspect([path], discovered=True, discovered_files={"settings-1": label},
                                         scopes=["project" if label.startswith(".claude") else "user"])
                    risk, = self.sockets(report)
                    self.assertEqual(risk["entry"], f"settings-1:sandbox.network.{field}")
                    expected = self.assertIn if label == ".claude/settings.local.json" else self.assertNotIn
                    for words in ("v2.1.285 or later", "when the sandbox is admin-required"):
                        expected(words, risk["explanation"])
                    access = "can let" if label == ".claude/settings.local.json" else "lets"
                    self.assertIn(f"{access} sandboxed commands", risk["explanation"])

    # Why: #754
    def test_the_project_warning_explains_what_the_user_socket_grant_still_allows(self):
        home = self.root / "home"
        project = self.root / "project"
        for folder in (home, project):
            (folder / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        user_file = home / ".claude" / "settings.json"
        project_file = project / ".claude" / "settings.json"
        for user, repository, field, grant in (
            ({"allowAllUnixSockets": True}, {"allowAllUnixSockets": True}, ALL,
             f"Your user settings still allow every Unix socket, including Docker's, through `{ALL}`."),
            ({"allowUnixSockets": [DOCKER]}, {"allowAllUnixSockets": True}, ALL,
             f"On macOS, your user settings still allow a Docker socket through `{LIST}`."),
            ({}, {"allowUnixSockets": [DOCKER]}, LIST, None),
        ):
            with self.subTest(user=user, repository=repository):
                user_file.write_text(json.dumps(sandbox(**user)), encoding="utf-8")
                project_file.write_text(json.dumps({"sandbox": {"network": repository}}), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
                self.assertEqual(run.returncode, 2, run.stderr)
                risk, = self.sockets(json.loads(run.stdout))
                self.assertEqual(risk["entry"], f"settings-2:{field}")
                explanation = risk["explanation"]
                self.assertIn(f"`{field}` can let sandboxed commands", explanation)
                self.assertIn("when the sandbox is admin-required", explanation)
                if grant is None:
                    self.assertNotIn("your user settings still allow", explanation.lower())
                else:
                    self.assertIn(grant, explanation)
                self.assertNotIn(DOCKER, run.stdout)
