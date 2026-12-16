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

    def test_switching_mode_explains_the_sandbox_approval_left_in_each_file(self):
        home = agent_home(self.root)
        args = ["--agent", "claude"]
        paths = []
        for i, sandbox in enumerate(({"enabled": True, "autoAllowBashIfSandboxed": True},
                                     {"enabled": True, "autoAllowBashIfSandboxed": False},
                                     {"enabled": True}, {"enabled": False, "autoAllowBashIfSandboxed": True},
                                     {"enabled": True, "autoAllowBashIfSandboxed": "bad"})):
            path = self.config(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}, "sandbox": sandbox}),
                               f"selected-{i}.json")
            args.extend(("--config", str(path)))
            paths.append(path)
        report = run_home(home, *args)
        self.assertEqual(report.returncode, 2)
        found = items(section(report.stdout, "Claude Code findings").split("\n\n", 1)[1])
        fallbacks = [item for item in found if "`sandbox_fallback`" in item]
        self.assertEqual(len(fallbacks), 4)
        for number, item in zip((1, 2, 3, 5), fallbacks):
            path = f"`<settings-{number}>`"
            steps = [p for p in item.split("\n\n") if p.startswith(("*What to do:*", "*Change it:*", "*Check:*"))]
            self.assertEqual([step.split(":*", 1)[0] for step in steps], ["*What to do", "*Change it", "*Check"])
            self.assertIn(f"`sandbox` in {path}", steps[1])
            self.assertIn("`sandbox.failIfUnavailable` to `true`", steps[1])
            self.assertIn(f"Look for `failIfUnavailable` under `sandbox` in {path}", steps[2])
        findings = [item for item in found if "`unsandboxed_reads`" not in item and item not in fallbacks]
        self.assertEqual(len(findings), 5)
        self.assertIn("autoAllowBashIfSandboxed", findings[0])
        self.assertIn("without a prompt", findings[0])
        self.assertNotIn("autoAllowBashIfSandboxed", findings[1])
        self.assertIn("v2.1.324", findings[2])
        self.assertNotIn("autoAllowBashIfSandboxed", findings[3])
        self.assertIn("autoAllowBashIfSandboxed", findings[4])
        self.assertIn("invalid", findings[4])
        self.assertNotIn("v2.1.324", findings[4])
        encoded = json.loads(run_home(home, *args, "--format", "json").stdout)
        risks = without_read_risks(encoded["risks"])
        self.assertEqual(len(findings), len(risks))
        for i, (finding, risk) in enumerate(zip(findings, risks)):
            self.assertIn(f"<settings-{i + 1}>", finding)
            self.assertIn(risk["explanation"], finding)
        selected = json.loads(paths[0].read_text())
        selected["permissions"]["defaultMode"] = "default"
        paths[0].write_text(json.dumps(selected))
        after = json.loads(run_home(home, "--agent", "claude", "--config", str(paths[0]), "--format", "json").stdout)
        self.assertEqual(without_fallback(after["risks"]), [])
        self.assertIn(("sandbox.autoAllowBashIfSandboxed", ["true"]),
                      [(e["name"], e["observations"]) for e in after["catalog"]])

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

    def test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit(self):
        mode = {"permissions": {"defaultMode": "bypassPermissions"}}
        sandbox = {"enabled": True, "autoAllowBashIfSandboxed": True}
        home = agent_home(self.root, claude=json.dumps(mode))
        user = home / ".claude/settings.json"
        project = self.root / "project"
        settings = project / ".claude/settings.json"
        settings.parent.mkdir(parents=True)

        def report(*extra):
            run = run_home(home, "--agent", "claude", "--format", "json", *extra, cwd=project)
            return json.loads(run.stdout), run

        settings.write_text(json.dumps({"sandbox": sandbox}))
        data, run = report()
        self.assertEqual((run.returncode, run.stderr, data["inspection_gaps"]), (0, "", []))
        risk, = without_read_risks(data["risks"])
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        for phrase in ("sandbox.autoAllowBashIfSandboxed", "in .claude/settings.json", "without a prompt",
                       "regular permission checks"):
            self.assertIn(phrase, risk["explanation"])
        markdown = run_home(home, "--agent", "claude", cwd=project)
        self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
        self.assertIn(risk["explanation"], section(markdown.stdout, "Claude Code findings"))

        selected, _ = report("--config", str(user), "--config", str(settings))
        self.assertNotIn("autoAllowBashIfSandboxed", selected["risks"][0]["explanation"])
        user.write_text(json.dumps({"permissions": {"defaultMode": "default"}}))
        for auto in (True, False):
            settings.write_text(json.dumps({"sandbox": {**sandbox, "autoAllowBashIfSandboxed": auto}}))
            edited, run = report()
            self.assertEqual((run.returncode, run.stderr, without_fallback(edited["risks"])), (0, "", []))
            observation = next(e["observations"] for e in edited["catalog"]
                               if e["id"] == "settings-2:sandbox.autoAllowBashIfSandboxed")
            self.assertEqual(observation, [str(auto).lower()])

        for lower, upper, origin in (({"enabled": True}, {"autoAllowBashIfSandboxed": True}, ".claude/settings.json"),
                                     ({"autoAllowBashIfSandboxed": True}, {"enabled": True}, "~/.claude/settings.json")):
            user.write_text(json.dumps({**mode, "sandbox": lower}))
            settings.write_text(json.dumps({"sandbox": upper}))
            data, run = report()
            self.assertEqual((run.returncode, data["inspection_gaps"]), (0, []))
            self.assertIn(f"in {origin}", data["risks"][0]["explanation"])

        user.write_text(json.dumps(mode))
        settings.write_text(json.dumps({"sandbox": {"enabled": True}}))
        data, run = report()
        self.assertEqual(run.returncode, 2)
        missing, = data["inspection_gaps"]
        for text in (missing, data["risks"][0]["explanation"]):
            self.assertIn("autoAllowBashIfSandboxed", text)
            self.assertIn("v2.1.324", text)
        self.assertIn("settings-2", missing)

        user.write_text(json.dumps({**mode, "sandbox": sandbox}))
        for override in ({"enabled": False}, {"autoAllowBashIfSandboxed": False}):
            settings.write_text(json.dumps({"sandbox": override}))
            data, _ = report()
            self.assertNotIn("without a prompt", data["risks"][0]["explanation"])

        for override, problem, unread in (({"enabled": "invalid"}, "sandbox.enabled", True),
                                          ({"autoAllowBashIfSandboxed": "invalid"},
                                           "sandbox.autoAllowBashIfSandboxed", False),
                                          ("invalid", "sandbox must be a table", True)):
            settings.write_text(json.dumps({"sandbox": override}))
            data, run = report()
            self.assertEqual(run.returncode, 2)
            self.assertTrue(any(problem in gap for gap in data["inspection_gaps"]))
            explanation = data["risks"][0]["explanation"]
            self.assertNotIn("can still run without a prompt", explanation)
            self.assertEqual("so it can't tell whether eligible sandboxed Bash commands" in explanation, unread)

    def test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open(self):
        mode = {"permissions": {"defaultMode": "bypassPermissions"}}
        home = agent_home(self.root, claude=json.dumps({**mode, "sandbox": {"enabled": True}}))
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)

        def unread(field, place):
            return (f" stay-safe can't read {field} in {place}, so it can't tell whether eligible sandboxed Bash "
                    "commands could still run without a prompt after you switch to default. Correct "
                    f"{field} in {place} using a text editor and run stay-safe again.")

        overrides = " Check .claude/settings.local.json, --settings and managed settings for overrides."
        for content, gap, advice in (
            ({"sandbox": "wrong"}, "settings-2: sandbox must be a table.",
             unread("sandbox", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": "wrong", "autoAllowBashIfSandboxed": True}},
             "settings-2: sandbox.enabled has an invalid boolean; its behavior is unknown.",
             unread("sandbox.enabled", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": None}},
             "settings-2: sandbox.enabled has an invalid boolean; its behavior is unknown.",
             unread("sandbox.enabled", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}, None,
             " If the settings checked apply, changing only the permission mode leaves "
             "sandbox.autoAllowBashIfSandboxed set to true, so eligible sandboxed Bash commands can still run without "
             "a prompt. To request regular permission checks, set that sandbox option in .claude/settings.json to "
             "false." + overrides),
            (None, "settings-1: sandbox.autoAllowBashIfSandboxed is unset. Its default changed from true to false "
                   "in v2.1.324. Check your Claude Code version to determine how sandboxed Bash approvals work.",
             " This file omits sandbox.autoAllowBashIfSandboxed. If the settings checked apply, switching "
             "to default can still leave eligible sandboxed Bash commands running without a prompt before v2.1.324. "
             "From v2.1.324, the default uses regular permission checks." + overrides),
        ):
            with self.subTest(project=content):
                if content is None:
                    shared.unlink()
                else:
                    shared.write_text(json.dumps(content))
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
                data = json.loads(run.stdout)
                self.assertEqual(data["inspection_gaps"], [gap] if gap else [])
                self.assertEqual(run.returncode, 2 if gap else 0, run.stderr)
                risk, = without_read_risks(data["risks"])
                self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                self.assertEqual(risk["explanation"],
                                 "This file selects bypassPermissions, which can skip permission prompts. From "
                                 "v2.1.257, project and project-local settings cannot enable this mode." + advice)
                markdown = run_home(home, "--agent", "claude", cwd=project)
                self.assertEqual(markdown.returncode, run.returncode, markdown.stderr)
                self.assertIn(risk["explanation"], section(markdown.stdout, "Claude Code findings"))

        user.write_text(json.dumps({"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": True}}))
        shared.write_text(json.dumps({"sandbox": "wrong"}))
        auto = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        self.assertEqual(auto.returncode, 2, auto.stderr)
        note, = [g for g in json.loads(auto.stdout)["inspection_gaps"] if "permissions.defaultMode is auto" in g]
        self.assertTrue(note.endswith(unread("sandbox", ".claude/settings.json") + overrides), note)
        user.write_text(json.dumps({**mode, "sandbox": {"enabled": True}}))

        selected = run_home(home, "--agent", "claude", "--format", "json", "--config", str(user),
                            "--config", str(shared), cwd=project)
        data = json.loads(selected.stdout)
        self.assertEqual(selected.returncode, 2, selected.stderr)
        self.assertIn("settings-2: sandbox must be a table.", data["inspection_gaps"])
        risk, push = without_read_risks(data["risks"])
        self.assertEqual((push["rule"], push["entry"]), ("auto_mode_pushes", "settings-2:permissions.defaultMode"))
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        self.assertNotIn("can't read", risk["explanation"])
        self.assertIn("This file omits sandbox.autoAllowBashIfSandboxed.", risk["explanation"])

        user.write_text(json.dumps({**mode, "sandbox": {"enabled": "wrong"}}))
        alone = run_home(home, "--agent", "claude", "--format", "json", "--config", str(user), cwd=project)
        self.assertEqual(alone.returncode, 2, alone.stderr)
        risk, = json.loads(alone.stdout)["risks"]
        self.assertTrue(risk["explanation"].endswith(
            unread("sandbox.enabled", "this file") + " Check where this snapshot applies in settings precedence."))

    def test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit(self):
        home = agent_home(self.root)
        settings = {"permissions": {"defaultMode": "auto"},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        enabled = self.config(json.dumps(settings), "enabled.json")
        regular = {**settings, "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False}}
        disabled = self.config(json.dumps(regular), "disabled.json")
        args = ("--agent", "claude", "--config", str(enabled))
        before = run_home(home, *args, "--config", str(disabled))
        self.assertEqual(before.returncode, 2, before.stderr)
        warning, control = items(section(before.stdout, "Claude Code not checked").split("\n\n", 1)[1])
        self.assertIn("Not checked: auto mode", warning)
        self.assertIn("*File `settings-1`*", warning)
        self.assertIn("`permissions.defaultMode` to `default`", warning)
        self.assertIn("sandbox.autoAllowBashIfSandboxed", warning)
        self.assertIn("eligible sandboxed Bash commands can still run without a prompt", warning)
        self.assertIn("false", warning)
        self.assertIn("regular permission checks", warning)
        self.assertIn("Not checked: auto mode", control)
        self.assertIn("*File `settings-2`*", control)
        self.assertNotIn("without a prompt", control)

        settings["permissions"]["defaultMode"] = "default"
        enabled.write_text(json.dumps(settings))
        after = run_home(home, *args, "--format", "json")
        self.assertEqual(after.returncode, 0, after.stderr)
        report = json.loads(after.stdout)
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["sandbox_fallback"])
        self.assertEqual(report["inspection_gaps"], [])
        self.assertIn(("sandbox.autoAllowBashIfSandboxed", ["true"]),
                      [(entry["name"], entry["observations"]) for entry in report["catalog"]])

    def test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        sandbox = {"enabled": True, "autoAllowBashIfSandboxed": True}
        local = shared.parent / "settings.local.json"
        local.write_text(json.dumps({"sandbox": {"autoAllowBashIfSandboxed": False}}))

        def advice(mode, *selected):
            args = ("--agent", "claude", *selected)
            data = json.loads(run_home(home, *args, "--format", "json", cwd=project).stdout)
            md = run_home(home, *args, "--format", "markdown", cwd=project).stdout
            if mode == "auto":
                note = next(g for g in data["inspection_gaps"] if "permissions.defaultMode is auto" in g)
                return note, section(md, "Claude Code not checked")
            return data["risks"][0]["explanation"], section(md, "Claude Code findings")

        for mode in ("auto", "bypassPermissions"):
            with self.subTest(mode=mode):
                user.write_text(json.dumps({"permissions": {"defaultMode": mode}}))
                shared.write_text(json.dumps({"sandbox": sandbox}))
                for output in advice(mode):
                    self.assertIn("If the settings checked apply", output)
                    self.assertIn("eligible sandboxed Bash commands can still run without a prompt", output)
                    self.assertIn("in .claude/settings.json", output)
                    self.assertIn(".claude/settings.local.json", output)
                    self.assertIn("--settings", output)
                    self.assertIn("managed settings", output)

                shared.write_text(json.dumps({"sandbox": {"enabled": True}}))
                for output in advice(mode):
                    self.assertIn("v2.1.324", output)
                    self.assertIn("If the settings checked apply", output)
                    self.assertIn(".claude/settings.local.json", output)

                user.write_text(json.dumps({"permissions": {"defaultMode": mode}, "sandbox": sandbox}))
                shared.write_text(json.dumps({"sandbox": {"autoAllowBashIfSandboxed": False}}))
                for output in advice(mode):
                    self.assertNotIn("without a prompt", output)
                for output in advice(mode, "--config", str(user), "--config", str(shared)):
                    self.assertIn("eligible sandboxed Bash commands can still run without a prompt", output)
                    self.assertNotIn("in .claude/settings.json", output)

    def test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        flag = "autoAllowBashIfSandboxed"

        def advice(mode, *selection):
            args = ("--agent", "claude", *selection)
            run = run_home(home, *args, "--format", "json", cwd=project)
            data = json.loads(run.stdout)
            if mode == "auto":
                note = next(gap for gap in data["inspection_gaps"] if "permissions.defaultMode is auto" in gap)
                heading = "Claude Code not checked"
            else:
                note = data["risks"][0]["explanation"]
                heading = "Claude Code findings"
            markdown = run_home(home, *args, cwd=project)
            self.assertEqual(markdown.returncode, run.returncode, markdown.stderr)
            return run.returncode, note, section(markdown.stdout, heading)

        for mode, extra, content in (("bypassPermissions", {flag: True}, "{"),
                                     ("auto", {flag: True}, "{"),
                                     ("bypassPermissions", {flag: False}, "{"),
                                     ("auto", None, "{"),
                                     ("auto", {}, "{}" + " " * (1024 * 1024)),
                                     ("bypassPermissions", {flag: "invalid"}, "{}" + " " * (1024 * 1024))):
            with self.subTest(mode=mode, extra=extra):
                config = {"permissions": {"defaultMode": mode}}
                if extra is not None:
                    config["sandbox"] = {"enabled": True, **extra}
                user.write_text(json.dumps(config))
                shared.write_text(content)
                status, note, markdown = advice(mode)
                self.assertEqual(status, 2)
                for output in (note, markdown):
                    self.assertIn("Check .claude/settings.json first", output)
                    self.assertIn("whether it overrides the user file", output)
                    self.assertIn("before deciding where to change sandbox.autoAllowBashIfSandboxed", output)
                    self.assertNotIn("set that sandbox option in ~/.claude/settings.json", output)

        user.write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                                    "sandbox": {"enabled": True, flag: True}}))
        status, note, markdown = advice("bypassPermissions", "--config", str(user), "--config", str(shared))
        self.assertEqual(status, 2)
        for output in (note, markdown):
            self.assertIn("set that sandbox option to false", output)
            self.assertNotIn("Check .claude/settings.json first", output)

        shared.unlink()
        status, note, markdown = advice("bypassPermissions")
        self.assertEqual(status, 0)
        for output in (note, markdown):
            self.assertIn("set that sandbox option in ~/.claude/settings.json to false", output)
        shared.parent.rmdir()
        shared.parent.symlink_to(".claude", target_is_directory=True)
        status, note, markdown = advice("bypassPermissions")
        self.assertEqual(status, 2)
        for output in (note, markdown):
            self.assertIn("Check .claude/settings.json first", output)
            self.assertNotIn("set that sandbox option in ~/.claude/settings.json", output)

    def test_project_bypass_advice_checks_the_version_and_applicable_mode_source(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        config = json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                             "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "failIfUnavailable": True}})
        shared.write_text(config)

        def reports(*selection):
            args = ("--agent", "claude", *selection)
            data = run_home(home, *args, "--format", "json", cwd=project)
            markdown = run_home(home, *args, cwd=project)
            self.assertEqual((data.returncode, markdown.returncode), (0, 0))
            return json.loads(data.stdout), markdown.stdout

        data, markdown = reports()
        risk, = without_read_risks(data["risks"])
        self.assertEqual((risk["rule"], risk["entry"], risk["configured_evidence"]),
                         ("commands_without_prompts", "settings-2:permissions.defaultMode", ["bypassPermissions"]))
        catalog = {entry["id"]: entry["observations"] for entry in data["catalog"]}
        self.assertEqual(catalog["settings-2:permissions.defaultMode"], ["bypassPermissions"])
        self.assertEqual(catalog["settings-2:sandbox.autoAllowBashIfSandboxed"], ["true"])
        self.assertIn("Auto-allow sandboxed Bash commands: on", section(markdown, "Claude Code setup"))
        finding = section(markdown, "Claude Code findings")
        for output in (risk["explanation"], finding):
            self.assertIn("From v2.1.257, project and project-local settings cannot enable this mode.", output)
            self.assertIn("Earlier versions could use this file to select bypass.", output)
            self.assertIn("user settings", output)
            for flag in ("--settings", "--permission-mode", "--dangerously-skip-permissions"):
                self.assertIn(flag, output)
            self.assertNotIn("changing only the permission mode", output)
            self.assertNotIn("set that sandbox option", output)
        self.assertNotIn("Set `permissions.defaultMode` to `default`", finding)
        self.assertNotIn("Edit `.claude/settings.json`", finding)
        self.assertNotIn("Change the file named in each finding", finding)

        user.write_text(config)
        data, markdown = reports()
        risks = without_read_risks(data["risks"])
        self.assertEqual(len(risks), 2)
        self.assertIn("eligible sandboxed Bash commands", risks[0]["explanation"])
        self.assertNotIn("set that sandbox option", risks[1]["explanation"])
        self.assertIn("Edit `~/.claude/settings.json`", markdown)
        self.assertNotIn("Edit `.claude/settings.json`", markdown)

        copy = self.config(config, "explicit-snapshot.json")
        for path in (shared, copy):
            selected, rendered = reports("--config", str(path))
            line = selected["risks"][0]["explanation"]
            self.assertIn("If the settings checked apply", line)
            self.assertIn("eligible sandboxed Bash commands", line)
            self.assertIn("If this file can select bypass mode", section(rendered, "Claude Code findings"))
            self.assertNotIn("explicit-snapshot.json", rendered)
            self.assertNotIn("Edit `.claude/settings.json`", rendered)

        user.parent.rename(home / "saved-user-settings")
        only = run_home(home, "--format", "json", cwd=project)
        self.assertEqual(only.returncode, 0, only.stderr)
        project_risk, = json.loads(only.stdout)["risks"]
        self.assertEqual(project_risk["entry"], "settings-1:permissions.defaultMode")
        self.assertEqual(project_risk["explanation"], risk["explanation"])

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
             + " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."],
        ])
        self.assertNotIn("seed", run.stdout)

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
