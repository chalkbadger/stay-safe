import json
import re

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.managed_settings import ManagedSettingsCase
from tests.support import ROOT, ConfigCase, agent_home, run_home, section, without_rule_links

ADMIN_REPORT = "https://github.com/anthropics/claude-code/issues/117158"
WINDOWS_REPORT = "https://github.com/anthropics/claude-code/issues/117221"
INCIDENT = "I11"
RULE = "sandbox_fallback"
ISSUE_SETTINGS = {"permissions": {"defaultMode": "default"},
                  "sandbox": {"enabled": True, "allowUnsandboxedCommands": False}}
FAIL = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}}


def with_sandbox(settings, **values):
    return {**settings, "sandbox": {**settings.get("sandbox", {}), **values}}


class SandboxFallback(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def fallbacks(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def discovered(self, user, project=None, name="case", local=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=None if user is None else json.dumps(user))
        (home / ".claude").mkdir(exist_ok=True)
        if project is not None or local is not None:
            (root / ".claude").mkdir()
        for file, value in (("settings.json", project), ("settings.local.json", local)):
            if value is not None:
                text = value if isinstance(value, str) else json.dumps(value)
                (root / ".claude" / file).write_text(text, encoding="utf-8")
        return run_home(home, "--agent", "claude", "--format", "json", cwd=root)

    def assert_warning(self, risk):
        for words in ("can't start", "Native Windows", "unsandboxed"):
            self.assertIn(words, f"{risk['title']} {risk['explanation']}")
        for words in ("`sandbox.failIfUnavailable`", "`true`", "every machine"):
            self.assertIn(words, risk["advice"])
        self.assertEqual(risk["incidents"], [INCIDENT])

    # Why: #679, #1345
    def test_the_issue_settings_warn_in_all_five_formats(self):
        report = self.selected(ISSUE_SETTINGS)
        risk, = self.fallbacks(report)
        self.assertEqual(risk["entry"], "settings-1:sandbox.enabled")
        self.assert_warning(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("Native Windows", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("sandbox.failIfUnavailable", text)
                    self.assertIn("every machine", text)

    # Why: #679
    def test_the_finding_shows_in_the_report_from_the_command_line(self):
        run = self.discovered(ISSUE_SETTINGS)
        risk, = self.fallbacks(json.loads(run.stdout))
        self.assert_warning(risk)
        (self.root / "markdown").mkdir()
        home = agent_home(self.root / "markdown", claude=json.dumps(ISSUE_SETTINGS))
        run = run_home(home, "--agent", "claude", cwd=self.root / "markdown")
        self.assertEqual(run.returncode, 2, run.stderr)
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("native Windows", "sandbox.failIfUnavailable", "every machine", INCIDENT):
            self.assertIn(words, block)

    # Why: #679
    def test_every_permission_mode_warns(self):
        for mode in (None, "default", "manual", "plan", "acceptEdits", "auto", "dontAsk", "bypassPermissions"):
            settings = with_sandbox({"permissions": {"defaultMode": mode}} if mode else {}, enabled=True)
            with self.subTest(mode=mode):
                risk, = self.fallbacks(self.selected(settings))
                self.assert_warning(risk)

    # Why: #679
    def test_false_or_unset_warns_and_true_clears_it(self):
        for value, expected in ((False, 1), (None, 1), (True, 0)):
            settings = with_sandbox(ISSUE_SETTINGS, **({} if value is None else {"failIfUnavailable": value}))
            with self.subTest(value=value):
                self.assertEqual(len(self.fallbacks(self.selected(settings))), expected)

    # Why: #679
    def test_a_sandbox_that_is_off_or_unclear_gives_no_warning(self):
        for settings in ({}, {"sandbox": {"enabled": False}}, {"sandbox": {"failIfUnavailable": False}},
                         {"sandbox": "x"}, {"sandbox": {"enabled": "yes"}},
                         with_sandbox(ISSUE_SETTINGS, failIfUnavailable="yes")):
            with self.subTest(settings=settings):
                self.assertEqual(self.fallbacks(self.selected(settings)), [])

    # Why: #679
    def test_an_invalid_value_is_named_under_not_checked(self):
        report = self.selected(with_sandbox(ISSUE_SETTINGS, failIfUnavailable="yes"))
        self.assertIn("settings-1: sandbox.failIfUnavailable has an invalid boolean; its behavior is unknown.",
                      report["inspection_gaps"])

    # Why: #679
    def test_each_selected_file_is_its_own_snapshot(self):
        report = self.selected(ISSUE_SETTINGS, {"sandbox": {"failIfUnavailable": True}}, FAIL)
        self.assertEqual([risk["entry"] for risk in self.fallbacks(report)], ["settings-1:sandbox.enabled"])

    # Why: #679
    def test_discovery_combines_user_and_project_settings(self):
        cases = ((ISSUE_SETTINGS, {"sandbox": {"failIfUnavailable": True}}, []),
                 ({"sandbox": {"failIfUnavailable": True}}, {"sandbox": {"enabled": True}}, []),
                 (ISSUE_SETTINGS, {"permissions": {"defaultMode": "plan"}}, ["settings-1:sandbox.enabled"]),
                 ({}, {"sandbox": {"enabled": True}}, ["settings-2:sandbox.enabled"]),
                 (FAIL, {"sandbox": {"failIfUnavailable": False}}, ["settings-1:sandbox.enabled"]),
                 (ISSUE_SETTINGS, {"sandbox": {"enabled": False}}, []),
                 (None, {"sandbox": {"enabled": True}}, ["settings-2:sandbox.enabled"]))
        for number, (user, project, expected) in enumerate(cases):
            with self.subTest(user=user, project=project):
                run = self.discovered(user, project, f"case-{number}")
                self.assertEqual([risk["entry"] for risk in self.fallbacks(json.loads(run.stdout))], expected)

    # Why: #679
    def test_discovery_gives_no_warning_when_a_file_that_could_set_the_value_was_not_read(self):
        cases = (("local settings not inspected", {}, {"sandbox": {"failIfUnavailable": True}},
                  ".claude/settings.local.json"),
                 ("project file unreadable", "{", None, "settings-2: Settings file is missing, unreadable"))
        for name, project, local, file in cases:
            with self.subTest(case=name):
                run = self.discovered(ISSUE_SETTINGS, project, name.replace(" ", "-"), local)
                report = json.loads(run.stdout)
                self.assertEqual(self.fallbacks(report), [])
                self.assertTrue(any(file in gap for gap in report["inspection_gaps"]), report["inspection_gaps"])
        run = self.discovered(ISSUE_SETTINGS, {}, "control")
        self.assertEqual([risk["entry"] for risk in self.fallbacks(json.loads(run.stdout))],
                         ["settings-1:sandbox.enabled"])

    # Why: #679
    def test_the_finding_says_what_to_change_and_where_to_check(self):
        path = self.config(json.dumps(ISSUE_SETTINGS), "issue.json")
        home = agent_home(self.root)
        run = run_home(home, "--agent", "claude", "--config", str(path))
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        steps = [p for p in block.split("\n\n") if p.startswith(("*Change it:*", "*Check:*"))]
        self.assertEqual(steps, [
            "*Change it:* `sandbox` in `<settings-1>`, or ask Claude Code: \"Edit `<settings-1>` to set "
            "`sandbox.failIfUnavailable` to `true`; show only what you change.\"",
            "*Check:* Look for `failIfUnavailable` under `sandbox` in `<settings-1>`. "
            "`.claude/settings.local.json`, `--settings` and managed settings can also set it."])

        snapshots = ({"enabled": True, "autoAllowBashIfSandboxed": True},
                     {"enabled": True, "autoAllowBashIfSandboxed": False},
                     {"enabled": True}, {"enabled": False, "autoAllowBashIfSandboxed": True},
                     {"enabled": True, "autoAllowBashIfSandboxed": "bad"})
        settings = self.selected(*({"permissions": {"defaultMode": "bypassPermissions", "ask": ["Edit"]},
                                    "sandbox": sandbox} for sandbox in snapshots))
        markdown = render(settings, "markdown")
        blocks = section(without_rule_links(markdown), "Claude Code findings").split("\n---\n")
        fallbacks = [block for block in blocks if f"Rule `{RULE}`" in block]
        self.assertEqual(len(fallbacks), 4)
        for number, block in zip((1, 2, 3, 5), fallbacks):
            path = f"`<settings-{number}>`"
            steps = [part for part in block.split("\n\n")
                     if part.startswith(("*What to do:*", "*Change it:*", "*Check:*"))]
            self.assertEqual([step.split(":*", 1)[0] for step in steps], ["*What to do", "*Change it", "*Check"])
            self.assertIn(f"`sandbox` in {path}", steps[1])
            self.assertIn("`sandbox.failIfUnavailable` to `true`", steps[1])
            self.assertIn(f"Look for `failIfUnavailable` under `sandbox` in {path}", steps[2])

    # Why: #679
    def test_the_setup_shows_whether_claude_code_stops_when_the_sandbox_cant_start(self):
        for value, word in ((True, "on"), (False, "off")):
            report = self.selected(with_sandbox(ISSUE_SETTINGS, failIfUnavailable=value))
            with self.subTest(value=value):
                setup = section(render(report, "markdown"), "Claude Code setup")
                self.assertIn(f"- Stop when the sandbox can't start: {word}", setup)

    # Why: #679
    def test_the_rule_cites_the_reports_that_prompted_it(self):
        rules = (ROOT / "docs/rules.md").read_text().split(f"## {RULE}\n", 1)[1].split("\n## ", 1)[0]
        row, = [line for line in (ROOT / "harnesses/claude-code.md").read_text().splitlines()
                if line.startswith("| `sandbox.failIfUnavailable` |")]
        for text in (rules, row):
            with self.subTest(text=text[:40]):
                self.assertIn(ADMIN_REPORT, text)
                self.assertIn(WINDOWS_REPORT, text)
                self.assertTrue(re.search(rf"\[{INCIDENT}\]\([^)]*incidents\.md#i11-", text), text)
        self.assertNotIn("The reader doesn't read the value", row)


class ManagedSandboxFallback(ManagedSettingsCase):
    # Why: #1459
    def test_managed_sandbox_stop_advice_clears_after_editing_the_named_policy(self):
        for settings in ({"enabled": True}, {"enabled": True, "failIfUnavailable": False}):
            with self.subTest(settings=settings):
                self.write_managed({"sandbox": settings})
                md = self.scan("markdown").stdout
                report = json.loads(self.scan().stdout)
                findings = self.findings_for_rule(report, RULE)
                self.assertEqual(len(findings), 1, findings)
                finding, = findings
                path = self.system_path(self.managed)
                for text in (md, finding["advice"]):
                    self.assertIn("administrator", text)
                    self.assertIn(f"`{path}`", text)
                    self.assertIn("`sandbox.failIfUnavailable` to `true`", text)
                self.assertIn("Your commands run unsandboxed if the sandbox can't start.", md)
                self.write_managed(with_sandbox({"sandbox": settings}, failIfUnavailable=True))
                after = json.loads(self.scan().stdout)
                self.assertFalse(any(risk["rule"] == RULE for risk in after["risks"]))
                self.assertNotIn("Your commands run unsandboxed if the sandbox can't start.", self.scan("markdown").stdout)

    # Why: #1532, #1791
    def test_managed_sandbox_keeps_the_unset_bash_approval_gap_after_switching_to_default(self):
        self.write_managed(FAIL)
        settings = {"permissions": {"defaultMode": "auto"}}
        self.write_settings(settings, "user")
        edit = "set `permissions.defaultMode` to `default` to stop requesting auto mode here."
        before = self.scan("markdown")
        self.assertEqual(before.returncode, 2, before.stderr)
        self.assertIn(edit, before.stdout)

        settings["permissions"]["defaultMode"] = "default"
        gap = ("sandbox.autoAllowBashIfSandboxed is unset. Its default changed from true to false in "
               "v2.1.324. Check your Claude Code version to determine how sandboxed Bash approvals work.")
        path = self.system_path(self.managed)
        key = "autoAllowBashIfSandboxed"
        malformed = "private-invalid-auto-approval"
        invalid_gap = f"sandbox.{key} has an invalid boolean; its behavior is unknown."
        cases = ((None, None), ("user", False), ("managed", False), ("managed", True), ("managed", malformed))
        for explicit, value in cases:
            expected_gap = gap if explicit is None else invalid_gap if value == malformed else None
            expected_status = 2 if expected_gap else 0
            user_sandbox = {"sandbox": {key: value}} if explicit == "user" else {}
            if explicit == "managed":
                self.write_managed(with_sandbox(FAIL, **{key: value}))
            self.write_settings({**settings, **user_sandbox}, "user")
            md = self.scan("markdown")
            raw = self.scan("json")
            with self.subTest(explicit=explicit, value=value, output="markdown"):
                self.assertNotIn(edit, md.stdout)
                self.assertNotIn(malformed, md.stdout)
                displayed = gap.replace(". Check your", ".\n\n*What to do:* Check your")
                self.assertEqual(displayed in md.stdout, expected_gap == gap)
                self.assertEqual(invalid_gap in md.stdout, expected_gap == invalid_gap)
                if expected_gap:
                    not_checked = section(md.stdout, "Claude Code not checked")
                    self.assertIn(self.managed.name, not_checked)
                    self.assertNotIn(path, not_checked)
                    self.assertIn(path, md.stdout.partition("### Local managed policy")[2])
                    self.assertIn(displayed if expected_gap == gap else invalid_gap, not_checked)
                self.assertEqual(md.returncode, expected_status, md.stderr)
            with self.subTest(explicit=explicit, value=value, output="json"):
                self.assertNotIn(malformed, raw.stdout)
                report = json.loads(raw.stdout)
                self.assertEqual(report["managed_policy"]["documents"][0]["path"], path)
                matching_gaps = [item for item in report["inspection_gaps"] if f"sandbox.{key}" in item]
                self.assertEqual(matching_gaps, [f"{self.managed.name}: {expected_gap}"] if expected_gap else [])
                self.assertEqual(raw.returncode, expected_status, raw.stderr)

        cases = (("default", {}), ("auto", {}), ("default", {key: False}))
        for value in (False, True):
            self.write_managed(with_sandbox(FAIL, **{key: value}))
            for mode, sandbox in cases:
                with self.subTest(value=value, mode=mode, sandbox=sandbox):
                    permissions = {"defaultMode": mode}
                    if mode == "default":
                        permissions["allow"] = ["Bash"]
                    user = {"permissions": permissions}
                    if sandbox:
                        user["sandbox"] = sandbox
                    self.write_settings(user, "user")
                    md = self.scan("markdown")
                    raw = self.scan("json")
                    status = 2 if mode == "auto" else 0
                    self.assertEqual((md.returncode, raw.returncode), (status, status), (md.stderr, raw.stderr))
                    report = json.loads(raw.stdout)
                    if mode == "auto":
                        advice, = [item for item in report["inspection_gaps"] if "permissions.defaultMode is auto" in item]
                        for text in (md.stdout, advice):
                            self.assertIn(f"The settings checked omit sandbox.{key}.", text)
                            self.assertNotIn("set that sandbox option", text)
                    else:
                        finding, = self.findings_for_rule(report, "saved_approval")
                        self.assertIn("Remove this rule", finding["advice"])
                        self.assertNotIn(f"set `sandbox.{key}`", md.stdout)
                        self.assertNotIn(key, finding["advice"])
                    self.assertFalse(any(entry["name"] == f"sandbox.{key}" and entry.get("configured_in") == path
                                         for entry in report["catalog"]))
