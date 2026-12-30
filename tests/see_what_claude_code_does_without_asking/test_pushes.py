import json
import os
import re
import sys
from unittest.mock import patch

from stay_safe import claude

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.paste_support import paste_settings
from tests.nothing_in_my_setup_changes.process_support import trapped_run
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath, full_scope, run_home, section, without_rule_links

PROMPTED_BY = "https://github.com/anthropics/claude-code/issues/117131"
OUR_REPLY = "https://github.com/anthropics/claude-code/issues/117131#issuecomment-7751988145"
RULE = "auto_mode_pushes"
BRANCH_CHECK = "Check GitHub’s rules for your default branch"
BRANCH_PATH = "docs/rules.md#check-github-branch-rules"
AUTO = {"permissions": {"defaultMode": "auto"}}
ASK = "`Bash(git push *)`"
PR_ASK = "`Bash(gh pr create *)`"
MERGE_ASK = "Bash(gh pr merge *)"
RELEASE_ASK = "Bash(gh release create *)"
MERGE_AND_RELEASE_DECISION = (
    "In auto mode, a classifier can approve `gh pr merge` or `gh release create` without asking."
)
RELEASE_DECISION = "a classifier, not you, decides whether Claude can publish a release"
COVERING = ("Bash", "Bash(*)")
PUSH_COVERING = ("Bash(git push *)", "Bash(git push:*)", "Bash(git *)", "Bash(git:*)")
PR_COVERING = ("Bash(gh pr create *)", "Bash(gh pr create:*)", "Bash(gh pr *)", "Bash(gh pr:*)", "Bash(gh *)",
               "Bash(gh:*)")
STRICT = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False}}
FORCE = ["Bash(git push *--force*)", "Bash(git push -f*)", "Bash(git push * -f*)"]
MAIN = ["Bash(git push * main)", "Bash(git push *:main)"]
MASTER = ["Bash(git push * master)", "Bash(git push *:master)"]


def branch_url(report):
    revision = report["provenance"]["source_revision"] or "main"
    return f"https://github.com/chalkbadger/stay-safe/blob/{revision}/{BRANCH_PATH}"


class Pushes(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def pushes(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def assert_warning(self, risk):
        self.assertIn("push to any branch (including the default branch)", risk["title"])
        self.assertIn("without asking", risk["explanation"])
        for words in (ASK, PR_ASK, "`permissions.ask`", "as written", "script", "pull request"):
            self.assertIn(words, risk["advice"])
        self.assertIn("open pull requests or try merging them", risk["title"])
        self.assertEqual(risk["incidents"], ["I67", "I64"])

    # Why: #1056, #1422
    def test_auto_mode_shows_the_release_decision_and_ask_rule_in_each_format(self):
        report = self.selected(AUTO)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                if output == "sarif":
                    run, = json.loads(text)["runs"]
                    result, = [result for result in run["results"] if result["ruleId"] == RULE]
                    text = result["message"]["text"]
                elif output == "json":
                    risk, = self.pushes(json.loads(text))
                    text = risk["explanation"] + " " + risk["advice"]
                decision = MERGE_AND_RELEASE_DECISION
                if output == "plain":
                    decision = decision.replace("`", "")
                elif output == "html":
                    decision = re.sub(r"`([^`]+)`", r"<code>\g<1></code>", decision)
                self.assertIn(decision, text)
                self.assertIn(RELEASE_ASK, text)
                self.assertNotIn(",,", text)

    # Why: #1428
    def test_merge_ask_rule_keeps_the_release_decision_in_the_combined_finding(self):
        for rules in ([MERGE_ASK], [MERGE_ASK, PUSH_COVERING[0]], [MERGE_ASK, PR_COVERING[0]]):
            with self.subTest(rules=rules):
                report = self.selected({"permissions": {"defaultMode": "auto", "ask": rules}})
                risk, = self.pushes(report)
                self.assertIn(RELEASE_DECISION, risk["explanation"])

    # Why: #1422
    def test_github_ask_limit_names_only_uncovered_actions_once(self):
        actions = ((PR_ASK.strip("`"), "opening pull requests"),
                   (MERGE_ASK, "merging pull requests"),
                   (RELEASE_ASK, "publishing releases"))
        for covered in (None, *[rule for rule, _ in actions]):
            with self.subTest(covered=covered):
                rules = [PUSH_COVERING[0]] + ([covered] if covered else [])
                risk, = self.pushes(self.selected({"permissions": {"defaultMode": "auto", "ask": rules}}))
                advice = risk["advice"]
                self.assertEqual(advice.count("such as with `gh api` or from a script"), 1)
                for rule, action in actions:
                    self.assertEqual(rule in advice, rule != covered)
                    self.assertEqual(action in advice, rule != covered)

    # Why: #1218, #1249
    def test_push_and_release_title_and_body_in_markdown(self):
        cases = (
            ([], "push to any branch (including the default branch), open pull requests or try merging them and try publishing releases"),
            ([PR_COVERING[0]], "push to any branch (including the default branch), try merging pull requests and try publishing releases"),
            ([PUSH_COVERING[0]], "open pull requests or try merging them and try publishing releases"),
        )
        for rules, push_text in cases:
            with self.subTest(rules=rules):
                report = self.selected({"permissions": {"ask": rules}})
                markdown = render(report, "markdown")
                title = f"Claude can {push_text}."
                number, = re.findall(r"^(\d+)\. \[Git and GitHub commands\]\(#claude-code-finding-\1\)", markdown, re.M)
                self.assertIn(f"### Claude Code finding {number}\n\n**{title}**", markdown)
                self.assertEqual(markdown.count(title), 1)
                push = "push"
                consequence = ("open pull requests" if rules == [PUSH_COVERING[0]] else
                               push if rules == [PR_COVERING[0]] else f"{push} and open pull requests")
                lead = (f"Claude can {consequence} in your working repository without asking. "
                        f"{MERGE_AND_RELEASE_DECISION} Merging changes the shared branch.")
                self.assertIn(f"\n**{title}** {lead} A push or a pull request publishes commits where others can "
                              "pull, review, merge or deploy them before you've seen them.\n", markdown)

    # Why: #1056, #1345
    def test_push_and_pull_request_rules_leave_only_release_explanation_and_advice(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": [PUSH_COVERING[0], PR_COVERING[0], MERGE_ASK]}})
        risks = self.pushes(report)
        self.assertEqual(len(risks), 1, "expected a finding for the uncovered release command")
        risk, = risks
        self.assertEqual(risk["explanation"], "Publishing a release puts it in front of other people.")
        self.assertIn(f"Add `{RELEASE_ASK}` to `permissions.ask`", risk["advice"])
        self.assertIn("such as with `gh api` or from a script", risk["advice"])
        self.assertNotIn(ASK, risk["advice"])
        self.assertNotIn(PR_ASK, risk["advice"])
        markdown = render(report, "markdown")
        self.assertIn("[Git and GitHub commands](#claude-code-finding-", markdown)
        self.assertIn("\n**Claude can publish a release if the classifier approves.** Publishing a release puts it in front of other people.\n", markdown)

    # Why: #1217
    def test_release_only_finding_omits_push_and_pull_request_history(self):
        push, pr = PUSH_COVERING[0], "Bash(gh pr *)"
        for rules, expected in (([], ["I67", "I64"]), ([push], ["I67", "I64"]),
                                ([pr], ["I67", "I64"]), ([push, pr], [])):
            permissions = {"defaultMode": "auto"}
            if rules:
                permissions["ask"] = rules
            report = self.selected({"permissions": permissions})
            for output in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(rules=rules, output=output):
                    text = render(report, output)
                    if output == "json":
                        risk, = self.pushes(json.loads(text))
                        incidents = risk["incidents"]
                    elif output == "sarif":
                        run, = json.loads(text)["runs"]
                        risk, = [result for result in run["results"] if result["ruleId"] == RULE]
                        incidents = risk["properties"]["incidents"]
                    else:
                        block, = [block for block in re.split(r"Claude Code finding \d+", text)[1:] if RULE in block]
                        incidents = re.findall(r"\bI(?:67|64)\b", block)
                        if output in ("markdown", "plain"):
                            self.assertEqual("How it has gone wrong:" in block, bool(expected))
                    self.assertEqual(incidents, expected)

    # Why: #1056
    def test_covering_ask_or_deny_rules_clear_the_release_warning(self):
        for key in ("ask", "deny"):
            for rule in (*COVERING, RELEASE_ASK, "Bash(gh release create:*)", "Bash(gh release create*)",
                         "Bash(gh release *)", "Bash(gh release:*)", "Bash(gh *)", "Bash(gh:*)"):
                with self.subTest(key=key, rule=rule):
                    permissions = {"defaultMode": "auto", key: [rule]}
                    risks = self.pushes(self.selected({"permissions": permissions}))
                    if rule in COVERING:
                        self.assertEqual(risks, [])
                    else:
                        risk, = risks
                        self.assertIn(ASK, risk["advice"])
                        self.assertEqual(PR_ASK in risk["advice"], rule not in ("Bash(gh *)", "Bash(gh:*)"))
                        self.assertNotIn(RELEASE_DECISION, risk["explanation"])
                        self.assertNotIn("`gh release create`", risk["explanation"])
                        self.assertNotIn(RELEASE_ASK, risk["advice"])
                    permissions[key].extend((PUSH_COVERING[0], PR_COVERING[0], MERGE_ASK))
                    self.assertEqual(self.pushes(self.selected({"permissions": permissions})), [])

    # Why: #1056, #1345
    def test_narrow_or_unrelated_rules_leave_the_release_warning(self):
        for key, rule in (("ask", "Bash(gh release view *)"), ("deny", "Bash(gh release create v1 *)"),
                          ("allow", RELEASE_ASK)):
            with self.subTest(key=key, rule=rule):
                permissions = {"defaultMode": "auto", "ask": [PUSH_COVERING[0], PR_COVERING[0], MERGE_ASK]}
                permissions.setdefault(key, []).append(rule)
                report = self.selected({"permissions": permissions})
                risks = self.pushes(report)
                self.assertEqual(len(risks), 1, "expected a finding for the uncovered release command")
                risk, = risks
                self.assertIn(RELEASE_DECISION, self.pushes(json.loads(render(report, "json")))[0]["explanation"])
                self.assertIn(RELEASE_ASK, risk["advice"])
                self.assertNotIn("v1", risk["advice"])

    # Why: #1056, #1344
    def test_release_rule_is_recognized_without_a_cloud_push_note(self):
        home = agent_home(self.root, claude=json.dumps({"permissions": {"ask": [RELEASE_ASK]}}))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("1 thing not checked.", run.stdout)
        self.assertIn("Scripts started in auto mode", section(run.stdout, "Claude Code not checked"))
        self.assertIn("docs/report.md#full-scope)", section(run.stdout, "What the Claude Code report can't see"))
        data = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        report = json.loads(data.stdout)
        self.assertEqual(report["inspection_gaps"], [])
        for scope in (" ".join(report["scope"]), " ".join(full_scope().split())):
            self.assertIn("push, open or merge pull requests, publish releases", scope)
        self.assertNotIn("Cloud sessions, including cloud threads", run.stdout)

    # Why: #678, #1266, #1280, #1789
    def test_selected_auto_mode_warns_in_all_five_formats(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "deny": ["Bash(pkill *)", "Bash(killall *)", "Bash(kill *)"]}})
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
                    self.assertIn("Bash(gh pr create *)", text)
                    if output in ("markdown", "html", "plain"):
                        self.assertIn("Bash rules match the command as written.", text)
                        self.assertIn("A push written another way", text)
                        self.assertEqual(text.count("Bash rules match the command as written"), 1)
                    else:
                        self.assertIn("match the command as written, so a push written another way", text)

    # Why: #678, #1266
    def test_discovered_auto_mode_shows_the_push_finding(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        number = re.search(r"### Claude Code finding (\d+)", block)[1]
        title = re.search(rf"(?m)^{number}\. \[(.*)\]\(#claude-code-finding-{number}\)", run.stdout)[1]
        self.assertEqual(title, "Git and GitHub commands")
        self.assertIn("any branch (including the default branch)", block)
        step, = [line for line in section(run.stdout, "What to change").splitlines() if "the ask rules below" in line]
        self.assertIn(f"#claude-code-finding-{number})", step)
        asks = paste_settings(run.stdout)["permissions"]["ask"]
        self.assertIn("Bash(git push *)", asks)
        self.assertIn("Bash(gh pr create *)", asks)
        self.assertIn("permissions.ask", step)
        self.assertIn(f"[What to change step {step.split('.')[0]}](#what-to-change)", block)
        for words in ("without asking",
                      "A push written another way",
                      "I67", "I64", "settings-1:permissions.defaultMode"):
            self.assertIn(words, block)
        self.assertIn("Bash rules match the command as written.", section(run.stdout, "What to change"))

    # Why: #678, #1345, #1716, #1719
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

        title = "Claude can push to any branch (including the default branch), open pull requests or try merging them and try publishing releases."
        push = ("Claude can push and open pull requests in your working repository without asking. "
                f"{MERGE_AND_RELEASE_DECISION} Merging changes the shared branch. "
                "A push or a pull request publishes commits where others can pull, review, merge or deploy them "
                "before you've seen them.")
        mode = "In auto mode, a classifier, not you, approves Bash commands."
        push_advice = (
            "Add `Bash(git push *)`, `Bash(gh pr create *)`, `Bash(gh pr merge *)` and `Bash(gh release create *)` to `permissions.ask` so "
            "Claude Code normally asks before each push, each new pull request, each pull request merge and each release. Bash rules match the command "
            "as written, so a push written another way, including from a script or a git "
            "alias, or opening pull requests, merging pull requests or publishing releases another way, "
            "such as with `gh api` or from a script, won't trigger the prompt. "
            "Or let Claude push feature branches (see the recipe in the rule link). "
            "Deny `git push *--force*`, `git push -f*`, `git push * -f*` and both destination patterns for main or master. "
            "Ask before or deny `gh pr merge`. A plain push can use the current branch or configured destination. "
            "A leading `+` in a refspec can force an update. Other pushes may run via other spellings, scripts or `gh api`. "
            "Also add `Bash(git -* push)`, `Bash(git -* push *)`, `Bash(npm publish *)`, `Bash(npm -* publish)` "
            "and `Bash(npm -* publish *)` to `permissions.ask`. "
            "Without these rules, auto mode may approve publication. Matching `npm publish` commands normally prompt.")
        protected = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True},
                     "disableAutoMode": "disable"}
        for snapshots, source in ((({}, protected), "settings-1"), ((protected, {}), "settings-2")):
            with self.subTest(source=source):
                report = self.selected(*snapshots)
                entry = f"{source}:permissions.defaultMode"
                self.assert_finding(report, RULE, entry, title=title, explanation=push)
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                self.assertEqual([(item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"],
                                   item["message"]["text"]) for item in results if item["ruleId"] == RULE],
                                 [(entry, f"{title} {push} {mode} {push_advice} [{BRANCH_CHECK}]({branch_url(report)}). "
                                          "Option patterns can match `git -C <folder> push` or another Git command with a `push` argument. "
                                          "Bash rules don't cover MCP tools.")])

    # Why: #678, #712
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

        mode = "settings-1:permissions.defaultMode"
        sandbox = "settings-1:sandbox.enabled"
        for status, settings in ((0, {}), (2, {"sandbox": {"enabled": True}})):
            with self.subTest(settings=settings):
                folder = self.root / str(status)
                folder.mkdir()
                home = agent_home(folder, claude=json.dumps(settings))
                run = run_home(home, "--format", "json", cwd=folder)
                self.assertEqual(run.returncode, status, run.stderr)
                report = json.loads(run.stdout)
                risk, = self.pushes(report)
                self.assertEqual((risk["entry"], risk["configured_evidence"]), (mode, ["absent"]))
                entries = {risk["rule"]: risk["entry"] for risk in report["risks"]}
                self.assertEqual(entries["auto_mode_deletes"], mode)
                self.assertEqual(entries["unsandboxed_reads"], sandbox)
                self.assertEqual(entries["unsandboxed_processes"], sandbox)
                run = run_home(home, "--format", "markdown", cwd=folder)
                self.assertEqual(run.returncode, status, run.stderr)
                block, = [block for block in run.stdout.split("\n\n")
                          if f"`{RULE}`" in block and "· setting" in block]
                self.assertIn(f"setting `{mode}` = `absent`", block)

    # Why: #678
    def test_the_sandbox_does_not_hide_the_warning(self):
        for settings in ({**AUTO, **STRICT}, STRICT):
            with self.subTest(settings=settings):
                risk, = self.pushes(self.selected(settings))
                self.assert_warning(risk)
        home = agent_home(self.root, claude=json.dumps(STRICT))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        risk, = self.pushes(json.loads(run.stdout))
        self.assert_warning(risk)

    # Why: #678
    def test_a_covering_ask_or_deny_rule_clears_the_warning(self):
        for key in ("ask", "deny"):
            rules = ([[rule] for rule in COVERING] + [[push, PR_COVERING[0], MERGE_ASK, RELEASE_ASK] for push in PUSH_COVERING]
                     + [[PUSH_COVERING[0], pr, MERGE_ASK, RELEASE_ASK] for pr in PR_COVERING])
            for covering in rules:
                for settings in ({"permissions": {"defaultMode": "auto", key: covering}},
                                 {"permissions": {key: covering}}):
                    with self.subTest(key=key, rules=covering, settings=settings):
                        self.assertEqual(self.pushes(self.selected(settings)), [])
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": ["Bash(git push *)"],
                                                "deny": ["Bash(gh pr create *)", MERGE_ASK, RELEASE_ASK]}})
        self.assertEqual(self.pushes(report), [])

    # Why: #678, #1345
    def test_one_covered_command_leaves_advice_for_the_other(self):
        for key in ("ask", "deny"):
            for rule in PUSH_COVERING:
                with self.subTest(key=key, rule=rule):
                    risk, = self.pushes(self.selected({"permissions": {"defaultMode": "auto", key: [rule, MERGE_ASK, RELEASE_ASK]}}))
                    self.assertIn(PR_ASK, risk["advice"])
                    self.assertNotIn(ASK, risk["advice"])
                    self.assertIn("open pull requests", risk["title"])
                    self.assertNotIn("any branch", risk["title"])
                    self.assertEqual(risk["incidents"], ["I67", "I64"])
            for rule in PR_COVERING:
                with self.subTest(key=key, rule=rule):
                    risk, = self.pushes(self.selected({"permissions": {"defaultMode": "auto", key: [rule, MERGE_ASK, RELEASE_ASK]}}))
                    self.assertIn(ASK, risk["advice"])
                    self.assertNotIn(PR_ASK, risk["advice"])
                    self.assertIn("any branch", risk["title"])
                    self.assertNotIn("pull request", risk["title"])

    # Why: #1345
    def test_a_trailing_star_without_a_space_covers_commands_that_start_with_its_text(self):
        for key in ("ask", "deny"):
            with self.subTest(key=key, rule="Bash(git push*)"):
                settings = {"permissions": {"defaultMode": "auto", key: ["Bash(git push*)", MERGE_ASK, RELEASE_ASK]}}
                risk, = self.pushes(self.selected(settings))
                self.assertIn(PR_ASK, risk["advice"])
                self.assertNotIn(ASK, risk["advice"])
                self.assertNotIn("any branch", risk["title"])
            with self.subTest(key=key, rule="Bash(gh pr create*)"):
                settings = {"permissions": {"defaultMode": "auto", key: ["Bash(gh pr create*)", MERGE_ASK, RELEASE_ASK]}}
                risk, = self.pushes(self.selected(settings))
                self.assertIn(ASK, risk["advice"])
                self.assertNotIn(PR_ASK, risk["advice"])
                self.assertNotIn("pull request", risk["title"])
            with self.subTest(key=key, rules="all four"):
                settings = {"permissions": {"defaultMode": "auto",
                                            key: ["Bash(git push*)", "Bash(gh pr create*)", "Bash(gh pr merge*)", "Bash(gh release create*)"]}}
                self.assertEqual(self.pushes(self.selected(settings)), [])

    def test_a_trailing_star_after_other_text_leaves_the_warning(self):
        for key in ("ask", "deny"):
            for rule in ("Bash(git pushx*)", "Bash(git push --force*)", "Bash(git push)"):
                with self.subTest(key=key, rule=rule):
                    risk, = self.pushes(self.selected({"permissions": {"defaultMode": "auto", key: [rule]}}))
                    self.assert_warning(risk)

    # Why: #678
    def test_discovery_combines_push_rules_across_files(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        (self.root / ".claude").mkdir()
        self.config(json.dumps({"permissions": {"ask": ["Bash(git push *)", "Bash(gh pr create *)", MERGE_ASK, RELEASE_ASK]}}),
                    ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(self.pushes(json.loads(run.stdout)), [])

    # Why: #678
    def test_disabled_auto_and_other_modes_give_no_warning(self):
        for settings in ({**AUTO, "disableAutoMode": "disable"}, {"permissions": {"disableAutoMode": "disable"}},
                         *({"permissions": {"defaultMode": mode}}
                           for mode in ("default", "plan", "acceptEdits", "bypassPermissions"))):
            with self.subTest(settings=settings):
                report = self.selected(settings, AUTO)
                self.assertEqual([risk["entry"] for risk in self.pushes(report)],
                                 ["settings-2:permissions.defaultMode"])

    # Why: #678
    def test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private(self):
        report = self.selected({"permissions": {
            "defaultMode": "auto", "ask": ["Bash(git push private-remote main)", "Bash(git -C private-dir push *)",
                                           "Bash(gh pr create --base private-branch)"],
            "deny": ["Bash(gitx *)", "Bash(git pushx *)", "Bash(git pu *)", "Bash(gi:*)", "Bash(gh pr cr *)",
                     "Bash(gh -R private-org/repo pr create *)"]}})
        risk, = self.pushes(report)
        self.assert_warning(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertNotIn("private-remote", text)
                self.assertNotIn("private-dir", text)
                self.assertNotIn("private-branch", text)
                self.assertNotIn("private-org", text)

    def feature_notes(self, report):
        return [entry["observations"][0] for entry in report["catalog"]
                if entry["kind"] == "setup note" and "Feature pushes" in entry["observations"][0]]

    # Why: #1716
    def test_feature_pushes_name_the_branch_and_merge_decision(self):
        for branches, destinations in (("main", MAIN), ("master", MASTER), ("main and master", MAIN + MASTER)):
            for key, action in (("ask", "ask before"), ("deny", "deny")):
                for merge in (MERGE_ASK, "Bash(gh pr merge:*)", "Bash(gh pr merge*)", "Bash(gh pr:*)", "Bash(gh *)"):
                    with self.subTest(branches=branches, key=key, merge=merge):
                        permissions = {"deny": FORCE + destinations, "ask": [RELEASE_ASK]}
                        permissions[key].append(merge)
                        report = self.selected({"permissions": permissions})
                        self.assertEqual(self.pushes(report), [])
                        note, = self.feature_notes(report)
                        self.assertIn("explicit pushes to " + branches, note)
                        self.assertIn(action + " `gh pr merge`", note)
                        self.assertEqual("may still open pull requests" in note, "merge" in merge)
                        self.assertNotIn("permissions.deny", " ".join(report["inspection_gaps"]))

    # Why: #1716
    def test_feature_pushes_list_only_missing_parts(self):
        for destinations in (MAIN, MASTER):
            recipe = FORCE + destinations + [MERGE_ASK]
            for missing in recipe:
                for key in ("allow", "ask") if missing != MERGE_ASK else ("allow",):
                    with self.subTest(missing=missing, key=key):
                        rules = [part for part in recipe if part != missing]
                        report = self.selected({"permissions": {"deny": rules, key: [missing]}})
                        risk, = self.pushes(report)
                        self.assertIn(ASK, risk["advice"])
                        self.assertEqual(self.feature_notes(report), [])
                        choice = risk["advice"].split("let Claude push feature branches", 1)[-1]
                        self.assertIn("let Claude push feature branches", risk["advice"])
                        for part in recipe:
                            self.assertEqual(part[5:-1].removesuffix(" *") in choice, part == missing)
        report = self.selected({"permissions": {"deny": FORCE + [MAIN[0], MASTER[1], MERGE_ASK,
                                                                 "Bash(git push private-x*)", "Read(private-y)",
                                                                 "Bash(private-z"]}})
        risk, = self.pushes(report)
        self.assertIn("git push *:main", risk["advice"])
        self.assertIn("git push * master", risk["advice"])
        gaps = " ".join(report["inspection_gaps"])
        self.assertIn("Rules 7 and 8 in permissions.deny", gaps)
        self.assertIn("Rule 9 in permissions.deny", gaps)
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            self.assertNotIn("private-", render(report, fmt))

    # Why: #1716
    def test_feature_pushes_keep_release_and_web_findings_in_each_format(self):
        for complete in (False, True):
            permissions = {"defaultMode": "auto", "allow": ["Bash(curl *)"], "ask": [MERGE_ASK],
                           "deny": FORCE + (MAIN if complete else MAIN[:1])}
            report = self.selected({"permissions": permissions})
            risk, = self.pushes(report)
            self.assertEqual(risk["incidents"], [] if complete else ["I67", "I64"])
            self.assertIn(RELEASE_ASK, risk["advice"])
            self.assertEqual(ASK in risk["advice"], not complete)
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(complete=complete, fmt=fmt):
                    text = render(report, fmt)
                    web = "A web page could get Claude to share your project files."
                    self.assertLess(text.index(web), text.index(risk["title"]))
                    if fmt == "sarif":
                        run, = json.loads(text)["runs"]
                        if complete:
                            notes = run["invocations"][0]["toolExecutionNotifications"]
                            note, = [row for row in notes if "Feature pushes" in row["message"]["text"]]
                            self.assertEqual(note["level"], "note")
                            text = note["message"]["text"]
                        else:
                            row, = [row for row in run["results"] if row["ruleId"] == RULE]
                            text = row["message"]["text"]
                    if fmt == "json":
                        data = json.loads(text)
                        text = self.feature_notes(data)[0] if complete else self.pushes(data)[0]["advice"]
                    if fmt in ("markdown", "plain", "html"):
                        self.assertEqual(text.count("Feature pushes remain possible"), int(complete))
                        self.assertIn(RELEASE_ASK, text)
                    for words in ("plain push", "current branch", "configured destination", "+", "force an update",
                                  "other spellings", "scripts", "gh api",
                                  "Feature pushes" if complete else "git push *:main"):
                        self.assertIn(words, text)

    # Why: #1716
    def test_feature_pushes_combine_discovery_but_keep_selected_files_independent(self):
        home = agent_home(self.root, codex="", claude=json.dumps({"permissions": {
            "defaultMode": "auto", "allow": ["Bash(curl *)"], "deny": FORCE}}))
        folder = self.root / ".claude"
        folder.mkdir()
        project = self.config(json.dumps({"permissions": {"deny": MAIN + [MERGE_ASK, RELEASE_ASK]}}),
                              ".claude/settings.json")
        self.config("Never push.", "CLAUDE.md")
        user = home / ".claude/settings.json"
        for custom in (False, True):
            if custom:
                user.parent.rename(home / "custom")
                user = home / "custom/settings.json"
            env = {"CLAUDE_CONFIG_DIR": str(user.parent)} if custom else {}
            run = run_home(home, "--format", "json", cwd=self.root, **env)
            self.assertEqual(run.returncode, 2, run.stderr)
            _, report = json.loads(run.stdout)["reports"]
            self.assertEqual(self.pushes(report), [])
            self.assertIn("explicit pushes to main", self.feature_notes(report)[0])
            self.assertIn("unenforced_push_instruction", [risk["rule"] for risk in report["risks"]])
            markdown = run_home(home, "--format", "markdown", cwd=self.root, **env).stdout
            self.assertEqual(markdown.count(f'{len(report["risks"])} findings,'), 2)
            self.assertIn("A web page could get Claude", markdown.splitlines()[1])
        args = ("--agent", "claude", "--format", "json")
        run = run_home(home, *args, "--config", str(user), "--config", str(project), cwd=self.root)
        selected = json.loads(run.stdout)
        self.assertEqual(self.feature_notes(selected), [])
        self.assertEqual(len(self.pushes(selected)), 2)
        local = self.config(json.dumps({"permissions": {"deny": FORCE + MAIN + [MERGE_ASK, RELEASE_ASK]}}),
                            ".claude/settings.local.json")
        self.config("""import sys
def trap(event, args):
    if event == "open" and str(args[0]).endswith("settings.local.json"):
        raise SystemExit(77)
sys.addaudithook(trap)
import stay_safe_system_fixture
""", "sitecustomize.py")
        run = run_home(home, *args, cwd=self.root, PYTHONPATH=str(self.root) + os.pathsep + fixture_pythonpath(), **env)
        self.assertEqual(run.returncode, 2, run.stderr)
        data = json.loads(run.stdout)
        self.assertIn("settings.local.json", " ".join(data["inspection_gaps"]))
        self.assertEqual(self.feature_notes(data), [])
        for path in (local, self.config(local.read_text(), "profile.json")):
            data = json.loads(run_home(home, *args, "--config", str(path), cwd=self.root).stdout)
            self.assertEqual(self.pushes(data), [])
            self.assertIn("explicit pushes to main", self.feature_notes(data)[0])

    # Why: #1716
    def test_feature_pushes_respect_mode_whole_push_and_managed_only_policy(self):
        rules = FORCE + MAIN + [MERGE_ASK, RELEASE_ASK]
        for permissions in ({"defaultMode": "default"}, {"ask": [PUSH_COVERING[0]]}):
            report = self.selected({"permissions": {"deny": rules, **permissions}})
            self.assertEqual(self.feature_notes(report), [])
            if "ask" in permissions:
                risk, = self.pushes(report)
                self.assertIn(PR_ASK, risk["advice"])
                self.assertNotIn("feature branches", risk["advice"])
        path = self.config(json.dumps({"permissions": {"defaultMode": "auto", "deny": rules}}))
        document = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                          {"allowManagedPermissionRulesOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        self.assertEqual(self.feature_notes(report), [])
        risk, = self.pushes(report)
        self.assertIn("managed", risk["advice"])

    # Why: #1716
    def test_feature_pushes_show_deny_before_ask_and_keep_creation_separate(self):
        report = self.selected({"permissions": {"deny": FORCE + MAIN + [MERGE_ASK],
                                                 "ask": [MERGE_ASK, PR_COVERING[0], RELEASE_ASK]}})
        self.assertEqual(self.pushes(report), [])
        note, = self.feature_notes(report)
        self.assertIn("deny `gh pr merge`", note)
        self.assertNotIn("may still open pull requests", note)

    # Why: #1716, #1719
    def test_managed_push_advice_replaces_local_edits_in_opening_and_exports(self):
        path = self.config(json.dumps(AUTO))
        for locked in (True, False):
            policy = {"allowManagedPermissionRulesOnly": True} if locked else {}
            document = claude.ManagedDocument("file", self.root / "managed-settings.json", policy)
            with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                    claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                    claude, "read_managed_documents", return_value=[document]):
                report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
            markdown = render(report, "markdown")
            opening = section(markdown, "What to change")
            block, = [part for part in section(markdown, "Claude Code findings").split("\n---\n") if RULE in part]
            data = json.loads(render(report, "json"))
            risk, = self.pushes(data)
            run, = json.loads(render(report, "sarif"))["runs"]
            result, = [row for row in run["results"] if row["ruleId"] == RULE]
            for view in (opening, json.dumps(data["grouped_changes"]["edits"]), risk["advice"], result["message"]["text"]):
                with self.subTest(locked=locked, view=view[:30]):
                    for rule in (PUSH_COVERING[0], PR_COVERING[0], MERGE_ASK, RELEASE_ASK):
                        self.assertEqual(rule in view, not locked)
            for view in (block, risk["advice"], result["message"]["text"]):
                with self.subTest(locked=locked, view=view[:30]):
                    self.assertIn(branch_url(report), view)
                    self.assertEqual("Ask your administrator" in view, locked)
                    self.assertEqual("let Claude push feature branches" in view, not locked)
                    if locked:
                        self.assertNotIn("permissions.ask", view)
                        self.assertNotIn("Claude Code asks before", view)

    # Why: #1719
    def test_github_branch_check_prefers_push_advice_then_setup_once_in_each_format(self):
        complete = {"permissions": {"deny": FORCE + MAIN + [MERGE_ASK]}}
        release = {"permissions": {"ask": [PUSH_COVERING[0], PR_COVERING[0], MERGE_ASK]}}
        merge = {"permissions": {"ask": [PUSH_COVERING[0], PR_COVERING[0], RELEASE_ASK]}}
        for settings, location in (((AUTO,), "advice"), ((merge,), "advice"), ((AUTO, AUTO), "advice"),
                                   ((complete, AUTO), "advice"), ((AUTO, complete), "advice"),
                                   ((complete,), "setup"), ((complete, complete), "setup"),
                                   ((release, complete), "setup"), ((release,), None),
                                   (({"permissions": {"defaultMode": "plan"}},), None)):
            report = self.selected(*settings)
            url = branch_url(report)
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(settings=settings, fmt=fmt):
                    text = render(report, fmt)
                    self.assertEqual(text.count(BRANCH_PATH), int(bool(location)))
                    if not location:
                        continue
                    if fmt == "json":
                        data = json.loads(text)
                        views = (self.feature_notes(data) if location == "setup" else
                                 [risk["advice"] for risk in self.pushes(data) if risk["incidents"]])
                    elif fmt == "sarif":
                        run, = json.loads(text)["runs"]
                        rows = (run["invocations"][0]["toolExecutionNotifications"] if location == "setup" else
                                [row for row in run["results"] if row["ruleId"] == RULE])
                        views = [row["message"]["text"] for row in rows]
                    else:
                        marker = "Feature pushes remain possible" if location == "setup" else "What to do:"
                        views = [line for line in text.splitlines() if marker in line]
                    view, = [line for line in views if BRANCH_CHECK in line]
                    self.assertIn(url, view)
                    if fmt == "html":
                        self.assertIn(f'href="{url}"', view)
                    if fmt == "markdown":
                        self.assertIn(f"[{BRANCH_CHECK}]({url})", view)

    # Why: #1719
    def test_github_branch_check_reaches_the_read_only_command(self):
        with patch("stay_safe.provenance.source_revision", return_value=(None, None)):
            report = self.selected(AUTO)
        self.assertIsNone(report["provenance"]["source_revision"])
        url = "https://github.com/chalkbadger/stay-safe/blob/main/docs/rules.md#check-github-branch-rules"
        self.assertIn(f"[{BRANCH_CHECK}]({url})", section(render(report, "markdown"), "Claude Code findings"))

        reference = (ROOT / "docs/rules.md").read_text(encoding="utf-8")
        push = reference.split("\n## auto_mode_pushes\n")[1].split("\n## ")[0]
        heading = "### Check GitHub branch rules\n"
        self.assertIn(heading, push)
        guide = push.split(heading)[1].split("\n### ")[0]
        self.assertIn("gh api 'repos/{owner}/{repo}/rules/branches/main' --jq '.[].type'", guide)
        for name in ("master", "pull_request", "non_fast_forward", "required_status_checks"):
            self.assertIn(f"`{name}`", guide)

    # Why: #1719
    def test_github_branch_check_is_text_without_process_or_network_access(self):
        home = agent_home(self.root, codex="", claude=json.dumps(AUTO))
        run, record = trapped_run(ROOT, home, self.root, self.root / "record.json",
                                  "--format", "markdown", forbid_network=True)
        self.assertEqual(record, {"started": [], "status": 2}, run.stderr)
        self.assertEqual(run.stdout.count(BRANCH_PATH), 1)
        self.assertIn(BRANCH_CHECK, section(run.stdout, "Claude Code findings"))

    # Why: #992
    def test_auto_bash_asks_have_one_background_exception_even_without_a_finding(self):
        for rules in ([], ["Bash"], ["Bash(*)"], ["Bash(gh *)", "Bash(git push:*)"],
                      ["Bash(gh*)", "Bash(git push *)"]):
            report = self.selected({"permissions": {"defaultMode": "auto", "ask": rules}})
            if rules:
                self.assert_no_finding(report, RULE)
            for output in ("markdown", "plain", "json", "sarif"):
                with self.subTest(rules=rules, output=output):
                    text = render(report, output).replace("`", "")
                    self.assertEqual(text.count("background subagent"), 1)
                    for part in ("2.1.352", "reported", "unverified", "Bash ask", "permissions.deny",
                                 "leave auto mode", "session prompts"):
                        self.assertIn(part, text)
                    self.assertNotIn("Claude Code asks before each push", text)
                    if not rules:
                        self.assertIn("normally asks before each push", text)
                        self.assertIn("Matching npm publish commands normally prompt", text)
        denied = {"permissions": {"defaultMode": "auto", "deny": ["Bash"]}}
        manual = {"permissions": {"defaultMode": "default", "ask": ["Bash"]}}
        for output in ("markdown", "plain", "json", "sarif"):
            self.assertNotIn("background subagent", render(self.selected(denied, manual), output))
            text = render(self.selected(AUTO, manual, AUTO), output)
            self.assertEqual(text.count("background subagent"), 2)
            if output == "sarif":
                notes = json.loads(text)["runs"][0]["properties"]["autoModeBashAsks"]
                self.assertEqual(set(notes), {"settings-1", "settings-3"})

    # Why: #992
    def test_discovered_auto_grouped_bash_advice_qualifies_prompts(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "auto", "allow": ["Bash(npm *)"]}}))
        report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        opening = section(render(report), "What to change")
        self.assertIn("Matching calls normally prompt you.", opening)
        self.assertNotIn("background subagent", opening)
