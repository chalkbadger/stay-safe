import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links

PROMPTED_BY = "https://github.com/anthropics/claude-code/issues/117131"
OUR_REPLY = "https://github.com/anthropics/claude-code/issues/117131#issuecomment-7751988145"
RULE = "auto_mode_pushes"
AUTO = {"permissions": {"defaultMode": "auto"}}
ASK = "`Bash(git push *)`"
COVERING = ("Bash", "Bash(*)", "Bash(git push *)", "Bash(git push:*)", "Bash(git *)", "Bash(git:*)")
STRICT = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False}}


class Pushes(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def pushes(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def assert_warning(self, risk):
        for words in ("auto mode", "push", "default branch", "without asking"):
            self.assertIn(words, risk["explanation"])
        for words in (ASK, "`permissions.ask`", "as written", "script"):
            self.assertIn(words, risk["advice"])
        self.assertEqual(risk["incidents"], ["I67"])

    def test_selected_auto_mode_warns_in_all_five_formats(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "deny": ["Bash(pkill *)", "Bash(killall *)"]}})
        self.assertNotIn("unsandboxed_processes", [risk["rule"] for risk in report["risks"]])
        risk, = self.pushes(report)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        self.assert_warning(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("default branch", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("Bash(git push *)", text)
                    self.assertIn("match the command as written, so a push written another way", text)

    def test_discovered_auto_mode_shows_the_push_finding(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("default branch", "without asking", "Bash(git push *)", "permissions.ask", "as written",
                      "I67", "settings-1:permissions.defaultMode"):
            self.assertIn(words, block)

    def test_built_in_auto_mode_warns(self):
        home = agent_home(self.root, claude=json.dumps({}))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        risk, = self.pushes(json.loads(run.stdout))
        self.assert_warning(risk)
        risk, = self.pushes(self.selected({}))
        self.assert_warning(risk)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        for settings in ({"sandbox": "x"}, {"sandbox": {"enabled": "yes"}}):
            with self.subTest(settings=settings):
                report = self.selected(settings)
                risk, = self.pushes(report)
                self.assert_warning(risk)
                self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                self.assertIn("default branch", render(report, "markdown"))

    def test_a_file_with_no_mode_names_the_mode_and_the_sandbox_findings_keep_the_sandbox(self):
        line = "setting `settings-1:permissions.defaultMode` = `absent`"
        for settings in ({}, {"sandbox": {"enabled": True}}):
            with self.subTest(settings=settings):
                report = self.selected(settings)
                risk, = self.pushes(report)
                self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                shown, = [risk for risk in json.loads(render(report, "json"))["risks"] if risk["rule"] == RULE]
                self.assertEqual((shown["entry"], shown["configured_evidence"]),
                                 ("settings-1:permissions.defaultMode", ["absent"]))
                block, = [block for block in render(report, "markdown").split("\n\n")
                          if f"`{RULE}`" in block and "· setting" in block]
                self.assertIn(line, block)
        report = self.selected({})
        self.assertEqual({risk["rule"]: risk["entry"] for risk in report["risks"]
                          if risk["rule"] in ("unsandboxed_reads", "unsandboxed_processes")},
                         {"unsandboxed_reads": "settings-1:sandbox.enabled",
                          "unsandboxed_processes": "settings-1:sandbox.enabled"})

    def test_the_sandbox_does_not_hide_the_warning(self):
        for settings in ({**AUTO, **STRICT}, STRICT):
            with self.subTest(settings=settings):
                risk, = self.pushes(self.selected(settings))
                self.assert_warning(risk)
        home = agent_home(self.root, claude=json.dumps(STRICT))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        risk, = self.pushes(json.loads(run.stdout))
        self.assert_warning(risk)

    def test_a_covering_ask_or_deny_rule_clears_the_warning(self):
        for key in ("ask", "deny"):
            for rule in COVERING:
                for settings in ({"permissions": {"defaultMode": "auto", key: [rule]}},
                                 {"permissions": {key: [rule]}}):
                    with self.subTest(key=key, rule=rule, settings=settings):
                        self.assertEqual(self.pushes(self.selected(settings)), [])

    def test_discovery_combines_push_rules_across_files(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        (self.root / ".claude").mkdir()
        self.config(json.dumps({"permissions": {"ask": ["Bash(git push *)"]}}), ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(self.pushes(json.loads(run.stdout)), [])

    def test_disabled_auto_and_other_modes_give_no_warning(self):
        for settings in ({**AUTO, "disableAutoMode": "disable"}, {"permissions": {"disableAutoMode": "disable"}},
                         *({"permissions": {"defaultMode": mode}}
                           for mode in ("default", "plan", "acceptEdits", "bypassPermissions"))):
            with self.subTest(settings=settings):
                report = self.selected(settings, AUTO)
                self.assertEqual([risk["entry"] for risk in self.pushes(report)],
                                 ["settings-2:permissions.defaultMode"])

    def test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private(self):
        report = self.selected({"permissions": {
            "defaultMode": "auto", "ask": ["Bash(git push private-remote main)", "Bash(git -C private-dir push *)"],
            "deny": ["Bash(gitx *)", "Bash(git pushx *)", "Bash(git pu *)", "Bash(gi:*)"]}})
        risk, = self.pushes(report)
        self.assert_warning(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertNotIn("private-remote", text)
                self.assertNotIn("private-dir", text)
