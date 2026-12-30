from tests.claude_scope import ScopeCase

SHELL = "Bash may miss"
SCRIPTS = "writable package scripts"
PREFIX = "start other programs"
ON = {"sandbox": {"enabled": True}}
STRICT = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False,
                      "filesystem": {"denyWrite": ["./private-marker"]}}}


class WriteScope(ScopeCase):
    # Why: #1756
    def test_write_denies_explain_bash_without_crediting_path_matches(self):
        for tool in ("Edit", "Write"):
            for prefix in ("//", "/", "./"):
                rule = f"{tool}({prefix}private-marker/**)"
                data = {"permissions": {"deny": [rule]}}
                for report in (self.selected(data), self.discovered(data), self.discovered(project=data),
                               self.discovered(managed=data)):
                    with self.subTest(rule=rule):
                        self.check_scope(report, SHELL, "denyWrite", "sandboxed", "Edit", "Write")
                        self.assertFalse(any("Rule 1 in permissions.deny was not checked" in gap
                                             for gap in report["inspection_gaps"]))
        for source, anchor in (("user", "user settings directory"), ("project", "primary working directory")):
            data = {"permissions": {"deny": ["Edit(/private-marker/**)"]}}
            self.check_scope(self.discovered(**{source: data}), SHELL, anchor)
        self.check_scope(self.selected(data), SHELL, "anchor unknown")
        self.assertTrue(any("anchor unknown" in gap for gap in self.selected(data)["inspection_gaps"]))

    # Why: #1756
    def test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot(self):
        data = {"permissions": {"deny": ["Edit(./private-marker/**)", "Write"]}}
        for control in ({**data, **STRICT}, {"permissions": {"deny": ["Bash(*)", "Edit"]}},
                        {"permissions": {"deny": ["Read(./private-marker)"]}}):
            self.absent(self.selected(control), SHELL)
        for exception in ({"excludedCommands": ["private-marker *"]}, {"filesystem": {"disabled": True}}):
            with self.subTest(exception=exception):
                sandbox = {"enabled": True, "allowUnsandboxedCommands": False, **exception}
                self.check_scope(self.selected({**data, "sandbox": sandbox}), SHELL, "denyWrite")
        self.absent(self.discovered(data, STRICT), SHELL)
        self.absent(self.discovered(data, managed={"permissions": {"deny": ["Bash"]}}), SHELL)
        self.check_scope(self.selected(data, STRICT), SHELL)
        self.check_scope(self.selected(data, {"permissions": {"deny": ["Bash"]}}), SHELL)
        self.check_scope(self.selected({**data, "sandbox": {"enabled": False}}), SHELL)

    # Why: #993
    def test_broad_git_and_ssh_exclusions_explain_child_programs(self):
        for pattern in ("git *", "git:*", "git*", "ssh *", "ssh:*", "ssh*"):
            data = {"sandbox": {"excludedCommands": [pattern, "private-marker *"]}}
            for report in (self.selected({"sandbox": {"enabled": True, **data["sandbox"]}}),
                           self.discovered(data, ON), self.discovered(ON, data), self.discovered(ON, managed=data)):
                with self.subTest(pattern=pattern):
                    self.check_scope(report, PREFIX, "normal permission rules", "Remove", "excludedCommands")
                    self.assertTrue(any("Which commands match" in gap for gap in report["inspection_gaps"]))
                    self.assertEqual(len(self.findings_for_rule(report, "sandbox_excluded_commands")), 1)
        self.absent(self.selected(ON, data), PREFIX)
        self.absent(self.selected({"sandbox": {"enabled": True, "excludedCommands": [
            "git", "ssh", "git status *", "ssh host", "other *"]}}), PREFIX)

    # Why: #995
    def test_writable_scripts_can_run_later_outside_the_sandbox(self):
        for report in (self.selected(ON), self.selected(STRICT), self.selected(ON, STRICT),
                       self.discovered(ON), self.discovered(project=ON), self.discovered(managed=ON)):
            self.check_scope(report, SCRIPTS, "later run outside", "denyWrite", "isolate untrusted code")
        self.absent(self.selected({"sandbox": {"enabled": False}}), SCRIPTS)

    # Why: #1756
    def test_scoped_write_uses_edit_for_file_tools_even_with_retries_off(self):
        for rule in ("Write(./private-marker/**)", "Write(private-marker)", "Write(C:/private-marker)"):
            data = {**STRICT, "permissions": {"deny": [rule]}}
            for report in (self.selected(data), self.discovered(managed=data)):
                self.check_scope(report, "Use `Edit(path)`", "Write(path)")
        for rule in ("Write", "Write(*)", "Edit(./private-marker/**)"):
            self.absent(self.selected({"permissions": {"deny": [rule]}}), "Use `Edit(path)`")
