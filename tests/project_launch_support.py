import html
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render

from tests.support import ConfigCase, agent_home, run_home


RULE = "project_checks_off_launch"
CLAUDE_OPTION = "--dangerously-skip-permissions"
SOURCE_MARKER = "private-source-text"
CODEX_CONFIG = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'


def formatted_scan(home, agent, project):
    start = Path.cwd()
    try:
        os.chdir(project)
        args = SimpleNamespace(config=None, rules=None, workspace=None, check_header_credentials=False)
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True):
            (report, files), = discover_runs(args, [agent])
        return (html.unescape(render(report, output, files)) for output in ("plain", "html"))
    finally:
        os.chdir(start)


class DirectLaunchCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, codex=CODEX_CONFIG, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "project"
        self.project.mkdir()

    def scan_project(self, agent, output, *args, cwd=None, status=0):
        result = run_home(self.home, "--agent", agent, "--format", output, *args, cwd=cwd or self.project)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn(SOURCE_MARKER, result.stdout)
        return result.stdout

    def findings(self, agent, *args, cwd=None, status=0):
        return [risk for risk in json.loads(self.scan_project(agent, "json", *args, cwd=cwd, status=status))["risks"]
                if risk["rule"] == RULE]

    def check_launch(self, agent, name, template, position, tool, option):
        path = self.project / name
        try:
            path.write_text(template.replace("{option}", option), encoding="utf-8")
            findings = self.findings(agent)
            self.assertEqual(len(findings), 1, "The literal launch should give a finding")
            finding, = findings
            self.assertIn("monitor-1b7b58", finding["incidents"])
            self.assertIn(f"`{name}`", finding["explanation"])
            self.assertIn(position, finding["explanation"])
            self.assertIn(tool, finding["explanation"])
            self.assertIn(f"can start {tool} without permission prompts.", finding["title"])
            self.assertIn(f"{tool} launch without permission prompts", finding["explanation"])
            self.assertIn(f"Remove `{option}`", finding["advice"])
            if tool == "Claude Code":
                self.assertIn('`permissions.disableBypassPermissionsMode` to `"disable"`', finding["advice"])
                self.assertIn("Claude Code's bypass mode", finding["advice"])
            for output in ("markdown", "sarif"):
                view = self.scan_project(agent, output)
                for expected in (tool, name, position, "without permission prompts", f"Remove `{option}`"):
                    self.assertIn(expected, view)
                if tool == "Claude Code":
                    self.assertIn("permissions.disableBypassPermissionsMode", view)
                if output == "markdown":
                    setup_heading = "## Claude Code setup" if agent == "claude" else "## Your setup"
                    setup = view.split(setup_heading, 1)[1]
                    self.assertNotIn("launch without permission prompts", setup)
                    kind = "instruction file" if name.endswith(".md") else "project file"
                    footer, = [line for line in view.splitlines()
                               if line.startswith("*Rule") and "project_checks_off_launch" in line]
                    self.assertIn(f"· {kind} ", footer)
                    self.assertEqual(footer.count("`"), 6, footer)
            for view in formatted_scan(self.home, agent, self.project):
                for expected in (tool, name, position, option):
                    self.assertIn(expected, view)
                self.assertNotIn(SOURCE_MARKER, view)
                if tool == "Claude Code":
                    self.assertIn("permissions.disableBypassPermissionsMode", view)
            path.write_text(template.replace("{option}", ""), encoding="utf-8")
            self.assertEqual(self.findings(agent), [])
        finally:
            path.unlink(missing_ok=True)
