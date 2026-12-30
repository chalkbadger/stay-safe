import json

from tests.support import ConfigCase, ROOT, run_checkout, section, without_rule_links


class SandboxExclusionTests(ConfigCase):
    # Why: #183
    def test_correcting_a_rejected_exclusion_restores_the_network_finding(self):
        settings = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
                    'shell_environment_policy.inherit = "none"\n[sandbox_workspace_write]\n'
                    'network_access = true\n')
        network = "sandbox_workspace_write.network_access"
        for format_name in ("json", "markdown"):
            control_path = self.config(settings)
            control = run_checkout(ROOT, "--agent", "codex", "--config", str(control_path), "--format",
                                   format_name, cwd=self.root)
            for field in ("exclude_slash_tmp", "exclude_tmpdir_env_var"):
                label = f"sandbox_workspace_write.{field}"
                for mode, value in (("workspace-write", '"yes"'), ("workspace-write", "true"),
                                    ("workspace-write", "false"), ("workspace-write", None),
                                    ("read-only", '"yes"')):
                    with self.subTest(format=format_name, mode=mode, field=field, value=value):
                        config = settings.replace('sandbox_mode = "workspace-write"', f'sandbox_mode = "{mode}"')
                        path = self.config(config + (f"{field} = {value}\n" if value is not None else ""))
                        run = run_checkout(ROOT, "--agent", "codex", "--config", str(path), "--format",
                                           format_name, cwd=self.root)
                        invalid = value == '"yes"'
                        self.assertEqual(run.returncode, 2 if invalid else 0, run.stderr)
                        self.assertNotRegex(run.stdout + run.stderr, r"\byes\b")
                        if not invalid:
                            self.assertEqual(run.stdout, control.stdout)
                            self.assertEqual(run.stderr, "")
                        if format_name == "json":
                            report = json.loads(run.stdout)
                            gap = f"config-1: Codex cannot load this configuration file because {label} is not a boolean."
                            self.assertEqual(report["inspection_gaps"], [gap] if invalid else [])
                            if invalid:
                                self.assertEqual(report["risks"], [])
                            if not invalid:
                                self.assertIn(("network_access", f"config-1:{network}"),
                                              {(risk["rule"], risk["entry"]) for risk in report["risks"]})
                            if mode == "workspace-write":
                                entries = {entry["name"]: entry["observations"] for entry in report["catalog"]}
                                self.assertEqual(entries[network], ["true", "workspace-write option"])
                        else:
                            if not invalid:
                                findings = section(without_rule_links(run.stdout), "Findings")
                                self.assertIn(f"Rule `network_access` · setting `config-1:{network}`", findings)
                            if invalid:
                                problems = section(run.stdout, "Problems in your config file")
                                self.assertIn("**Codex can't load your config file.**", problems)
                                self.assertIn(f"`{label}` must be `true` or `false` without quotes.", problems)
                                self.assertIn(f"Set `{label}` to `true` or `false` without quotes.", run.stdout)
                                self.assertIn("## Findings (0)", run.stdout)
                                self.assertNotIn("Rule `network_access`", run.stdout)
                            else:
                                self.assertIn("0 things not checked.", run.stdout)
