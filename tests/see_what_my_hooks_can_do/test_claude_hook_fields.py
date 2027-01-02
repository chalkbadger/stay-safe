import json

from tests.support import ConfigCase, agent_home, run_home, hang_guard, SUBAGENT_LAUNCH

SKIPPED = "Claude Code skipped such a hook in our test"
TESTED = ("In our test, Claude Code skipped a command or HTTP hook with such a value; stay-safe can't tell "
          "how other Claude Code versions or hook types treat it.")
MATCHER_SKIPPED = ("In our test, Claude Code skipped a `SessionStart` matcher group whose `matcher` was a "
                   "number or a list, so none of its hooks ran")
INVALID_MATCH = "invalid `matcher`"
APPROVES = "can block, change or approve tool calls"


TOOLS = ("tool calls", ["Bash", "Edit", "Write", "mcp__"])
PINNED_MATCHES = {
    **dict.fromkeys(("PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied"), TOOLS),
    "SessionStart": ("session starts", ["startup", "resume", "clear", "compact", "fork"]),
    "Setup": ("setup runs", ["init", "maintenance"]),
    "SessionEnd": ("session ends", ["clear", "resume", "logout", "prompt_input_exit", "other"]),
    "Notification": ("notification types", ["permission_prompt", "idle_prompt", "auth_success"]),
    "SubagentStart": ("agent types", ["general-purpose", "Explore", "Plan"]),
    "SubagentStop": ("agent types", ["general-purpose", "Explore", "Plan"]),
    "PreCompact": ("compactions", ["manual", "auto"]), "PostCompact": ("compactions", ["manual", "auto"]),
    "PreModelSwitch": ("model switches", ["claude-opus-5"]), "PostModelSwitch": ("model switches", ["claude-opus-5"]),
    "ConfigChange": ("configuration sources", ["user_settings", "project_settings", "local_settings"]),
    "DirectoryAdded": ("ways a directory was added", ["slash_command", "register_repo_root"]),
    "FileChanged": ("watched files", [".envrc", ".env"]),
    "StopFailure": ("error types", ["rate_limit", "authentication_failed", "server_error"]),
    "InstructionsLoaded": ("load reasons", ["session_start", "nested_traversal", "include"]),
    "UserPromptExpansion": ("command names", []), "PreSkillShellCommand": ("shell tools", ["Bash", "PowerShell"]),
    "Elicitation": ("MCP servers", []), "ElicitationResult": ("MCP servers", [])}
UNMATCHED = ("UserPromptSubmit", "PostToolBatch", "Stop", "TeammateIdle", "TaskCreated", "TaskCompleted",
             "WorktreeCreate", "WorktreeRemove", "MessageDisplay", "CwdChanged")


class ClaudeHookFieldTests(ConfigCase):
    def run_hooks(self, name, hooks):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        run = run_home(home, "--format", "json", cwd=root)
        return run, json.loads(run.stdout)

    def command(self, **fields):
        return {"type": "command", "command": "seed-command", **fields}

    def notes(self, report):
        return [note for entry in report["catalog"] if entry["name"].startswith("hooks")
                for note in entry["observations"]]

    def gaps(self, report):
        return [gap for gap in report["inspection_gaps"] if "under hooks." in gap]

    # Why: #263
    def test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook(self):
        cases = {("timeout", "forever"): "is not a number of seconds above 0. " + TESTED,
                 ("timeout", True): "is not a number of seconds above 0. " + TESTED,
                 ("timeout", 0): "is not a number of seconds above 0. " + TESTED,
                 ("timeout", -1): "is not a number of seconds above 0. " + TESTED,
                 ("async", "true"): "is not true or false. " + TESTED,
                 ("asyncRewake", 1): "is not true or false. " + TESTED,
                 ("onFailure", "blockish"): 'is not "continue" or "block". ' + TESTED}
        for (field, value), reason in cases.items():
            with self.subTest(field=field, value=value):
                run, report = self.run_hooks(f"{field}-{value}", {
                    "PreToolUse": [{"hooks": [self.command(), self.command(**{field: value})]}]})
                gaps = self.gaps(report)
                self.assertEqual(len(gaps), 1)
                self.assertIn(f"{field} under hooks.PreToolUse in matcher group 1, hook 2 {reason}", gaps[0])
                self.assertEqual(run.returncode, 2)
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                self.assertNotIn("seed", run.stdout)

    # Why: #263
    def test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero(self):
        for value in (0, -1, -0.5):
            with self.subTest(value=value):
                root = self.root / f"timeout-step-{value}"
                root.mkdir()
                settings = {"permissions": {"defaultMode": "default"},
                            "hooks": {"Stop": [{"hooks": [self.command(timeout=value)]}]}}
                run = run_home(agent_home(root, claude=json.dumps(settings)), "--format", "markdown", cwd=root)
                self.assertEqual(run.returncode, 2)
                self.assertIn("Set `timeout` to a number of seconds above 0, or remove it. Use a text editor.", run.stdout)

    # Why: #263
    def test_valid_field_values_give_no_gap(self):
        hook = self.command(timeout=hang_guard(30), **{"async": False, "asyncRewake": False, "onFailure": "block"})
        run, report = self.run_hooks("valid", {"PreToolUse": [{"matcher": "Bash", "hooks": [
            hook, {"type": "http", "url": "https://seed.example/x", "timeout": 1.5, "onFailure": "continue"},
            {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool", "onFailure": "block"}]}]})
        self.assertEqual(self.gaps(report), [])

    # Why: #263
    def test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named(self):
        run, report = self.run_hooks("mcp", {"PostToolUse": [{"hooks": [
            {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool", "onFailure": 3}]}]})
        self.assertEqual(len(self.gaps(report)), 1)
        self.assertIn("onFailure under hooks.PostToolUse in matcher group 1, hook 1", self.gaps(report)[0])

    # Why: #263
    def test_fields_a_hook_type_does_not_document_are_not_checked_on_it(self):
        run, report = self.run_hooks("undocumented", {"PreToolUse": [{"hooks": [
            {"type": "http", "url": "https://seed.example/x", "async": "true", "asyncRewake": "x"},
            {"type": "prompt", "prompt": "seed", "onFailure": "blockish"}]}]})
        self.assertEqual(self.gaps(report), [])
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["network_access"])
        self.assertEqual(run.returncode, 0)

    # Why: #263
    def test_each_field_gap_and_hook_entry_give_the_repair_for_that_field(self):
        repairs = {
            ("timeout", 0): ("Set `timeout` to a number of seconds above 0, or remove it. Use a text editor.",
                             "set `timeout` to a number of seconds above 0 or delete the `timeout` field"),
            ("async", 1): ("Set `async` to `true` or `false`, or remove it. Use a text editor.",
                                "set `async` to `true` or `false` or delete the `async` field"),
            ("asyncRewake", 0): ("Set `asyncRewake` to `true` or `false`, or remove it. Use a text editor.",
                                     "set `asyncRewake` to `true` or `false` or delete the `asyncRewake` field"),
            ("onFailure", "stop"): ('Set `onFailure` to `"continue"` or `"block"`, or remove it. Use a text editor.',
                                    'set `onFailure` to `"continue"` or `"block"` or delete the `onFailure` field')}
        for (field, value), (step, fix) in repairs.items():
            with self.subTest(field=field):
                markdown = self.markdown(f"repair-{field}", {"PreToolUse": [{"hooks": [self.command(**{field: value})]}]})
                self.assertIn(step, markdown)
                self.assertIn(f"If you want this hook to run, {fix}.", markdown)

    # Why: #263
    def test_each_optional_field_gap_says_what_to_use_and_that_our_run_skipped_such_a_hook(self):
        hooks = {"command": self.command(), "http": {"type": "http", "url": "https://seed.example/x"},
                 "mcp_tool": {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool"},
                 "prompt": {"type": "prompt", "prompt": "seed-prompt"}}
        cases = {("once", "command", "yes"): "true or false", ("statusMessage", "command", 5): "text",
                 ("shell", "command", "zsh"): '"bash" or "powershell"',
                 ("headers", "http", "h"): "an object with text values",
                 ("allowedEnvVars", "http", "V"): "a list of environment variable names written as text",
                 ("input", "mcp_tool", "x"): "an object of tool arguments", ("model", "prompt", 5): "text"}
        for (field, kind, value), use in cases.items():
            with self.subTest(field=field):
                markdown = self.markdown(f"option-{field}", {"UserPromptSubmit": [{"hooks": [
                    {**hooks[kind], field: value}]}]})
                self.assertIn(f"**Not checked: `{field}`.** `{field}` in `hooks.UserPromptSubmit`, matcher group 1, "
                              f"hook 1 is invalid. Use {use}. Claude Code skipped such a hook in our test.", markdown)
                self.assertIn(f"*What to do:* Set `{field}` to {use}, or remove it. Use a text editor.", markdown)

    # Why: #263
    def test_one_hook_with_two_invalid_fields_gets_a_gap_for_each(self):
        run, report = self.run_hooks("two-fields", {"PreToolUse": [{"hooks": [
            self.command(timeout=0, onFailure="stop")]}]})
        gaps = self.gaps(report)
        self.assertEqual(len(gaps), 2)
        for expected in ("timeout under hooks.PreToolUse in matcher group 1, hook 1 is not a number of seconds above 0.",
                         'onFailure under hooks.PreToolUse in matcher group 1, hook 1 is not "continue" or "block".'):
            self.assertEqual(len([gap for gap in gaps if expected in gap]), 1)
        self.assertEqual(run.returncode, 2)

    # Why: #263
    def test_a_failure_setting_of_null_or_in_another_case_is_invalid(self):
        for value in (None, "Block", "CONTINUE"):
            with self.subTest(value=value):
                run, report = self.run_hooks(f"failure-case-{value}", {"PreToolUse": [{"hooks": [
                    self.command(onFailure=value)]}]})
                self.assertEqual(len(self.gaps(report)), 1)
                self.assertIn('onFailure under hooks.PreToolUse in matcher group 1, hook 1 is not "continue" or "block".',
                              self.gaps(report)[0])

    # Why: #297
    def test_ignore_is_not_a_failure_policy(self):
        run, report = self.run_hooks("failure-ignore", {"PreToolUse": [{"hooks": [
            self.command(onFailure="ignore")]}]})
        gap, = self.gaps(report)
        self.assertIn('onFailure under hooks.PreToolUse in matcher group 1, hook 1 is not "continue" or "block".', gap)
        self.assertEqual(run.returncode, 2)

    # Why: #297
    def test_args_on_an_http_hook_replace_the_network_finding_with_a_gap(self):
        hook = {"type": "http", "url": "https://seed.example/x"}
        for name, handler, status, rules, gaps in (
            ("http", hook, 0, ["network_access"], []),
            ("http-args", {**hook, "args": []}, 2, [],
             ["settings-1: hooks contains a handler that is not a valid hook; it was not evaluated."]),
        ):
            with self.subTest(name=name):
                run, report = self.run_hooks(name, {"PreToolUse": [{"hooks": [handler]}]})
                self.assertEqual(run.returncode, status)
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertEqual([risk["rule"] for risk in report["risks"]], rules)
                self.assertNotIn("seed.example", run.stdout)

    # Why: #297
    def test_prompt_continue_on_block_requires_a_boolean_and_leaves_runtime_unknown(self):
        hook = {"type": "prompt", "prompt": "seed-prompt"}
        for name, fields, status in (("absent", {}, 0), ("true", {"continueOnBlock": True}, 0),
                                     ("false", {"continueOnBlock": False}, 0),
                                     ("string", {"continueOnBlock": "seed-private-value"}, 2)):
            with self.subTest(name=name):
                hooks = {"Stop": [{"hooks": [{**hook, **fields}]}]}
                run, report = self.run_hooks(name, hooks)
                self.assertEqual(run.returncode, status)
                markdown = self.markdown(f"{name}-markdown", hooks)
                if status:
                    gap, = report["inspection_gaps"]
                    self.assertIn("continueOnBlock under hooks.Stop in matcher group 1, hook 1", gap)
                    self.assertIn("stay-safe can't tell whether Claude Code runs it", gap)
                    self.assertNotIn("skipped such a hook in our test", markdown)
                    self.assertIn("Set `continueOnBlock` to true or false, or remove it.", markdown)
                else:
                    self.assertEqual(report["inspection_gaps"], [])
                self.assertNotIn("seed-", run.stdout + markdown)

    # Why: #263
    def test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim(self):
        run, report = self.run_hooks("async", {"PreToolUse": [{"hooks": [self.command(**{"async": "true"})]}]})
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
        explanation = report["risks"][0]["explanation"]
        self.assertIn("The `PreToolUse` hook at matcher group 1, hook 1 has an invalid `async`, and Claude Code "
                      "skipped such a hook in our test.", explanation)
        self.assertNotIn("approve", explanation)
        self.assertIn(SKIPPED, " ".join(self.notes(report)))
        self.assertNotIn(APPROVES, " ".join(self.notes(report)))

    # Why: #263, #1345
    def test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim(self):
        run, report = self.run_hooks("repeat", {"PreToolUse": [{"hooks": [
            self.command(**{"async": "true"}), self.command(**{"async": "true"}), self.command()]}]})
        gaps = self.gaps(report)
        self.assertEqual(len(gaps), 1)
        self.assertIn("async under hooks.PreToolUse in matcher group 1, hooks 1 and 2 is not true or false", gaps[0])
        notes = [note for note in self.notes(report) if note.startswith("PreToolUse")]
        self.assertEqual([SKIPPED in note for note in notes], [True, True, False])
        self.assertEqual([APPROVES in note for note in notes], [False, False, True])
        risk, = report["risks"]
        self.assertIn("Hook 3 can block", risk["title"])
        self.assertIn("matcher group 1, hook 3", risk["explanation"])
        self.assertNotIn("can also block", risk["explanation"])

    # Why: #263
    def test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim(self):
        hooks = [self.command(), {"type": "http", "url": "https://seed.example/x"}]
        run, report = self.run_hooks("matcher", {
            "PreToolUse": [{"matcher": {"tool": "Bash"}, "hooks": hooks}, {"matcher": "Bash", "hooks": [self.command()]}]})
        gaps = self.gaps(report)
        self.assertEqual(len(gaps), 1)
        self.assertIn("matcher under hooks.PreToolUse in matcher group 1 is not text", gaps[0])
        self.assertEqual(sorted(risk["rule"] for risk in report["risks"]), ["configured_program", "network_access"])
        for risk in report["risks"]:
            self.assertIn("has an invalid `matcher`, and Claude Code skipped such a hook in our test",
                          risk["explanation"])
            self.assertNotIn("approve", risk["explanation"].split("hook 1 has an invalid")[0])
        notes = [note for note in self.notes(report) if note.startswith("PreToolUse")]
        self.assertEqual([INVALID_MATCH in note for note in notes], [True, False, True])
        self.assertEqual([APPROVES in note for note in notes], [False, True, False])
        self.assertNotIn("seed", run.stdout)

    # Why: #263
    def test_markdown_tells_the_reader_which_hooks_to_repair(self):
        root = self.root / "markdown"
        root.mkdir()
        hooks = {"PreToolUse": [{"hooks": [self.command(**{"async": "true"}), self.command(**{"async": "true"})]}]}
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        markdown = run_home(home, cwd=root).stdout
        self.assertIn("**Not checked: `async`.** `async` in `hooks.PreToolUse`, matcher group 1, hooks 1 and 2 is not "
                      "true or false", markdown)
        self.assertIn("Set `async` to `true` or `false`, or remove it. Use a text editor.", markdown)
        self.assertNotIn("seed", markdown)

    def markdown(self, name, hooks):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        return run_home(home, cwd=root).stdout

    # Why: #263
    def test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting(self):
        hooks = {"command": self.command(), "http": {"type": "http", "url": "https://seed.example/x"},
                 "mcp_tool": {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool"}}
        rules = {"command": ["configured_program"], "http": ["network_access"], "mcp_tool": []}
        for kind, hook in hooks.items():
            with self.subTest(kind=kind):
                run, report = self.run_hooks(f"failure-{kind}", {
                    "PreToolUse": [{"hooks": [{**hook, "onFailure": "blockish"}]}]})
                self.assertEqual(len(self.gaps(report)), 1)
                self.assertIn('onFailure under hooks.PreToolUse in matcher group 1, hook 1 is not "continue" or "block".',
                              self.gaps(report)[0])
                self.assertEqual([risk["rule"] for risk in report["risks"]], rules[kind])
                self.assertEqual(run.returncode, 2)
                self.assertNotIn("seed", run.stdout)
                ok = self.run_hooks(f"failure-ok-{kind}", {"PreToolUse": [{"hooks": [{**hook, "onFailure": "block"}]}]})
                self.assertEqual(self.gaps(ok[1]), [])

    # Why: #263
    def test_a_malformed_matcher_repair_fits_the_event(self):
        cases = {"PreToolUse": ("names the tool calls you mean", '`"Bash"`'),
                 "Notification": ("names the notification types you mean", '`"permission_prompt"`'),
                 "SessionStart": ("names the session starts you mean", '`"startup"`'),
                 "Elicitation": ("names the MCP servers you mean", "names the MCP servers you mean, or remove it")}
        for event, (diagnosis, repair) in cases.items():
            with self.subTest(event=event):
                markdown = self.markdown(f"matcher-{event}", {event: [{"matcher": {"tool": "seed"}, "hooks": [self.command()]}]})
                self.assertIn(MATCHER_SKIPPED, markdown)
                self.assertIn(diagnosis, markdown)
                self.assertIn(repair, markdown)
                if event != "PreToolUse":
                    self.assertNotIn("`\"Bash\"`", markdown)
                self.assertNotIn("seed", markdown)

    # Why: #263
    def test_an_event_without_matcher_support_says_claude_code_documents_none(self):
        for event in ("Stop", "UserPromptSubmit", "CwdChanged"):
            with self.subTest(event=event):
                hooks = {event: [{"matcher": ["seed"], "hooks": [self.command()]}]}
                markdown = self.markdown(f"none-{event}", hooks)
                self.assertIn("Claude Code documents no matcher for this event", markdown)
                self.assertIn("Remove `matcher`, because Claude Code documents none for this event.", markdown)
                self.assertNotIn("tool calls", markdown.replace(SUBAGENT_LAUNCH, "", 1))
                details = markdown.split("## Claude Code findings", 1)[1]
                findings_and_gaps, _, setup = details.partition("\n## Claude Code setup\n")
                self.assertNotIn("Bash", findings_and_gaps)
                self.assertNotIn("Bash", setup.replace("`Bash(git commit *)`", "", 1))
                run, report = self.run_hooks(f"none-json-{event}", hooks)
                self.assertEqual(len(self.gaps(report)), 1)
                self.assertTrue(any(INVALID_MATCH in note for note in self.notes(report)))
                self.assertIn(MATCHER_SKIPPED, " ".join(self.gaps(report)))
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])

    # Why: #263
    def test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it(self):
        from stay_safe.claude import HOOK_EVENTS
        self.assertEqual(set(PINNED_MATCHES) | set(UNMATCHED), HOOK_EVENTS)
        self.assertEqual(len(HOOK_EVENTS), 34)
        for event in sorted(HOOK_EVENTS):
            with self.subTest(event=event):
                markdown = self.markdown(f"sweep-{event}", {
                    event: [{"matcher": {"seed": 1}, "hooks": [self.command()]}]})
                run, report = self.run_hooks(f"sweep-json-{event}", {
                    event: [{"matcher": {"seed": 1}, "hooks": [self.command()]}]})
                self.assertEqual(len(self.gaps(report)), 1)
                self.assertTrue(any(INVALID_MATCH in note for note in self.notes(report)))
                self.assertIn(MATCHER_SKIPPED, markdown)
                if event in UNMATCHED:
                    self.assertIn("Claude Code documents no matcher for this event", markdown)
                    self.assertIn("Remove `matcher`", markdown)
                else:
                    noun, examples = PINNED_MATCHES[event]
                    self.assertIn(f"names the {noun} you mean", markdown)
                    quoted = [value for value in examples if f'`"{value}"`' in markdown]
                    self.assertEqual(len(quoted), 1 if examples else 0)
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                self.assertNotIn("seed", markdown)

    # Why: #263
    def test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note(self):
        for disabled in (True, False):
            with self.subTest(disable_all_hooks=disabled):
                root = self.root / f"disabled-{disabled}"
                root.mkdir()
                hooks = {"PreToolUse": [{"hooks": [self.command(**{"async": "true"})]}]}
                settings = {"permissions": {"defaultMode": "default"}, "disableAllHooks": disabled, "hooks": hooks}
                home = agent_home(root, claude=json.dumps(settings))
                report = json.loads(run_home(home, "--format", "json", cwd=root).stdout)
                self.assertEqual(len(self.gaps(report)), 1)
                self.assertEqual(any(SKIPPED in note for note in self.notes(report)), not disabled)
                self.assertEqual(any("turned off by disableAllHooks" in note for note in self.notes(report)), disabled)

    # Why: #263
    def test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks(self):
        hooks = {"command": self.command(), "http": {"type": "http", "url": "https://seed.example/x"}}
        fields = {"command": {"timeout": "forever", "async": "true", "asyncRewake": 1, "onFailure": "blockish"},
                  "http": {"timeout": "abc", "onFailure": "stop"}}
        for kind, hook in hooks.items():
            for field, value in fields[kind].items():
                with self.subTest(kind=kind, field=field):
                    run, report = self.run_hooks(f"claim-{kind}-{field}", {
                        "PreToolUse": [{"hooks": [{**hook, field: value}]}]})
                    explanation = report["risks"][0]["explanation"]
                    self.assertIn(f"has an invalid `{field}`, and Claude Code skipped such a hook in our test",
                                  explanation)
                    self.assertNotIn("approve", explanation)
                    self.assertNotIn(APPROVES, " ".join(self.notes(report)))
                    self.assertEqual(run.returncode, 2)

    # Why: #263
    def test_an_untested_hook_type_gets_no_claim_about_the_live_run(self):
        run, report = self.run_hooks("untested", {"PostToolUse": [{"hooks": [
            {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool", "timeout": -1},
            {"type": "prompt", "prompt": "seed", "timeout": "abc"}]}]})
        notes = [note for entry in report["catalog"] for note in entry["observations"] if "invalid `timeout`" in note]
        self.assertEqual(len(notes), 2)
        for note in notes:
            self.assertIn("stay-safe can't tell whether Claude Code runs it", note)
            self.assertNotIn("in our test", note)

    # Why: #263
    def test_the_two_hook_sample_gives_each_hook_its_own_entry(self):
        markdown = self.markdown("sample", {"PreToolUse": [{"matcher": "Bash", "hooks": [
            self.command(timeout=-1), self.command()]}]})
        self.assertIn(
            "*Change it, one hook at a time, using a text editor:*\n\n"
            "**Hook 1 has an invalid `timeout`.** In our test, Claude Code skipped a command hook with such a "
            "value. If you want this hook to run, set `timeout` to a number of seconds above 0 or delete the `timeout` "
            "field. If you want the hook gone, delete hook 1.\n\n"
            "**Where to edit:** `~/.claude/settings.json`, under `hooks.PreToolUse`, matcher group 1, hook 1."
            "\n\n"
            "**Hook 2 can run before Claude uses a tool.** Claude Code usually continues to its normal permission "
            'checks when this hook fails or times out. `"onFailure": "block"` stops the call instead.\n\n'
            "**Where to edit:** `~/.claude/settings.json`, under `hooks.PreToolUse`, matcher group 1, hook 2.",
            markdown)
        headline = markdown.split("## What Claude can do without asking you", 1)[1].split("## What to change", 1)[0]
        self.assertIn("1. [Attempt to run command hooks](#claude-code-finding-1)", headline)
        self.assertIn("### Claude Code finding 1\n\n**Hook 2 can block or change a matching tool call, "
                      "or approve it without asking you.**", markdown)
        self.assertNotIn("Hook 1 can block or change", headline)
        check = markdown.split("*Check:*", 1)[1]
        self.assertIn("Outside Code Mode, Claude Code 2.1.295 or later", check)
        self.assertIn("With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing.", check)
        self.assertNotIn("seed", markdown)
