import json
from html import unescape

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.paste_support import paste_settings
from tests.support import ConfigCase, agent_home, full_scope, run_home, section, with_claude_finding_titles

RULE = "auto_mode_deletes"
AUTO = {"permissions": {"defaultMode": "auto"}}
INCIDENTS = ["deletion-523d24", "deletion-a947e9", "worktree-cb7c90"]
FORMATS = ("markdown", "plain", "html", "json", "sarif")


def delete_findings(report):
    return [finding for finding in report["risks"] if finding["rule"] == RULE]


class Deletes(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{index}.json")
                        for index, data in enumerate(settings, 1)])

    def delete_warning(self, report):
        warnings = delete_findings(report)
        self.assertEqual(len(warnings), 1, "Expected one auto_mode_deletes finding")
        return warnings[0]

    # Why: #954, #1280, #1300, #1344, #1346, #1345
    def test_auto_mode_warns_and_shows_the_ask_rule_in_each_format(self):
        for enabled in (True, False):
            report = self.selected({**AUTO, "sandbox": {"enabled": enabled, "allowUnsandboxedCommands": False}})
            for scope in (" ".join(report["scope"]), " ".join(full_scope().split())):
                self.assertIn("open or merge pull requests, publish releases or delete files with `rm`, stay-safe recognizes", scope)
            for output in FORMATS:
                with self.subTest(enabled=enabled, output=output):
                    shown = render(report, output)
                    if output == "json":
                        warning = self.delete_warning(json.loads(shown))
                        shown = f"{warning['title']} {warning['explanation']} {warning['advice']}"
                    elif output == "sarif":
                        warnings = [result for result in json.loads(shown)["runs"][0]["results"]
                                    if result["ruleId"] == RULE]
                        self.assertEqual(len(warnings), 1, "Expected one auto_mode_deletes SARIF result")
                        shown = warnings[0]["message"]["text"]
                    else:
                        self.assertIn(RULE, shown)
                        shown = unescape(shown)
                        if output == "markdown":
                            findings = section(with_claude_finding_titles(shown), "Claude Code findings").split("\n---\n")
                            warning, = [finding for finding in findings if f"`{RULE}`" in finding]
                            step = 1 if enabled else 2
                            self.assertIn(f"[What to change step {step}](#what-to-change)", warning)
                            self.assertRegex(section(shown, "What to change"),
                                             rf"(?m)^{step}\. Add the ask rules below to `permissions\.ask` in `<settings-1>`\.")
                            self.assertIn("Bash(rm *)", paste_settings(shown)["permissions"]["ask"])
                            self.assertIn(
                                "**Bash can delete files in your working folder even with the sandbox on.**", warning)
                            self.assertIn("removing a worktree deleted model checkpoints.", warning)
                            self.assertIn("docs/report.md#full-scope)", section(shown, "What the Claude Code report can't see"))
                    classifier = "a classifier, not you, approves Bash commands"
                    consequence = "Bash can delete files in your working folder even with the sandbox on."
                    if output not in ("json", "sarif"):
                        self.assertEqual(shown.count(classifier), 1)
                    for phrase in (classifier, consequence,
                                   "Bash(rm *)", "permissions.ask", "match the command as written",
                                   "git worktree remove", "find -delete", "script", "won't trigger the prompt"):
                        self.assertIn(phrase, shown)

    # Why: #954, #1300
    def test_discovered_auto_mode_warns_and_cites_the_incidents(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        warning = self.delete_warning(json.loads(run.stdout))
        self.assertEqual(warning["incidents"], INCIDENTS)
        self.assertEqual(warning["entry"], "settings-1:permissions.defaultMode")

    # Why: #954, #1345
    def test_omitted_modes_show_the_warning(self):
        home = agent_home(self.root, claude=json.dumps({}))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        for scan, report in (("discovered", json.loads(run.stdout)), ("selected", self.selected({}))):
            with self.subTest(scan=scan):
                warning = self.delete_warning(report)
                self.assertIn("Bash(rm *)", warning["advice"])

        title = "Bash can delete files in your working folder even with the sandbox on."
        delete = "A mistaken delete can remove work that exists only on this computer."
        mode = "In auto mode, a classifier, not you, approves Bash commands."
        delete_advice = ("Add `Bash(rm *)` to `permissions.ask` so Claude Code normally asks before each `rm` command. Bash rules "
                         "match the command as written, so a delete written another way, such as `git worktree remove` "
                         "or `find -delete`, or run from a script, won't trigger the prompt.")
        protected = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True},
                     "disableAutoMode": "disable"}
        for snapshots, source in ((({}, protected), "settings-1"), ((protected, {}), "settings-2")):
            with self.subTest(source=source):
                report = self.selected(*snapshots)
                entry = f"{source}:permissions.defaultMode"
                self.assert_finding(report, RULE, entry, title=title, explanation=delete)
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                self.assertEqual([(item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"],
                                   item["message"]["text"]) for item in results if item["ruleId"] == RULE],
                                 [(entry, f"{title} {delete} {mode} {delete_advice}")])

    # Why: #954
    def test_covering_ask_or_deny_rules_clear_the_warning(self):
        self.delete_warning(self.selected(AUTO))
        for key in ("ask", "deny"):
            for rule in ("Bash(rm *)", "Bash(rm:*)", "Bash(rm*)", "Bash", "Bash(*)"):
                with self.subTest(key=key, rule=rule):
                    report = self.selected({"permissions": {"defaultMode": "auto", key: [rule]}})
                    self.assertEqual(delete_findings(report), [])
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": ["Bash(rm:*)"]}})
        gap, = report["inspection_gaps"]
        self.assertIn("permissions.defaultMode is auto", gap)

    # Why: #954
    def test_narrow_and_unrelated_rules_leave_the_warning_and_stay_private(self):
        for key in ("ask", "deny"):
            for pattern in ("rm -rf *", "rmdir *", "rm -rf private-argument *"):
                with self.subTest(key=key, pattern=pattern):
                    report = self.selected({"permissions": {"defaultMode": "auto", key: [f"Bash({pattern})"]}})
                    warning = self.delete_warning(report)
                    self.assertIn("Bash(rm *)", warning["advice"])
                    for output in FORMATS:
                        shown = render(report, output)
                        self.assertNotIn(pattern, shown)
                        self.assertNotIn("private-argument", shown)

    # Why: #954
    def test_other_modes_and_disabled_auto_give_no_warning(self):
        self.delete_warning(self.selected(AUTO))
        for settings in ({"permissions": {"defaultMode": "bypassPermissions"}},
                         {"permissions": {"defaultMode": "default"}},
                         {**AUTO, "disableAutoMode": "disable"},
                         {"disableAutoMode": "disable"}):
            with self.subTest(settings=settings):
                self.assertEqual(delete_findings(self.selected(settings)), [])
