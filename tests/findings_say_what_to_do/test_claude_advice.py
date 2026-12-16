import json
import re

from tests.support import ConfigCase, agent_home, items, run_home, section

SETTINGS = ('{"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash(*)", "Bash(git push:*)", '
            '"WebFetch(domain:seed-host.example)"]}, "sandbox": {"enabled": false}}')


def without_fallback(risks):
    return [risk for risk in risks if risk["rule"] != "sandbox_fallback"]


def without_read_risks(risks):
    return [risk for risk in without_fallback(risks) if risk["rule"] != "unsandboxed_reads"]


class ClaudeAdviceTests(ConfigCase):
    def test_command_edits_name_the_user_file_or_selected_snapshot(self):
        commands = {"apiKeyHelper": "private-key",
                    "fileSuggestion": {"type": "command", "command": "private-files"},
                    "statusLine": {"type": "command", "command": "private-status"}}
        settings = json.dumps({"permissions": {"defaultMode": "default"}, **commands})
        home = agent_home(self.root, claude=settings)
        second = self.config(settings, "private-settings.json")
        for args, command, paths in (
            ((), "the command from your user settings", ["~/.claude/settings.json"]),
            (("--config", str(home / ".claude/settings.json"), "--config", str(second)),
             "the selected file’s command", ["<settings-1>", "<settings-2>"]),
        ):
            with self.subTest(paths=paths):
                run = run_home(home, "--agent", "claude", *args)
                self.assertEqual(run.returncode, 0, run.stderr)
                blocks = items(section(run.stdout, "Claude Code findings"))
                self.assertEqual(len(blocks), len(paths) * len(commands))
                for number, path in enumerate(paths, 1):
                    for name in commands:
                        block, = [b for b in blocks if f"· setting `settings-{number}:{name}`" in b]
                        self.assertIn(f"To stop using {command}, remove `{name}` from `{path}`.", block)
                self.assertNotIn("private-", run.stdout)

    def test_auto_mode_edit_is_conditional_on_user_settings(self):
        settings = '{"permissions":{"defaultMode":"auto"}}'
        home = agent_home(self.root, claude=settings)
        project = self.root / "project" / ".claude"
        project.mkdir(parents=True)
        for name in ("settings.json", "settings.local.json"):
            (project / name).write_text(settings)
        for path in (home / ".claude/settings.json", project / "settings.json", project / "settings.local.json"):
            with self.subTest(path=path):
                run = run_home(home, "--agent", "claude", "--config", str(path))
                self.assertEqual(run.returncode, 2, run.stderr)
                gap = section(run.stdout, "Claude Code not checked")
                self.assertIn("ignores `auto` in project and project-local settings", gap)
                advice = gap.split("*What to do:* ", 1)[1]
                self.assertTrue(advice.startswith("If this is your user settings file, set `permissions.defaultMode` "
                                                  "to `default`"), advice)

    def test_each_claude_code_finding_says_what_to_change_where_and_how_to_check(self):
        home = agent_home(self.root, claude=SETTINGS)
        run = run_home(home, "--agent", "claude")
        self.assertEqual(run.returncode, 0, run.stderr)
        found = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
        steps = [[p for p in item.split("\n\n") if p.startswith(("*What to do:*", "*Change it:*", "*Check:*"))]
                 for item in found]
        self.assertEqual(steps, [
            ["*What to do:* Set `permissions.defaultMode` to `default` to stop requesting bypass in this file. "
             "Review any separate allow rules for actions you want to approve yourself.",
             "*Change it:* `permissions.defaultMode` in `~/.claude/settings.json`, or ask Claude Code: \"Edit "
             "`~/.claude/settings.json` to set `permissions.defaultMode` to `default`; show only what you change.\"",
             "*Check:* Look for `defaultMode` under `permissions` in `~/.claude/settings.json`. A `--permission-mode` "
             "flag or managed settings can still choose another mode."],
            ["*What to do:* Set "
             "`sandbox.enabled` to `true`, which also applies your `Read` deny rules to sandboxed commands. List "
             "credential paths, such as `~/.ssh`, in `sandbox.filesystem.denyRead`. Set "
             "`sandbox.allowUnsandboxedCommands` to `false` so Claude can't retry a command outside the sandbox, and "
             "`sandbox.failIfUnavailable` to `true` so Claude Code stops instead of running commands unsandboxed when "
             "the sandbox can't start.",
             "*Change it:* `sandbox` in `~/.claude/settings.json`, or ask Claude Code: \"Edit `~/.claude/settings.json` "
             "to set `sandbox.enabled` to `true` and `sandbox.allowUnsandboxedCommands` to `false`; show only what you "
             "change.\"",
             "*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in `~/.claude/settings.json`. "
             "`.claude/settings.local.json`, `--settings` and managed settings can change them."],
            ["*What to do:* Keep this rule only if you want every Bash command eligible to run without asking. Remove "
             "this rule and allow only the commands you run often, for example `Bash(npm run test *)`. Check your "
             "other rules for overlapping allowances.",
             "*Change it:* rule 1 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: \"Show me "
             "rule 1 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change.\"",
             "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."],
            ["*What to do:* Keep this shortcut for commands you want Claude Code to run without asking. Remove it to "
             "withdraw this allowance. Your other rules can still allow matching commands.",
             "*Change it:* rule 2 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: \"Show me "
             "rule 2 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change.\"",
             "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."],
            ["*What to do:* Keep this rule if Claude Code needs to fetch from these domains without asking and you trust "
             "them. Remove it to withdraw this allowance. Your other rules can still allow matching fetches.",
             "*Change it:* rule 3 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: \"Show me "
             "rule 3 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change.\"",
             "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."],
        ])
        self.assertNotIn("seed-host", run.stdout)
        self.assertTrue(all(re.match(r"### Claude Code finding \d+\n\n", item) for item in found))

    def test_all_domain_rule_gets_broad_advice_and_distinct_evidence(self):
        home = agent_home(self.root)
        for rule, scope in (("WebFetch", "every address"), ("WebFetch(domain:*)", "every domain"),
                            ("WebFetch(domain:private.example)", "addresses withheld")):
            with self.subTest(rule=rule):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}))
                args = ("--agent", "claude", "--config", str(path))
                report = json.loads(run_home(home, *args, "--format", "json").stdout)
                risk, = report["risks"]
                self.assertIn(scope, risk["configured_evidence"])
                text = run_home(home, *args).stdout
                finding = section(text, "Claude Code findings")
                advice = next(p for p in finding.split("\n\n") if p.startswith("*What to do:*"))
                if rule == "WebFetch":
                    self.assertIn("Remove", advice)
                    self.assertNotIn("domain:", advice)
                elif rule == "WebFetch(domain:*)":
                    self.assertIn("Remove", advice)
                    self.assertNotIn("limit it to", advice)
                    self.assertNotIn("domain:", advice)
                    for version in ("v2.1.172", "v2.1.186"):
                        self.assertIn(version, risk["explanation"])
                    self.assertIn(risk["explanation"], finding)
                else:
                    self.assertIn("trust", advice)
                self.assertNotIn("private.example", text)

    def test_bash_allowance_edit_names_the_remaining_sandbox_approval(self):
        user_settings = {"permissions": {"defaultMode": "default", "allow": ["Bash"]}}
        home = agent_home(self.root, claude=json.dumps(user_settings))
        project = self.root / "project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text(json.dumps({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}))

        def report():
            run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            data = json.loads(run.stdout)
            self.assertEqual(data["inspection_gaps"], [])
            return data

        risk, = without_fallback(report()["risks"])
        self.assertEqual(risk["entry"], "settings-1:permissions.allow.1")
        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        finding = section(run.stdout, "Claude Code findings")
        step = finding.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
        for advice in (risk.get("advice", ""), step):
            for detail in ("Remove this rule", "eligible sandboxed Bash commands", "without asking",
                           "regular permission checks", "set `sandbox.autoAllowBashIfSandboxed` to `false`",
                           "in `.claude/settings.json`"):
                self.assertIn(detail, advice)
        self.assertIn("rule 1 of `permissions.allow` in `~/.claude/settings.json`", finding)

        del user_settings["permissions"]["allow"]
        (home / ".claude/settings.json").write_text(json.dumps(user_settings))
        after = report()
        self.assertEqual(without_fallback(after["risks"]), [])
        self.assertEqual([row["observations"] for row in after["catalog"]
                          if row["id"] == "settings-2:sandbox.autoAllowBashIfSandboxed"], [["true"]])

        user_settings["permissions"]["allow"] = ["Bash"]
        user_settings["sandbox"] = {"autoAllowBashIfSandboxed": True, "enabled": True}
        (home / ".claude/settings.json").write_text(json.dumps(user_settings))
        shared = folder / "settings.json"
        shared.write_text('{"sandbox":{"enabled":true}}')
        advice = report()["risks"][0]["advice"]
        self.assertIn("in `~/.claude/settings.json`", advice)
        self.assertNotIn("in `.claude/settings.json`", advice)

        shared.write_text("{")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        unchecked = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        self.assertTrue(any("settings-2" in gap and "JSON" in gap for gap in unchecked["inspection_gaps"]))
        self.assertNotIn("autoAllowBashIfSandboxed", unchecked["risks"][0]["advice"])

    def test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval(self):
        settings = {"permissions": {"defaultMode": "default", "allow": ["Bash", "Bash(git status)"]},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        path = self.config(json.dumps(settings))
        home = agent_home(self.root)
        args = ("--agent", "claude", "--config", str(path))
        data = run_home(home, *args, "--format", "json")
        markdown = run_home(home, *args, "--format", "markdown")
        self.assertEqual((data.returncode, markdown.returncode), (0, 0))
        broad, scoped = without_fallback(json.loads(data.stdout)["risks"])
        self.assertIn("broad: every command", broad["configured_evidence"])
        self.assertIn("program: git", scoped["configured_evidence"])
        first = items(section(markdown.stdout, "Claude Code findings"))[0]
        step = first.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
        for label, advice in (("JSON", broad["advice"]), ("Markdown", step)):
            with self.subTest(format=label):
                self.assertIn("set `sandbox.autoAllowBashIfSandboxed` to `false`", advice)
                self.assertIn("Check your other rules for overlapping allowances.", advice)

    def test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on(self):
        home = agent_home(self.root)
        for rule, enabled, auto in (("Bash(*)", True, True), ("Bash", True, False), ("Bash", False, True),
                                    ("WebFetch", True, True), ("Bash(git status)", True, True)):
            with self.subTest(rule=rule, enabled=enabled, auto=auto):
                settings = {"permissions": {"defaultMode": "default", "allow": [rule]},
                            "sandbox": {"enabled": enabled, "autoAllowBashIfSandboxed": auto}}
                path = self.config(json.dumps(settings))
                args = ("--agent", "claude", "--config", str(path))
                data = json.loads(run_home(home, *args, "--format", "json").stdout)
                risk, = without_fallback(data["risks"])
                markdown = section(run_home(home, *args).stdout, "Claude Code findings")
                for advice in (risk.get("advice", ""), markdown):
                    if rule == "Bash(*)":
                        self.assertIn("set `sandbox.autoAllowBashIfSandboxed` to `false` in `<settings-1>`", advice)
                    else:
                        self.assertNotIn("sandbox.autoAllowBashIfSandboxed", advice)
                        if rule == "Bash":
                            self.assertIn("Remove this rule", advice)

    def test_separately_selected_sandbox_does_not_change_bash_allowance_advice(self):
        home = agent_home(self.root)
        user = self.config('{"permissions":{"defaultMode":"default","allow":["Bash"]}}')
        project = self.config('{"permissions":{"defaultMode":"default"},'
                              '"sandbox":{"enabled":true,"autoAllowBashIfSandboxed":true}}', "project.json")
        args = ("--agent", "claude", "--config", str(user), "--config", str(project))
        risk, = without_fallback(json.loads(run_home(home, *args, "--format", "json").stdout)["risks"])
        for advice in (risk.get("advice", ""), section(run_home(home, *args).stdout, "Claude Code findings")):
            self.assertIn("Remove this rule", advice)
            self.assertNotIn("sandbox.autoAllowBashIfSandboxed", advice)

    def test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text(self):
        home = agent_home(self.root)
        rules = ["Bash(git:* seed-private-word)", "Bash(git seed-private-word:*)", "Bash(git:seed-private-word)",
                 "Bash(curl:* seed-private-host:*)"]
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules},
                                       "sandbox": {"enabled": False}}))
        args = ("--agent", "claude", "--config", str(path))
        plain = "This file has an allow rule for matching Bash commands."
        colon = (plain + " Claude Code reads a `:*` that isn't at the end of a rule as text, so this rule doesn't "
                 "match the program its first word names.")
        data = json.loads(run_home(home, *args, "--format", "json").stdout)
        self.assertEqual(data["inspection_gaps"], [])
        self.assertEqual([(r["entry"], r["explanation"], r["configured_evidence"]) for r in data["risks"]], [
            ("settings-1:permissions.allow.1", colon, ["tool: Bash", "colon: read as text"]),
            ("settings-1:permissions.allow.2", plain, ["tool: Bash", "program: git"]),
            ("settings-1:permissions.allow.3", plain, ["tool: Bash"]),
            ("settings-1:permissions.allow.4", colon, ["tool: Bash", "colon: read as text"]),
        ])
        run = run_home(home, *args)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        found = items(section(run.stdout, "Claude Code findings").split("\n\n", 1)[1])
        advice = [next(p for p in item.split("\n\n") if p.startswith("*What to do:*")) for item in found]
        fix = ("*What to do:* If you meant a wildcard, replace that `:*` with a space and `*`, for example "
               "`Bash(git push *)`. Remove the rule if you don't need it. Your other rules can still allow matching "
               "commands.")
        shortcut = ("*What to do:* Keep this shortcut for commands you want Claude Code to run without asking. Remove "
                    "it to withdraw this allowance. Your other rules can still allow matching commands.")
        self.assertEqual(advice, [fix, shortcut, shortcut, fix])
        self.assertIn(f"**{colon}**", found[0])
        setup = [line for line in run.stdout.splitlines() if line.startswith("- Allow rule")]
        self.assertEqual(setup, ["- Allow rule 1: `Bash`, Claude Code reads its `:*` as text",
                                 "- Allow rule 2: `Bash`, starts with `git`",
                                 "- Allow rule 3: `Bash` (details left out)",
                                 "- Allow rule 4: `Bash`, Claude Code reads its `:*` as text"])
        self.assertNotIn("seed-private", run.stdout + json.dumps(data))
