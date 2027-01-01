import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links

PROMPTED_BY = "https://github.com/anthropics/claude-code/issues/116781"
OUR_REPLY = "https://github.com/anthropics/claude-code/issues/116781#issuecomment-7753566765"
INBOUND_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                "docs/cross-session-messaging.md#L204-L219")
UNRECOGNIZED_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                     "docs/settings-reference.md#L4839-L4858")
CLASSIFY_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                 "docs/auto-mode-config.md#L289-L293")
CLASSIFY_SCOPE_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                       "docs/auto-mode-config.md#L72-L80")
RULE = "auto_mode_peer_messages"
PUSH = {"permissions": {"defaultMode": "auto", "allow": ["Bash(git push:*)"]}}
CLASSIFY = {"autoMode": {"classifyAllShell": True}}
CLASSIFIED_TITLE = "Messages from other Claude sessions can start Bash commands that the classifier checks."


class PeerMessages(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def peers(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def discovered(self, user, project=None):
        home = agent_home(self.root, claude=json.dumps(user))
        if project is not None:
            (self.root / ".claude").mkdir()
            self.config(json.dumps(project), ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        return self.peers(json.loads(run.stdout))

    def assert_warning(self, risk, rules="rule 1"):
        self.assertIn("another of your Claude Code sessions", risk["explanation"])
        for words in ("Bash allow rules", "classifier"):
            self.assertIn(words, risk["title"])
        for words in (rules, "`permissions.allow`", "`autoMode.classifyAllShell`", "`true`",
                      "`crossSessionInbound`", '`"refuse"`', "v2.1.224 or later (v2.1.234 on native Windows)"):
            self.assertIn(words, risk["advice"])
        self.assertEqual(risk["incidents"], ["I14"])

    # Why: #699
    def test_accept_or_unset_warns_in_all_five_formats(self):
        for inbound in ({"crossSessionInbound": "accept"}, {}):
            with self.subTest(inbound=inbound):
                report = self.selected({**PUSH, **inbound})
                risk, = self.peers(report)
                self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                self.assert_warning(risk)
                self.assertIn("usually `~/.claude/settings.json`", risk["advice"])
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        self.assertIn("another of your Claude Code sessions", text)
                        if output == "sarif":
                            self.assertIn(f"docs/rules.md#{RULE}", text)
                        else:
                            self.assertIn("autoMode.classifyAllShell", text)
                            self.assertIn("v2.1.224 or later", text)

    # Why: #699
    def test_refuse_hold_or_unrecognized_clears_it_and_classify_all_shell_hands_it_to_the_classifier(self):
        for extra in ({"crossSessionInbound": "refuse"}, {"crossSessionInbound": "hold"},
                      {"crossSessionInbound": "Accept"}, {"crossSessionInbound": True}):
            with self.subTest(extra=extra):
                report = self.selected({**PUSH, **extra})
                self.assertEqual(self.peers(report), [])
                self.assertIn("saved_approval", [risk["rule"] for risk in report["risks"]])
        risk, = self.peers(self.selected({**PUSH, "autoMode": {"classifyAllShell": False}}))
        self.assert_warning(risk)
        classified, = self.peers(self.selected({**PUSH, **CLASSIFY}))
        self.assertEqual(classified["title"], CLASSIFIED_TITLE)
        self.assertEqual(classified["decision"], "Another AI decides.")
        self.assertIn('set `crossSessionInbound` to `"refuse"`', classified["advice"])
        self.assertNotIn("classifyAllShell", classified["advice"])
        unrecognized = render(self.selected({**PUSH, "crossSessionInbound": "Accept"}), "markdown")
        self.assertIn("v2.1.248 or later holds messages while it's present; earlier versions deliver them", unrecognized)
        cleared = render(self.selected({**PUSH, **CLASSIFY}), "markdown")
        self.assertIn("counts only when this file is your user settings or passed with `--settings`", cleared)

    # Why: #699
    def test_discovery_reads_inbound_from_every_file_and_classify_all_shell_only_from_user_settings(self):
        user = {**PUSH, "crossSessionInbound": "accept"}
        risk, = self.discovered(user, project=CLASSIFY)
        self.assert_warning(risk)
        self.assertIn("`true` in `~/.claude/settings.json`", risk["advice"])
        for project in ({"crossSessionInbound": "refuse"}, {"crossSessionInbound": "hold"},
                        {"crossSessionInbound": "other"}):
            with self.subTest(project=project):
                self.root = self.root / "next"
                self.root.mkdir()
                self.assertEqual(self.discovered(user, project=project), [])

    # Why: #699
    def test_my_story_adding_classify_all_shell_to_user_settings_hands_it_to_the_classifier(self):
        risk, = self.discovered(PUSH)
        self.assert_warning(risk)
        self.assertEqual(risk["decision"], "Already approved.")
        self.root = self.root / "after"
        self.root.mkdir()
        classified, = self.discovered({**PUSH, **CLASSIFY})
        self.assertEqual(classified["title"], CLASSIFIED_TITLE)
        self.assertEqual(classified["decision"], "Another AI decides.")

    # Why: #699
    def test_project_allow_rules_count_and_are_named_by_file(self):
        risk, = self.discovered({"permissions": {"defaultMode": "auto"}},
                                project={"permissions": {"allow": ["Read", "Bash(npm test)", "Bash(make:*)"]}})
        self.assert_warning(risk, rules="rules 2 and 3")
        self.assertIn("`.claude/settings.json`", risk["advice"])

    # Why: #699
    def test_each_selected_file_counts_only_its_own_rules_and_inbound_value(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "allow": ["Bash(ls)"]}},
                               {"crossSessionInbound": "refuse"})
        risk, = self.peers(report)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        report = self.selected({"permissions": {"defaultMode": "auto"}}, {"permissions": {"allow": ["Bash(make:*)"]}})
        risk, = self.peers(report)
        self.assertEqual(risk["entry"].partition(":")[0], "settings-2")
        self.assert_warning(risk)

    # Why: #699
    def test_only_broad_bash_allow_rules_or_a_bash_deny_give_no_warning(self):
        for permissions in ({"allow": ["Bash"]}, {"allow": ["Bash(*)", "Bash"]}, {"allow": ["WebFetch"]}, {},
                            {"allow": ["Bash(git push:*)"], "deny": ["Bash"]}):
            with self.subTest(permissions=permissions):
                report = self.selected({"permissions": {"defaultMode": "auto", **permissions}})
                self.assertEqual(self.peers(report), [])
        risk, = self.peers(self.selected({"permissions": {"defaultMode": "auto", "allow": ["Bash(*)", "Bash(ls)"]}}))
        self.assert_warning(risk, rules="rule 2")
        self.assertNotIn("rule 1", risk["advice"])

    # Why: #699
    def test_built_in_auto_mode_warns_and_other_modes_or_disabled_auto_do_not(self):
        allow = {"permissions": {"allow": ["Bash(git push:*)"]}}
        risk, = self.peers(self.selected(allow))
        self.assert_warning(risk)
        risk, = self.discovered(allow)
        self.assert_warning(risk)
        for settings in ({**PUSH, "disableAutoMode": "disable"},
                         *({"permissions": {**PUSH["permissions"], "defaultMode": mode}}
                           for mode in ("default", "plan", "acceptEdits", "bypassPermissions"))):
            with self.subTest(settings=settings):
                self.assertEqual(self.peers(self.selected(settings)), [])

    # Why: #699, #712
    def test_a_file_with_no_mode_names_the_mode(self):
        report = self.selected({"permissions": {"allow": ["Bash(git push:*)"]}})
        risk, = self.peers(report)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        block, = [block for block in render(report, "markdown").split("\n\n")
                  if f"`{RULE}`" in block and "· setting" in block]
        self.assertIn("setting `settings-1:permissions.defaultMode` = `absent`", block)

        risk, = self.discovered({"permissions": {"allow": ["Bash(ls)"]}})
        self.assertEqual((risk["entry"], risk["configured_evidence"]),
                         ("settings-1:permissions.defaultMode", ["absent"]))

    # Why: #699
    def test_rule_arguments_and_unrecognized_values_stay_private(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "allow": ["Bash(git push --private-flag:*)"]},
                                "autoMode": {"classifyAllShell": False, "futureField": ["private value"]}})
        self.assert_warning(self.peers(report)[0])
        hidden = self.selected({**PUSH, "crossSessionInbound": "private value"})
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                for text in (render(report, output), render(hidden, output)):
                    self.assertNotIn("--private-flag", text)
                    self.assertNotIn("private value", text)
        self.assertTrue(any("autoMode" in gap for gap in report["inspection_gaps"]))

    # Why: #1762, #1771
    def test_auto_peer_warning_distinguishes_dropped_interpreters(self):
        for rules in (["Bash(python3 *)"], ["Bash(python3:*)", "Bash(git status)"]):
            report = self.selected({"permissions": {"defaultMode": "auto", "allow": rules}})
            if len(rules) == 1:
                self.assertEqual(self.peers(report), [])
                self.assertIn("Claude Code drops allow rule 1 for `python3` in auto mode and restores it when you leave", render(report))
                continue
            risk, = self.peers(report)
            self.assertNotIn("without classifier checks", risk["title"])
            self.assertNotIn("These allow rules can let matching commands skip the classifier", risk["advice"])
            self.assertIn("rules that remain active", risk["explanation"])
            self.assertIn("permissions.allow", risk["advice"])
            self.assertIn("autoMode.classifyAllShell", risk["advice"])

    # Why: #1771, #1827
    def test_peer_warning_counts_only_eligible_rules_even_for_conditional_auto(self):
        for mode in ({}, {"defaultMode": "auto"}):
            for command in ("python3.11", "uv run", "npx"):
                for suffix in (" *", ":*"):
                    rule = f"Bash({command}{suffix})"
                    with self.subTest(mode=mode, rule=rule):
                        report = self.selected({"permissions": {"allow": [rule], **mode}})
                        self.assertEqual(len(self.peers(report)), 1)
                        self.assert_warning(self.peers(report)[0])
            for wildcard in ("Bash(python3 *)", "Bash(python3:*)"):
                alone = {"permissions": {"allow": [wildcard], **mode}}
                mixed = {"permissions": {"allow": [wildcard, "Bash(git status)"], **mode}}
                report = self.selected(alone, mixed)
                with self.subTest(mode=mode, wildcard=wildcard):
                    self.assertEqual([risk["entry"] for risk in self.peers(report)],
                                     ["settings-2:permissions.defaultMode"])
                    risk, = self.peers(report)
                    self.assertIn("rule 2 of `permissions.allow`", risk["advice"])
                    self.assertNotIn("rule 1", risk["advice"])
                    for fmt in ("markdown", "plain", "html", "json", "sarif"):
                        self.assertNotIn("another of your Claude Code sessions", render(self.selected(alone), fmt))

    # Why: #1966
    def test_private_approval_summary_stops_messages_and_the_finding_offers_classification_when_unset(self):
        home = agent_home(self.root, claude="{}")
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        private = {"permissions": {"allow": ["Bash(./publish.sh)"]}}
        (project / ".claude/settings.local.json").write_text(json.dumps(private), encoding="utf-8")
        for user in (CLASSIFY, {}):
            with self.subTest(user=user):
                (home / ".claude/settings.json").write_text(json.dumps(user), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--include-private", "--full", cwd=project)
                self.assertEqual(run.returncode, 0, run.stderr)
                summary = section(run.stdout, "What to change")
                findings = section(run.stdout, "Claude Code findings").split("### Claude Code finding ")
                peer, = [item for item in findings if "A message from another of your Claude Code sessions" in item]
                number = peer.splitlines()[0]
                advice = peer.split("*What to do:* ")[1].split("\n")[0]
                self.assertIn('set `crossSessionInbound` to `"refuse"`', advice)
                self.assertEqual("set `autoMode.classifyAllShell` to `true`" in advice, not user, CLASSIFY_DOCS)
                self.assertNotIn("autoMode.classifyAllShell", summary)
                self.assertIn('Set `crossSessionInbound` to `"refuse"` in your user settings. '
                              f'Covers [finding {number}](#claude-code-finding-{number}).', summary)
