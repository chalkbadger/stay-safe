import json

from stay_safe.report import render
from tests.sharing_support import PUSH, SHARE, SharingCase
from tests.startup_config import CHROME, StartupConfigCase
from tests.support import run_home


KEY = "disableClaudeAiConnectors"
ACTION = KEY + ": true"
ALLOW = {"permissions": {"allow": ["Bash(*)", PUSH], "defaultMode": "default"}}


class SignedInAccess(StartupConfigCase):
    # Why: #1879
    def test_one_account_note_and_chrome_fix_travel_with_the_warning(self):
        self.write_settings(ALLOW, "user")
        config = self.home / ".claude"
        self.write_config({CHROME: True}, root=config)
        env = {"CLAUDE_CONFIG_DIR": str(config)}
        report = json.loads(self.scan(**env).stdout)
        warning, = [r for r in report["risks"] if r.get("title") == SHARE]
        self.assertIn(ACTION, warning["advice"])
        self.assertIn("terminal", warning["advice"])
        self.assertIn("site approval", warning["explanation"])
        self.assertIn("signed-in browser", warning["explanation"])
        self.assertIn("$CLAUDE_CONFIG_DIR/.claude.json", warning["advice"])
        self.assertIn(f'"{CHROME}": false', warning["advice"])
        self.assertFalse(any(r["entry"].endswith(CHROME) for r in report["risks"]))
        self.assertNotIn("connector", " ".join(report["scope"]))
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text('sandbox_mode="read-only"', encoding="utf-8")
        for fmt in ("markdown", "json", "sarif"):
            for args in (("--agent", "claude"), ()):
                with self.subTest(fmt=fmt, args=args):
                    run = run_home(self.home, *args, "--format", fmt, cwd=self.project, **env)
                    self.assertEqual(run.returncode, 0 if args else 2)
                    for text in (ACTION, "--no-chrome", "Remote Control auto-connect default"):
                        self.assertEqual(run.stdout.count(text), 1, text)
                    self.assertIn(SHARE, run.stdout)
                    if args and fmt == "markdown":
                        self.assertEqual(run.stdout.count(SHARE), 1)
                    if not args and fmt == "markdown":
                        self.assertIn(SHARE, run.stdout.split("# Codex configuration diagnostic")[0])

    # Why: #1879
    def test_session_and_account_access_remain_unchecked_even_with_bad_or_unread_files(self):
        self.write_settings(ALLOW, "user")
        for config in ({}, {CHROME: False}, {CHROME: "private-value"}):
            self.write_config(config)
            run = self.scan()
            self.assertEqual(run.returncode, 2 if config.get(CHROME) else 0)
            warning, = [r for r in json.loads(run.stdout)["risks"] if r.get("title") == SHARE]
            self.assertIn("Not checked", warning["advice"])
            self.assertIn("claude.ai", warning["advice"])
            self.assertIn("session", warning["advice"])
            self.assertNotIn("--no-chrome", run.stdout)
            self.assertNotIn("private-value", run.stdout)
        self.write_settings({KEY: True}, "local")
        self.write_config({})
        run = self.scan()
        self.assertEqual(run.returncode, 2)
        self.assertIn("settings.local.json is present", run.stdout)
        self.assertIn(ACTION, run.stdout)
        self.assertNotIn(ACTION, self.scan("json", "--include-private").stdout)

    # Why: #1879
    def test_scope_keeps_only_remote_control_with_terminal_connectors_off(self):
        self.write_config({})
        for disabled in (True, False):
            self.write_settings({"permissions": {"allow": [PUSH], "defaultMode": "default"},
                                 KEY: disabled}, "user")
            for fmt in ("markdown", "json", "sarif"):
                with self.subTest(disabled=disabled, fmt=fmt):
                    run = self.scan(fmt, "--full")
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertNotIn(SHARE, run.stdout)
                    self.assertEqual("claude.ai connector tools and instructions" in run.stdout, not disabled)
                    self.assertIn("Remote Control auto-connect default", run.stdout)
                    if disabled:
                        self.assertIn("Not checked: Remote Control auto-connect default.", run.stdout)
                    else:
                        self.assertIn(ACTION, run.stdout)

    # Why: #1879
    def test_unread_local_override_keeps_terminal_remedy_and_gap(self):
        for source in ("user", "project"):
            for local in (True, False):
                with self.subTest(source=source, local=local):
                    self.write_settings({**ALLOW, **({KEY: not local} if source == "user" else {})}, "user")
                    self.write_settings({KEY: not local} if source == "project" else {}, "project")
                    self.write_settings({KEY: local}, "local")
                    skipped = self.scan()
                    self.assertEqual(skipped.returncode, 2)
                    self.assertIn("settings.local.json is present", skipped.stdout)
                    self.assertIn(ACTION, skipped.stdout)
                    read = self.scan("json", "--include-private")
                    self.assertNotIn("settings.local.json is present", read.stdout)
                    self.assertEqual(ACTION in read.stdout, not local)


class ConnectorSettings(SharingCase):
    # Why: #1879
    def test_terminal_remedy_respects_read_layers_and_independent_snapshots(self):
        off = {KEY: True}
        for user, project, managed in ((off, {}, {}), ({}, off, {}), ({}, {}, off)):
            report = self.discovery({**ALLOW, **user}, project, managed)
            self.assertNotIn(ACTION, render(report))
            self.assertNotIn("Not checked: claude.ai connectors", render(report))
            self.assertIn("Not checked: per-session Chrome or logins.", report["risks"][0]["advice"])
        on = {KEY: False}
        self.assertIn(ACTION, render(self.discovery({**ALLOW, **off}, on, {})))
        self.assertNotIn(ACTION, render(self.discovery({**ALLOW, **on}, on, off)))
        unloaded = self.scan({**ALLOW, **off, "cleanupPeriodDays": "invalid"})
        self.assertIn(ACTION, render(unloaded))
        self.assertTrue(any("cleanupPeriodDays" in gap for gap in unloaded["inspection_gaps"]))
        for value in (False, "true", 1, None):
            self.assertIn(ACTION, render(self.scan({**ALLOW, KEY: value})))
        self.assertNotIn(ACTION, render(self.scan(off)))
        for configs in ((off, ALLOW), (ALLOW, off)):
            report = self.scan(*configs)
            self.assertEqual(render(report, "plain").count(ACTION), 1)
            self.assertIn(ACTION, report["risks"][0]["advice"])
