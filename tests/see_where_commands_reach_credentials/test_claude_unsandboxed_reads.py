import re
import json
import subprocess
import sys

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.paste_support import check_sandbox, paste_settings
from tests.support import with_claude_finding_titles, hang_guard, SUBAGENT_NOTIFICATION
from tests.support import closing_line, ROOT, ConfigCase, run_home, section, without_rule_links, fixture_pythonpath

RULE = "unsandboxed_reads"
WRITE_KEY = "blockWritesOutsideWorkingDirectories"
WRITE_LIMIT = "permissions.blockWritesOutsideWorkingDirectories limits file tools. Bash write limits need sandbox.enabled=true."
READ_TITLE = "**Unsandboxed Bash commands can read your credentials and change or delete your files.**"
READ_REACH = ("Unsandboxed Bash and programs it starts can reach any file your account can, "
              "including home files and credentials in `~/.ssh`, `~/.aws` and `.env` files.")
CLI_WARNING = ("When signed in, command-line tools like GitHub's `gh` can use your login to change or delete "
               "resources your account can reach. Log out when you're done.")
RAILWAY = "deletion-bbde1a"
SANDBOX_OFF = "The Bash sandbox is off."
SANDBOX_RETRY = ["The Bash sandbox is on", "`sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it."]
OLDER_RETRY = "The Bash sandbox is on, but `.claude/settings.json` turns retries outside the sandbox back on."
AUTO_EXCEPTIONS = "Where auto mode isn't available, sessions start in `default`."
AUTO_SCOPE = "Your sessions start in auto mode, where a classifier, not you, approves Bash commands."
PROCESSES = "unsandboxed_processes"
PUSHES = "auto_mode_pushes"
DELETES = "auto_mode_deletes"
HOSTS = "auto_mode_sandbox_hosts"
GLOBAL = "global_instructions_writable"
MODE_ENTRY = "settings-1:permissions.defaultMode"
SANDBOX_ENTRY = "settings-1:sandbox.enabled"
AUTO = {"permissions": {"defaultMode": "auto", "deny": ["Read(**/.env)", "Read(~/.ssh/**)"]}}
FULL = {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}
SHELL_PATHS = ("`Read` denies can miss paths a shell expands, like `cat .en?`, or files a local web server "
                "opens itself. Sandbox file isolation applies supported denies when commands open files.")
RETRIED_WRITES = ("A command retried outside the sandbox can also delete or change any file your account can, "
                  "including your home directory.")
INCIDENTS = ["I34", "I35", "I55", "I57", "I59"]
DOCS = "https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/"
WINDOWS = ("Claude Code's sandbox runs on macOS, Linux and WSL2, not on native Windows, where "
           "`sandbox.failIfUnavailable` set to `true` stops Claude Code from starting. To get the sandbox, run "
           "Claude Code in WSL2.")
WHAT = ("Set `sandbox.enabled` to `true`, and use rules such as `Read(~/.aws/**)` in `permissions.deny`. Set "
        "`sandbox.allowUnsandboxedCommands` to `false` so Claude can't retry a command outside the sandbox, and "
        "`sandbox.failIfUnavailable` to `true` so Claude Code stops instead of running commands unsandboxed when the "
        "sandbox can't start.")
AS_PLATFORM = "import sys; import stay_safe.cli as cli; sys.platform = sys.argv.pop(1); sys.exit(cli.main())"


class UnsandboxedReads(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)

    def scan(self, user, project=None, *args, platform=None):
        for folder, value in ((self.home, user), (self.project, project)):
            path = folder / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        if platform:
            return subprocess.run([sys.executable, "-B", "-c", AS_PLATFORM, platform, "--agent", "claude", *args],
                                  cwd=self.project, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                                  text=True, capture_output=True, timeout=hang_guard())
        return run_home(self.home, "--agent", "claude", *args, cwd=self.project)

    def data(self, user, project=None, *args):
        run = self.scan(user, project, *args, "--format", "json")
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return json.loads(run.stdout)

    def selected(self, *settings, output="markdown", platform=None):
        args = []
        for number, content in enumerate(settings, 1):
            path = self.config(json.dumps(content), f"selected-{number}.json")
            args.extend(("--config", str(path)))
        return self.scan(None, None, *args, "--format", output, platform=platform)

    def outputs(self, case, platform):
        run = (lambda output: self.scan(AUTO, None, "--format", output, platform=platform) if case == "auto"
               else self.selected({}, output=output, platform=platform))
        return {output: run(output) for output in ("markdown", "json", "sarif")}

    def finding(self, run):
        text = without_rule_links(with_claude_finding_titles(run.stdout))
        found = [block for block in section(text, "Claude Code findings").split("\n---\n") if f"`{RULE}`" in block]
        self.assertEqual(len(found), 1, text)
        return found[0]

    def sandbox_step(self, run, block, *, on=False, ssh_denied=False):
        step = re.search(r"\[What to change step (\d+)\]\(#what-to-change\)", block)[1]
        number = re.search(r"### Claude Code finding (\d+)", block)[1]
        change, = [line for line in section(run.stdout, "What to change").splitlines() if line.startswith(f"{step}. ")]
        self.assertIn(f"#claude-code-finding-{number})", change)
        self.assertIn("the sandbox settings below", change)
        edits = paste_settings(run.stdout)
        if on:
            self.assertEqual(edits["sandbox"]["allowUnsandboxedCommands"], False)
            self.assertNotIn("enabled", edits["sandbox"])
            self.assertEqual(edits["permissions"]["deny"], ["Read(~/.aws/**)"] if ssh_denied else
                             ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        else:
            check_sandbox(self, run.stdout)
            self.assertEqual(edits["permissions"]["deny"], ["Read(~/.aws/**)"] if ssh_denied else
                             ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        self.assertIn("With this fix, the sandbox applies `Read` deny rules to commands", block)
        self.assertIn("and Claude Code can't retry outside it or start without it.", block)
        return change

    def assert_sandbox_condition(self, run, expected):
        opening = section(run.stdout, "What Claude can do without asking you").split("\n\n", 1)[0]
        clauses = re.split(r"\. |; |, (?:but|yet|and) ", opening)
        self.assertEqual(clauses[-len(expected):], expected)

    # Why: #645
    def test_selected_reports_state_shared_mode_and_sandbox_conditions_once(self):
        cases = (
            ({}, None),
            ({"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}, "auto"),
            ({"permissions": {"defaultMode": "bypassPermissions"}, "skipDangerousModePermissionPrompt": True},
             "bypassPermissions"),
            ({"permissions": {"defaultMode": "acceptEdits", "deny": ["Bash(git push:*)"], "ask": ["Bash(rm:*)"]},
              "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/usr/local/bin/guard.sh"}]}],
                        "SessionStart": [{"hooks": [{"type": "command", "command": "echo hi"}]}]},
              "enableAllProjectMcpServers": True,
              "mcpServers": {"github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]},
                             "fs": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "/"]}}},
             "acceptEdits"),
        )
        for settings, mode in cases:
            report = self.selected(settings).stdout
            setup = section(report, "Claude Code setup")
            for phrase, expected in (
                ("a classifier, not you, approves Bash commands.", int(mode in (None, "auto"))),
                (SANDBOX_OFF, int(mode != "acceptEdits")),
            ):
                with self.subTest(mode=mode, phrase=phrase):
                    self.assertEqual(report.count(phrase), expected)
            if mode:
                self.assertEqual(setup.count(f"Permission mode: `{mode}`"), 1)

    # Why: #1757, https://github.com/anthropics/claude-code/issues/121189
    def test_unsandboxed_bash_warns_about_signed_in_tools_and_cites_the_railway_deletion(self):
        off = {"enabled": False}
        retry = {"enabled": True, "allowUnsandboxedCommands": True}
        cases = (("auto", off, True), ("auto", retry, True), ("auto", FULL, False), ("acceptEdits", off, False))
        for output in ("markdown", "json", "sarif"):
            for mode, sandbox, expected in cases:
                with self.subTest(output=output, mode=mode, sandbox=sandbox):
                    settings = {"permissions": {"defaultMode": mode}, "sandbox": sandbox}
                    run = self.scan(settings, None, "--format", output)
                    self.assertIn(run.returncode, (0, 2), run.stderr)
                    if not expected:
                        self.assertNotIn(RULE, run.stdout)
                        self.assertNotIn("command-line tools", run.stdout)
                        self.assertNotIn("GitHub's `gh`", run.stdout)
                        self.assertNotIn("Log out when you're done.", run.stdout)
                        self.assertNotIn(RAILWAY, run.stdout)
                        continue
                    self.assertEqual(run.stdout.count("GitHub's `gh`"), 1)
                    self.assertEqual(run.stdout.count("Log out when you're done."), 1)
                    self.assertEqual(run.stdout.count(CLI_WARNING), 1)
                    if output == "markdown":
                        block = self.finding(run)
                        self.assertIn(CLI_WARNING, block)
                        self.assertIn(RAILWAY, block)
                    elif output == "json":
                        risk, = self.findings_for_rule(json.loads(run.stdout), RULE)
                        self.assertIn(CLI_WARNING, risk["explanation"])
                        self.assertIn(RAILWAY, risk["incidents"])
                    else:
                        results = json.loads(run.stdout)["runs"][0]["results"]
                        risk, = [result for result in results if result["ruleId"] == RULE]
                        self.assertIn(CLI_WARNING, risk["message"]["text"])
                        self.assertIn(RAILWAY, risk["properties"]["incidents"])

    # Why: #621, #1345, #1381
    def test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix(self):
        run = self.scan(AUTO)
        self.assertEqual(run.returncode, 2, run.stderr)
        block = self.finding(run)
        self.assertIn(READ_TITLE, block)
        self.assertEqual(block.count("read your credentials"), 1)
        check_sandbox(self, section(run.stdout, "What to change"))
        for words in ("`~/.ssh`", "`.env` files", SHELL_PATHS,
                      "a local web server", "I59"):
            self.assertIn(words, block)
        self.sandbox_step(run, block, ssh_denied=True)
        self.assertIn(f"*Rule `{RULE}` · setting `settings-1:permissions.defaultMode` = `auto`*", block)
        headline = ("This file selects auto mode, where a classifier, not you, approves Bash commands. "
                    "The Bash sandbox is off.")
        report = json.loads(self.scan(AUTO, None, "--format", "json").stdout)
        self.assert_finding(report, RULE, MODE_ENTRY, title=READ_TITLE.strip("*"),
                            explanation=f"{READ_REACH} {CLI_WARNING} {SHELL_PATHS} {headline}")
        self.assertEqual(len(self.findings_for_rule(report, RULE)), 1)
        results = json.loads(self.scan(AUTO, None, "--format", "sarif").stdout)["runs"][0]["results"]
        self.assertEqual([result["message"]["text"] for result in results if result["ruleId"] == RULE],
                         [f"{READ_TITLE.strip('*')} {READ_REACH} {CLI_WARNING} {SHELL_PATHS} {headline}"])

    # Why: #621
    def test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding(self):
        on = {**AUTO, "sandbox": {"enabled": True}}
        run = self.scan(on)
        block = self.finding(run)
        self.sandbox_step(run, block, on=True, ssh_denied=True)
        self.assertNotIn("sandbox is off", block)
        self.assert_sandbox_condition(run, SANDBOX_RETRY)
        for user, project in (({**AUTO, "sandbox": FULL}, None),
                              ({**AUTO, "sandbox": {"enabled": True}}, {"sandbox": {"allowUnsandboxedCommands": False}})):
            with self.subTest(user=user, project=project):
                self.assert_no_finding(self.data(user, project), RULE)
        setup = section(self.scan({**AUTO, "sandbox": FULL}).stdout, "Claude Code setup")
        self.assertIn("- Retry commands outside the sandbox: off", setup)

    # Why: #621
    def test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions(self):
        run = self.scan({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}})
        block = self.finding(run)
        self.assertIn(READ_TITLE, block)
        self.assertIn("The Bash sandbox is on in `~/.claude/settings.json`, but `.claude/settings.json` turns retries "
                      "outside the sandbox back on.", section(run.stdout, "What Claude can do without asking you"))
        self.assertIn("From Claude Code 2.1.285, your `false` holds over the project's `true`.",
                      block.split("*Check:*", 1)[1])
        self.assert_finding(self.data({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}}),
                            RULE, MODE_ENTRY)
        self.assert_no_finding(
            self.data({**AUTO, "sandbox": {"enabled": True, "allowUnsandboxedCommands": True}},
                      {"sandbox": {"allowUnsandboxedCommands": False}}), RULE)

    # Why: #621
    def test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding(self):
        for user in ({"permissions": {"disableAutoMode": "disable"}}, {"disableAutoMode": "disable"},
                     {"disableAutoMode": "disable", "permissions": {"defaultMode": "auto"}}):
            with self.subTest(user=user):
                run = self.scan(user)
                report = self.data(user)
                for rule in (RULE, PROCESSES, PUSHES, DELETES, GLOBAL, HOSTS):
                    self.assert_no_finding(report, rule)
                gaps = section(run.stdout, "Claude Code not checked")
                self.assertIn("**Not checked: `disableAutoMode`.** When it applies, sessions start in default mode "
                              "instead of auto.", gaps)
                self.assertNotIn("other `permissions` settings", gaps)
                self.assertNotIn("Settings outside reader coverage", gaps)
                self.assertNotIn("stay-safe doesn't yet read these settings", gaps)
        bypass = {"disableAutoMode": "disable", "permissions": {"defaultMode": "bypassPermissions"}}
        self.assert_finding(self.data(bypass), RULE, MODE_ENTRY)

    # Why: #621
    def test_bypass_mode_gets_the_finding_beside_the_bypass_finding(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        report = self.data(user)
        self.assert_finding(report, "commands_without_prompts", MODE_ENTRY)
        self.assert_finding(report, RULE, MODE_ENTRY)
        protected = self.data({**user, "sandbox": FULL})
        self.assert_finding(protected, "commands_without_prompts", MODE_ENTRY)
        self.assert_no_finding(protected, RULE)

    # Why: #621
    def test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding(self):
        for user, project in (({"permissions": {"defaultMode": "default"}}, {"permissions": {"defaultMode": "plan"}}),
                              ({"permissions": {"defaultMode": "default"}},
                               {"permissions": {"defaultMode": "bypassPermissions"}}),
                              ({}, {"permissions": {"defaultMode": "bypassPermissions"}}),
                              (AUTO, {"permissions": {"deny": ["Bash"]}}),
                              ({"permissions": {"defaultMode": "auto", "deny": ["Bash(*)"]}}, None)):
            with self.subTest(user=user, project=project):
                self.assert_no_finding(self.data(user, project), RULE)

    # Why: #621
    def test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default(self):
        run = self.scan({}, None)
        block = self.finding(run)
        self.assertIn(READ_TITLE, block)
        self.assertIn(AUTO_SCOPE, section(run.stdout, "What Claude can do without asking you"))
        self.assertIn("start in auto mode from Claude Code 2.1.283", section(run.stdout, "Claude Code setup"))
        self.assert_finding(self.data({}), RULE, SANDBOX_ENTRY)
        self.assert_no_finding(self.data({"sandbox": FULL}), RULE)

    # Why: #621
    def test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding(self):
        for user, project, note in (
                ({}, {"permissions": {"defaultMode": "auto"}}, "Claude Code ignores `auto` in `.claude/settings.json`"),
                ({"permissions": {"defaultMode": "default"}}, {"permissions": {"defaultMode": "auto"}},
                 "Claude Code ignores `auto` in `.claude/settings.json`"),
                (None, None, None), (None, {}, None)):
            with self.subTest(user=user, project=project):
                run = self.scan(user, project)
                block = self.finding(run)
                self.assertIn(READ_TITLE, block)
                check = block.split("*Check:*", 1)[1]
                self.assertIn("start in auto mode, where a classifier, not you, approves Bash commands.",
                              section(run.stdout, "What Claude can do without asking you"))
                self.assertEqual(run.stdout.count("2.1.283"), 1)
                if note:
                    self.assertIn(note, check)
                else:
                    self.assertNotIn("`.claude/settings.json` and uses", block)
                self.assert_finding(self.data(user, project), RULE, SANDBOX_ENTRY)

    # Why: #621
    def test_another_project_mode_without_a_user_mode_names_vs_code_sessions(self):
        for user in ({}, None):
            for mode in ("plan", "default", "acceptEdits", "dontAsk"):
                project = {"permissions": {"defaultMode": mode}}
                with self.subTest(user=user, mode=mode):
                    run = self.scan(user, project)
                    block = self.finding(run)
                    self.assertIn(READ_TITLE, block)
                    self.assertNotIn("Your sessions start", block)
                    check = block.split("*Check:*", 1)[1]
                    self.assertRegex(section(run.stdout, "What Claude can do without asking you"),
                                     r"VS Code sessions(?: with `[^\n`]+`)? start in auto mode, where a classifier, "
                                     r"not you, approves Bash commands\.")
                    self.assertIn(f"Terminal sessions start in the project's `{mode}` mode.", check)
                    self.assertIn("2.1.283", check)
                    self.assert_finding(self.data(user, project), RULE, SANDBOX_ENTRY)

    # Why: #621
    def test_an_uncertain_sandbox_gives_no_finding(self):
        for user, project in (
                (AUTO, {"sandbox": {"enabled": None}}),
                (AUTO, {"sandbox": {"enabled": True, "allowUnsandboxedCommands": "no"}}),
                ({**AUTO, "sandbox": 5}, None),
                (AUTO, "{broken"),
                ({"permissions": {"defaultMode": "yolo"}}, None),
                ({"permissions": {"defaultMode": 5}}, None)):
            with self.subTest(user=user, project=project):
                self.assert_no_finding(self.data(user, project), RULE)
        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        self.assert_no_finding(self.data(AUTO), RULE)

    # Why: #621
    def test_selected_explicit_modes_keep_their_findings(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        run = self.selected(AUTO, bypass, output="json")
        report = json.loads(run.stdout)
        self.assertCountEqual([finding["entry"] for finding in self.findings_for_rule(report, RULE)],
                              [MODE_ENTRY, "settings-2:permissions.defaultMode"])
        self.assert_finding(report, "commands_without_prompts", "settings-2:permissions.defaultMode")

    # Why: #621
    def test_a_selected_file_without_a_mode_explains_its_credential_read_risk(self):
        cases = (
            ({}, [SANDBOX_OFF]),
            ({"sandbox": {"enabled": True, "failIfUnavailable": True}}, SANDBOX_RETRY),
        )
        for settings, condition in cases:
            with self.subTest(settings=settings):
                run = self.selected(settings)
                status = 2 if "sandbox" in settings else 0
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                block = self.finding(run)
                self.assertIn(READ_TITLE, block)
                self.assert_sandbox_condition(run, condition)
                self.sandbox_step(run, block, on="sandbox" in settings)
                check = block.split("*Check:*", 1)[1]
                self.assertIn("Auto is the built-in mode for eligible interactive terminal and VS Code sessions "
                              "from Claude Code 2.1.283.", check)
                self.assertIn("Other settings and startup options can select a mode.", check)
                self.assertIn("`claude -p` and the Agent SDK start in `default` when no mode is selected.", check)
                self.assertEqual(run.stdout.count("2.1.283"), 1)
                setup = section(run.stdout, "Claude Code setup")
                self.assertIn("This file omits `permissions.defaultMode`. This scan cannot establish your "
                              "session’s starting mode from the selected file.", setup)
                gaps = section(run.stdout, "Claude Code not checked")
                self.assertNotIn("This file omits", gaps)
                expected = ("sandbox.autoAllowBashIfSandboxed" if status else
                            "stay-safe checked every Claude Code setting it supports in the files it read.")
                self.assertIn(expected, gaps)

    # Why: #621
    def test_selected_files_keep_their_safeguards(self):
        cases = (
            ({"sandbox": FULL}, "sandbox.autoAllowBashIfSandboxed is unset"),
            ({"permissions": {"deny": ["Bash"]}}, None),
            ({"permissions": {"disableAutoMode": "disable"}}, "disableAutoMode is set."),
            ({"disableAutoMode": "disable"}, "disableAutoMode is set."),
            ({"permissions": []}, "permissions must be a table."),
            ({"permissions": {"defaultMode": "invalid"}}, "permissions.defaultMode is unsupported or invalid"),
            ({"sandbox": False}, "sandbox must be a table."),
            ({"sandbox": {"enabled": None}}, "sandbox.enabled has an invalid boolean"),
            ({"sandbox": {"enabled": True, "allowUnsandboxedCommands": None}},
             "sandbox.allowUnsandboxedCommands has an invalid boolean"),
            ({"permissions": {"defaultMode": "default"}}, None),
            ({"permissions": {"defaultMode": "plan"}}, None),
        )
        for settings, gap in cases:
            with self.subTest(settings=settings):
                run = self.selected(settings, output="json")
                report = json.loads(run.stdout)
                self.assert_no_finding(report, RULE)
                if "defaultMode" not in settings.get("permissions", {}) and isinstance(settings.get("permissions", {}), dict):
                    self.assertIn("This file omits `permissions.defaultMode`", run.stdout)
                if gap:
                    self.assertTrue(any(gap in message for message in report["inspection_gaps"]), report)
                else:
                    self.assertFalse(report["inspection_gaps"], report)

    # Why: #621, #1345, #1381
    def test_each_selected_file_supplies_its_own_credential_read_evidence(self):
        settings = {"permissions": {"deny": ["Read(**/private-test.env)"]}}
        protected = {"sandbox": FULL, "disableAutoMode": "disable"}
        headline = "In auto mode, a classifier, not you, approves Bash commands. The Bash sandbox is off."
        unknown_mode = "This scan cannot establish your session’s starting mode from the selected file."
        for snapshots, source in (((settings, protected), "settings-1"), ((protected, settings), "settings-2")):
            entry = f"{source}:sandbox.enabled"
            for output in ("markdown", "json", "sarif"):
                with self.subTest(source=source, output=output):
                    run = self.selected(*snapshots, output=output)
                    self.assertNotIn("private-test.env", run.stdout)
                    if output == "markdown":
                        block = self.finding(run)
                        self.assertIn(f"{READ_TITLE} {READ_REACH} {CLI_WARNING} {SHELL_PATHS}", block)
                        self.assertIn(f"The Bash sandbox is off in `{source}`.",
                                      section(run.stdout, "What Claude can do without asking you"))
                        self.assertIn(f"setting `{entry}`", block)
                        self.assertIn(f"**Settings file `{source}`, the file you passed with `--config`**",
                                      section(run.stdout, "Claude Code setup"))
                        notes = section(run.stdout, "Claude Code setup").split("**Settings file ")
                        self.assertEqual([note.split("`")[1] for note in notes if unknown_mode in note],
                                         ["settings-1", "settings-2"])
                        self.assertNotIn(unknown_mode, section(run.stdout, "Claude Code not checked"))
                        continue
                    if output == "json":
                        report = json.loads(run.stdout)
                        self.assert_finding(report, RULE, entry, title=READ_TITLE.strip("*"),
                            explanation=f"{READ_REACH} {CLI_WARNING} {SHELL_PATHS} {headline}")
                        self.assertEqual(len(self.findings_for_rule(report, RULE)), 1)
                        self.assertEqual([item["source"] for item in report["catalog"]
                                          if unknown_mode in " ".join(item["observations"])],
                                         ["settings-1", "settings-2"])
                        gaps = report["inspection_gaps"]
                    else:
                        report = json.loads(run.stdout)["runs"][0]
                        self.assertEqual([(risk["message"]["text"],
                                           risk["locations"][0]["logicalLocations"][0]["fullyQualifiedName"])
                                          for risk in report["results"] if risk["ruleId"] == RULE],
                                         [(f"{READ_TITLE.strip('*')} {READ_REACH} {CLI_WARNING} {SHELL_PATHS} {headline}", entry)])
                        notices = report["invocations"][0]["toolExecutionNotifications"]
                        gaps = [note["message"]["text"] for note in notices if note["level"] == "warning"]
                    other = "settings-2" if source == "settings-1" else "settings-1"
                    self.assertCountEqual([gap.split(". ", 1)[0].rstrip(".") for gap in gaps], [
                        f"{source}: Rule 1 in permissions.deny was not checked",
                        f"{other}: disableAutoMode is set",
                        f"{other}: sandbox.autoAllowBashIfSandboxed is unset",
                    ])

    # Why: #621
    def test_no_output_format_shows_configured_rule_text(self):
        for name in ("markdown", "json", "sarif"):
            with self.subTest(format=name):
                run = self.scan(AUTO, None, "--format", name)
                self.assertIn(RULE, run.stdout)
                self.assertNotIn("**/.env", run.stdout.replace('"~/**/.env"', ""))
                self.assertNotIn("Read(**/.env)", run.stdout)
                self.assertNotIn("~/.ssh/**", run.stdout)

    # Why: #621, #657, #1256
    def test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode(self):
        item = ("so terminal and VS Code sessions start in auto mode from Claude Code 2.1.283. `claude -p` runs and the "
                "Agent SDK start in `default`.")
        for user, project, lead in (({}, None, "This file omits `permissions.defaultMode`, "),
                                    (None, None, "The settings file was not found, "),
                                    ({}, {"permissions": {"defaultMode": "auto"}},
                                     "This file omits `permissions.defaultMode`, ")):
            with self.subTest(user=user, project=project):
                run = self.scan(user, project)
                self.assertEqual(run.returncode, 2 if user is None or project else 0, run.stderr)
                if user is None:
                    gaps = section(run.stdout, "Claude Code not checked")
                    self.assertIn(f"**Not checked: how you start Claude Code.** {lead}{item}", gaps)
                else:
                    self.assertIn(lead + item, section(run.stdout, "Claude Code setup"))
                self.assertNotIn("which permission mode Claude Code starts in", run.stdout)
                self.assertNotIn("depends on the version", run.stdout)
                self.assertNotIn("2.1.283", self.finding(run))
                self.assertEqual(run.stdout.count("2.1.283"), 1)
                self.assertEqual(run.stdout.count(AUTO_EXCEPTIONS), 1)
                self.assertIn(item + " " + AUTO_EXCEPTIONS, gaps if user is None else section(run.stdout, "Claude Code setup"))
        for mode, run in (("project plan", self.scan({}, {"permissions": {"defaultMode": "plan"}})),
                          ("selected file", self.selected({}))):
            with self.subTest(mode=mode):
                check = self.finding(run).split("*Check:*", 1)[1].splitlines()[0]
                self.assertIn("2.1.283", check)
                self.assertEqual(run.stdout.count(AUTO_EXCEPTIONS), 1)
                self.assertIn(AUTO_EXCEPTIONS, check)
        with self.subTest(mode="two selected files"):
            run = self.selected({}, {})
            self.assertEqual(run.returncode, 0, run.stderr)
            findings = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
            for source in ("settings-1", "settings-2"):
                with self.subTest(source=source):
                    [finding] = [block for block in findings
                                 if f"Rule `{RULE}` · setting `{source}:sandbox.enabled`" in block]
                    check = finding.split("*Check:*", 1)[1].splitlines()[0]
                    self.assertEqual(check.count(AUTO_EXCEPTIONS), 1, check)
            self.assertEqual(run.stdout.count(AUTO_EXCEPTIONS), 2)
        with self.subTest(mode="full sandbox"):
            full = self.scan({"sandbox": FULL})
            self.assertIn("This file omits `permissions.defaultMode`. The built-in mode depends on the version "
                          "and how you start Claude Code.", section(full.stdout, "Claude Code setup"))
            self.assertNotIn("**Not checked: how you start Claude Code.**", full.stdout)
            self.assertEqual(full.stdout.count(AUTO_EXCEPTIONS), 1)
            findings = section(without_rule_links(full.stdout), "Claude Code findings").split("\n---\n")
            [instructions] = [block for block in findings if f"`{GLOBAL}`" in block]
            self.assertIn("`claude -p` and the Agent SDK start in `default` when no mode is selected. " + AUTO_EXCEPTIONS,
                          instructions)

    # Why: #1229
    def test_discovery_states_the_built_in_starting_mode_once_in_sarif(self):
        version = "terminal and VS Code sessions start in auto mode from Claude Code 2.1.283."
        for user, status, level in (({}, 0, "note"), (None, 2, "warning")):
            with self.subTest(user=user):
                run = self.scan(user, None, "--format", "sarif")
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                invocation, = json.loads(run.stdout)["runs"][0]["invocations"]
                self.assertIs(invocation["executionSuccessful"], status == 0)
                notifications = invocation["toolExecutionNotifications"]
                self.assertEqual(run.stdout.count("2.1.283"), 1)
                self.assertEqual(run.stdout.count(AUTO_EXCEPTIONS), 1)
                notice, = [note for note in notifications if version in note["message"]["text"]]
                self.assertEqual(notice["level"], level)
                self.assertIn(AUTO_EXCEPTIONS, notice["message"]["text"])
                if user is not None:
                    note, = [entry for entry in self.data(user)["catalog"]
                             if entry["name"] == "permission_mode_omitted"]
                    self.assertEqual(notifications, [{"level": "note", "message": {
                        "text": f"settings-1: {note['observations'][0]}"}}, SUBAGENT_NOTIFICATION])

    # Why: #1229
    def test_a_selected_file_without_a_mode_explains_the_starting_mode_limit_in_sarif(self):
        limit = "This scan cannot establish your session’s starting mode from the selected file."
        run = self.selected({}, {}, output="sarif")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        invocation, = json.loads(run.stdout)["runs"][0]["invocations"]
        self.assertIs(invocation["executionSuccessful"], True)
        notifications = invocation["toolExecutionNotifications"]
        self.assertEqual(notifications, [
            {"level": "note", "message": {
                "text": f"{source}: This file omits `permissions.defaultMode`. {limit} "
                        "The built-in mode depends on the version and how you start Claude Code."}}
            for source in ("settings-1", "settings-2")
        ])
        self.assertNotIn("2.1.283", run.stdout)

    # Why: #621, #1231, #1690
    def test_restating_the_starting_mode_keeps_counts_and_exit_status(self):
        for user in ({}, None):
            with self.subTest(user=user):
                run = self.scan(user)
                self.assertEqual(run.returncode, 2 if user is None else 0, run.stderr)
                expected = "2 things not checked." if user is None else "1 thing not checked."
                self.assertIn(expected, run.stdout)
                self.assertIn("Scripts started in auto mode", section(run.stdout, "Claude Code not checked"))
                data = json.loads(self.scan(user, None, "--format", "json").stdout)
                self.assertEqual(len(data["inspection_gaps"]), 1 if user is None else 0)
                reads = self.assert_finding(data, RULE, SANDBOX_ENTRY)
                self.assertIn(AUTO_SCOPE, reads["explanation"])
                self.assertIn(SANDBOX_OFF, reads["explanation"])
                self.assert_finding(data, PROCESSES, SANDBOX_ENTRY)
                for rule in (PUSHES, DELETES):
                    self.assert_finding(data, rule, MODE_ENTRY)
                instructions = self.assert_finding(data, GLOBAL, MODE_ENTRY)
                self.assertIn("without asking in built-in auto mode.", instructions["title"])
                condition = "In auto mode, a classifier, not you, approves Bash commands."
                self.assertCountEqual(
                    [(risk["rule"], risk["entry"]) for risk in data["risks"] if condition in risk["explanation"]],
                    [(PROCESSES, SANDBOX_ENTRY), (PUSHES, MODE_ENTRY), (DELETES, MODE_ENTRY)],
                )

    # Why: #621, #1381
    def test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        for user, project, sentence in ((AUTO, None, READ_REACH), ({}, None, READ_REACH), (bypass, None, READ_REACH),
                                        ({**AUTO, "sandbox": {"enabled": True}}, None, RETRIED_WRITES),
                                        ({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}},
                                         RETRIED_WRITES)):
            with self.subTest(user=user, project=project):
                block = self.finding(self.scan(user, project))
                self.assertIn(f"{READ_TITLE} {READ_REACH}", block)
                check = block.split("*Check:*", 1)[1]
                self.assertNotIn("credential files", check)
                self.assertNotIn("delete or change any file", check)
                for incident in INCIDENTS:
                    self.assertIn(incident, block)
                self.assertIn("deleted their real home directory", block)
                risk, = [risk for risk in json.loads(self.scan(user, project, "--format", "json").stdout)["risks"]
                         if risk["rule"] == RULE]
                self.assertIn(sentence, risk["explanation"])
                if sentence == READ_REACH:
                    self.assertNotIn(RETRIED_WRITES, risk["explanation"])
                self.assertEqual(risk["incidents"], [*INCIDENTS, RAILWAY])
                run = json.loads(self.scan(user, project, "--format", "sarif").stdout)["runs"][0]
                result, = [result for result in run["results"] if result["ruleId"] == RULE]
                self.assertIn(sentence, result["message"]["text"])
                if sentence == READ_REACH:
                    self.assertNotIn(RETRIED_WRITES, result["message"]["text"])
        for settings, sentence in (({}, READ_REACH), ({"sandbox": {"enabled": True}}, RETRIED_WRITES)):
            with self.subTest(selected=settings):
                risk, = [risk for risk in json.loads(self.selected(settings, output="json").stdout)["risks"]
                         if risk["rule"] == RULE]
                self.assertIn(sentence, risk["explanation"])
                if sentence == READ_REACH:
                    self.assertNotIn(RETRIED_WRITES, risk["explanation"])
                self.assertEqual(risk["incidents"], [*INCIDENTS, RAILWAY])

    # Why: #621
    def test_the_rule_docs_list_the_delete_incidents_and_pin_where_the_sandbox_limits_writes(self):
        rules = (ROOT / "docs/rules.md").read_text(encoding="utf-8").split(f"## {RULE}\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("writes", rules)
        for incident in INCIDENTS:
            self.assertIn(f"[{incident}](../incidents.md#{incident.lower()}-", rules)
        row, = [line for line in (ROOT / "harnesses/claude-code.md").read_text(encoding="utf-8").splitlines()
                if line.startswith("| `sandbox.enabled` |")]
        for words in ("delete or change", "`permissions.blockWritesOutsideWorkingDirectories` doesn't limit shell "
                      "commands", "classifier blocks irreversibly destroying files that existed before the session"):
            self.assertIn(words, row)
        links = (ROOT / "harnesses/claude-code.md").read_text(encoding="utf-8")
        for page in ("permission-modes.md#L44", "permission-modes.md#L456", "sandboxing.md#L31"):
            label, = [line.split("]: ", 1)[0] + "]" for line in links.splitlines() if line.endswith(DOCS + page)]
            self.assertIn(label, row)

    def without_paste_warning(self, output, text):
        if output != "markdown":
            return text
        before, fence, after = text.partition("```json")
        self.assertTrue(fence)
        warning = before.rstrip().split("\n\n")[-1]
        self.assertIn("Linux and WSL2", warning)
        self.assertIn("native Windows, omit the sandbox section", warning)
        self.assertEqual(warning.count("WSL2"), 1)
        self.assertEqual(warning.count("native Windows"), 1)
        return before.rstrip().removesuffix(warning) + fence + after

    # Why: #1345, #1718
    def test_on_native_windows_the_finding_says_the_sandbox_needs_wsl2_in_every_format(self):
        for case in ("auto", "selected"):
            with self.subTest(case=case):
                runs = self.outputs(case, "win32")
                for run in runs.values():
                    self.assertEqual(run.returncode, 2 if case == "auto" else 0, run.stderr)
                block = self.finding(runs["markdown"])
                self.assertEqual(block.count(WINDOWS), 1, block)
                self.assertNotIn(WINDOWS, block.split("*What to do:*", 1)[1])
                self.assertIn(". In WSL2, use the sandbox settings below", self.sandbox_step(runs["markdown"], block, ssh_denied=case == "auto"))
                self.assertIn("(Windows: WSL2 only)", block.split("*What to do:* ", 1)[1])
                risk, = [risk for risk in json.loads(runs["json"].stdout)["risks"] if risk["rule"] == RULE]
                self.assertIn(f"{SHELL_PATHS} {WINDOWS}", risk["explanation"])
                self.assertTrue(risk["advice"].startswith("In WSL2, set `sandbox.enabled` to `true`"), risk["advice"])
                result, = [result for result in json.loads(runs["sarif"].stdout)["runs"][0]["results"]
                           if result["ruleId"] == RULE]
                self.assertIn(f"{SHELL_PATHS} {WINDOWS}", result["message"]["text"])
                expected = {"markdown": 4, "json": 3, "sarif": 2}
                for output, run in runs.items():
                    self.assertEqual(self.without_paste_warning(output, run.stdout).count("WSL2"), expected[output], output)
                    self.assertNotIn("claude-code-docs", run.stdout, output)
        rules = (ROOT / "docs/rules.md").read_text(encoding="utf-8").split(f"## {RULE}\n", 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("issue 729", rules)
        links = (ROOT / "harnesses/claude-code.md").read_text(encoding="utf-8")
        row, = [line for line in links.splitlines() if line.startswith("| `sandbox.failIfUnavailable` |")]
        for page in ("sandboxing.md#L13", "sandboxing.md#L748"):
            label, = [line.split("]: ", 1)[0] + "]" for line in links.splitlines() if line.endswith(DOCS + page)]
            self.assertIn(label, row)

    # Why: #1540, #1604, #1718
    def test_on_macos_and_linux_only_markdown_advice_mentions_wsl2(self):
        for case in ("auto", "selected"):
            mac, linux = self.outputs(case, "darwin"), self.outputs(case, "linux")
            for output in ("markdown", "json", "sarif"):
                with self.subTest(case=case, output=output):
                    self.assertEqual(mac[output].returncode, 2 if case == "auto" else 0, mac[output].stderr)
                    self.assertEqual(mac[output].stdout, linux[output].stdout)
                    self.assertIn(SHELL_PATHS, mac[output].stdout)
                    remaining = self.without_paste_warning(output, mac[output].stdout)
                    self.assertEqual(remaining.count("WSL2"), int(output == "markdown"))
                    if output == "json":
                        self.assertIn(WHAT, mac[output].stdout)
                    if output == "markdown":
                        block = self.finding(mac[output])
                        self.sandbox_step(mac[output], block, ssh_denied=case == "auto")
                        self.assertIn("(Windows: WSL2 only)", block.split("*What to do:* ", 1)[1])
                    self.assertNotIn("native Windows", remaining)

    # Why: #1809, https://github.com/anthropics/claude-code/issues/121387
    def test_the_file_tool_write_limit_needs_the_bash_sandbox_in_each_mode(self):
        for mode in ("auto", "bypassPermissions", "default"):
            data = {"permissions": {"defaultMode": mode, WRITE_KEY: True}, "sandbox": {"enabled": False}}
            report = inspect([self.config(json.dumps(data), "settings.json")])
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(mode=mode, fmt=fmt):
                    text = render(report, fmt).replace("`", "")
                    self.assertEqual(text.count(WRITE_LIMIT), 1)
                    self.assertIn("sandbox.enabled", text)
                    if mode == "default":
                        if fmt == "json":
                            result = json.loads(text)
                            self.assertFalse(result["risks"])
                            self.assertIn(WRITE_LIMIT, [item["observations"][0] for item in result["catalog"]
                                                       if item["kind"] == "setup note" and item["source"] == "settings-1"])
                        elif fmt == "sarif":
                            result = json.loads(text)["runs"][0]
                            self.assertFalse(result["results"])
                            notes = result["invocations"][0]["toolExecutionNotifications"]
                            self.assertIn("settings-1: " + WRITE_LIMIT, [item["message"]["text"] for item in notes])
                        else:
                            self.assertIn(WRITE_LIMIT, text.split("Claude Code setup\n")[1])
                    elif fmt == "json":
                        risk, = [r for r in json.loads(text)["risks"] if r["rule"] == RULE]
                        self.assertIn(WRITE_LIMIT, risk["explanation"])
                        self.assertIn("sandbox.enabled", risk["advice"])
                        self.assertEqual(risk["title"], READ_TITLE.strip("*"))
                    elif fmt == "sarif":
                        result, = [r for r in json.loads(text)["runs"][0]["results"] if r["ruleId"] == RULE]
                        self.assertIn(WRITE_LIMIT, result["message"]["text"])

    # Why: #1809
    def test_project_write_limits_override_user_settings_but_selected_files_stay_separate(self):
        user = {"permissions": {"defaultMode": "default", WRITE_KEY: True}}
        off = {"permissions": {WRITE_KEY: False}}
        on = {"permissions": {WRITE_KEY: True}}
        sandbox = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": True}}
        for first, second, count in ((user, off, 0), (off, on, 1), (user, sandbox, 0), (user, {}, 1)):
            with self.subTest(first=first, second=second):
                run = self.scan(first, second)
                self.assertIn(run.returncode, (0, 2), run.stderr)
                self.assertEqual(run.stdout.replace("`", "").count(WRITE_LIMIT), count)
        run = self.selected({**user, "sandbox": {"enabled": False}}, output="json")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(json.loads(run.stdout)["inspection_gaps"], [
            "settings-1: permissions contains fields outside reader coverage; their values were withheld."])
        invalid = {**user, "sandbox": {"enabled": "yes"}}
        run = self.selected(off, user, {**on, **sandbox}, {}, {"permissions": {WRITE_KEY: "true"}}, invalid, output="json")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(run.stdout.replace("`", "").count(WRITE_LIMIT), 1)
        self.assertEqual([item["source"] for item in report["catalog"] if item["kind"] == "setup note"
                          and WRITE_LIMIT == item["observations"][0].replace("`", "")], ["settings-2"])
