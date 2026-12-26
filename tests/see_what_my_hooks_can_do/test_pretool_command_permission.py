import json

from tests.support import ConfigCase, run_home, section, with_claude_finding_titles


CAPABILITY = "can block or change a matching tool call, or approve it without asking you."
INPUT = "Before the tool runs, the `PreToolUse` hook receives the tool name and arguments."
CHECK = "To see what this hook is set up to do, check the program named in `command` and any rules it uses."


class PreToolCommandPermission(ConfigCase):
    def report(self, events, *, disabled=False, program="private-program", launcher_args=True):
        args = {"args": ["private-script"]} if launcher_args else {}
        hooks = {event: [{"hooks": [{"type": "command", "command": program, **args,
                                     **fields} for fields in group]} for group in groups]
                 for event, groups in events.items()}
        settings = {"hooks": hooks, "disableAllHooks": disabled, "permissions": {"defaultMode": "default"}}
        path = self.config(json.dumps(settings), "settings.json")
        return run_home(self.root, "--agent", "claude", "--config", str(path))

    # Why: #586
    def test_one_reviewing_program_sees_arguments_and_can_stop_change_or_approve_the_call(self):
        events = {"PreToolUse": [[{}]], "PostToolUse": [[{}]]}
        for program in ("private-program", "private-other-program"):
            with self.subTest(program=program):
                run = self.report(events, program=program)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn("1 finding, 0 things not checked.", run.stdout)
                overview, details = with_claude_finding_titles(run.stdout).split("## Claude Code findings", 1)
                title = "Hook 1 in group 1 under `hooks.PreToolUse` " + CAPABILITY
                self.assertIn("[Attempt to run command hooks](#claude-code-finding-1)", overview)
                finding = details.split("## Claude Code setup", 1)[0]
                self.assertIn("**" + title + "** " + INPUT + " " + CHECK, finding)
                self.assertEqual(finding.count(CAPABILITY), 1)
                edit = finding.split("*Change it,", 1)[1].split("*Check:*", 1)[0]
                self.assertNotIn("approve it without asking you", edit)
                self.assertNotIn(INPUT, edit)
                self.assertIn("program reviewing those calls, remove hook 1 from the first group", finding)
                self.assertIn("with `args`, its `args` list too", finding)
                self.assertNotIn("private-", run.stdout + run.stderr)
        after = self.report({"PostToolUse": [[{}]]})
        self.assertNotIn(CAPABILITY, after.stdout)
        self.assertIn("`PostToolUse`", after.stdout)

    # Why: #586
    def test_a_lone_pretool_command_receives_input_with_or_without_launcher_arguments(self):
        for launcher_args in (False, True):
            with self.subTest(launcher_args=launcher_args):
                run = self.report({"PreToolUse": [[{}]]}, launcher_args=launcher_args)
                finding = section(with_claude_finding_titles(run.stdout), "Claude Code findings")
                self.assertIn("**Hook 1 " + CAPABILITY + "** " + INPUT + " " + CHECK, finding)
                self.assertIn("remove hook 1 from the first group under `hooks.PreToolUse`", finding)

    # Why: #586
    def test_two_eligible_pretool_commands_each_receive_the_inputs_for_their_matching_calls(self):
        run = self.report({"PreToolUse": [[{}], [{}]]}, launcher_args=False)
        finding = section(with_claude_finding_titles(run.stdout), "Claude Code findings")
        self.assertIn("**Two hooks " + CAPABILITY + "** Before the tool runs, each matching hook receives "
                      "its name and arguments. To see what each hook is set up to do", finding)
        self.assertIn("under `hooks.PreToolUse`, matcher group 1, hook 1", finding)
        self.assertIn("under `hooks.PreToolUse`, matcher group 2, hook 1", finding)

    # Why: #586
    def test_only_matching_foreground_pretool_commands_get_the_permission_explanation(self):
        for fields, disabled in (({"async": True}, False), ({"timeout": -1}, False), ({}, True)):
            with self.subTest(fields=fields, disabled=disabled):
                run = self.report({"PreToolUse": [[fields]]}, disabled=disabled)
                self.assertNotIn(CAPABILITY, run.stdout)
                self.assertNotIn(CHECK, run.stdout)
        filtered = self.report({"PreToolUse": [[{"if": "Bash(private-pattern *)"}]]}, launcher_args=False)
        finding = section(with_claude_finding_titles(filtered.stdout), "Claude Code findings")
        self.assertIn("**Hook 1 " + CAPABILITY + "** " + INPUT + " " + CHECK, finding)
        self.assertIn("only for tool calls that match its `if` rule", finding)
        self.assertLess(finding.index("only for tool calls"), finding.index("when this hook fails or times out"))
        self.assertNotIn("private-pattern", filtered.stdout)
        self.assertNotIn(CHECK, self.report({"PermissionRequest": [[{}]]}).stdout)
        mixed = self.report({"PreToolUse": [[{}]], "PermissionRequest": [[{}]]})
        finding = section(with_claude_finding_titles(mixed.stdout), "Claude Code findings")
        shared = "Two hooks can change a matching tool call or approve it without asking you."
        self.assertIn("[Attempt to run command hooks](#claude-code-finding-1)", with_claude_finding_titles(mixed.stdout).split("## Claude Code findings", 1)[0])
        self.assertIn("**" + shared + "**", finding)
        self.assertIn("a matching `PreToolUse` hook receives the tool name and arguments and can also block the call.", finding)
        self.assertIn("grant the permission without asking", finding)
        self.assertIn("under `hooks.PreToolUse`, matcher group 1, hook 1", finding)
        self.assertIn("under `hooks.PermissionRequest`, matcher group 1, hook 1", finding)

    # Why: #586
    def test_mixed_hook_types_share_one_permission_explanation_and_identify_who_can_block(self):
        for n, shared, only in ((1, "Two hooks", "a matching"), (2, "3 hooks", "each matching")):
            with self.subTest(n=n):
                run = self.report({"PreToolUse": [[{}] for _ in range(n)], "PermissionRequest": [[{}]]})
                lead = section(with_claude_finding_titles(run.stdout), "Claude Code findings").split("*What to do", 1)[0]
                self.assertIn(shared + " can change a matching tool call or approve it without asking you.", lead)
                self.assertIn(f"Before the tool runs, {only} `PreToolUse` hook receives the tool name and arguments "
                              "and can also block the call.", lead)
                self.assertEqual(lead.count("approve it without asking you"), 1)
                self.assertNotIn("each matching hook receives", lead)
                check = "that hook is" if n == 1 else "each of those hooks is"
                self.assertIn(f"To see what {check} set up to do, check the program", lead)

    # Why: #586
    def test_project_trust_names_the_hook_even_after_mentioning_its_program_and_rules(self):
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        for n, subject in ((1, "this hook"), (2, "these hooks")):
            with self.subTest(n=n):
                hook = {"type": "command", "command": "private-program"}
                settings.write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                                "hooks": {"PreToolUse": [{"hooks": [hook] * n}]}}))
                run = run_home(self.root, "--agent", "claude", cwd=project)
                finding = section(run.stdout, "Claude Code findings")
                self.assertIn("Claude Code runs " + subject + " from a project's settings", finding)
                self.assertNotIn("private-program", run.stdout)

    # Why: #586
    def test_project_trust_covers_every_hook_when_the_file_also_has_hooks_for_other_events(self):
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        hook = {"type": "command", "command": "private-program"}
        for other in ("SessionStart", "PostToolUse"):
            for n in (1, 2):
                with self.subTest(other=other, n=n):
                    settings.write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                                    "hooks": {other: [{"hooks": [hook] * n}],
                                                              "PreToolUse": [{"hooks": [hook] * n}]}}))
                    run = run_home(self.root, "--agent", "claude", cwd=project)
                    finding = section(run.stdout, "Claude Code findings")
                    self.assertIn("Claude Code runs every hook in this file from a project's settings", finding)
                    self.assertNotIn("Claude Code runs these hooks", finding)
                    if n == 2:
                        self.assertIn("Before the tool runs, each matching `PreToolUse` hook receives its name "
                                      "and arguments. To see what each of those hooks is set up to do", finding)
                    self.assertNotIn("private-program", run.stdout)
