import json
from unittest import skipUnless

from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture
from tests.support import ConfigCase, section


RULE = "commands_without_prompts"
ENTRY = "settings-1:permissions.defaultMode"
OVERRIDES = "Check .claude/settings.local.json, --settings and managed settings for overrides."
KNOWN_OVERRIDE_ADVICE = ("Before switching to default, check .claude/settings.local.json, --settings and managed "
                         "settings for sandbox.autoAllowBashIfSandboxed overrides.")
BEFORE = "can still leave eligible sandboxed Bash commands running without a prompt before v2.1.324"
AFTER = "From v2.1.324, the default uses regular permission checks"


@skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
class ClaudeBypassSandboxDefaultAdvice(ConfigCase):
    def settings(self, fixture, *, deny=(), **sandbox):
        permissions = {"defaultMode": "bypassPermissions"}
        if deny:
            permissions["deny"] = list(deny)
        path = fixture.home / ".claude/settings.json"
        path.write_text(json.dumps({
            "permissions": permissions,
            "sandbox": {"enabled": True, "allowUnsandboxedCommands": False, **sandbox},
        }), encoding="utf-8")
        return path

    def reports(self, fixture, *args, status):
        raw, audit = fixture.scan(*args, "--format", "json")
        stderr = "1 thing not checked. See inspection_gaps in the report.\n" if status else ""
        self.assertEqual((raw.returncode, raw.stderr, audit), (0, stderr, {"started": [], "status": status}))
        markdown, audit = fixture.scan(*args)
        stderr = "1 thing not checked. See Claude Code not checked in the report.\n" if status else ""
        self.assertEqual((markdown.returncode, markdown.stderr, audit), (0, stderr, {"started": [], "status": status}))
        report = json.loads(raw.stdout)
        finding = self.assert_finding(report, RULE, ENTRY)
        return report, finding["explanation"], markdown.stdout

    # Why: #1519
    def test_bypass_report_states_the_known_sandbox_default_once_and_keeps_override_checks(self):
        fixture = NativeLauncherFixture(self.root)
        self.settings(fixture)
        for version, default, effect in (
            ("2.1.323", "true", "automatically approves eligible sandboxed Bash commands"),
            ("2.1.324", "false", "uses regular permission checks"),
        ):
            with self.subTest(version=version):
                fixture.point_to(fixture.executable(fixture.versions / version))
                report, explanation, markdown = self.reports(fixture, status=0)
                note = (f"With the sandbox enabled, unset `sandbox.autoAllowBashIfSandboxed` "
                        f"defaults to `{default}` and {effect} in `{version}`.")
                self.assertEqual(report["scope"].count(note), 1)
                self.assertEqual(markdown.count(note), 1)
                for finding in (explanation, section(markdown, "Claude Code findings")):
                    self.assertIn(KNOWN_OVERRIDE_ADVICE, finding)
                    self.assertNotIn(BEFORE, finding)
                    self.assertNotIn(AFTER, finding)

    # Why: #1519
    def test_bypass_keeps_the_whole_bash_deny_advice_with_a_known_launcher(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.323"))
        self.settings(fixture, deny=["Bash"])
        report, explanation, markdown = self.reports(fixture, status=0)
        self.assertTrue(any("defaults to `true` and automatically approves eligible sandboxed Bash commands"
                            in note for note in report["scope"]))
        for finding in (explanation, section(markdown, "Claude Code findings")):
            self.assertIn("If the settings checked apply after the mode change, rule 1 in permissions.deny "
                          "keeps Bash blocked, including sandboxed commands.", finding)

    # Why: #1519
    def test_bypass_keeps_the_two_release_explanation_when_the_default_is_unresolved(self):
        fixture = NativeLauncherFixture(self.root)
        path = self.settings(fixture)
        for args, override in (
            ((), OVERRIDES),
            (("--config", str(path)), "Check where this snapshot applies in settings precedence."),
        ):
            with self.subTest(selected=bool(args)):
                if args:
                    fixture.point_to(fixture.executable(fixture.versions / "2.1.324"))
                report, explanation, markdown = self.reports(fixture, *args, status=2)
                self.assertTrue(any("Check your Claude Code version" in gap for gap in report["inspection_gaps"]))
                self.assertFalse(any("unset `sandbox.autoAllowBashIfSandboxed`" in note for note in report["scope"]))
                for finding in (explanation, section(markdown, "Claude Code findings")):
                    self.assertIn(BEFORE, finding)
                    self.assertIn(AFTER, finding)
                    self.assertIn(override, finding)

    # Why: #1519
    def test_bypass_keeps_advice_for_explicit_sandbox_approval_with_a_known_launcher(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.324"))
        explicit_advice = "eligible sandboxed Bash commands can still run without a prompt"
        for enabled in (True, False):
            with self.subTest(enabled=enabled):
                self.settings(fixture, autoAllowBashIfSandboxed=enabled)
                report, explanation, markdown = self.reports(fixture, status=0)
                self.assertFalse(any("unset `sandbox.autoAllowBashIfSandboxed`" in note for note in report["scope"]))
                for finding in (explanation, section(markdown, "Claude Code findings")):
                    self.assertEqual(explicit_advice in finding, enabled)
                    self.assertEqual(OVERRIDES in finding, enabled)
                    if enabled:
                        self.assertIn("set that sandbox option in ~/.claude/settings.json to false", finding)
