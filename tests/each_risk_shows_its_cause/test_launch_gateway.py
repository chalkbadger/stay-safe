import json

from tests.project_launch_support import DirectLaunchCase, RULE, SOURCE_MARKER, formatted_scan


class LaunchGatewayTests(DirectLaunchCase):
    # Why: #1852
    def test_only_matching_literal_launch_assignments_warn_without_disclosing_the_command(self):
        package = self.project / "package.json"
        make = self.project / "Makefile"
        for executable, tool, setting, other, flag in (
            ("claude", "Claude Code", "ANTHROPIC_BASE_URL", "OPENAI_BASE_URL", "--dangerously-skip-permissions"),
            ("codex", "Codex", "OPENAI_BASE_URL", "ANTHROPIC_BASE_URL", "--yolo"),
        ):
            excluded = [
                f"{other}=fixture {executable}", f"{setting}=fixture && {executable}",
                f"{setting}=fixture\n{executable}", f"env {setting}=fixture {executable}",
                f"{executable} {setting}=fixture", f"{setting}=fixture ./{executable}",
                f"{executable} {flag}",
                *(f"{setting}={value} {executable}" for value in
                  ("", "''", '""', "$HOST", '"prefix/${HOST}"', "$(address)", '"`address`"')),
            ]
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, tool=tool):
                    package.write_text(json.dumps({"scripts": dict(enumerate(excluded))}), encoding="utf-8")
                    make.write_text("test:\n\t" + setting + "=$(HOST) " + executable + "\n", encoding="utf-8")
                    before = json.loads(self.scan_project(agent, "json"))
                    risks = before["risks"]
                    self.assertFalse(any(r["rule"] == "model_gateway" for r in risks))
                    self.assertTrue(any(r["rule"] == RULE and flag in r["advice"] for r in risks))
                    value = "https://hidden.invalid/private-route"
                    if agent == "claude":
                        value = f"'{value}'"
                    launch = f"true && X=y {setting}={value} {executable} {SOURCE_MARKER}"
                    package.write_text(json.dumps({"scripts": {"test": launch}}), encoding="utf-8")
                    make.write_text(f'test:\n\t@{setting}="hidden.invalid" {executable} {flag}\n', encoding="utf-8")
                    data = self.scan_project(agent, "json")
                    after = json.loads(data)
                    self.assertEqual(before["inspection_gaps"], after["inspection_gaps"])
                    risks = after["risks"]
                    gateways = [r for r in risks if r["rule"] == "model_gateway"]
                    self.assertEqual(len(gateways), 2)
                    self.assertTrue(any(r["rule"] == RULE and flag in r["advice"] for r in risks))
                    for location in ("Script 1 in `package.json`", "Line 2 of `Makefile`"):
                        self.assertTrue(any(location in r["explanation"] for r in gateways))
                    for risk in gateways:
                        self.assertIn(setting, risk["explanation"])
                        self.assertIn(f"commands {tool} runs", risk["explanation"])
                        self.assertIn(f"Remove `{setting}`", risk["advice"])
                    markdown = self.scan_project(agent, "markdown")
                    self.assertIn(f"[Line 2 of `Makefile`: `{setting}`](#", markdown)
                    self.assertIn("[Line 2 of `Makefile`](#", markdown)
                    for text in (data, markdown, self.scan_project(agent, "sarif"),
                                 *formatted_scan(self.home, agent, self.project)):
                        for expected in (setting, "Script 1", "package.json", "Line 2", "Makefile", tool):
                            self.assertIn(expected, text)
                        if executable == "codex":
                            self.assertIn("fallback", text)
                        self.assertNotIn("Settings file `project-", text)
                        for private in ("hidden.invalid", "private-route", SOURCE_MARKER):
                            self.assertNotIn(private, text)
