import json
import os
from unittest.mock import patch

from stay_safe.report import inspect

from tests.support import ConfigCase, agent_home, closing_line, run_home

MCP = '[mcp_servers.x]\nurl = "https://example.com/mcp"\n'
DEFAULT_TITLE = "By default, Codex passes environment variables to the commands it runs."
EXPLICIT_TITLE = "Your config tells Codex to pass environment variables to the commands it runs."


class ProjectInheritanceRiskTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.workspace = self.root / "repo"
        self.project = self.workspace / ".codex" / "config.toml"
        self.project.parent.mkdir(parents=True)
        self.project.write_text(MCP, encoding="utf-8")
        self.workspace_args = ("--workspace", str(self.workspace))

    def report(self, *args, **env):
        env.setdefault("USERPROFILE", str(self.home))
        run = run_home(self.home, "--agent", "codex", "--format", "json", *args, **env)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        return json.loads(run.stdout)

    # Why: #507
    def test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance(self):
        for policy, explicit in (
            ("", False),
            ('[shell_environment_policy]\nexclude = ["EXAMPLE_*"]\n', False),
            ('[shell_environment_policy]\ninherit = "all"\n', True),
        ):
            self.project.write_text(MCP + policy, encoding="utf-8")
            args = (*self.workspace_args, "--config", str(self.project))
            with self.subTest(policy=policy, format="json"):
                data = self.report(*args)
                risks = [("self_described_tools", "config-1:mcp_servers.x")]
                if explicit:
                    risks.append(("environment_inheritance", "config-1:shell_environment_policy"))
                self.assertEqual([(risk["rule"], risk["entry"]) for risk in data["risks"]], risks)
                self.assertTrue(any("sandbox_mode is absent" in gap for gap in data["inspection_gaps"]))
                if "exclude" in policy:
                    self.assertTrue(any("other fields under [shell_environment_policy]" in gap
                                        for gap in data["inspection_gaps"]))
            with self.subTest(policy=policy, format="markdown"):
                run = run_home(self.home, "--agent", "codex", *args, USERPROFILE=str(self.home))
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertIn("Codex can use tools of your `x` MCP server without asking", run.stdout)
                self.assertNotIn(DEFAULT_TITLE, run.stdout)
                self.assertEqual(EXPLICIT_TITLE in run.stdout, explicit)
                self.assertEqual('set `inherit = "core"`' in run.stdout, explicit)
                self.assertIn("**Not checked: your sandbox setting.**", run.stdout)
                if "exclude" in policy:
                    self.assertIn("**Not checked: other fields under `[shell_environment_policy]`.**", run.stdout)

    # Why: #507, #369
    def test_other_codex_configs_keep_default_inheritance_and_each_file_keeps_its_own_result(self):
        self.require_no_system_folder()
        user = self.home / ".codex" / "config.toml"
        user.parent.mkdir()
        user.write_text("", encoding="utf-8")
        other_workspace = self.root / "other"
        other_workspace.mkdir()
        for args, env, expected_sources in (
            (("--config", str(user), *self.workspace_args), {}, ["config-1"]),
            (("--config", str(self.project), "--workspace", str(other_workspace)), {}, ["config-1"]),
            (("--config", str(self.project)), {}, ["config-1"]),
            (("--config", str(self.project), *self.workspace_args), {"HOME": "", "USERPROFILE": ""}, ["config-1"]),
            (("--config", str(self.project), *self.workspace_args),
             {"CODEX_HOME": str(self.project.parent)}, ["config-1"]),
            (("--config", str(self.project), *self.workspace_args), {"HOME": str(self.workspace), "USERPROFILE": str(self.workspace)}, ["config-1"]),
            (("--config", str(user), "--config", str(self.project), *self.workspace_args), {}, ["config-1"]),
            (("--config", str(self.project), "--config", str(user), *self.workspace_args), {}, ["config-2"]),
            ((), {"CODEX_HOME": str(other_workspace)}, ["config-1"]),
        ):
            with self.subTest(args=args, env=env):
                report = self.report(*args, **env)
                warnings = [(risk["entry"], risk["configured_evidence"][0]) for risk in report["risks"]
                            if risk["rule"] == "environment_inheritance"]
                self.assertEqual(warnings, [(f"{source}:shell_environment_policy", "inherit: all (default)")
                                            for source in expected_sources])

        with patch.dict(os.environ, {"CODEX_HOME": str(self.home)}):
            with patch("stay_safe.codex.matches_project_config", side_effect=PermissionError):
                report = inspect([user], workspace=self.workspace)
        warning, = [risk for risk in report["risks"] if risk["rule"] == "environment_inheritance"]
        self.assertEqual(warning["entry"], "config-1:shell_environment_policy")
        self.assertEqual(warning["configured_evidence"][0], "inherit: all (default)")
