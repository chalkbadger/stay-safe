import json
import re

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, formatted_scan
from tests.support import run_home


class LaunchCounts(DirectLaunchCase):
    # Why: #1599
    def test_both_openings_count_each_launch_location_across_formats(self):
        commands = [("claude", "Claude Code", CLAUDE_OPTION), ("codex", "Codex", "--yolo"),
                    ("gemini", "Gemini CLI", "-y"), ("gemini", "Gemini CLI", "--approval-mode=yolo"),
                    ("gemini", "Gemini CLI", "--yolo"), ("gemini", "Gemini CLI", "--approval-mode yolo"),
                    ("codex", "Codex", "--yolo")]
        recipe = "".join(f"\t{command} {flag}\n" for command, _, flag in commands)
        (self.project / "Makefile").write_text("check:\n" + recipe, encoding="utf-8")
        expected = [(f"Line {i} of `Makefile`", tool, flag) for i, (_, tool, flag) in enumerate(commands, 2)]
        for compact in (False, True):
            if compact:
                (self.project / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
                expected.append(("Line 1 of `GEMINI.md`", "Gemini CLI", "--yolo"))
            both = run_home(self.home, "--format", "markdown", "--fail-on-findings", cwd=self.project)
            self.assertEqual(both.returncode, 3, both.stderr)
            for agent, label in (("codex", "Codex"), ("claude", "Claude Code")):
                with self.subTest(agent=agent, compact=compact):
                    risks = json.loads(self.scan_project(agent, "json"))["risks"]
                    launches = [risk for risk in risks if risk["rule"] == RULE]
                    results = json.loads(self.scan_project(agent, "sarif"))["runs"][0]["results"]
                    exported = {item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]: item
                                for item in results if item["ruleId"] == RULE}
                    self.assertEqual(len(launches), len(expected))
                    self.assertCountEqual(exported, [risk["entry"] for risk in launches])
                    for location, tool, flag in expected:
                        risk, = [risk for risk in launches if location in risk["title"]]
                        item = exported[risk["entry"]]
                        for text in (risk["title"] + risk["advice"], item["message"]["text"]):
                            self.assertIn(f"{location} can start {tool}", text)
                            self.assertIn(f"Remove `{flag}`", text)
                        for data in (risk, item["properties"]):
                            self.assertIn("monitor-1b7b58", data["incidents"])
                    total = f"{len(risks)} findings"
                    self.assertRegex(both.stdout.split("\n\n")[0], rf"\[{label}\]\([^)]+\) — {total}\.")
                    for text in (self.scan_project(agent, "markdown"), *formatted_scan(self.home, agent, self.project)):
                        self.assertIn(total + ",", text)
                        self.assertIn("monitor-1b7b58", text)
                        for location, _, flag in expected:
                            self.assertIn(location.split("`")[0], text)
                            self.assertIn(flag, text)
