import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links, with_claude_finding_titles

RULE = "unsandboxed_processes"
AUTO = {"permissions": {"defaultMode": "auto"}}
BOTH = ["Bash(pkill *)", "Bash(killall *)"]


class Processes(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    # Why: #682, #1266, #1345
    def test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("Not checked: auto mode", section(run.stdout, "Claude Code not checked"))
        blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
        self.assertIn(RULE, run.stdout)
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        self.assertIn("auto mode", section(run.stdout, "What Claude can do without asking you"))
        for words in ("outside the Bash sandbox", "stop programs it didn't start", "desktop session",
                      "without asking", "permissions.deny", *BOTH, "These rules can't see commands inside a script",
                      "I76", "reported, not verified", "settings-1:permissions.defaultMode"):
            self.assertIn(words, block)
        self.assertIn("Bash rules match the command as written.", section(run.stdout, "What to change"))
        self.assertIn("unsandboxed_reads", run.stdout)

        title = "Claude can stop your programs or end your desktop session."
        process = "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking."
        mode = "In auto mode, a classifier, not you, approves Bash commands."
        protected = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True},
                     "disableAutoMode": "disable"}
        for snapshots, source in ((({}, protected), "settings-1"), ((protected, {}), "settings-2")):
            with self.subTest(source=source):
                report = self.selected(*snapshots)
                entry = f"{source}:sandbox.enabled"
                self.assert_finding(report, RULE, entry, title=title, explanation=process)
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                self.assertEqual([(item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"],
                                   item["message"]["text"]) for item in results if item["ruleId"] == RULE],
                                 [(entry, f"{title} {process} {mode} Add `Bash(pkill *)` and `Bash(killall *)` to "
                                   "`permissions.deny`. Add `Bash(kill *)` to `permissions.ask` for review. Bash rules "
                                   "match the command as written, so these rules can't see commands inside a script or prevent "
                                   "a program from stopping other processes itself.")])

    # Why: #682, #1345
    def test_ask_or_deny_leaves_only_the_other_edit(self):
        for key in ("ask", "deny"):
            for first, second in (BOTH, BOTH[::-1]):
                for rule in (first, first.replace(" *", ":*")):
                    with self.subTest(key=key, rule=rule):
                        report = self.selected({"permissions": {key: [rule]}})
                        risks = [r for r in report["risks"] if r["rule"] == RULE]
                        self.assertEqual(len(risks), 1)
                        risk, = risks
                        self.assertIn(second, risk["advice"])
                        self.assertNotIn(first, risk["advice"])
                        exported, = self.findings_for_rule(json.loads(render(report, "json")), RULE)
                        self.assertIn("In auto mode", exported["explanation"])
                        self.assertEqual(report["inspection_gaps"], [])

    def test_a_trailing_star_without_a_space_covers_the_command_it_starts(self):
        for key in ("ask", "deny"):
            for rule, left in (("Bash(pkill*)", BOTH[1]), ("Bash(killall*)", BOTH[0])):
                with self.subTest(key=key, rule=rule):
                    risk, = [r for r in self.selected({"permissions": {key: [rule]}})["risks"] if r["rule"] == RULE]
                    self.assertEqual([edit for edit in BOTH if edit in risk["advice"]], [left])
            with self.subTest(key=key, rule="Bash(pkillx*)"):
                report = self.selected({"permissions": {key: ["Bash(pkillx*)"]}})
                risk, = [r for r in report["risks"] if r["rule"] == RULE]
                for edit in BOTH:
                    self.assertIn(edit, risk["advice"])

    # Why: #1789
    def test_only_plain_kill_needs_review_in_all_five_formats(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "deny": BOTH}})
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("desktop session", text)
                words = text.replace("`", "").replace("<code>", "").replace("</code>", "")
                self.assertIn("Add Bash(kill *) to permissions.ask for review.", words)
                for rule in BOTH:
                    self.assertNotIn(rule, text)
                if output != "sarif":
                    self.assertEqual(text.count("background subagent"), 1)
        text = render(report)
        self.assertIn("[Stop programs]", section(text, "What Claude can do without asking you"))
        block, = [part for part in text.split("\n---\n") if "desktop session" in part]
        self.assertIn("Add `Bash(kill *)` to `permissions.ask` for review.", block)
        self.assertIn("*Change it:* Edit `permissions.ask` in", block)
        self.assertNotIn("to `permissions.deny`", block)

    # Why: #682, #1789
    def test_all_three_commands_or_all_bash_covered_clears_only_the_process_warning_unless_bash_is_denied(self):
        for rules in ({"deny": BOTH}, {"ask": BOTH}, {"ask": [BOTH[0]], "deny": [BOTH[1]]}):
            with self.subTest(rules=rules):
                report = self.selected({"permissions": {"defaultMode": "auto", **rules}})
                process, = self.findings_for_rule(report, RULE)
                self.assertIn("Bash(kill *)", process["advice"])
                self.assert_finding(report, "unsandboxed_reads", "settings-1:permissions.defaultMode")
                self.assertTrue(any("classifier" in gap for gap in report["inspection_gaps"]))
        for rules in ({"deny": BOTH + ["Bash(kill *)"]}, {"ask": BOTH + ["Bash(kill:*)"]},
                      {"ask": [BOTH[0], "Bash(kill *)"], "deny": [BOTH[1]]},
                      {"ask": ["Bash"]}, {"ask": ["Bash(*)"]}, {"deny": ["Bash"]}, {"deny": ["Bash(*)"]}):
            with self.subTest(rules=rules):
                report = self.selected({"permissions": {"defaultMode": "auto", **rules}})
                blocked = rules.get("deny") in (["Bash"], ["Bash(*)"])
                self.assert_no_finding(report, RULE)
                if blocked:
                    self.assert_no_finding(report, "unsandboxed_reads")
                else:
                    self.assert_finding(report, "unsandboxed_reads", "settings-1:permissions.defaultMode")
                self.assertTrue(any("classifier" in gap for gap in report["inspection_gaps"]))

    # Why: #682, #1789
    def test_discovery_combines_rules_but_separate_snapshots_keep_their_own_advice(self):
        user = {"permissions": {"ask": ["Bash(pkill:*)"]}}
        project = {"permissions": {"deny": ["Bash(killall *)"]}}
        home = agent_home(self.root, claude=json.dumps(user))
        (self.root / ".claude").mkdir()
        args = ("--agent", "claude", "--format", "json")
        before = run_home(home, *args, cwd=self.root)
        risks = [r for r in json.loads(before.stdout)["risks"] if r["rule"] == RULE]
        self.assertEqual(len(risks), 1)
        self.assertIn(BOTH[1], risks[0]["advice"])
        self.assertNotIn(BOTH[0], risks[0]["advice"])
        self.config(json.dumps(project), ".claude/settings.json")
        run = run_home(home, *args, cwd=self.root)
        process, = self.findings_for_rule(json.loads(run.stdout), RULE)
        self.assertIn("Bash(kill *)", process["advice"])
        for rule in BOTH:
            self.assertNotIn(rule, process["advice"])
        self.config(json.dumps({"permissions": {"ask": ["Bash(kill *)"]}}), ".claude/settings.local.json")
        self.assert_no_finding(json.loads(run_home(home, *args, cwd=self.root).stdout), RULE)
        report = self.selected(user, project)
        edits = {r["entry"]: r["advice"] for r in report["risks"] if r["rule"] == RULE}
        self.assertEqual(set(edits), {"settings-1:sandbox.enabled", "settings-2:sandbox.enabled"})
        for index, expected in enumerate(BOTH[::-1], 1):
            advice = edits[f"settings-{index}:sandbox.enabled"]
            self.assertIn(expected, advice)
            self.assertNotIn(BOTH[index - 1], advice)

    # Why: #682
    def test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked(self):
        retry = {**AUTO, "sandbox": {"enabled": True}}
        for settings in ({"permissions": {"defaultMode": "bypassPermissions"}},
                         {"permissions": {"defaultMode": "default"}},
                         {**AUTO, "sandbox": {"enabled": True, "allowUnsandboxedCommands": False}},
                         {**AUTO, "disableAutoMode": "disable"}, {"permissions": {"disableAutoMode": "disable"}}):
            with self.subTest(settings=settings):
                report = self.selected(settings, retry)
                self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == RULE],
                                 ["settings-2:permissions.defaultMode"])
                if "disableAutoMode" in settings or "disableAutoMode" in settings["permissions"]:
                    self.assertTrue(any("settings-1: disableAutoMode" in gap for gap in report["inspection_gaps"]))
                    self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "unsandboxed_reads"],
                                     ["settings-2:permissions.defaultMode"])

    # Why: #682
    def test_unrelated_and_narrow_rules_stay_private_and_leave_both_edits(self):
        report = self.selected({"permissions": {"allow": BOTH, "ask": ["Bash(pkill private-test)"],
                                                 "deny": ["Bash(kill *)", "Bash(killall private-marker *)"]}})
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("desktop session", text)
                self.assertNotIn("private-test", text)
                self.assertNotIn("private-marker", text)
                if output != "sarif":
                    for edit in BOTH:
                        self.assertIn(edit, text)

    # Why: #1748
    def test_plain_kill_ask_only_for_uncovered_prefixes_in_process_advice(self):
        for key in ("ask", "deny"):
            for rule, missing in (("kill *", False), ("kill:*", False), ("kill*", False),
                                  ("kill -TERM *", True), ("killall *", True)):
                report = self.selected({"permissions": {"defaultMode": "auto", key: [f"Bash({rule})"]}})
                for output in ("markdown", "plain", "json", "sarif"):
                    with self.subTest(key=key, rule=rule, output=output):
                        text = render(report, output).replace("`", "")
                        self.assertIn("Bash(pkill *)", text)
                        self.assertEqual("Bash(kill *) to permissions.ask" in text, missing)
                        self.assertIn("permissions.deny", text)
                        if missing:
                            self.assertEqual(text.count("background subagent"), 1)
