import json

from tests.support import ConfigCase, agent_home, run_home

FIELDS = {"command": {"command": "seed-command"}, "http": {"url": "https://seed-collector.example/hook"},
          "mcp_tool": {"server": "seed-server", "tool": "seed-tool"}, "prompt": {"prompt": "seed prompt"},
          "agent": {"prompt": "seed prompt"}}
SKIP = "{} isn't supported on {}, so Claude Code skips it"
NAMES = {"command": "command hook", "http": "HTTP hook", "mcp_tool": "MCP tool hook", "prompt": "prompt hook",
         "agent": "agent hook"}
TYPES = ("command", "http", "mcp_tool", "prompt", "agent")
EVERY_TYPE = {"PermissionDenied", "PostToolBatch", "PostToolUse", "PostToolUseFailure", "PreToolUse", "Stop",
              "SubagentStop", "TaskCompleted", "TaskCreated", "TeammateIdle", "UserPromptExpansion",
              "UserPromptSubmit"}
THREE_TYPES = {"ConfigChange", "CwdChanged", "DirectoryAdded", "Elicitation", "ElicitationResult", "FileChanged",
               "InstructionsLoaded", "MessageDisplay", "Notification", "PostCompact", "PostModelSwitch", "PreCompact",
               "PreModelSwitch", "PreSkillShellCommand", "SessionEnd", "StopFailure", "SubagentStart",
               "WorktreeCreate", "WorktreeRemove"}
PINNED = {**dict.fromkeys(EVERY_TYPE, set(TYPES)), "PermissionRequest": set(TYPES[:4]),
          **dict.fromkeys(THREE_TYPES, set(TYPES[:3])), "Setup": {"command"}, "SessionStart": {"command", "mcp_tool"}}
SKILL = "Claude Code can't run it and blocks each injected shell command it matches"
READS = "can read and search files"


class ClaudeHookPairTests(ConfigCase):
    def run_hooks(self, name, hooks):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        run = run_home(home, "--format", "json", cwd=root)
        return run, json.loads(run.stdout)

    def hook(self, kind):
        return {"type": kind, **FIELDS[kind]}

    def notes(self, report):
        return [note for entry in report["catalog"] if entry["name"].startswith("hooks")
                for note in entry["observations"]]

    def test_the_table_lists_all_34_events(self):
        from stay_safe.claude import ALL_TYPES, EVENT_TYPES
        self.assertEqual(len(PINNED), 34)
        self.assertEqual(set(EVENT_TYPES), set(PINNED))
        self.assertEqual(set(ALL_TYPES), set(TYPES))
        self.assertEqual({event: set(allowed) for event, allowed in EVENT_TYPES.items()}, PINNED)

    def test_each_event_and_type_pair_is_checked_against_the_pinned_table(self):
        for event, allowed in PINNED.items():
            for kind in TYPES:
                with self.subTest(event=event, kind=kind):
                    run, report = self.run_hooks(f"{event}-{kind}", {event: [{"hooks": [self.hook(kind)]}]})
                    notes = self.notes(report)
                    skip = SKIP.format(NAMES[kind], event)
                    self.assertEqual(any(skip in note for note in notes), kind not in allowed)
                    self.assertTrue(any(event in note for note in notes))
                    rules = [risk["rule"] for risk in report["risks"]]
                    gaps = [gap for gap in report["inspection_gaps"] if "MCP tool hooks" in gap]
                    expected = {"command": ["configured_program"], "http": ["network_access"]}
                    self.assertEqual(rules, expected.get(kind, []) if kind in allowed else [])
                    self.assertEqual(len(gaps), 1 if kind == "mcp_tool" and kind in allowed else 0)
                    self.assertEqual(any(READS in note for note in notes), kind == "agent" and kind in allowed)
                    self.assertNotIn("seed", run.stdout)

    def test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect(self):
        for kind in ("prompt", "agent"):
            for name, hooks in (("explicit", {"disableAllHooks": True}), ("enabled", {"disableAllHooks": False})):
                with self.subTest(kind=kind, setting=name):
                    root = self.root / f"disabled-{kind}-{name}"
                    root.mkdir()
                    settings = {"permissions": {"defaultMode": "default"}, **hooks,
                                "hooks": {"PreSkillShellCommand": [{"hooks": [self.hook(kind)]}]}}
                    home = agent_home(root, claude=json.dumps(settings))
                    run = run_home(home, "--format", "json", cwd=root)
                    notes = self.notes(json.loads(run.stdout))
                    self.assertTrue(any("needs Claude Code v2.1.332 or later" in note for note in notes))
                    self.assertEqual(any(SKILL in note for note in notes), name == "enabled")
                    self.assertEqual(any("turned off by disableAllHooks" in note for note in notes), name == "explicit")

    def test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect(self):
        root = self.root / "project-disables-user"
        folder = root / "work"
        (folder / ".claude").mkdir(parents=True)
        user = {"permissions": {"defaultMode": "default"},
                "hooks": {"PreSkillShellCommand": [{"hooks": [self.hook("prompt")]}]}}
        (folder / ".claude" / "settings.json").write_text(json.dumps({"disableAllHooks": True}), encoding="utf-8")
        home = agent_home(root, claude=json.dumps(user))
        report = json.loads(run_home(home, "--format", "json", cwd=folder).stdout)
        notes = self.notes(report)
        self.assertTrue(any("PreSkillShellCommand" in note for note in notes))
        self.assertFalse(any(SKILL in note for note in notes))

    # Why: #262
    def test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding(self):
        run, report = self.run_hooks("session-start", {"SessionStart": [{"hooks": [self.hook("http")]}]})
        self.assertEqual((run.returncode, report["risks"], report["inspection_gaps"]), (0, [], []))
        self.assertIn("SessionStart: matcher group 1, hook 1; HTTP hook isn't supported on SessionStart, so "
                      "Claude Code skips it", self.notes(report))

    def test_http_hooks_on_setup_and_mcp_tool_hooks_on_setup_add_nothing_to_report(self):
        for kind in ("http", "mcp_tool"):
            with self.subTest(kind=kind):
                run, report = self.run_hooks(f"setup-{kind}", {"Setup": [{"hooks": [self.hook(kind)]}]})
                self.assertEqual((report["risks"], report["inspection_gaps"]), ([], []))

    # Why: #262
    def test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one(self):
        hooks = {"SessionStart": [{"hooks": [self.hook("http")]}], "PostToolUse": [{"hooks": [self.hook("http")]}]}
        run, report = self.run_hooks("mixed", hooks)
        self.assertEqual([(risk["entry"], risk["rule"]) for risk in report["risks"]],
                         [("settings-1:hooks.http", "network_access")])
        explanation = report["risks"][0]["explanation"]
        self.assertIn("PostToolUse", explanation)
        self.assertNotIn("SessionStart", explanation)

    def test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands(self):
        for kind in ("prompt", "agent"):
            with self.subTest(kind=kind):
                run, report = self.run_hooks(f"skill-{kind}", {"PreSkillShellCommand": [{"hooks": [self.hook(kind)]}]})
                line = (f"PreSkillShellCommand: matcher group 1, hook 1; needs Claude Code v2.1.332 or later; "
                        f"{kind} hook isn't supported on PreSkillShellCommand, so Claude Code skips it; {SKILL}")
                self.assertIn(line, self.notes(report))
                self.assertEqual(report["risks"], [])

    def test_a_command_hook_on_pre_skill_shell_command_does_not_get_the_blocking_note(self):
        run, report = self.run_hooks("skill-command", {"PreSkillShellCommand": [{"hooks": [self.hook("command")]}]})
        self.assertFalse(any(SKILL in note for note in self.notes(report)))
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])

    # Why: #262
    def test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter(self):
        plain = {"hooks": [self.hook("command")]}
        filtered = {"hooks": [{**self.hook("command"), "if": "Bash(seed-rule)"}]}
        for name, group, note in (("plain", plain, None),
                                  ("filtered", filtered, "runs only for matching tool calls; if rule withheld")):
            with self.subTest(name=name):
                run, report = self.run_hooks(f"skill-{name}", {"PreSkillShellCommand": [group]})
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                notes = self.notes(report)
                self.assertIn("PreSkillShellCommand: matcher group 1, hook 1", " ".join(notes))
                self.assertTrue(any("needs Claude Code v2.1.332 or later" in note for note in notes))
                self.assertEqual(any("if rule withheld" in n for n in notes), note is not None)
                self.assertIn("needs Claude Code v2.1.332 or later", report["risks"][0]["explanation"])
                self.assertEqual("runs only for tool calls that match its `if` rule" in report["risks"][0]["explanation"],
                                 note is not None)
                self.assertNotIn("never runs", run.stdout)
                self.assertNotIn("seed", run.stdout)
