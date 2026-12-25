import json
from pathlib import Path
import re

from tests.support import ConfigCase, agent_home, run_home, section


STRICT_SETTINGS = Path(__file__).with_name("claude-settings-strict.json")
PROXY_PORTS = ("httpProxyPort", "socksProxyPort")
WARNING = "Claude Code may ignore this entire settings file."
BYPASS_OFF = "Bypass mode: turned off by `permissions.disableBypassPermissionsMode`"


class ClaudeNullProxyPortTests(ConfigCase):
    def scan(self, *args):
        return run_home(agent_home(self.root), "--agent", "claude", *args, cwd=self.root,
                        STAY_SAFE_TEST_NO_NETWORK="1")

    def assert_load_warning(self, run, file_label, ports):
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout.count(WARNING), 1)
        problems = section(run.stdout, "Claude Code not checked")
        fields = " and ".join(f"`sandbox.network.{port}`" for port in ports)
        self.assertIn(f"**{WARNING}**\n\n*What to do:* Remove {fields}.\n\n*File `{file_label}`*", problems)
        for port in ports:
            self.assertEqual(run.stdout.count(f"sandbox.network.{port}"), 1)
        return re.findall(r"`sandbox\.network\.(\w+)`", problems)

    # Why: #1440
    def test_the_strict_example_is_skipped_until_i_remove_the_keys_listed(self):
        path = self.config(STRICT_SETTINGS.read_text(encoding="utf-8"), "strict.json")
        args = ("--config", str(path))
        broken = self.scan(*args)
        keys_to_remove = self.assert_load_warning(broken, "settings-1", PROXY_PORTS)
        self.assertEqual(broken.stderr, "1 thing not checked. See Claude Code not checked in the report.\n")
        self.assertNotIn(BYPASS_OFF, broken.stdout)
        result = self.scan(*args, "--format", "json")
        report = json.loads(result.stdout)
        self.assertEqual(report["file_inspection"], "incomplete")
        self.assertEqual(report["sources_read"], [])
        self.assertEqual(report["risks"], [])
        self.assertEqual(report["catalog"], [])
        self.assertEqual(report["inspection_gaps"], [
            f"settings-1: {WARNING} Remove sandbox.network.httpProxyPort and sandbox.network.socksProxyPort.",
        ])

        settings = json.loads(path.read_text(encoding="utf-8"))
        for key in keys_to_remove:
            del settings["sandbox"]["network"][key]
        self.config(json.dumps(settings), path.name)
        fixed = self.scan(*args)
        self.assertNotIn(WARNING, fixed.stdout)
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
        self.assertNotIn("settings-1", report["sources_read"])
        self.assertIn("settings-2", report["sources_read"])
        self.assertEqual([entry for entry in report["catalog"] if entry["source"] == "settings-1"], [])
