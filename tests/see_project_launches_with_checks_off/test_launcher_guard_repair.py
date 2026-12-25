import os
import unittest

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


@unittest.skipUnless(os.name == "posix", "The default installer uses Unix shell startup files")
class LauncherGuardRepairTests(DirectLaunchCase):
    # Why: #1464
    def test_the_same_launch_repair_clears_the_finding_with_the_guard_marker_present(self):
        makefile = self.project / "Makefile"
        recipe = f"check:\n\tclaude {CLAUDE_OPTION} -p {SOURCE_MARKER}\n"
        makefile.write_text(recipe, encoding="utf-8")
        before = {agent: self.findings(agent) for agent in ("codex", "claude")}
        guard = self.home / ".local/share/agent-launch-guard/agent-launch-guard"
        guard.parent.mkdir(parents=True)
        guard.touch(mode=0o700)

        for agent, findings in before.items():
            with self.subTest(agent=agent):
                risk, = findings
                self.assertEqual(risk["entry"], "project-Makefile:launch-1")
                self.assertEqual(findings, self.findings(agent))
                advice = f"Remove `{CLAUDE_OPTION}` from this launch and scan again."
                self.assertIn(advice, risk["advice"])
        makefile.write_text(recipe.replace(f" {CLAUDE_OPTION}", ""), encoding="utf-8")
        for agent in before:
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent), [])
                self.assertIn("agent-launch-guard: guard file found. Launch handling was not checked.",
                              self.scan_project(agent, "markdown"))
