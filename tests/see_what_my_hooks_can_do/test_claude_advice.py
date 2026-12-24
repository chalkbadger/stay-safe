from tests.support import ConfigCase, agent_home, items, run_home, section


class ClaudeAdviceTests(ConfigCase):
    # Why: #163
    def test_program_settings_say_how_to_remove_them_and_where_to_look(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}, "hooks": {"PostToolUse": '
                                            '[{"matcher": "Edit", "hooks": [{"type": "command", "command": "seed-fmt"}]}]}}')
        project = self.root / "repo"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(
            '{"hooks": {"SessionEnd": [{"hooks": [{"type": "command", "command": "seed-hook"}]}]}}')
        run = run_home(home, "--agent", "claude", cwd=project)
        self.assertEqual(run.returncode, 0, run.stderr)
        found = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
        steps = [[p for p in item.split("\n\n") if p.startswith(("*What to do:*", "*Change it:*", "*Check:*"))]
                 for item in found]
        keep = ("*What to do:* Keep a hook if you rely on the automation it provides when this event occurs. Remove the "
                "hook to stop this entry from calling the program. Other hooks can still run the same command.")
        script = ("If it runs a script file, check that file too: changes to the script don't show in {}. Find out who "
                  "wrote them before you trust them.")
        user = "hook 1 of matcher group 1 under `hooks.PostToolUse`"
        project = "hook 1 of matcher group 1 under `hooks.SessionEnd`"
        self.assertEqual(steps, [
            [keep,
             f"*Change it:* in `~/.claude/settings.json`, remove {user} using a text editor.",
             "*Check:* In `~/.claude/settings.json`, this hook's `command` is what it runs. "
             + script.format("`~/.claude/settings.json`")],
            [keep,
             f"*Change it:* in `.claude/settings.json`, remove {project} using a text editor.",
             "*Check:* In `.claude/settings.json`, this hook's `command` is what it runs. "
             + script.format("`.claude/settings.json`")
             + " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
             + " Cloud threads in projects skip this file's hooks and permission rules."
             + " Before you check out a branch or pull request you didn't write in an agent session, read its changes "
             "to `.claude/` and to the scripts these hooks run. Or review it with project hooks off: set "
             "`\"disableAllHooks\": true` in `.claude/settings.local.json`, or pass "
             "`--settings '{\"disableAllHooks\": true}'` to `claude -p`."],
        ])
        self.assertNotIn("seed", run.stdout)
