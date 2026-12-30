import json

from tests.support import ConfigCase, closing_line, run_home, section, without_rule_links


class ClaudeSandboxGapTests(ConfigCase):
    def scan(self, sandbox, output):
        config = self.config(json.dumps({"sandbox": sandbox, "permissions": {"defaultMode": "default"}}),
                             "settings.json")
        result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", output)
        self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
        return result.stdout

    # Why: #1533
    def test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap(self):
        generic = "**Not checked: other `sandbox` settings.**"
        malformed = "**Not checked: `sandbox.filesystem.denyRead`.** It needs a list of paths."
        for filesystem, expected, status in (
            ({"denyRead": ["~/.ssh"]}, None, 0),
            ({"denyRead": ["~/.ssh", 42]}, generic, 2),
            ({"denyRead": ["~/.ssh"], "futureField": True}, generic, 2),
            ({"denyRead": "private-deny-read-value"}, malformed, 2),
        ):
            with self.subTest(filesystem=filesystem):
                sandbox = {"enabled": True, "autoAllowBashIfSandboxed": False, "failIfUnavailable": True,
                           "filesystem": filesystem}
                config = self.config(json.dumps({"sandbox": sandbox, "permissions": {"defaultMode": "default"}}),
                                     "settings.json")
                run = run_home(self.root, "--agent", "claude", "--config", str(config))
                self.assertEqual(generic in run.stdout, expected == generic, run.stdout)
                self.assertEqual(malformed in run.stdout, expected == malformed, run.stdout)
                self.assertEqual(run.returncode, status, run.stdout + run.stderr)
                self.assertNotIn("private-deny-read-value", run.stdout + run.stderr)

    # Why: #935, #1791
    def test_configured_exclusions_warn_and_leave_command_matching_unchecked(self):
        sandbox = {"enabled": True, "excludedCommands": ["docker *"],
                   "filesystem": {"allowWrite": ["~", "/private-sandbox-write"]},
                   "network": {"deniedDomains": ["private-sandbox-host.example"]}}
        for commands in (["docker *"], []):
            with self.subTest(commands=commands):
                sandbox["excludedCommands"] = commands
                markdown = self.scan(sandbox, "markdown")
                raw = self.scan(sandbox, "json")
                report = json.loads(raw)
                gaps = section(markdown, "Claude Code not checked")
                self.assertEqual("Rule `sandbox_excluded_commands`" in without_rule_links(markdown), bool(commands))
                self.assertEqual([risk["entry"] for risk in report["risks"]
                                  if risk["rule"] == "sandbox_excluded_commands"],
                                 ["settings-1:sandbox.excludedCommands"] if commands else [])
                exclusions = [block for block in gaps.split("\n\n---\n\n") if "sandbox.excludedCommands" in block]
                expected = ("**Not checked: command matching for `sandbox.excludedCommands`.**\n\n"
                            "*What to do:* Review the patterns in `sandbox.excludedCommands` in your settings file."
                            "\n\n*File `settings-1`*")
                self.assertEqual(exclusions, [expected] if commands else [])
                self.assertEqual(any("Which commands match these patterns" in gap and "sandbox.excludedCommands" in gap
                                     for gap in report["inspection_gaps"]), bool(commands))
                self.assertIn("**Not checked: other `sandbox` settings.**", gaps)
                self.assertIn("settings-1: sandbox contains fields outside reader coverage; their values were withheld.",
                              report["inspection_gaps"])
                for private in ("docker *", "/private-sandbox-write", "private-sandbox-host.example"):
                    self.assertNotIn(private, markdown + raw)

    # Why: #935, #297
    def test_malformed_filesystem_and_malformed_write_list_name_the_field_to_fix(self):
        for filesystem, field, reason in (
            ("private-filesystem-value", "sandbox.filesystem", "It needs a JSON object."),
            (None, "sandbox.filesystem", "It needs a JSON object."),
            ({"allowWrite": "private-filesystem-value"}, "sandbox.filesystem.allowWrite",
             "**Not checked: `sandbox.filesystem.allowWrite`.** It needs a list of paths."),
            ({"allowWrite": ["private-filesystem-value", 5]}, "sandbox.filesystem.allowWrite",
             "should be a list of text entries"),
        ):
            with self.subTest(filesystem=filesystem):
                sandbox = {"enabled": True, "autoAllowBashIfSandboxed": False, "filesystem": filesystem}
                markdown = self.scan(sandbox, "markdown")
                raw = self.scan(sandbox, "json")
                gaps = section(markdown, "Claude Code not checked")
                self.assertIn(f"`{field}`", gaps)
                self.assertIn(reason, gaps)
                self.assertEqual("**Not checked: `sandbox.filesystem`.**" in gaps, field == "sandbox.filesystem")
                if isinstance(filesystem, dict) and isinstance(filesystem["allowWrite"], str):
                    self.assertIn("Set `sandbox.filesystem.allowWrite` to a list of paths sandboxed commands may "
                                  "write to, or remove it.", gaps)
                matching = [gap for gap in json.loads(raw)["inspection_gaps"] if field in gap]
                self.assertEqual(len(matching), 1)
                self.assertNotIn("private-filesystem-value", markdown + raw)

    # Why: #1238
    def test_non_list_credential_files_name_the_field_to_fix(self):
        for files in ("private-credentials-value", None):
            with self.subTest(files=files):
                markdown = self.scan({"enabled": True, "credentials": {"files": files}}, "markdown")
                gaps = section(markdown, "Claude Code not checked")
                self.assertIn("**Not checked: `sandbox.credentials.files`.** It needs a list of entries.", gaps)
                self.assertNotIn("private-credentials-value", markdown)

    # Why: #1238
    def test_credential_env_vars_still_leave_an_inspection_gap(self):
        markdown = self.scan({"enabled": True, "credentials": {
            "files": [], "envVars": [{"name": "PRIVATE_ENV_NAME", "mode": "deny"}],
        }}, "markdown")
        self.assertIn("**Not checked: other `sandbox` settings.**", section(markdown, "Claude Code not checked"))
        self.assertNotIn("PRIVATE_ENV_NAME", markdown)
