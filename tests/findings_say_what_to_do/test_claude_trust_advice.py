import json
from pathlib import Path

from tests.support import ConfigCase, agent_home, run_home

TRUST = "hasTrustDialogAccepted"


class ClaudeTrustAdviceTests(ConfigCase):
    # Why: #923
    def test_broad_recorded_marks_name_the_location_and_where_to_review_it(self):
        self.require_no_system_folder()
        settings = '{"permissions":{"defaultMode":"default"}}'
        home = agent_home(self.root, claude=settings).resolve()
        linked_home = self.root.resolve() / "linked-home"
        linked_home.symlink_to(home, target_is_directory=True)
        custom = self.root.resolve() / "custom-parent" / "config"
        custom.mkdir(parents=True)
        (custom / "settings.json").write_text(settings, encoding="utf-8")
        project = self.root.resolve() / "workspace"
        project.mkdir()

        for scan_home, config, label, marked, expected in (
                (home, None, "~/.claude.json", self.root.resolve(),
                 "a folder containing the Claude Code configuration directory"),
                (home, None, "~/.claude.json", home, "your home folder"),
                (linked_home, None, "~/.claude.json", home, "your home folder"),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", home, "your home folder"),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", Path(home.anchor), "the filesystem root"),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", custom.parent,
                 "a folder containing the Claude Code configuration directory"),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", custom.parent.with_name("custom-par"), None),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", custom.parent / "sibling", None),
                (home, custom, "$CLAUDE_CONFIG_DIR/.claude.json", custom, None)):
            with self.subTest(marked=marked, home=scan_home):
                marked.mkdir(exist_ok=True)
                account = (config or home) / ".claude.json"
                account.write_text(json.dumps({"projects": {str(marked): {TRUST: True},
                                                             str(project): {TRUST: True}}}), encoding="utf-8")
                env = {"CLAUDE_CONFIG_DIR": str(config)} if config else {}
                markdown = run_home(scan_home, "--agent", "claude", "--format", "markdown", cwd=project, **env)
                run = run_home(scan_home, "--agent", "claude", "--format", "json", cwd=project, **env)
                report = json.loads(run.stdout)
                if expected is None:
                    self.assertEqual(report["risks"], [])
                    self.assertNotIn("Review the recorded trust marks", markdown.stdout)
                    self.assertEqual((run.returncode, run.stderr, markdown.returncode, markdown.stderr), (0, "", 0, ""))
                    continue
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
                self.assertEqual(len(report["risks"]), 1, report["risks"])
                risk, = report["risks"]
                self.assertIn(expected, risk["explanation"])
                self.assertIn(expected, markdown.stdout)
                self.assertEqual(risk["configured_evidence"], [expected])
                rule_line, = [line for line in markdown.stdout.splitlines()
                              if line.startswith("*Rule ") and "broad_workspace_trust" in line]
                self.assertTrue(rule_line.endswith(f"= `{expected}`*"), rule_line)
                for detail in ("Review the recorded trust marks", label, "projects", TRUST):
                    self.assertIn(detail, risk["advice"])
                    self.assertIn(detail, markdown.stdout)
                for output in (run.stdout, markdown.stdout):
                    self.assertIn("records a trust mark for this project", output)
                    self.assertIn("records 2 folders marked as trusted in total", output)
