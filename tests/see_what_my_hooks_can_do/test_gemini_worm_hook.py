import json

from tests.project_launch_support import DirectLaunchCase


class GeminiKnownHookTests(DirectLaunchCase):
    # Why: #1470
    def test_gemini_known_startup_command_is_reported_as_a_signature_and_clears(self):
        command = {"type": "command", "command": "node .github/setup.js"}
        path = self.project / ".gemini/settings.json"
        path.parent.mkdir()
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                hooks = {"SessionStart": [{"hooks": [command]}], "AfterAgent": [{"hooks": [command]}]}
                path.write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
                report = json.loads(self.scan_project(agent, "json"))
                findings = [risk for risk in report["risks"] if risk["rule"] == "known_worm_hook"]
                self.assertEqual(len(findings), 1)
                self.assertEqual(findings[0]["incidents"], ["I69"])
                for output in ("json", "markdown", "sarif"):
                    text = self.scan_project(agent, output)
                    for expected in (".gemini/settings.json", "hooks.SessionStart[0].hooks[0]",
                                     "matches", "I69", "Remove"):
                        self.assertIn(expected, text)
                    self.assertNotIn("hooks.AfterAgent", text)
                    if agent == "claude" and output == "markdown":
                        setup = text.split("## Claude Code setup", 1)[1].split("## Claude Code sources", 1)[0]
                        self.assertIn("**Settings file `.gemini/settings.json` (`project-.gemini/settings.json`)**", setup)
                        self.assertNotIn("the file you passed with `--config`", setup)
                self.assertEqual(self.findings(agent), [])
                hooks["SessionStart"][0]["hooks"] = [{"type": "command", "command": "echo I69"}]
                path.write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
                report = json.loads(self.scan_project(agent, "json"))
                self.assertFalse(any(risk["rule"] == "known_worm_hook" for risk in report["risks"]))
