import json
from unittest import skipUnless

from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture
from tests.support import ConfigCase


@skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
class LauncherModes(ConfigCase):
    def reports(self, fixture, version, status=0):
        fixture.point_to(fixture.executable(fixture.versions / version))
        for fmt in ("markdown", "json", "sarif"):
            run, audit = fixture.scan("--format", fmt)
            self.assertEqual((run.returncode, audit), (0, {"started": [], "status": status}), run.stderr)
            self.assertNotIn("claude --version", run.stdout)
            self.assertNotIn("Check your Claude Code version", run.stdout)
            yield run.stdout

    # Why: #1504
    def test_project_bypass_uses_the_native_release_and_keeps_other_mode_sources(self):
        fixture = NativeLauncherFixture(self.root)
        user = fixture.home / ".claude/settings.json"
        user.write_text('{"permissions":{"defaultMode":"plan"}}')
        shared = self.root / ".claude/settings.json"
        shared.parent.mkdir()
        shared.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        for version, allowed in (("2.1.256", True), ("2.1.257", False)):
            for text in self.reports(fixture, version):
                self.assertIn("This project file requests bypassPermissions.", text)
                self.assertEqual("can select bypassPermissions" in text, allowed)
                self.assertEqual("cannot enable bypassPermissions" in text, not allowed)
                self.assertEqual("restore `plan`" in text, not allowed)
                self.assertNotIn("Earlier versions", text)
                for source in ("user settings", "managed settings", "--settings", "--permission-mode",
                               "--dangerously-skip-permissions"):
                    self.assertIn(source, text)
        shared.write_text("{}")
        run, audit = fixture.scan("--format", "json")
        self.assertEqual(audit, {"started": [], "status": 0})
        self.assert_no_finding(json.loads(run.stdout), "commands_without_prompts")

    # Why: #1504
    def test_built_in_startup_names_only_the_native_releases_eligibility_conditions(self):
        fixture = NativeLauncherFixture(self.root)
        user = fixture.home / ".claude/settings.json"
        user.write_text("{}")
        for patch in (227, 228, 282, 283, 285, 325, 326):
            for text in self.reports(fixture, f"2.1.{patch}"):
                self.assertNotIn("from Claude Code 2.1.283", text)
                self.assertNotIn("Your sessions start in auto mode", text)
                self.assertEqual("Pro, Max, Ultra or Team" in text, 228 <= patch < 283)
                self.assertEqual("fetch feature flags" in text, 228 <= patch < 283)
                self.assertEqual("HIPAA" in text, 285 <= patch <= 325)
                if patch < 228:
                    self.assertIn("built-in mode is Manual", text)
                    self.assertNotIn("built-in auto mode", text)
                else:
                    self.assertIn("eligible interactive terminal and VS Code sessions", text)
                    self.assertIn("start in auto mode", text)
                    self.assertIn("auto mode is unavailable", text)
                    self.assertIn("`claude -p` and the Agent SDK start in `default`", text)

    # Why: #1504
    def test_missing_settings_and_project_mode_keep_the_native_startup_limits(self):
        fixture = NativeLauncherFixture(self.root)
        user = fixture.home / ".claude/settings.json"
        user.unlink()
        for text in self.reports(fixture, "2.1.282", status=2):
            self.assertIn("settings file was not found", text.lower())
            self.assertIn("fetch feature flags", text)
        user.write_text("{}")
        shared = self.root / ".claude/settings.json"
        shared.parent.mkdir()
        shared.write_text('{"permissions":{"defaultMode":"plan"}}')
        for text in self.reports(fixture, "2.1.283"):
            self.assertIn("Terminal sessions start in the project's `plan` mode.", text)
            self.assertIn("eligible VS Code sessions start in auto mode", text)
            self.assertNotIn("from version 2.1.283", text)

    # Why: #1487
    def test_only_older_project_bypass_requests_get_the_user_lock_note(self):
        fixture = NativeLauncherFixture(self.root)
        (fixture.home / ".claude/settings.json").write_text('{"permissions":{"disableBypassPermissionsMode":"disable"}}')
        shared = self.root / ".claude/settings.json"
        shared.parent.mkdir()
        shared.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        for version in ("2.1.256", "2.1.257"):
            for text in self.reports(fixture, version):
                self.assertEqual("only when Claude Code loads your user settings" in text, version == "2.1.256")
                if version == "2.1.256":
                    self.assertIn("v2.1.257", text)
