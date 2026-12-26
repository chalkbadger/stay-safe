import json
from pathlib import Path
import re

from tests.support import ConfigCase, agent_home, run_home, section


STRICT_SETTINGS = Path(__file__).with_name("claude-settings-strict.json")
PROXY_PORTS = ("httpProxyPort", "socksProxyPort")
WARNING = "Claude Code may not load this settings file."
BYPASS_OFF = "Bypass mode: turned off by `permissions.disableBypassPermissionsMode`"
BYPASS_CONFIGURED = 'Bypass mode: `permissions.disableBypassPermissionsMode` is set to `"disable"`.'
MAY_NOT_LOAD = "Claude Code may not load this settings file."


class ClaudeNullProxyPortTests(ConfigCase):
    def scan(self, *args):
        return run_home(agent_home(self.root), "--agent", "claude", *args, cwd=self.root,
                        STAY_SAFE_TEST_NO_NETWORK="1")

    def assert_load_warning(self, run, file_label, ports):
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout.count(WARNING), 1)
        problems = section(run.stdout, "Claude Code not checked")
        fields = " and ".join(f"`sandbox.network.{port}`" for port in ports)
        self.assertIn(f"*What to do:* Remove {fields}.\n\n*File `{file_label}`*", problems)
        if WARNING not in problems:
            findings = section(run.stdout, "Claude Code findings")
            link = re.search(r"\[finding (\d+)\]\(#claude-code-finding-\1\) about loading this file", problems)
            self.assertIsNotNone(link)
            detail = findings.split(f"### Claude Code finding {link[1]}\n", 1)[1].split("\n### ", 1)[0]
            self.assertIn(f"**{WARNING}**", detail)
        for port in ports:
            self.assertEqual(run.stdout.count(f"sandbox.network.{port}"), 1)
        return re.findall(r"`sandbox\.network\.(\w+)`", problems)

    # Why: #1440
    def test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed(self):
        path = self.config(STRICT_SETTINGS.read_text(encoding="utf-8"), "strict.json")
        args = ("--config", str(path))
        broken = self.scan(*args)
        keys_to_remove = self.assert_load_warning(broken, "settings-1", PROXY_PORTS)
        setup = section(broken.stdout, "Claude Code setup")
        self.assertIn(f"{BYPASS_CONFIGURED}\n  - See [Not checked](#claude-code-not-checked) for the warning "
                      "about loading this file.", setup)
        self.assertNotIn(BYPASS_OFF, setup)
        result = self.scan(*args, "--format", "json")
        report = json.loads(result.stdout)
        self.assertEqual(report["file_inspection"], "incomplete")
        self.assertIn("settings-1", report["sources_read"])
        bypass, = (entry for entry in report["catalog"] if entry["id"] ==
                   "settings-1:permissions.disableBypassPermissionsMode")
        self.assertEqual((bypass["observations"], bypass["state_note"]), (["disable"], MAY_NOT_LOAD))
        self.assertIn(
            f"settings-1: {WARNING} Remove sandbox.network.httpProxyPort and sandbox.network.socksProxyPort.",
            report["inspection_gaps"],
        )
        self.assert_finding(report, "unsandboxed_reads", "settings-1:sandbox.enabled")

        settings = json.loads(path.read_text(encoding="utf-8"))
        for key in keys_to_remove:
            del settings["sandbox"]["network"][key]
        self.config(json.dumps(settings), path.name)
        fixed = self.scan(*args)
        self.assertNotIn(WARNING, fixed.stdout)
        self.assertNotIn(MAY_NOT_LOAD, fixed.stdout)
        self.assertIn(BYPASS_OFF, section(fixed.stdout, "Claude Code setup"))
        self.assertIn("Unsandboxed Bash and programs it starts can reach any file your account can",
                      section(fixed.stdout, "Claude Code findings"))

    # Why: #1440
    def test_either_null_port_triggers_the_warning_and_numeric_ports_keep_the_report(self):
        settings = json.loads(STRICT_SETTINGS.read_text(encoding="utf-8"))
        network = settings["sandbox"]["network"]
        for port in PROXY_PORTS:
            del network[port]
        path = self.config(json.dumps(settings), "strict.json")
        args = ("--config", str(path))
        ordinary = self.scan(*args)
        network.update(zip(PROXY_PORTS, (8080, 1080)))
        self.config(json.dumps(settings), path.name)
        numeric = self.scan(*args)
        self.assertEqual((numeric.returncode, numeric.stdout, numeric.stderr),
                         (ordinary.returncode, ordinary.stdout, ordinary.stderr))
        for port in PROXY_PORTS:
            with self.subTest(port=port):
                numeric_port = network[port]
                network[port] = None
                self.config(json.dumps(settings), path.name)
                self.assert_load_warning(self.scan(*args), "settings-1", (port,))
                network[port] = numeric_port

    # Why: #1440
    def test_discovery_warns_about_user_settings_and_keeps_project_settings(self):
        home = agent_home(self.root, claude=STRICT_SETTINGS.read_text(encoding="utf-8"))
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        path = project / ".claude" / "settings.json"
        path.write_text('{"permissions":{"defaultMode":"plan"}}', encoding="utf-8")
        args = ("--agent", "claude")
        options = {"cwd": project, "STAY_SAFE_TEST_NO_NETWORK": "1"}
        run = run_home(home, *args, **options)
        self.assert_load_warning(run, "~/.claude/settings.json", PROXY_PORTS)
        setup = section(run.stdout, "Claude Code setup")
        self.assertIn("`.claude/settings.json`", setup)
        self.assertIn("Permission mode: `plan`", setup)
        self.assertNotIn(BYPASS_OFF, setup)
        result = run_home(home, *args, "--format", "json", **options)
        report = json.loads(result.stdout)
        self.assertIn("settings-1", report["sources_read"])
        self.assertIn("settings-2", report["sources_read"])
        self.assertIn(BYPASS_CONFIGURED, setup)

    # Why: #1440
    def test_the_file_load_warning_keeps_and_qualifies_the_inert_hook_finding(self):
        hook = {"type": "command", "command": "offline-fixture-command"}
        user = {"permissions": {"defaultMode": "plan", "disableBypassPermissionsMode": "disable"},
                "hooks": {"SessionEnd": [{"hooks": [hook]}]}}
        home = agent_home(self.root, claude=json.dumps(user))
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        path = project / ".claude" / "settings.json"
        settings = {"permissions": {"disableBypassPermissionsMode": "disable"},
                    "hooks": {"SessionStart": [{"hooks": [hook]}]},
                    "sandbox": {"network": {"httpProxyPort": None}}}
        path.write_text(json.dumps(settings), encoding="utf-8")
        options = {"cwd": project, "STAY_SAFE_TEST_NO_NETWORK": "1"}
        for args, source, label in (
            ((), "settings-2", ".claude/settings.json"),
            (("--config", str(path)), "settings-1", "settings-1"),
        ):
            with self.subTest(source=source):
                run = run_home(home, "--agent", "claude", *args, **options)
                self.assert_load_warning(run, label, ("httpProxyPort",))
                self.assertNotIn("other `sandbox` settings", section(run.stdout, "Claude Code not checked"))
                findings = section(run.stdout, "Claude Code findings")
                self.assertIn(f"**{MAY_NOT_LOAD}**", findings)
                self.assertIn(f"setting `{source}:hooks`", findings)
                result = run_home(home, "--agent", "claude", *args, "--format", "json", **options)
                report = json.loads(result.stdout)
                self.assert_finding(report, "configured_program", f"{source}:hooks", state_note=MAY_NOT_LOAD)
                if not args:
                    other = self.assert_finding(report, "configured_program", "settings-1:hooks")
                    self.assertNotIn("state_note", other)
                    setup = section(run.stdout, "Claude Code setup")
                    user_setup, project_setup = setup.split("**Settings file `.claude/settings.json`", 1)
                    self.assertIn(BYPASS_OFF, user_setup)
                    self.assertNotIn(MAY_NOT_LOAD, user_setup)
                    self.assertIn(BYPASS_CONFIGURED, project_setup)
                    reference = re.search(r"\[finding (\d+)\]\(#claude-code-finding-\1\) about loading this file",
                                          project_setup)
                    self.assertIsNotNone(reference)
                    detail = findings.split(f"### Claude Code finding {reference[1]}\n", 1)[1]
                    self.assertIn(f"**{MAY_NOT_LOAD}**", detail.split("\n### ", 1)[0])
                    self.assertEqual(run.stdout.count(MAY_NOT_LOAD), 1)
                    self.assertNotIn(BYPASS_OFF, project_setup)

        del settings["sandbox"]["network"]["httpProxyPort"]
        path.write_text(json.dumps(settings), encoding="utf-8")
        run = run_home(home, "--agent", "claude", **options)
        self.assertNotIn(WARNING, run.stdout)
        self.assertNotIn(MAY_NOT_LOAD, run.stdout)
        self.assertIn("setting `settings-2:hooks`", section(run.stdout, "Claude Code findings"))

    # Why: #1497
    def test_the_proxy_port_gap_links_the_single_file_load_warning(self):
        for ports in (PROXY_PORTS[:1], PROXY_PORTS[1:], PROXY_PORTS):
            with self.subTest(ports=ports):
                path = self.config(json.dumps({
                    "permissions": {"defaultMode": "default", "disableBypassPermissionsMode": "disable"},
                    "sandbox": {"network": dict.fromkeys(ports)},
                    "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "unused-example"}]}]},
                }), "project.json")
                run = self.scan("--config", str(path))
                self.assertEqual(run.returncode, 2)
                warning = "Claude Code may not load this settings file."
                self.assertIn(warning, section(run.stdout, "Claude Code findings"))
                gaps = section(run.stdout, "Claude Code not checked")
                self.assertEqual(run.stdout.count(warning), 1)
                link = re.search(r"\[finding (\d+)\]\(#claude-code-finding-\1\) about loading this file", gaps)
                self.assertIsNotNone(link)
                self.assertIn("**Not checked: proxy port settings.** See " + link[0], gaps)
                detail = section(run.stdout, "Claude Code findings").split(f"### Claude Code finding {link[1]}\n", 1)[1]
                self.assertIn(warning, detail.split("\n### ", 1)[0])
                fields = " and ".join(f"`sandbox.network.{port}`" for port in ports)
                self.assertIn(f"Remove {fields}.", gaps)
