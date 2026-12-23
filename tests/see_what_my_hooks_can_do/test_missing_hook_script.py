import json

from tests.support import ConfigCase, agent_home, plugin_home, run_home, section


MISSING = "The script file this hook runs is missing, so the hook fails each time it runs."


def settings(commands, event="PreToolUse", **other):
    hooks = [{"type": "command", **command} for command in commands]
    return {"permissions": {"defaultMode": "default"},
            "hooks": {event: [{"matcher": "Bash", "hooks": hooks}]}, **other}


def findings(run):
    return section(run.stdout, "Claude Code findings")


class MissingHookScriptTests(ConfigCase):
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
                parts = [p for p in findings(run).split("\n\n") if p.startswith("**Hook ")]
                self.assertEqual(len(parts), 2, parts)
                for part, effect in zip(parts, ("blocks the matching call", "continues to its normal permission checks")):
                    self.assertIn(effect, part)
                    if present:
                        self.assertNotIn(MISSING, part)
                    else:
                        self.assertIn(MISSING, part)
                        self.assertLess(part.index(MISSING), part.index(effect))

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

    # Why: #956
    def test_plugin_hook_gets_no_missing_script_sentence(self):
        hooks = settings([{"command": "~/missing.sh"}])["hooks"]
        home = plugin_home(self.root, {"permissions": {"defaultMode": "default"}}, hooks)
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)
