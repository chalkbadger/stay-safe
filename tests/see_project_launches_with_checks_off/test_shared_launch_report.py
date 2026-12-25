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
                    self.assertEqual(markdown.count(CONTEXT), bool(locations))
                    self.assertEqual(markdown.count(f"[{INCIDENT}]("), bool(locations))
                    self.assertEqual(markdown.count("permissions.disableBypassPermissionsMode"),
                                     any(row[2] == "Claude Code" for row in locations.values()))
                    self.assertEqual(TITLE in markdown, bool(locations))
                combined = run_home(self.home, "--format", "markdown", cwd=self.project)
                self.assertEqual(combined.returncode, 0, combined.stderr)
                self.assertEqual(combined.stdout.count(CONTEXT), bool(locations))
                self.assertNotIn(SOURCE_MARKER, combined.stdout)
