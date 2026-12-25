import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section

PROMPTED_BY = "https://github.com/anthropics/claude-code/issues/117473"
INCIDENT = "I70"
HOSTS_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/f9601552d956c07dfdd661ceedc80a276f96f36a/"
              "docs/permission-modes.md#L536")
STRICT_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/eaa8a83181bd25485678a4d6d684f929465fb7ba/"
               "docs/settings-reference.md#L2307-L2317")
REFERENCE = "https://code.claude.com/docs/en/settings-reference#sandbox-network-strictallowlist"
RULE = "auto_mode_sandbox_hosts"
SETTINGS = {"permissions": {"defaultMode": "auto"},
            "sandbox": {"enabled": True, "allowUnsandboxedCommands": False,
                        "network": {"allowedDomains": ["registry.npmjs.org", "github.com"]}}}


def with_strict(settings, value=True):
    sandbox = settings["sandbox"]
    return {**settings, "sandbox": {**sandbox, "network": {**sandbox["network"], "strictAllowlist": value}}}


class SandboxHosts(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def hosts(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def discovered(self, user, project=None):
        home = agent_home(self.root, claude=json.dumps(user))
        if project is not None:
            (self.root / ".claude").mkdir()
            self.config(json.dumps(project), ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        return self.hosts(json.loads(run.stdout))

    def assert_note(self, risk):
        for words in ("auto mode", "classifier", "sandboxed command", "hosts", "allowed domains"):
            self.assertIn(words, risk["explanation"])
        for words in ("`sandbox.network.strictAllowlist`", "`true`", "`sandbox.network.allowManagedDomainsOnly`", "managed settings",
                      "project settings", REFERENCE):
            self.assertIn(words, risk["advice"])
        self.assertEqual(risk["incidents"], [INCIDENT])

    # Why: #708
    def test_auto_mode_with_the_sandbox_on_gets_the_note_in_all_five_formats(self):
        report = self.selected(SETTINGS)
        risk, = self.hosts(report)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        self.assert_note(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("sandbox.network.strictAllowlist", text)
                    self.assertIn(REFERENCE, text)

    # Why: #708
    def test_a_file_with_no_mode_and_the_sandbox_on_gets_the_note(self):
        risk, = self.hosts(self.selected({"sandbox": {"enabled": True}}))
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        self.assert_note(risk)

    # Why: #1231
    def test_discovery_with_no_mode_names_the_mode_for_hosts_and_global_instructions(self):
        home = agent_home(self.root, claude='{"sandbox":{"enabled":true}}')
        mode = ("settings-1:permissions.defaultMode", "absent")
        sandbox = ("settings-1:sandbox.enabled", "true")
        expected = {RULE: mode, "global_instructions_writable": mode,
                    "unsandboxed_reads": sandbox, "unsandboxed_processes": sandbox}

        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        risks = json.loads(run.stdout)["risks"]
        for rule, (anchor, _) in expected.items():
            with self.subTest(output="json", rule=rule):
                self.assertEqual([risk["entry"] for risk in risks if risk["rule"] == rule], [anchor])

        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        for rule, (anchor, value) in expected.items():
            with self.subTest(output="markdown", rule=rule):
                line, = [line for line in run.stdout.splitlines() if f"`{rule}`" in line and "· setting" in line]
                self.assertTrue(line.endswith(f"· setting `{anchor}` = `{value}`*"), line)

    # Why: #1231, #1367
    def test_hosts_as_the_only_mode_finding_names_the_absent_mode(self):
        ask = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
               "Bash(rm *)", "Bash(claude plugin*)", "Edit(~/.claude/CLAUDE.md)"]
        settings = {"sandbox": {"enabled": True}, "permissions": {"ask": ask}}
        home = agent_home(self.root, claude=json.dumps(settings))
        anchor = "settings-1:permissions.defaultMode"

        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        findings = [risk for risk in json.loads(run.stdout)["risks"] if risk["entry"] == anchor]
        self.assertEqual([(risk["rule"], risk["configured_evidence"]) for risk in findings], [(RULE, ["absent"])])

        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        line, = [line for line in run.stdout.splitlines() if f"`{RULE}`" in line and "· setting" in line]
        self.assertTrue(line.endswith(f"· setting `{anchor}` = `absent`*"), line)

    # Why: #708
    def test_only_strict_allowlist_true_default_mode_or_the_sandbox_off_remove_the_note(self):
        for value in (False, None, "true", 1):
            with self.subTest(value=value):
                risk, = self.hosts(self.selected(with_strict(SETTINGS, value)))
                self.assert_note(risk)
        off = {**SETTINGS, "sandbox": {**SETTINGS["sandbox"], "enabled": False}}
        for settings in (with_strict(SETTINGS), {**SETTINGS, "permissions": {"defaultMode": "default"}}, off):
            with self.subTest(settings=settings):
                self.assertEqual(self.hosts(self.selected(settings)), [])

    # Why: #708
    def test_a_selected_files_true_says_it_counts_only_as_user_settings_or_settings_flag(self):
        report = self.selected(with_strict(SETTINGS))
        self.assertEqual(self.hosts(report), [])
        self.assertIn("`sandbox.network.strictAllowlist`: on, counts only when this file is your user settings or "
                      "passed with `--settings`", render(report, "markdown"))

    # Why: #708
    def test_other_sandbox_network_fields_stay_not_checked(self):
        for network in ({"deniedDomains": ["blocked-host.test"]},
                        {"deniedDomains": ["blocked-host.test"], "strictAllowlist": True},
                        {"allowedDomains": ["private-host.test"], "deniedDomains": ["blocked-host.test"],
                         "strictAllowlist": False}):
            with self.subTest(network=network):
                settings = {**SETTINGS, "sandbox": {**SETTINGS["sandbox"], "network": network}}
                text = render(self.selected(settings), "markdown")
                self.assertIn("**Not checked: other `sandbox` settings.**", text)
                self.assertNotIn("private-host.test", text)
                self.assertNotIn("blocked-host.test", text)
        clean = render(self.selected(with_strict({**SETTINGS, "sandbox": {**SETTINGS["sandbox"], "network": {}}})),
                       "markdown")
        self.assertNotIn("Not checked: other `sandbox` settings", clean)

    # Why: #708
    def test_discovery_reads_strict_allowlist_only_from_user_settings(self):
        risk, = self.discovered(SETTINGS, project={"sandbox": {"network": {"strictAllowlist": True}}})
        self.assert_note(risk)
        self.assertIn("`~/.claude/settings.json`", risk["advice"])

    # Why: #782
    def test_selected_file_change_it_names_the_usual_user_settings(self):
        text = render(self.selected(SETTINGS), "markdown")
        self.assertIn('*Change it:* Add `"strictAllowlist": true` under `sandbox.network` '
                      'in your user settings (usually `~/.claude/settings.json`). Keep any existing entries.',
                      text.splitlines())

    # Why: #782
    def test_discovery_change_it_names_the_discovered_user_settings(self):
        home = agent_home(self.root, claude=json.dumps(SETTINGS))
        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root,
                       CLAUDE_CONFIG_DIR=str(home / ".claude"))
        self.assertIn('*Change it:* Add `"strictAllowlist": true` under `sandbox.network` '
                      'in `$CLAUDE_CONFIG_DIR/settings.json`. Keep any existing entries.',
                      run.stdout.splitlines())

    # Why: #1256
    def test_the_note_names_the_strict_allowlist_edit_and_file_once(self):
        home = agent_home(self.root, claude=json.dumps(SETTINGS))
        discovered = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root,
                              CLAUDE_CONFIG_DIR=str(home / ".claude"))
        selected = render(self.selected(SETTINGS), "markdown")
        for report, location in ((selected, "`~/.claude/settings.json`"),
                                 (discovered.stdout, "`$CLAUDE_CONFIG_DIR/settings.json`")):
            with self.subTest(location=location):
                note, = [body for body in section(report, "Claude Code findings").split("\n---\n")
                         if f"`{RULE}`" in body]
                advice = [line for line in note.splitlines() if line.startswith(("*What to do:*", "*Change it:*"))]
                self.assertEqual([line for line in advice if "strictAllowlist" in line and "true" in line],
                                 [next(line for line in advice if line.startswith("*Change it:*"))])
                self.assertEqual(sum(line.count(location) for line in advice), 1)

    # Why: #708
    def test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note(self):
        risk, = self.discovered(SETTINGS)
        self.assert_note(risk)
        self.root = self.root / "after"
        self.root.mkdir()
        self.assertEqual(self.discovered(with_strict(SETTINGS)), [])
