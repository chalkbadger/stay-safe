import json

from tests.managed_settings import KEY, ManagedSettingsCase
from tests.support import ConfigCase, agent_home, plugin_home, run_home, section


MISSING = "The script file this hook runs is missing, so the hook fails each time it runs."


def settings(commands, event="PreToolUse", **other):
    hooks = [{"type": "command", **command} for command in commands]
    return {"permissions": {"defaultMode": "default"},
            "hooks": {event: [{"matcher": "Bash", "hooks": hooks}]}, **other}


def findings(run):
    return section(run.stdout, "Claude Code findings")


class MissingHookScriptTests(ConfigCase):
    # Why: #645
    def test_three_missing_pretool_scripts_share_title_and_scope_but_keep_each_hook_effect(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/first-absent.sh"},
            {"command": "~/second-absent.sh"},
            {"command": "~/third-absent.sh"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        found = findings(run)
        title = next(line.split("**")[1] for line in found.splitlines() if line.startswith("**The script file"))
        for hook in range(1, 4):
            self.assertIn(f"hook {hook}", title.lower())
            self.assertIn(f"matcher group 1, hook {hook}.", found)
        self.assertEqual(found.count("usually continues to its normal permission checks"), 3)
        self.assertEqual(found.count('`"onFailure": "block"` stops the call instead.'), 3)
        for phrase, actual in (
            ("the hook fails each time it runs", title),
            ("Outside Code Mode, Claude Code 2.1.295 or later", run.stdout),
            ("With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing.", run.stdout),
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(actual.count(phrase), 1)
                if actual == run.stdout:
                    self.assertIn(phrase, found.split("*Check:*", 1)[1])

    # Why: #1253
    def test_missing_guard_script_replaces_the_decision_in_the_headline_and_overview(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/guard.sh", "onFailure": "block"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = ("The script file for `PreToolUse` (matcher group 1, hook 1) "
                 "is missing, so the hook fails each time it runs.")
        self.assertIn(f"\n**{title}** ", findings(run))
        self.assertIn(f"\n**Fix first**\n\n- [{title}](#claude-code-finding-1) — ", run.stdout)
        self.assertIn(f"\n1. [{title}](#claude-code-finding-1)\n", run.stdout)
        self.assertIn(f"\n**Hook 1 can run before Claude uses a tool.** {MISSING} "
                      "Claude Code blocks the matching call when this hook fails or times out.\n",
                      findings(run))
        self.assertIn("Outside Code Mode, Claude Code 2.1.295 or later", findings(run).split("*Check:*", 1)[1])

    # Why: #1253
    def test_missing_stop_script_replaces_the_effect_in_the_headline_and_overview(self):
        home = agent_home(self.root, claude="{}")
        (home / "working.sh").touch()
        path = home / ".claude/settings.json"
        missing = ("The script file for `Stop` (matcher group 1, hook 1) "
                   "is missing, so the hook fails each time it runs.")
        mixed = ("This file's `hooks` setting runs a command hook on your computer: on `Stop` (matcher group 1, hook 2). "
                 f"{missing} The `Stop` hook at matcher group 1, hook 2 can block stopping and keep Claude working.")
        env = {"USERPROFILE": str(home), "STAY_SAFE_TEST_NO_NETWORK": "1"}
        for extra, title in (([], missing), ([{"command": "~/working.sh"}], mixed)):
            with self.subTest(mixed=bool(extra)):
                path.write_text(json.dumps(settings([{"command": "~/stop.sh"}, *extra], event="Stop")), encoding="utf-8")
                run = run_home(home, "--agent", "claude", **env)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(f"\n**{title}** ", findings(run))
                self.assertIn(f"\n**Fix first**\n\n- [{title}](#claude-code-finding-1) — ", run.stdout)
                self.assertIn(f"\n1. [{title}](#claude-code-finding-1)\n", run.stdout)
                report = run_home(home, "--agent", "claude", "--format", "json", **env)
                self.assertEqual(report.returncode, 0, report.stderr)
                risk, = json.loads(report.stdout)["risks"]
                self.assertEqual(risk["explanation"], title)

    # Why: #1253
    def test_mixed_script_paths_keep_the_decision_for_the_working_hook(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/missing.sh"}, {"command": "~/working.sh"},
        ])))
        (home / "working.sh").touch()
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = ("The script file for `PreToolUse` (matcher group 1, hook 1) "
                 "is missing, so the hook fails each time it runs. "
                 "Hook 2 can block or change a matching tool call, or approve it without asking you.")
        self.assertIn(f"\n**{title}** ", findings(run))
        self.assertIn(f"\n**Fix first**\n\n- [{title}](#claude-code-finding-1) — ", run.stdout)
        self.assertIn(f"\n1. [{title}](#claude-code-finding-1)\n", run.stdout)

    # Why: #1253
    def test_present_guard_script_keeps_its_decision_and_entry(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/guard.sh", "onFailure": "block"},
        ])))
        (home / "guard.sh").touch()
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = "Hook 1 can block or change a matching tool call, or approve it without asking you."
        self.assertIn(f"\n**{title}** ", findings(run))
        self.assertIn(f"\n**Fix first**\n\n- [{title}](#claude-code-finding-1) — ", run.stdout)
        self.assertIn(f"\n1. [{title}](#claude-code-finding-1)\n", run.stdout)
        self.assertIn("\n**Hook 1 can run before Claude uses a tool.** "
                      "Claude Code blocks the matching call when this hook fails or times out.\n",
                      findings(run))
        self.assertIn("Outside Code Mode, Claude Code 2.1.295 or later", findings(run).split("*Check:*", 1)[1])

    # Why: #956
    def test_missing_script_is_named_at_its_hook_without_exposing_its_path(self):
        home = self.root / "home"
        absolute = home / "private-alex" / "absolute-hook.sh"
        tilde = absolute.with_name("tilde-hook.sh")
        agent_home(self.root, claude=json.dumps(settings([
            {"command": absolute.as_posix(), "onFailure": "block"},
            {"command": "~/private-alex/tilde-hook.sh", "onFailure": "continue"},
        ])))
        absolute.parent.mkdir()
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    absolute.touch()
                    tilde.touch()
                run = run_home(home, "--agent", "claude", USERPROFILE=str(home),
                               STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(run.returncode, 0, run.stderr)
                report = run.stdout + run.stderr
                for private in ("private-alex", "absolute-hook.sh", "tilde-hook.sh"):
                    self.assertNotIn(private, report)
                found = findings(run)
                consequence = "the hook fails each time it runs"
                self.assertEqual(found.count(consequence), int(not present))
                missing_file = "The script file this hook runs is missing."
                parts = [p for p in found.split("\n\n") if p.startswith("**Hook ")]
                self.assertEqual(len(parts), 2, parts)
                for part, effect in zip(parts, ("blocks the matching call", "continues to its normal permission checks")):
                    self.assertIn(effect, part)
                    if present:
                        self.assertNotIn(missing_file, part)
                    else:
                        self.assertIn(missing_file, part)
                        self.assertLess(part.index(missing_file), part.index(effect))

    # Why: #956
    def test_post_tool_and_stop_hooks_report_a_missing_script(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for event in ("PostToolUse", "Stop"):
            with self.subTest(event=event):
                name = f"{event}.sh"
                script = home / name
                path.write_text(json.dumps(settings([{"command": f"~/{name}"}], event=event)), encoding="utf-8")
                missing = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(missing.returncode, 0, missing.stderr)
                hook, = [part for part in findings(missing).split("\n\n") if part.startswith("**Hook 1 ")]
                self.assertIn(MISSING, hook)
                script.touch()
                present = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(present.returncode, 0, present.stderr)
                self.assertIn(f"on `{event}`", findings(present))
                self.assertNotIn(MISSING, present.stdout)

    # Why: #956
    def test_ambiguous_and_exec_form_commands_get_no_missing_script_sentence(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "python3 ~/missing.sh"},
            {"command": "$CLAUDE_PROJECT_DIR/missing.sh"},
            {"command": "~/missing.sh", "args": []},
            {"command": "~/missing.sh && true"},
            {"command": "~/missing*.sh"},
            {"command": "~/missing file.sh"},
            {"command": "./missing.sh"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("**Hook 7 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)

    # Why: #956
    def test_selected_and_hosted_settings_get_no_missing_script_sentence(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        project = self.root / "project"
        path = project / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(settings([{"command": "~/missing.sh"}])), encoding="utf-8")
        for args, remote in ((("--config", str(path)), "false"), ((), "true")):
            with self.subTest(args=args, remote=remote):
                run = run_home(home, "--agent", "claude", *args, cwd=project, CLAUDE_CODE_REMOTE=remote,
                               USERPROFILE=str(home))
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
                self.assertNotIn(MISSING, run.stdout)

    # Why: #956
    def test_turned_off_invalid_and_never_running_hooks_get_no_missing_script_sentence(self):
        home = agent_home(self.root)
        path = home / ".claude/settings.json"
        path.parent.mkdir()
        command = {"command": "~/missing.sh"}
        for data, status, listed in (
                (settings([command], disableAllHooks=True), 2, "turned off by disableAllHooks"),
                (settings([{**command, "onFailure": "stop"}]), 2, "has an invalid `onFailure`"),
                (settings([{**command, "if": "Bash"}], event="SessionStart"), 0, "never runs: if is set on an event without tool calls")):
            with self.subTest(listed=listed):
                path.write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertIn(listed, run.stdout)
                self.assertNotIn(MISSING, run.stdout)

        project = self.root / "project"
        local = project / ".claude/settings.local.json"
        local.parent.mkdir(parents=True)
        (local.parent / "settings.json").write_text(json.dumps(settings([command])), encoding="utf-8")
        path.write_text('{"permissions": {"defaultMode": "default"}}', encoding="utf-8")
        for disabled in (False, True):
            with self.subTest(private_switch=disabled):
                local.write_text(json.dumps({"disableAllHooks": disabled}), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--check-local-hooks", cwd=project, USERPROFILE=str(home))
                self.assertEqual(run.returncode, 2, run.stderr)
                if disabled:
                    self.assertIn("turned off in your private local settings", run.stdout)
                    self.assertNotIn(MISSING, run.stdout)
                else:
                    self.assertIn(MISSING, findings(run))

    # Why: #956
    def test_plugin_hook_gets_no_missing_script_sentence(self):
        hooks = settings([{"command": "~/missing.sh"}])["hooks"]
        home = plugin_home(self.root, {"permissions": {"defaultMode": "default"}}, hooks)
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)


class ManagedMissingHookScriptTests(ManagedSettingsCase):
    # Why: #956
    def test_managed_hooks_only_suppresses_the_missing_script_sentence(self):
        self.write_settings(settings([{"command": "~/missing.sh"}]), "user")
        for locked in (False, True):
            with self.subTest(locked=locked):
                self.write_managed({KEY: locked})
                run = self.scan("markdown")
                self.assertEqual(run.returncode, 0, run.stderr)
                if locked:
                    self.assertIn(f"Blocked by `{KEY}`", run.stdout)
                    self.assertNotIn(MISSING, run.stdout)
                else:
                    self.assertIn(MISSING, findings(run))
