import json
from unittest import skipUnless

from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture
from tests.support import ConfigCase


RULE = "claude_code_release_advisory"
BLOCK = '"onFailure": "block"'


@skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
class ClaudeUpgradeAdvice(ConfigCase):
    # Why: #1495
    def test_upgrade_covers_the_hook_edit_and_the_advisory_when_both_apply(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.100"))
        settings = fixture.home / ".claude/settings.json"
        hook = {"type": "command", "command": "inert-hook-fixture"}
        config = {"permissions": {"defaultMode": "default"},
                  "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [hook]}]}}
        settings.write_text(json.dumps(config), encoding="utf-8")

        before, audit = fixture.scan()
        self.assertEqual((before.returncode, before.stderr, audit), (0, "", {"started": [], "status": 0}))
        self.assertEqual(before.stdout.count("Update Claude Code"), 1)
        self.assertIn("Update Claude Code to `2.1.295` or later.", before.stdout)
        self.assertNotIn("Update Claude Code to `2.1.129`", before.stdout)
        self.assertIn(f"`{BLOCK}` stops the call instead", before.stdout)
        self.assertIn("Outside Code Mode", before.stdout)
        raw, _ = fixture.scan("--format", "json")
        advisory = self.assert_finding(json.loads(raw.stdout), RULE, "launcher:claude", configured_evidence=["2.1.100"])
        self.assertIn("Update Claude Code to `2.1.295` or later.", advisory["advice"])
        self.assertIn("The advisory fix shipped in `2.1.129`.", advisory["explanation"])

        hook.update(json.loads("{" + BLOCK + "}"))
        settings.write_text(json.dumps(config), encoding="utf-8")
        fixture.point_to(fixture.executable(fixture.versions / "2.1.295"))
        after, audit = fixture.scan()
        self.assertEqual((after.returncode, after.stderr, audit), (0, "", {"started": [], "status": 0}))
        self.assertIn("Claude Code blocks the matching call when this hook fails or times out.", after.stdout)
        self.assertNotIn(f"`{BLOCK}` stops the call instead", after.stdout)
        self.assertNotIn("Update Claude Code", after.stdout)
        raw, _ = fixture.scan("--format", "json")
        self.assert_no_finding(json.loads(raw.stdout), RULE)

    # Why: #1495
    def test_advisory_keeps_its_own_minimum_without_a_hook_change_to_make(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.100"))
        settings = fixture.home / ".claude/settings.json"
        for hook in (None, {"type": "command", "command": "inert-hook-fixture", "onFailure": "block"},
                     {"type": "command", "command": "inert-hook-fixture", "async": True}):
            with self.subTest(hook=hook):
                config = {"permissions": {"defaultMode": "default"}}
                if hook:
                    config["hooks"] = {"PreToolUse": [{"hooks": [hook]}]}
                settings.write_text(json.dumps(config), encoding="utf-8")
                run, audit = fixture.scan()
                self.assertEqual((run.returncode, run.stderr, audit), (0, "", {"started": [], "status": 0}))
                self.assertEqual(run.stdout.count("Update Claude Code"), 1)
                self.assertIn("Update Claude Code to `2.1.129` or later.", run.stdout)
                self.assertNotIn(f"`{BLOCK}` stops the call instead", run.stdout)

    # Why: #1495
    def test_hook_edit_gets_an_upgrade_target_until_the_launcher_supports_it(self):
        fixture = NativeLauncherFixture(self.root)
        settings = fixture.home / ".claude/settings.json"
        settings.write_text(json.dumps({
            "permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"hooks": [{"type": "http", "url": "https://example.invalid/check"}]}]},
        }), encoding="utf-8")
        for version, needs_upgrade in (("2.1.294", True), ("2.1.295", False)):
            with self.subTest(version=version):
                fixture.point_to(fixture.executable(fixture.versions / version))
                run, audit = fixture.scan()
                self.assertEqual((run.returncode, run.stderr, audit), (0, "", {"started": [], "status": 0}))
                self.assertIn(f'To block it instead, set `{BLOCK}`.', run.stdout)
                self.assertEqual(run.stdout.count("Update Claude Code to `2.1.295` or later."), int(needs_upgrade))
                raw, _ = fixture.scan("--format", "json")
                report = json.loads(raw.stdout)
                self.assert_no_finding(report, RULE)
                self.assertEqual(any("Update Claude Code to `2.1.295` or later." in note for note in report["scope"]),
                                 needs_upgrade)
