import json

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER
from tests.support import run_home


CODEX_OPTION = "--dangerously-bypass-approvals-and-sandbox"
TITLE = "This source can start an agent with its checks off."
CONTEXT = ("When an agent starts with its checks off, its own settings and the account it runs under "
           "determine what it can reach.")
INCIDENT = "monitor-1b7b58"


class SharedLaunchReportTests(DirectLaunchCase):
    # Why: #1463
    def test_shared_launch_context_and_each_location_clear_as_options_are_removed(self):
        inputs = {
            "package.json": json.dumps({"scripts": {
                "check": f"codex exec {CODEX_OPTION} {SOURCE_MARKER}",
                "helper": "sh ./helper.sh",
            }}),
            "Makefile": f"check:\n\tclaude {CLAUDE_OPTION} -p {SOURCE_MARKER}\n\tsh helper.sh\n",
            "helper.sh": f"#!/bin/sh\ncodex exec {CODEX_OPTION} {SOURCE_MARKER}\n",
            "AGENTS.md": f"# Checks\nRun `claude {CLAUDE_OPTION} -p {SOURCE_MARKER}`.\n",
        }
        locations = {
            "package.json": ("project-package.json:launch-1", "Script 1 in", "Codex", CODEX_OPTION),
            "Makefile": ("project-Makefile:launch-1", "Line 2 of", "Claude Code", CLAUDE_OPTION),
            "helper.sh": ("project-helper.sh:launch-1", "Line 2 of", "Codex", CODEX_OPTION),
            "AGENTS.md": ("instructions-1:launch-1", "Line 2 of", "Claude Code", CLAUDE_OPTION),
        }
        (self.project / ".mcp.json").write_text(
            json.dumps({"mcpServers": {"inert": {"command": "unused-example"}}}), encoding="utf-8")
        for name, content in inputs.items():
            (self.project / name).write_text(content, encoding="utf-8")
        for removed in (None, *inputs):
            if removed is not None:
                _, _, _, flag = locations.pop(removed)
                (self.project / removed).write_text(inputs[removed].replace(flag, ""), encoding="utf-8")
            with self.subTest(removed=removed):
                for agent in ("codex", "claude"):
                    report = json.loads(self.scan_project(agent, "json"))
                    risks = [risk for risk in report["risks"] if risk["rule"] == RULE]
                    self.assertCountEqual([risk["entry"] for risk in risks], [row[0] for row in locations.values()])
                    self.assertEqual(report["scope"].count(CONTEXT), bool(locations))
                    sarif = json.loads(self.scan_project(agent, "sarif"))["runs"][0]
                    results = [result for result in sarif["results"] if result["ruleId"] == RULE]
                    self.assertCountEqual(
                        [result["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] for result in results],
                        [row[0] for row in locations.values()],
                    )
                    self.assertEqual(CONTEXT in json.dumps(sarif), bool(locations))
                    markdown = self.scan_project(agent, "markdown")
                    by_id = {risk["entry"]: risk for risk in risks}
                    for name, (identifier, position, tool, flag) in locations.items():
                        risk = by_id[identifier]
                        self.assertEqual(risk["title"], TITLE)
                        self.assertIn(INCIDENT, risk["incidents"])
                        self.assertIn(f"{position} `{name}`", risk["explanation"])
                        self.assertIn(f"{tool} launch", risk["explanation"])
                        self.assertIn(f"Remove `{flag}` from this launch and scan again.", risk["advice"])
                        self.assertIn(f"{position} `{name}`", markdown)
                        self.assertIn(f"Remove `{flag}`", markdown)
                    if "helper.sh" in locations:
                        self.assertIn("Referenced from Script 2 in `package.json`, Line 3 of `Makefile`.", markdown)
                    self.assertEqual(markdown.count(CONTEXT), bool(locations))
                    self.assertEqual(markdown.count(f"[{INCIDENT}]("), bool(locations))
                    self.assertEqual(markdown.count("permissions.disableBypassPermissionsMode"),
                                     any(row[2] == "Claude Code" for row in locations.values()))
                    self.assertEqual(TITLE in markdown, bool(locations))
                combined = run_home(self.home, "--format", "markdown", cwd=self.project)
                self.assertEqual(combined.returncode, 0, combined.stderr)
                self.assertEqual(combined.stdout.count(CONTEXT), bool(locations))
                self.assertNotIn(SOURCE_MARKER, combined.stdout)
                if locations:
                    access_line, = [line for line in combined.stdout.splitlines() if CONTEXT in line]
                    self.assertRegex(access_line, r"\[credentials\]\(#finding-\d+\)")
                    self.assertIn("[MCP servers](#claude-code-setup)", access_line)

    # Why: #1463
    def test_two_options_on_one_line_share_a_location_with_both_repairs(self):
        path = self.project / "Makefile"
        other = "--permission-mode=bypassPermissions"
        command = f"check:\n\tclaude {CLAUDE_OPTION} {other} -p {SOURCE_MARKER}\n"
        path.write_text(command, encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                findings = self.findings(agent)
                self.assertEqual(len(findings), 1)
                risk, = findings
                self.assertEqual(risk["entry"], "project-Makefile:launch-1")
                self.assertEqual(risk["related_entries"], ["project-Makefile:launch-2"])
                for flag in (CLAUDE_OPTION, other):
                    self.assertIn(f"Remove `{flag}` from this launch and scan again.", risk["advice"])
                report = json.loads(self.scan_project(agent, "sarif"))["runs"][0]
                result, = [item for item in report["results"] if item["ruleId"] == RULE]
                self.assertEqual([location["fullyQualifiedName"]
                                  for location in result["locations"][0]["logicalLocations"]],
                                 [risk["entry"], *risk["related_entries"]])
                path.write_text(command.replace(CLAUDE_OPTION, ""), encoding="utf-8")
                remaining, = self.findings(agent)
                self.assertNotIn(CLAUDE_OPTION, remaining["advice"])
                self.assertIn(f"Remove `{other}`", remaining["advice"])
                path.write_text(command.replace(CLAUDE_OPTION, "").replace(other, ""), encoding="utf-8")
                self.assertEqual(self.findings(agent), [])
                path.write_text(command, encoding="utf-8")
