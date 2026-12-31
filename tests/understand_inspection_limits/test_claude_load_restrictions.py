import json

from tests.support import ConfigCase, run_home


INVALID = ({"cleanupPeriodDays": "invalid"}, {"sandbox": {"network": {"httpProxyPort": None}}},
           {"sandbox": {"network": {"socksProxyPort": None}}})
DENY = {"deny": ["Bash"]}
ALLOW = {"allow": ["Bash(npm install *)"]}
UNKNOWN = "We couldn't determine who decides."


class LoadRestrictionTests(ConfigCase):
    def scan(self, user, project):
        folder = self.root / "sample"
        for directory, settings in ((self.root, user), (folder, project)):
            path = directory / ".claude" / "settings.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(settings), encoding="utf-8")
        run = run_home(self.root, "--agent", "claude", "--format", "json", cwd=folder,
                       STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 2 if any(gap.items() <= layer.items() for gap in INVALID
                                               for layer in (user, project)) else 0, run.stderr)
        return json.loads(run.stdout)

    # Why: #1947
    def test_a_project_deny_that_may_not_load_keeps_the_user_read_warning(self):
        for mode in ("auto", "bypassPermissions"):
            user = {"permissions": {"defaultMode": mode, **ALLOW}}
            for gap in INVALID:
                with self.subTest(mode=mode, gap=gap):
                    report = self.scan(user, {**gap, "permissions": DENY})
                    self.assert_finding(report, "unsandboxed_reads", "settings-1:permissions.defaultMode",
                                        decision=UNKNOWN)

    # Why: #1947
    def test_only_a_loaded_deny_establishes_that_the_command_is_blocked(self):
        for user, project, expected in (
            ({"permissions": ALLOW}, {**INVALID[0], "permissions": DENY}, UNKNOWN),
            ({**INVALID[1], "permissions": DENY}, {"permissions": ALLOW}, UNKNOWN),
            ({"permissions": ALLOW}, {"permissions": DENY}, "Blocked."),
            ({"permissions": {**ALLOW, **DENY}}, {**INVALID[2], "permissions": DENY}, "Blocked."),
        ):
            with self.subTest(user=user, project=project):
                report = self.scan(user, project)
                source = "settings-1" if "allow" in user["permissions"] else "settings-2"
                self.assert_finding(report, "saved_approval", source + ":permissions.allow.1", decision=expected)

    # Why: #1947
    def test_a_possible_hook_override_adds_a_qualified_warning(self):
        hook = {"type": "command", "command": "offline-fixture-hook"}
        user = {"disableAllHooks": True, "hooks": {"SessionStart": [{"hooks": [hook]}]}}
        for gap in ({}, INVALID[0]):
            with self.subTest(gap=gap):
                report = self.scan({**user, **gap}, {**INVALID[1], "disableAllHooks": False})
                risk = self.assert_finding(report, "configured_program", "settings-1:hooks", decision=UNKNOWN)
                self.assertIn("Claude Code may not load this settings file.", risk["state_note"])

    # Why: #1947
    def test_a_possible_replacement_preserves_both_status_line_warnings(self):
        user = {"statusLine": {"type": "command", "command": "offline-user"}}
        project = {"statusLine": {"type": "command", "command": "offline-project"}, **INVALID[0]}
        for gap in ({}, INVALID[2]):
            with self.subTest(gap=gap):
                report = self.scan({**user, **gap}, project)
                replacement = self.assert_finding(report, "configured_program", "settings-2:statusLine")
                self.assertIn("Claude Code may not load this settings file.", replacement["state_note"])
                self.assert_finding(report, "configured_program", "settings-1:statusLine")
