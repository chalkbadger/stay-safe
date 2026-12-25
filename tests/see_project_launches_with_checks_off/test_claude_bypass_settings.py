import json

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE
from tests.support import run_home, section


BACKGROUND = "claude_background_bypass"
BLOCK = "disableBypassPermissionsMode"
LOCATION = "Line 2 of `Makefile`"


class ClaudeBypassLaunchSettingsTests(DirectLaunchCase):
    def scan(self, output):
        return run_home(self.home, "--agent", "claude", "--format", output, cwd=self.project,
                        STAY_SAFE_TEST_NO_NETWORK="1")

    # Why: #1496
    def test_discovered_request_stays_visible_when_user_settings_disable_bypass(self):
        makefile = self.project / "Makefile"
        recipe = f"check:\n\tclaude {CLAUDE_OPTION} -p fixture\n"
        makefile.write_text(recipe, encoding="utf-8")
        (self.project / ".mcp.json").write_text('{"mcpServers":{"fixture":{"command":"offline-fixture-server"}}}',
                                                     encoding="utf-8")
        path = self.home / ".claude" / "settings.json"
        settings = {"skipDangerousModePermissionPrompt": True, "permissions": {"defaultMode": "default"}}

        for state in ("accepted", "disabled", "uncertain", "removed"):
            if state == "disabled":
                settings["permissions"][BLOCK] = "disable"
            if state == "uncertain":
                settings["sandbox"] = {"network": {"httpProxyPort": None}}
            if state == "removed":
                del settings["sandbox"]
                makefile.write_text(recipe.replace(CLAUDE_OPTION, ""), encoding="utf-8")
            path.write_text(json.dumps(settings), encoding="utf-8")
            run = self.scan("markdown")
            self.assertEqual(run.returncode, 2 if state == "uncertain" else 0)
            findings = json.loads(self.scan("json").stdout)["risks"]
            with self.subTest(state=state, surface="background"):
                self.assertEqual(any(f["rule"] == BACKGROUND for f in findings), state == "accepted")
                if state == "uncertain":
                    self.assertIn("may ignore this entire settings file", run.stdout)
            with self.subTest(state=state, surface="setup"):
                setup = section(run.stdout, "Claude Code setup")
                if state == "accepted":
                    self.assertNotIn("how Claude Code starts", setup)
                    self.assertRegex(setup, r"\[.*project launch.*\]\(#claude-code-finding-\d+\)")
                elif state == "removed":
                    self.assertNotIn("project launch", setup)
            with self.subTest(state=state, surface="launch"):
                launch = [f for f in findings if f["rule"] == RULE]
                if state == "removed":
                    self.assertEqual(launch, [])
                    continue
                finding, = launch
                self.assertIn(LOCATION, finding["explanation"])
                self.assertIn(f"Remove `{CLAUDE_OPTION}` from this launch and scan again.", finding["advice"])
                if state == "disabled":
                    self.assertNotIn(f"{LOCATION} can start Claude Code with checks off", run.stdout)
                    self.assertIn(f"{LOCATION} requests", run.stdout)
                    self.assertIn(f"`permissions.{BLOCK}`", finding["explanation"])
                    self.assertIn("user settings", finding["explanation"])
                    self.assertNotIn("rejects", finding["explanation"])
                else:
                    self.assertNotIn(f"`permissions.{BLOCK}`", finding["explanation"])
