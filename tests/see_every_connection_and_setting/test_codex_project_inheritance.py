import json

from tests.support import ConfigCase, agent_home, closing_line, run_home, section

OMISSION = "inherit: unset in this project file (effective value unknown)"


class ProjectInheritanceSetupTests(ConfigCase):
    # Why: #507
    def test_selected_project_setup_shows_unset_inheritance_and_supported_policy_fields(self):
        home = agent_home(self.root)
        workspace = self.root / "repo"
        path = workspace / ".codex" / "config.toml"
        path.parent.mkdir(parents=True)
        for policy, filter_setting, origin in (
            ("", "true", "default"),
            ("shell_environment_policy.ignore_default_excludes = false", "false", "explicit"),
        ):
            path.write_text(policy, encoding="utf-8")
            args = ("--agent", "codex", "--workspace", str(workspace), "--config", str(path))
            with self.subTest(policy=policy, format="json"):
                run = run_home(home, *args, "--format", "json", USERPROFILE=str(home))
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                policy_entry, = [entry for entry in json.loads(run.stdout)["catalog"]
                                 if entry["id"] == "config-1:shell_environment_policy"]
                self.assertEqual(policy_entry["observations"],
                                 [OMISSION, f"ignore_default_excludes: {filter_setting} ({origin})"])
            with self.subTest(policy=policy, format="markdown"):
                run = run_home(home, *args, USERPROFILE=str(home))
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                setup = section(run.stdout, "Your setup").splitlines()
                setting_origin = "you set this" if origin == "explicit" else "default"
                self.assertIn("- Environment for commands: `inherit` unset in this project file "
                              f"(effective value unknown), `ignore_default_excludes` {filter_setting} "
                              f"({setting_origin})", setup)
