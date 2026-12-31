import io
import os
from unittest.mock import patch

from stay_safe.cli import main
from tests.codex_requirements import RequirementsCase
from tests.support import run_home


class ProjectReadTests(RequirementsCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "private-project"
        (self.project / ".codex").mkdir(parents=True)
        (self.project / ".git").mkdir()
        self.config_path = self.project / ".codex/config.toml"
        self.config_path.write_text('[mcp_servers.demo]\ncommand="private-command"', encoding="utf-8")

    # Why: #1772
    def test_codex_and_combined_openings_count_project_and_user_files(self):
        self.settings.write_text('sandbox_mode="workspace-write"', encoding="utf-8")
        (self.root / ".claude").mkdir()
        (self.root / ".claude/settings.json").write_text("{}", encoding="utf-8")
        os.chdir(self.project)
        for args in ([], ["--agent", "codex"]):
            for terminal in (False, True):
                with self.subTest(args=args, terminal=terminal):
                    out = io.StringIO()
                    with patch.dict(os.environ, self.env, clear=True), patch("sys.stdout", out), \
                            patch("sys.stderr", io.StringIO()), patch.object(out, "isatty", return_value=terminal):
                        self.assertEqual(main([*args, "--full"] if terminal else [*args, "--format", "markdown"]), 2)
                    opening = out.getvalue().split("Your setup")[0].replace("`", "")
                    self.assertEqual("Claude Code configuration diagnostic" in out.getvalue(), not args)
                    self.assertNotIn("private-", out.getvalue())
                    self.assertIn("stay-safe read two files: your Codex settings (~/.codex/config.toml) and "
                                  "project settings checked only for MCP declarations (.codex/config.toml).", opening)

    # Why: #1772
    def test_project_only_read_distinguishes_missing_user_settings(self):
        self.settings.unlink()
        result = run_home(self.root, "--agent", "codex", cwd=self.project)
        self.assertEqual(result.returncode, 2)
        opening = result.stdout.split("## Your setup")[0]
        self.assertIn("stay-safe read one file: project settings checked only for MCP declarations "
                      "(`.codex/config.toml`).", opening)
        self.assertIn("No Codex user config file found.", opening)
        self.assertNotIn("no codex config file", result.stdout.lower())

    # Why: #1772
    def test_workspace_counts_parsed_files_without_servers_and_excludes_refused_files(self):
        child = self.project / "private-middle" / "private-child"
        (child / ".codex").mkdir(parents=True)
        (child / ".codex/config.toml").write_text('model="private-model"', encoding="utf-8")
        (child.parent / ".codex/config.toml").mkdir(parents=True)
        result = run_home(self.root, "--agent", "codex", "--workspace", str(child))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("private-", result.stdout)
        self.assertIn("stay-safe read three files: your Codex settings (`~/.codex/config.toml`) and "
                      "project settings checked only for MCP declarations "
                      "(`.codex/config.toml` and `../../.codex/config.toml`).", result.stdout.split("## Your setup")[0])
        self.assertIn("../.codex/config.toml: Could not inspect project MCP declarations", result.stdout)

    # Why: #1772
    def test_repeated_selected_snapshots_keep_their_own_count(self):
        selected = ("--config", str(self.settings))
        text = run_home(self.root, "--agent", "codex", *selected, *selected, cwd=self.project).stdout
        self.assertIn("stay-safe read two files: your Codex settings (`config-1` and `config-2`).", text)
        self.assertIn("These files are read as separate snapshots", text)
        self.assertNotIn("mcp_servers.demo", text)

    # Why: #1772
    def test_project_approval_policy_does_not_supply_a_missing_user_setting(self):
        self.settings.write_text('sandbox_mode = "workspace-write"', encoding="utf-8")
        self.config_path.write_text('approval_policy = "never"\n[mcp_servers.demo]\ncommand = "demo"', encoding="utf-8")
        result = run_home(self.root, "--agent", "codex", "--format", "markdown", cwd=self.project)
        self.assertEqual(result.returncode, 2)
        opening = result.stdout.split("## Findings")[0]
        self.assertIn("stay-safe read two files", opening)
        self.assertIn("missing from your Codex settings or outside what stay-safe covers", opening)
        self.assertNotIn("missing from those files", opening)

    # Why: #1772
    def test_unreadable_user_config_keeps_the_project_count_and_user_gap(self):
        self.settings.write_text("sandbox_mode = ", encoding="utf-8")
        result = run_home(self.root, "--agent", "codex", "--format", "markdown", cwd=self.project)
        self.assertEqual(result.returncode, 2)
        opening, gaps = result.stdout.split("## Not checked (1)")
        self.assertIn("stay-safe read one file: project settings checked only for MCP declarations "
                      "(`.codex/config.toml`).", opening)
        self.assertIn("stay-safe could not read your Codex user settings.", opening)
        self.assertNotIn("could not read any configuration files", opening)
        self.assertIn("**Not checked: your config file.**", gaps)
        self.assertIn("*File `~/.codex/config.toml`*", gaps)
