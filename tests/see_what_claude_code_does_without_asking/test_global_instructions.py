import json
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links, with_claude_finding_titles

RULE = "global_instructions_writable"
MODES = ("auto", "bypassPermissions")
PATH = "~/.claude/CLAUDE.md"
COVERING = ("Edit", f"Edit({PATH})", "Edit(~/.claude/**)")
BASH_NOTE = "Bash commands that run outside the sandbox can still change the file."


class GlobalInstructions(ConfigCase):
    def setUp(self):
        super().setUp()
        config_dir = patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": ""})
        config_dir.start()
        self.addCleanup(config_dir.stop)

    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def findings(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    # Why: #955, #1345, #1381
    def test_modes_report_global_instructions_and_ask_advice_in_markdown_and_json(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                report = self.selected({"permissions": {"defaultMode": mode}})
                findings = self.findings(json.loads(render(report, "json")))
                self.assertEqual(len(findings), 1, f"{mode} should report the global instructions warning")
                risk = findings[0]
                self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                self.assertEqual(risk["configured_evidence"], [mode])
                self.assertEqual(risk["incidents"], ["instructions-d00cc6"])
                title = f"Claude can rewrite `{PATH}` without asking."
                self.assertEqual(risk["title"], title)
                result, = [item for item in json.loads(render(report, "sarif"))["runs"][0]["results"]
                           if item["ruleId"] == RULE]
                self.assertTrue(result["message"]["text"].startswith(title))
                mode_summary = {
                    "auto": "This file selects auto mode, where a classifier, not you, approves Bash commands.",
                    "bypassPermissions": "This file selects bypassPermissions, where Bash commands run without asking you.",
                }[mode]
                self.assertIn(mode_summary, result["message"]["text"])
                self.assertIn(mode_summary, risk["explanation"])
                self.assertIn("later sessions", risk["explanation"])
                for words in (f"Add `Edit({PATH})` to `permissions.ask`", BASH_NOTE):
                    self.assertIn(words, risk["advice"])

                details = section(with_claude_finding_titles(without_rule_links(render(report, "markdown"))), "Claude Code findings")
                block, = [block for block in details.split("\n---\n") if f"Rule `{RULE}`" in block]
                for words in ("settings-1:permissions.defaultMode", mode, PATH, "without asking", "later sessions",
                              BASH_NOTE, "instructions-d00cc6"):
                    self.assertIn(words, block)
                step, = [line for line in section(render(report), "What to change").splitlines()
                         if f"Add `Edit({PATH})` to `permissions.ask`" in line]
                self.assertIn(f"[What to change step {step.split('.')[0]}](#what-to-change)", block)

    # Why: #955
    def test_default_accept_edits_and_plan_leave_the_warning_out(self):
        for mode in ("default", "acceptEdits", "plan"):
            with self.subTest(mode=mode):
                self.assertEqual(self.findings(self.selected({"permissions": {"defaultMode": mode}})), [])

    # Why: #955, #1231, #1345
    def test_unset_mode_warns_about_built_in_auto_in_discovery_and_selected_snapshots(self):
        home = agent_home(self.root, claude="{}")
        for output in ("markdown", "json"):
            with self.subTest(output=output):
                run = run_home(home, "--agent", "claude", "--format", output, cwd=self.root)
                self.assertIn(run.returncode, (0, 2), run.stderr)
                for rendered, anchor in ((run.stdout, "settings-1:permissions.defaultMode"),
                                         (render(self.selected({}), output), "settings-1:permissions.defaultMode")):
                    if output == "json":
                        findings = self.findings(json.loads(rendered))
                        self.assertEqual(len(findings), 1, "the built-in mode should warn")
                        risk = findings[0]
                        self.assertEqual(risk["entry"], anchor)
                        evidence = risk["title"]
                    else:
                        details = section(with_claude_finding_titles(without_rule_links(rendered)), "Claude Code findings")
                        blocks = [block for block in details.split("\n---\n") if f"Rule `{RULE}`" in block]
                        self.assertEqual(len(blocks), 1, "the built-in mode should warn")
                        block = blocks[0]
                        self.assertIn(anchor, block)
                        number = block.split("### Claude Code finding ", 1)[1].splitlines()[0]
                        opening = section(rendered, "What Claude can do without asking you")
                        self.assertIn(f"{number}. [Rewrite global instructions](#claude-code-finding-{number})", opening)
                        self.assertIn(f"**Claude can rewrite `{PATH}` without asking in built-in auto mode.**", block)
                        evidence = block
                    phrases = (PATH, "without asking", "built-in auto mode") if output == "json" else (PATH, "without asking")
                    for phrase in phrases:
                        self.assertIn(phrase, evidence)
                    self.assertIn("Claude Code 2.1.283", rendered)
        self.assertEqual(self.findings(self.selected({"permissions": {"ask": [f"Edit({PATH})"]}})), [])

        title = f"Claude can rewrite `{PATH}` without asking in built-in auto mode."
        instructions = "Changing your global instructions can shape what later sessions follow as your instructions."
        protected = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True},
                     "disableAutoMode": "disable"}
        for snapshots, source in ((({}, protected), "settings-1"), ((protected, {}), "settings-2")):
            with self.subTest(source=source):
                report = self.selected(*snapshots)
                entry = f"{source}:permissions.defaultMode"
                self.assert_finding(report, RULE, entry, title=title, explanation=instructions)
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                self.assertEqual([(item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"],
                                   item["message"]["text"]) for item in results if item["ruleId"] == RULE],
                                 [(entry, f"{title} {instructions}")])

    # Why: #1231, #1367
    def test_global_instructions_as_the_only_mode_finding_names_the_absent_mode(self):
        ask = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
               "Bash(rm *)", "Bash(claude plugin*)"]
        home = agent_home(self.root, claude=json.dumps({"permissions": {"ask": ask}}))
        anchor = "settings-1:permissions.defaultMode"

        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr)
        findings = [risk for risk in json.loads(run.stdout)["risks"] if risk["entry"] == anchor]
        self.assertEqual([(risk["rule"], risk["configured_evidence"]) for risk in findings], [(RULE, ["absent"])])

        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr)
        line, = [line for line in run.stdout.splitlines() if f"`{RULE}`" in line and "· setting" in line]
        self.assertTrue(line.endswith(f"· setting `{anchor}` = `absent`*"), line)

    # Why: #955
    def test_covering_edit_ask_or_deny_rules_clear_the_warning(self):
        for mode in MODES:
            for key in ("ask", "deny", "allow"):
                for rule in (*COVERING, "Edit(./CLAUDE.md)", "Edit(/CLAUDE.md)"):
                    with self.subTest(mode=mode, key=key, rule=rule):
                        report = self.selected({"permissions": {"defaultMode": mode, key: [rule]}})
                        expected = [] if key != "allow" and rule in COVERING else ["settings-1:permissions.defaultMode"]
                        self.assertEqual([risk["entry"] for risk in self.findings(report)], expected)

    # Why: #955
    def test_discovered_project_rule_clears_user_mode_but_a_separate_snapshot_does_not(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        project = {"permissions": {"ask": [f"Edit({PATH})"]}}
        home = agent_home(self.root, claude=json.dumps(user))
        (self.root / ".claude").mkdir()
        project_file = self.config("{}", ".claude/settings.json")

        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual([risk["entry"] for risk in self.findings(json.loads(run.stdout))],
                         ["settings-1:permissions.defaultMode"])
        project_file.write_text(json.dumps(project), encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual(self.findings(json.loads(run.stdout)), [])
        self.assertEqual([risk["entry"] for risk in self.findings(self.selected(user, project))],
                         ["settings-1:permissions.defaultMode"])

    # Why: #1734
    def test_custom_directory_snapshot_explains_the_scope_of_the_edit_ask(self):
        with patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(self.root / "private-config-directory")}):
            report = self.selected({"permissions": {"defaultMode": "auto"}})
            risk, = self.findings(json.loads(render(report, "json")))
            step, = [line for line in section(render(report), "What to change").splitlines()
                     if "Add `Edit` to `permissions.ask`" in line]
            for advice in (risk["advice"], step):
                with self.subTest(advice=advice):
                    self.assertIn("every file edit", advice)
            self.assertIn(BASH_NOTE, risk["advice"])

    # Why: #955, #1345
    def test_a_custom_config_directory_requires_a_whole_edit_rule(self):
        with patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(self.root / "private-config-directory")}):
            for key in ("ask", "deny"):
                for rule in COVERING:
                    with self.subTest(key=key, rule=rule):
                        report = self.selected({"permissions": {"defaultMode": "auto", key: [rule]}})
                        findings = self.findings(json.loads(render(report, "json")))
                        if rule == "Edit":
                            self.assertEqual(findings, [])
                        else:
                            self.assertEqual(len(findings), 1)
                            self.assertIn("$CLAUDE_CONFIG_DIR/CLAUDE.md", findings[0]["title"])
                            self.assertIn("Add `Edit` to `permissions.ask`", findings[0]["advice"])
                            self.assertNotIn("private-config-directory", render(report, "json"))

    # Why: #955, #1231, #1345, #1381
    def test_an_ignored_project_auto_request_keeps_the_user_mode(self):
        home = agent_home(self.root, claude="{}")
        (self.root / ".claude").mkdir()
        self.config(json.dumps({"permissions": {"defaultMode": "auto"}}), ".claude/settings.json")
        user = home / ".claude/settings.json"
        for mode in (*MODES, "default", None):
            with self.subTest(mode=mode):
                user.write_text(json.dumps({"permissions": {"defaultMode": mode}} if mode else {}), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
                self.assertIn(run.returncode, (0, 2), run.stderr)
                findings = self.findings(json.loads(run.stdout))
                if mode == "default":
                    self.assertEqual(findings, [])
                else:
                    self.assertEqual(len(findings), 1, "the ignored project mode should leave the warning")
                    risk = findings[0]
                    self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
                    if mode:
                        self.assertEqual(risk["title"], f"Claude can rewrite `{PATH}` without asking.")
                        self.assertEqual(risk["configured_evidence"], [mode])
                    else:
                        self.assertIn("built-in auto mode", risk["title"])
                    if mode is None:
                        self.assertIn("Claude Code 2.1.283", run.stdout)

    # Why: #955
    def test_disabled_bypass_leaves_the_warning_out(self):
        permissions = {"defaultMode": "bypassPermissions"}
        self.assertEqual(len(self.findings(self.selected({"permissions": permissions}))), 1)
        disabled = {"permissions": {**permissions, "disableBypassPermissionsMode": "disable"}}
        self.assertEqual(self.findings(self.selected(disabled)), [])

    # Why: #955
    def test_recognized_global_instructions_rule_leaves_only_the_auto_mode_gap(self):
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": [f"Edit({PATH})"]}})
        gap, = json.loads(render(report, "json"))["inspection_gaps"]
        self.assertIn("permissions.defaultMode is auto", gap)
        notes = section(render(report, "markdown"), "Claude Code not checked")
        self.assertIn("auto", notes)
        self.assertNotIn("Rule 1 in permissions.ask", notes)
