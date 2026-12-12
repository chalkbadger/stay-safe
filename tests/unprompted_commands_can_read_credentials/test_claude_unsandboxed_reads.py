import json

from tests.support import ConfigCase, run_home, section, without_rule_links

RULE = "unsandboxed_reads"
AUTO = {"permissions": {"defaultMode": "auto", "deny": ["Read(**/.env)", "Read(~/.ssh/**)"]}}
FULL = {"enabled": True, "allowUnsandboxedCommands": False}


class UnsandboxedReads(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)

    def scan(self, user, project=None, *args):
        for folder, value in ((self.home, user), (self.project, project)):
            path = folder / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return run_home(self.home, "--agent", "claude", *args, cwd=self.project)

    def risks(self, user, project=None, *args):
        run = self.scan(user, project, *args, "--format", "json")
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return [(risk["rule"], risk["entry"]) for risk in json.loads(run.stdout)["risks"]]

    def finding(self, run):
        text = without_rule_links(run.stdout)
        found = [block for block in section(text, "Claude Code findings").split("\n---\n") if f"`{RULE}`" in block]
        self.assertEqual(len(found), 1, text)
        return found[0]

    def test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix(self):
        run = self.scan(AUTO)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("1 finding,", run.stdout)
        block = self.finding(run)
        for words in ("can read any file your account can", "`~/.ssh`", "`.env` files", "`cat`",
                      "a local web server", "`sandbox.enabled` to `true`", "`sandbox.filesystem.denyRead`",
                      "`sandbox.allowUnsandboxedCommands` to `false`", "`sandbox.failIfUnavailable` to `true`", "I59"):
            self.assertIn(words, block)
        self.assertIn(f"*Rule `{RULE}` · setting `settings-1:permissions.defaultMode` = `auto`*", block)
        self.assertEqual(self.risks(AUTO), [(RULE, "settings-1:permissions.defaultMode")])

    def test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding(self):
        on = {**AUTO, "sandbox": {"enabled": True}}
        block = self.finding(self.scan(on))
        self.assertIn("`sandbox.allowUnsandboxedCommands` to `false`", block)
        self.assertNotIn("sandbox is off", block)
        for user, project in (({**AUTO, "sandbox": FULL}, None),
                              ({**AUTO, "sandbox": {"enabled": True}}, {"sandbox": {"allowUnsandboxedCommands": False}})):
            with self.subTest(user=user, project=project):
                self.assertEqual(self.risks(user, project), [])
        setup = section(self.scan({**AUTO, "sandbox": FULL}).stdout, "Claude Code setup")
        self.assertIn("- Retry commands outside the sandbox: off", setup)

    def test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions(self):
        run = self.scan({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}})
        block = self.finding(run)
        self.assertIn("The Bash sandbox is on, but `.claude/settings.json` turns retries outside the sandbox back on. "
                      "Outside the sandbox,", block)
        self.assertIn("From Claude Code 2.1.285, your `false` holds over the project's `true`.",
                      block.split("*Check:*", 1)[1])
        self.assertEqual(self.risks({**AUTO, "sandbox": FULL}, {"sandbox": {"allowUnsandboxedCommands": True}}),
                         [(RULE, "settings-1:permissions.defaultMode")])
        self.assertEqual(self.risks({**AUTO, "sandbox": {"enabled": True, "allowUnsandboxedCommands": True}},
                                    {"sandbox": {"allowUnsandboxedCommands": False}}), [])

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

    def test_bypass_mode_gets_the_finding_beside_the_bypass_finding(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        self.assertEqual(self.risks(user), [("commands_without_prompts", "settings-1:permissions.defaultMode"),
                                            (RULE, "settings-1:permissions.defaultMode")])
        self.assertEqual(self.risks({**user, "sandbox": FULL}),
                         [("commands_without_prompts", "settings-1:permissions.defaultMode")])

    def test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding(self):
        for user, project in (({"permissions": {"defaultMode": "default"}}, {"permissions": {"defaultMode": "plan"}}),
                              ({"permissions": {"defaultMode": "default"}},
                               {"permissions": {"defaultMode": "bypassPermissions"}}),
                              ({}, {"permissions": {"defaultMode": "bypassPermissions"}}),
                              (AUTO, {"permissions": {"deny": ["Bash"]}}),
                              ({"permissions": {"defaultMode": "auto", "deny": ["Bash(*)"]}}, None)):
            with self.subTest(user=user, project=project):
                self.assertNotIn(RULE, [rule for rule, _ in self.risks(user, project)])

    def test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default(self):
        run = self.scan({}, None)
        block = self.finding(run)
        self.assertIn("**Your sessions start in auto mode, where a classifier, not you, approves Bash commands.", block)
        self.assertIn("Claude Code starts sessions in auto mode by default from version 2.1.283.",
                      block.split("*Check:*", 1)[1])
        self.assertEqual(self.risks({}), [(RULE, "settings-1:sandbox.enabled")])
        self.assertEqual(self.risks({"sandbox": FULL}), [])

    def test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding(self):
        for user, project, note in (
                ({}, {"permissions": {"defaultMode": "auto"}}, "Claude Code ignores `auto` in `.claude/settings.json`"),
                ({"permissions": {"defaultMode": "default"}}, {"permissions": {"defaultMode": "auto"}},
                 "Claude Code ignores `auto` in `.claude/settings.json`"),
                (None, None, None), (None, {}, None)):
            with self.subTest(user=user, project=project):
                block = self.finding(self.scan(user, project))
                self.assertIn("**Your sessions start in auto mode, where a classifier, not you, approves Bash commands.",
                              block)
                check = block.split("*Check:*", 1)[1]
                self.assertIn("2.1.283", check)
                if note:
                    self.assertIn(note, check)
                else:
                    self.assertNotIn("`.claude/settings.json` and uses", block)
                self.assertEqual(self.risks(user, project), [(RULE, "settings-1:sandbox.enabled")])

    def test_another_project_mode_without_a_user_mode_names_vs_code_sessions(self):
        for user in ({}, None):
            for mode in ("plan", "default", "acceptEdits", "dontAsk"):
                project = {"permissions": {"defaultMode": mode}}
                with self.subTest(user=user, mode=mode):
                    block = self.finding(self.scan(user, project))
                    self.assertIn("**VS Code sessions start in auto mode, where a classifier, not you, approves Bash "
                                  "commands.", block)
                    self.assertNotIn("Your sessions start", block)
                    check = block.split("*Check:*", 1)[1]
                    self.assertIn(f"Terminal sessions start in the project's `{mode}` mode.", check)
                    self.assertIn("2.1.283", check)
                    self.assertEqual(self.risks(user, project), [(RULE, "settings-1:sandbox.enabled")])

    def test_an_uncertain_sandbox_gives_no_finding(self):
        for user, project in ((AUTO, {"sandbox": {"enabled": None}}),
                              (AUTO, {"sandbox": {"enabled": True, "allowUnsandboxedCommands": "no"}}),
                              ({**AUTO, "sandbox": 5}, None),
                              (AUTO, "{broken"),
                              ({"permissions": {"defaultMode": "yolo"}}, None),
                              ({"permissions": {"defaultMode": 5}}, None)):
            with self.subTest(user=user, project=project):
                self.assertEqual(self.risks(user, project), [])
        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.risks(AUTO), [])

    def test_a_selected_file_gets_the_finding_only_when_it_selects_the_mode(self):
        auto = self.config(json.dumps(AUTO), "auto.json")
        omitted = self.config("{}", "omitted.json")
        run = run_home(self.home, "--agent", "claude", "--config", str(auto), "--config", str(omitted),
                       "--format", "json", cwd=self.project)
        self.assertEqual([(risk["rule"], risk["entry"]) for risk in json.loads(run.stdout)["risks"]],
                         [(RULE, "settings-1:permissions.defaultMode")])

    def test_no_output_format_shows_configured_rule_text(self):
        for name in ("markdown", "json", "sarif"):
            with self.subTest(format=name):
                run = self.scan(AUTO, None, "--format", name)
                self.assertIn(RULE, run.stdout)
                self.assertNotIn("**/.env", run.stdout)
                self.assertNotIn("~/.ssh/**", run.stdout)
