import json
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links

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

    # Why: #955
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
                for words in (PATH, "without asking", "later sessions"):
                    self.assertIn(words, risk["explanation"])
                for words in (f"Add `Edit({PATH})` to `permissions.ask`", BASH_NOTE):
                    self.assertIn(words, risk["advice"])

                details = section(without_rule_links(render(report, "markdown")), "Claude Code findings")
                block, = [block for block in details.split("\n---\n") if f"Rule `{RULE}`" in block]
                for words in ("settings-1:permissions.defaultMode", mode, PATH, "without asking", "later sessions",
                              f"Add `Edit({PATH})` to `permissions.ask`", BASH_NOTE, "instructions-d00cc6"):
                    self.assertIn(words, block)

    # Why: #955
    def test_other_modes_and_absent_mode_leave_the_warning_out(self):
        for settings in ({}, *({"permissions": {"defaultMode": mode}} for mode in ("default", "acceptEdits", "plan"))):
            with self.subTest(settings=settings):
                self.assertEqual(self.findings(self.selected(settings)), [])
        home = agent_home(self.root, claude="{}")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual(self.findings(json.loads(run.stdout)), [])

    # Why: #955
    def test_only_recognized_edit_rules_in_ask_or_deny_clear_the_warning(self):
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

    # Why: #955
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
                            self.assertIn("$CLAUDE_CONFIG_DIR/CLAUDE.md", findings[0]["explanation"])
                            self.assertIn("Add `Edit` to `permissions.ask`", findings[0]["advice"])
                            self.assertNotIn("private-config-directory", render(report, "json"))

    # Why: #955
    def test_a_project_auto_request_does_not_select_auto(self):
        home = agent_home(self.root, claude="{}")
        (self.root / ".claude").mkdir()
        self.config(json.dumps({"permissions": {"defaultMode": "auto"}}), ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual(self.findings(json.loads(run.stdout)), [])
