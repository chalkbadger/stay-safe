import json
import subprocess
import sys

from tests.support import with_claude_finding_titles
from tests.support import closing_line, ROOT, ConfigCase, run_home, section, without_rule_links, fixture_pythonpath

RULE = "unsandboxed_reads"
READ_TITLE = ("**Bash commands outside the sandbox can read, delete or change any file your account can, "
              "including your credential files.**")
READ_REACH = ("Bash commands' access extends to programs the commands start and covers files in your home directory as well as "
              "credentials in `~/.ssh`, `~/.aws` and `.env` files.")
SANDBOX_OFF = "The Bash sandbox is off."
SANDBOX_RETRY = ("The Bash sandbox is on, but `sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it.")
OLDER_RETRY = "The Bash sandbox is on, but `.claude/settings.json` turns retries outside the sandbox back on."
AUTO_SCOPE = "Your sessions start in auto mode, where a classifier, not you, approves Bash commands."
PROCESSES = "unsandboxed_processes"
PUSHES = "auto_mode_pushes"
DELETES = "auto_mode_deletes"
HOSTS = "auto_mode_sandbox_hosts"
GLOBAL = "global_instructions_writable"
USER_GLOBAL = (GLOBAL, "settings-1:permissions.defaultMode")
AUTO_RISKS = [(RULE, "settings-1:permissions.defaultMode"), (PROCESSES, "settings-1:permissions.defaultMode"),
              (PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode")]
BUILT_IN_RISKS = [(RULE, "settings-1:sandbox.enabled"), (PROCESSES, "settings-1:sandbox.enabled"),
                  (PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode")]
BUILT_IN_GLOBAL = (GLOBAL, "settings-1:sandbox.enabled")
AUTO = {"permissions": {"defaultMode": "auto", "deny": ["Read(**/.env)", "Read(~/.ssh/**)"]}}
FULL = {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}
SHELL_PATHS = ("`Read` deny rules cover file paths Claude Code can work out from a command's text. A path the shell "
               "builds, such as the glob in `cat .en?`, can get past them, and so can a program that opens files "
               "itself, such as a local web server. The sandbox applies these rules to the files commands open.")
WRITES = "These commands can also delete or change any file your account can, including your home directory."
RETRIED_WRITES = ("A command retried outside the sandbox can also delete or change any file your account can, "
                  "including your home directory.")
INCIDENTS = ["I34", "I35", "I55", "I57", "I59"]
DOCS = "https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/"
WINDOWS = ("Claude Code's sandbox runs on macOS, Linux and WSL2, not on native Windows, where "
           "`sandbox.failIfUnavailable` set to `true` stops Claude Code from starting. To get the sandbox, run "
           "Claude Code in WSL2.")
WHAT = ("Set `sandbox.enabled` to `true`, which also applies your `Read` deny rules to sandboxed commands. List "
        "credential paths, such as `~/.ssh`, in `sandbox.filesystem.denyRead`. Set "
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
                                  text=True, capture_output=True, timeout=10)
        return run_home(self.home, "--agent", "claude", *args, cwd=self.project)

    def risks(self, user, project=None, *args):
        run = self.scan(user, project, *args, "--format", "json")
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return [(risk["rule"], risk["entry"]) for risk in json.loads(run.stdout)["risks"]
                if risk["rule"] != "sandbox_fallback"]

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

    # Why: #621
    def test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix(self):
        run = self.scan(AUTO)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("5 findings,", run.stdout)
        block = self.finding(run)
        self.assertIn(READ_TITLE, block)
        self.assertEqual(block.count("credential files"), 1)
        self.assertIn("These settings leave the Bash sandbox off.", run.stdout.split("## Claude Code findings", 1)[0])
        for words in ("`~/.ssh`", "`.env` files", SHELL_PATHS,
                      "a local web server", "`sandbox.enabled` to `true`", "`sandbox.filesystem.denyRead`",
                      "`sandbox.allowUnsandboxedCommands` to `false`", "`sandbox.failIfUnavailable` to `true`", "I59"):
            self.assertIn(words, block)
        self.assertNotIn("commands such as `cat` that name a file", block)
        self.assertIn(f"*Rule `{RULE}` · setting `settings-1:permissions.defaultMode` = `auto`*", block)
        self.assertEqual(self.risks(AUTO), [*AUTO_RISKS, USER_GLOBAL])
        headline = ("This file selects auto mode, where a classifier, not you, approves Bash commands. The Bash sandbox "
                    "is off, so these commands and the programs they start can read any file your account can, "
                    f"including `~/.ssh`, `~/.aws` and `.env` files. {WRITES}")
        report = json.loads(self.scan(AUTO, None, "--format", "json").stdout)
        self.assertEqual([risk["explanation"] for risk in report["risks"] if risk["rule"] == RULE],
                         [f"{headline} {SHELL_PATHS}"])
        results = json.loads(self.scan(AUTO, None, "--format", "sarif").stdout)["runs"][0]["results"]
        self.assertEqual([result["message"]["text"] for result in results if result["ruleId"] == RULE],
                         [f"{headline} {SHELL_PATHS}"])

    # Why: #621
    def test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding(self):
        on = {**AUTO, "sandbox": {"enabled": True}}
        run = self.scan(on)
        block = self.finding(run)
        self.assertIn("`sandbox.allowUnsandboxedCommands` to `false`", block)
        self.assertNotIn("sandbox is off", block)
        self.assertIn(SANDBOX_RETRY, section(run.stdout, "What Claude can do without asking you"))
        for user, project in (({**AUTO, "sandbox": FULL}, None),
                              ({**AUTO, "sandbox": {"enabled": True}}, {"sandbox": {"allowUnsandboxedCommands": False}})):
            with self.subTest(user=user, project=project):
                self.assertEqual(self.risks(user, project), [(PUSHES, "settings-1:permissions.defaultMode"),
                                                             (DELETES, "settings-1:permissions.defaultMode"),
                                                             (HOSTS, "settings-1:permissions.defaultMode"),
                                                             USER_GLOBAL])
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
        self.assertEqual(self.risks({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}}),
                         [*AUTO_RISKS, (HOSTS, "settings-1:permissions.defaultMode"), USER_GLOBAL])
        self.assertEqual(self.risks({**AUTO, "sandbox": {"enabled": True, "allowUnsandboxedCommands": True}},
                                    {"sandbox": {"allowUnsandboxedCommands": False}}),
                         [(PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode"),
                          (HOSTS, "settings-1:permissions.defaultMode"), USER_GLOBAL])

    # Why: #621
    def test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding(self):
        for user in ({"permissions": {"disableAutoMode": "disable"}}, {"disableAutoMode": "disable"},
                     {"disableAutoMode": "disable", "permissions": {"defaultMode": "auto"}}):
            with self.subTest(user=user):
                run = self.scan(user)
                self.assertEqual(self.risks(user), [])
                gaps = section(run.stdout, "Claude Code not checked")
                self.assertIn("**Not checked: `disableAutoMode`.** When it applies, sessions start in default mode "
                              "instead of auto.", gaps)
                self.assertNotIn("other `permissions` settings", gaps)
                self.assertNotIn("Settings outside reader coverage", gaps)
                self.assertNotIn("stay-safe doesn't yet read these settings", gaps)
        bypass = {"disableAutoMode": "disable", "permissions": {"defaultMode": "bypassPermissions"}}
        self.assertIn((RULE, "settings-1:permissions.defaultMode"), self.risks(bypass))

    # Why: #621
    def test_bypass_mode_gets_the_finding_beside_the_bypass_finding(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        self.assertEqual(self.risks(user), [("commands_without_prompts", "settings-1:permissions.defaultMode"),
                                            (RULE, "settings-1:permissions.defaultMode"), USER_GLOBAL])
        self.assertEqual(self.risks({**user, "sandbox": FULL}),
                         [("commands_without_prompts", "settings-1:permissions.defaultMode"), USER_GLOBAL])

    # Why: #621
    def test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding(self):
        for user, project in (({"permissions": {"defaultMode": "default"}}, {"permissions": {"defaultMode": "plan"}}),
                              ({"permissions": {"defaultMode": "default"}},
                               {"permissions": {"defaultMode": "bypassPermissions"}}),
                              ({}, {"permissions": {"defaultMode": "bypassPermissions"}}),
                              (AUTO, {"permissions": {"deny": ["Bash"]}}),
                              ({"permissions": {"defaultMode": "auto", "deny": ["Bash(*)"]}}, None)):
            with self.subTest(user=user, project=project):
                self.assertNotIn(RULE, [rule for rule, _ in self.risks(user, project)])

    # Why: #621
    def test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default(self):
        run = self.scan({}, None)
        block = self.finding(run)
        self.assertIn(READ_TITLE, block)
        self.assertIn(AUTO_SCOPE, section(run.stdout, "What Claude can do without asking you"))
        self.assertIn("start in auto mode from Claude Code 2.1.283", section(run.stdout, "Claude Code setup"))
        self.assertEqual(self.risks({}), [*BUILT_IN_RISKS, BUILT_IN_GLOBAL])
        self.assertEqual(self.risks({"sandbox": FULL}),
                         [(PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode"),
                          (HOSTS, "settings-1:sandbox.enabled"),
                          BUILT_IN_GLOBAL])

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
                expected = [*BUILT_IN_RISKS, BUILT_IN_GLOBAL]
                if user == {"permissions": {"defaultMode": "default"}}:
                    expected = [*BUILT_IN_RISKS[:2], (PUSHES, "settings-1:sandbox.enabled"),
                                (DELETES, "settings-1:sandbox.enabled")]
                self.assertEqual(self.risks(user, project), expected)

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
                    self.assertEqual(self.risks(user, project), BUILT_IN_RISKS)

    # Why: #621
    def test_an_uncertain_sandbox_gives_no_finding(self):
        for user, project, expected in (
                (AUTO, {"sandbox": {"enabled": None}},
                 [(PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode"),
                  USER_GLOBAL]),
                (AUTO, {"sandbox": {"enabled": True, "allowUnsandboxedCommands": "no"}},
                 [(PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode"),
                  (HOSTS, "settings-1:permissions.defaultMode"), USER_GLOBAL]),
                ({**AUTO, "sandbox": 5}, None,
                 [(PUSHES, "settings-1:permissions.defaultMode"), (DELETES, "settings-1:permissions.defaultMode"),
                  USER_GLOBAL]),
                (AUTO, "{broken", []),
                ({"permissions": {"defaultMode": "yolo"}}, None, []),
                ({"permissions": {"defaultMode": 5}}, None, [])):
            with self.subTest(user=user, project=project):
                self.assertEqual(self.risks(user, project), expected)
        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.risks(AUTO), [])

    # Why: #621
    def test_selected_explicit_modes_keep_their_findings(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        run = self.selected(AUTO, bypass, output="json")
        self.assertCountEqual([(risk["rule"], risk["entry"]) for risk in json.loads(run.stdout)["risks"]],
                              [*AUTO_RISKS, USER_GLOBAL,
                               ("commands_without_prompts", "settings-2:permissions.defaultMode"),
                               (RULE, "settings-2:permissions.defaultMode"),
                               (GLOBAL, "settings-2:permissions.defaultMode")])

    # Why: #621
    def test_a_selected_file_without_a_mode_explains_its_credential_read_risk(self):
        cases = (
            ({}, SANDBOX_OFF, 5),
            ({"sandbox": {"enabled": True, "failIfUnavailable": True}}, SANDBOX_RETRY, 6),
        )
        for settings, condition, count in cases:
            with self.subTest(settings=settings):
                run = self.selected(settings)
                status = 2 if "sandbox" in settings else 0
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                self.assertIn(f"{count} findings,", run.stdout)
                block = self.finding(run)
                self.assertIn(READ_TITLE, block)
                self.assertIn(condition, section(run.stdout, "What Claude can do without asking you"))
                for advice in ("`sandbox.enabled` to `true`", "`sandbox.filesystem.denyRead`",
                               "`sandbox.allowUnsandboxedCommands` to `false`", "`sandbox.failIfUnavailable` to `true`"):
                    self.assertIn(advice, block.split("*What to do:*", 1)[1].split("*Change it:*", 1)[0])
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
                self.assertNotIn(RULE, [risk["rule"] for risk in report["risks"]])
                if "defaultMode" not in settings.get("permissions", {}) and isinstance(settings.get("permissions", {}), dict):
                    self.assertIn("This file omits `permissions.defaultMode`", run.stdout)
                if gap:
                    self.assertTrue(any(gap in message for message in report["inspection_gaps"]), report)
                else:
                    self.assertFalse(report["inspection_gaps"], report)

    # Why: #621
    def test_each_selected_file_supplies_its_own_credential_read_evidence(self):
        settings = {"permissions": {"deny": ["Read(**/private-test.env)"]}}
        protected = {"sandbox": FULL, "disableAutoMode": "disable"}
        headline = f"In auto mode, Bash commands can read your credential files when the sandbox is off. {WRITES}"
        process = ("In auto mode, Claude could run a command outside the Bash sandbox without asking and stop other "
                   "programs, even ending your desktop session.")
        push = ("In auto mode, Claude can push to any branch of the repository you're working in, including the "
                "default branch, and open pull requests there without asking you, and it can try to publish a release. "
                "In auto mode, a classifier, not you, decides whether Claude can publish a release.")
        push_advice = (
            "Add `Bash(git push *)`, `Bash(gh pr create *)` and `Bash(gh release create *)` to `permissions.ask` so "
            "Claude Code asks before each push, each new pull request and each release. Bash rules match the command "
            "as written, so a push written another way, such as `git -C <folder> push`, or run from a script or a git "
            "alias, a pull request opened another way, such as with `gh api` or from a script, or a release published "
            "another way, such as with `gh api` or from a script, won't trigger the prompt.")
        delete = ("In auto mode, a classifier, not you, approves Bash commands. Even with the sandbox on, they can "
                  "delete files in the folder you're working in.")
        delete_advice = ("Add `Bash(rm *)` to `permissions.ask` so Claude Code asks before each `rm` command. Bash rules "
                         "match the command as written, so a delete written another way, such as `git worktree remove` "
                         "or `find -delete`, or run from a script, won't trigger the prompt.")
        instructions = ("In built-in auto mode, Claude can rewrite `~/.claude/CLAUDE.md` without asking you. "
                        "The change can shape what later sessions follow as your instructions.")
        unknown_mode = "This scan cannot establish your session’s starting mode from the selected file."
        for snapshots, source in (((settings, protected), "settings-1"), ((protected, settings), "settings-2")):
            entry = f"{source}:sandbox.enabled"
            mode = f"{source}:permissions.defaultMode"
            for output in ("markdown", "json", "sarif"):
                with self.subTest(source=source, output=output):
                    run = self.selected(*snapshots, output=output)
                    self.assertNotIn("private-test.env", run.stdout)
                    if output == "markdown":
                        block = self.finding(run)
                        self.assertIn(f"{READ_TITLE} {READ_REACH} {SHELL_PATHS}", block)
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
                        self.assertEqual([(risk["rule"], risk["entry"], risk["explanation"])
                                          for risk in report["risks"]],
                                         [(RULE, entry, f"{headline} {SHELL_PATHS}"), (PROCESSES, entry, process),
                                          (PUSHES, mode, push), (DELETES, mode, delete), (GLOBAL, mode, instructions)])
                        self.assertEqual([item["source"] for item in report["catalog"]
                                          if unknown_mode in " ".join(item["observations"])],
                                         ["settings-1", "settings-2"])
                        gaps = report["inspection_gaps"]
                    else:
                        report = json.loads(run.stdout)["runs"][0]
                        self.assertEqual([(risk["ruleId"], risk["message"]["text"],
                                           risk["locations"][0]["logicalLocations"][0]["fullyQualifiedName"])
                                          for risk in report["results"]],
                                         [(RULE, f"{headline} {SHELL_PATHS}", entry), (PROCESSES, process, entry),
                                          (PUSHES, f"{push} {push_advice}", mode), (DELETES, f"{delete} {delete_advice}", mode),
                                          (GLOBAL, instructions, mode)])
                        notices = report["invocations"][0]["toolExecutionNotifications"]
                        gaps = [note["message"]["text"] for note in notices]
                    other = "settings-2" if source == "settings-1" else "settings-1"
                    self.assertCountEqual([gap.split(". ", 1)[0].rstrip(".") for gap in gaps], [
                        f"{source}: permissions.deny contains rules that can take precedence over allow",
                        f"{other}: disableAutoMode is set",
                        f"{other}: sandbox.autoAllowBashIfSandboxed is unset",
                    ])

    # Why: #621
    def test_no_output_format_shows_configured_rule_text(self):
        for name in ("markdown", "json", "sarif"):
            with self.subTest(format=name):
                run = self.scan(AUTO, None, "--format", name)
                self.assertIn(RULE, run.stdout)
                self.assertNotIn("**/.env", run.stdout)
                self.assertNotIn("~/.ssh/**", run.stdout)

    # Why: #621, #657
    def test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode(self):
        exceptions = ("Sessions eligible for your organization's HIPAA configuration on Claude Code 2.1.285 through "
                      "2.1.325, and sessions where auto mode isn't available, start in `default`.")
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
                self.assertEqual(run.stdout.count(exceptions), 1)
                self.assertIn(item + " " + exceptions, gaps if user is None else section(run.stdout, "Claude Code setup"))
        for mode, run in (("project plan", self.scan({}, {"permissions": {"defaultMode": "plan"}})),
                          ("selected file", self.selected({}))):
            with self.subTest(mode=mode):
                check = self.finding(run).split("*Check:*", 1)[1].splitlines()[0]
                self.assertIn("2.1.283", check)
                self.assertEqual(run.stdout.count(exceptions), 1)
                self.assertIn(exceptions, check)
        with self.subTest(mode="full sandbox"):
            full = self.scan({"sandbox": FULL})
            self.assertIn("This file omits `permissions.defaultMode`. The built-in mode depends on the version "
                          "and how you start Claude Code.", section(full.stdout, "Claude Code setup"))
            self.assertNotIn("**Not checked: how you start Claude Code.**", full.stdout)
            self.assertEqual(full.stdout.count(exceptions), 1)
            findings = section(without_rule_links(full.stdout), "Claude Code findings").split("\n---\n")
            [instructions] = [block for block in findings if f"`{GLOBAL}`" in block]
            self.assertIn("`claude -p` and the Agent SDK start in `default` when no mode is selected. " + exceptions,
                          instructions)

    # Why: #621
    def test_restating_the_starting_mode_keeps_counts_and_exit_status(self):
        for user in ({}, None):
            with self.subTest(user=user):
                run = self.scan(user)
                self.assertEqual(run.returncode, 2 if user is None else 0, run.stderr)
                self.assertIn(f"5 findings, {1 if user is None else 0} thing"
                              f"{'' if user is None else 's'} not checked.", run.stdout)
                data = json.loads(self.scan(user, None, "--format", "json").stdout)
                self.assertEqual(len(data["inspection_gaps"]), 1 if user is None else 0)
                self.assertEqual([risk["rule"] for risk in data["risks"]], [RULE, PROCESSES, PUSHES, DELETES, GLOBAL])

    # Why: #621
    def test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        for user, project, sentence in ((AUTO, None, WRITES), ({}, None, WRITES), (bypass, None, WRITES),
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
                self.assertEqual(risk["incidents"], INCIDENTS)
                run = json.loads(self.scan(user, project, "--format", "sarif").stdout)["runs"][0]
                result, = [result for result in run["results"] if result["ruleId"] == RULE]
                self.assertIn(sentence, result["message"]["text"])
        for settings, sentence in (({}, WRITES), ({"sandbox": {"enabled": True}}, RETRIED_WRITES)):
            with self.subTest(selected=settings):
                risk, = [risk for risk in json.loads(self.selected(settings, output="json").stdout)["risks"]
                         if risk["rule"] == RULE]
                self.assertIn(sentence, risk["explanation"])
                self.assertEqual(risk["incidents"], INCIDENTS)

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

    def test_on_native_windows_the_finding_says_the_sandbox_needs_wsl2_in_every_format(self):
        for case in ("auto", "selected"):
            with self.subTest(case=case):
                runs = self.outputs(case, "win32")
                for run in runs.values():
                    self.assertEqual(run.returncode, 2 if case == "auto" else 0, run.stderr)
                block = self.finding(runs["markdown"])
                self.assertEqual(block.count(WINDOWS), 1, block)
                self.assertNotIn(WINDOWS, block.split("*What to do:*", 1)[1])
                self.assertTrue(block.split("*What to do:* ", 1)[1].startswith("In WSL2, set `sandbox.enabled` to `true`"))
                risk, = [risk for risk in json.loads(runs["json"].stdout)["risks"] if risk["rule"] == RULE]
                self.assertTrue(risk["explanation"].endswith(f"{SHELL_PATHS} {WINDOWS}"), risk["explanation"])
                self.assertTrue(risk["advice"].startswith("In WSL2, set `sandbox.enabled` to `true`"), risk["advice"])
                result, = [result for result in json.loads(runs["sarif"].stdout)["runs"][0]["results"]
                           if result["ruleId"] == RULE]
                self.assertTrue(result["message"]["text"].endswith(f"{SHELL_PATHS} {WINDOWS}"), result)
                expected = {"markdown": 4, "json": 3, "sarif": 2}
                for output, run in runs.items():
                    self.assertEqual(run.stdout.count("WSL2"), expected[output], output)
                    self.assertNotIn("claude-code-docs", run.stdout, output)
        rules = (ROOT / "docs/rules.md").read_text(encoding="utf-8").split(f"## {RULE}\n", 1)[1].split("\n## ", 1)[0]
        self.assertNotIn("issue 729", rules)
        links = (ROOT / "harnesses/claude-code.md").read_text(encoding="utf-8")
        row, = [line for line in links.splitlines() if line.startswith("| `sandbox.failIfUnavailable` |")]
        for page in ("sandboxing.md#L13", "sandboxing.md#L748"):
            label, = [line.split("]: ", 1)[0] + "]" for line in links.splitlines() if line.endswith(DOCS + page)]
            self.assertIn(label, row)

    def test_on_macos_and_linux_the_report_leaves_out_the_windows_note(self):
        for case in ("auto", "selected"):
            mac, linux = self.outputs(case, "darwin"), self.outputs(case, "linux")
            for output in ("markdown", "json", "sarif"):
                with self.subTest(case=case, output=output):
                    self.assertEqual(mac[output].returncode, 2 if case == "auto" else 0, mac[output].stderr)
                    self.assertEqual(mac[output].stdout, linux[output].stdout)
                    self.assertIn(SHELL_PATHS, mac[output].stdout)
                    self.assertNotIn("WSL2", mac[output].stdout)
                    if output != "sarif":
                        self.assertIn(WHAT, mac[output].stdout)
                    self.assertNotIn("native Windows", mac[output].stdout)
