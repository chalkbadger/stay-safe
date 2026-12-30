import json

from tests.managed_settings import ManagedSettingsCase
from tests.startup_config import CHROME, DISABLE, IDE, KEYS, REMOTE, StartupConfigCase


class ClaudeStartupConfigTests(StartupConfigCase):
    # Why: #483
    def test_global_startup_values_are_listed_and_only_true_warns(self):
        for configured in ({key: True for key in KEYS}, {key: False for key in KEYS}, {}):
            with self.subTest(configured=configured):
                self.write_config(configured)
                run = self.scan()
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertEqual({entry["name"]: entry["observations"][0] for entry in report["catalog"]
                                  if entry["source"] == "global-config"},
                                 {key: str(value).lower() for key, value in configured.items()})
                self.assertEqual(set(self.findings(report)) & set(KEYS),
                                 {key for key, value in configured.items() if value})

    # Why: #483
    def test_chrome_and_ide_are_global_only(self):
        self.write_settings({CHROME: True, IDE: True}, "user")
        self.write_settings({CHROME: True, IDE: True}, "project")
        report = json.loads(self.scan().stdout)
        self.assertFalse(set(self.findings(report)) & {CHROME, IDE})
        self.write_config({CHROME: False, IDE: False})
        report = json.loads(self.scan().stdout)
        self.assertFalse(set(self.findings(report)) & {CHROME, IDE})

    # Why: #483, #1674
    def test_remote_control_fallback_respects_scanned_settings_and_keeps_other_findings(self):
        for user, project, expected in (
            (None, None, True), (False, None, False), (True, None, False),
            (None, True, True), (None, False, False), (False, True, False), (True, False, False),
        ):
            with self.subTest(user=user, project=project):
                self.write_config({REMOTE: True, CHROME: True, IDE: True,
                                   "mcpServers": {"sample": {"command": "npx"}}})
                self.write_settings({} if user is None else {REMOTE: user}, "user")
                self.write_settings({} if project is None else {REMOTE: project}, "project")
                run = self.scan()
                self.assertEqual(run.returncode, 0)
                report = json.loads(run.stdout)
                findings = self.findings(report)
                self.assertEqual(any(entry["name"] == REMOTE and entry["source"] == "global-config"
                                     for entry in report["catalog"]), expected)
                self.assertEqual({e["source"]: e["observations"] for e in report["catalog"]
                                  if e["name"] == REMOTE and e["source"] != "global-config"},
                                 {source: [str(value).lower()] for source, value in
                                  (("settings-1", user), ("settings-2", project)) if value is not None})
                warnings = [r["entry"] for r in report["risks"] if r["entry"].endswith(":" + REMOTE)]
                self.assertEqual(warnings, [f"global-config:{REMOTE}"] if expected else
                                 [f"settings-1:{REMOTE}"] if user and project is not False else [])
                self.assertTrue({CHROME, IDE, "mcpServers.sample"} <= findings.keys())

    # Why: #483
    def test_selected_settings_do_not_load_global_startup_values(self):
        self.write_config({key: True for key in KEYS})
        selected = self.home / ".claude" / "settings.json"
        for path in (selected, self.home / ".claude.json"):
            with self.subTest(path=path.name):
                report = json.loads(self.scan("json", "--config", str(path)).stdout)
                self.assertFalse(set(self.findings(report)) & set(KEYS))
                self.assertNotIn("global-config", report["sources_read"])
                if path != selected:
                    self.assertTrue(any("account" in gap.lower() for gap in report["inspection_gaps"]))

    # Why: #1674
    def test_disable_remote_control_is_listed_per_file_and_true_supersedes_the_fallback(self):
        self.write_config({REMOTE: True, IDE: True})
        for user, project in ((True, False), (False, True), (False, False)):
            with self.subTest(user=user, project=project):
                self.write_settings({DISABLE: user}, "user")
                self.write_settings({DISABLE: project}, "project")
                run = self.scan()
                self.assertEqual(run.returncode, 0)
                report = json.loads(run.stdout)
                self.assertEqual({e["source"]: e["observations"] for e in report["catalog"] if e["name"] == DISABLE},
                                 {"settings-1": [str(user).lower()], "settings-2": [str(project).lower()]})
                self.assertEqual(REMOTE in self.findings(report), not (user or project))
                self.assertIn(IDE, self.findings(report))

    # Why: #1674
    def test_user_auto_connect_warning_is_conditional_and_honors_opt_outs(self):
        self.write_settings({REMOTE: True}, "user")
        self.write_settings({REMOTE: False}, "local")
        report = json.loads(self.scan().stdout)
        warning, = [risk for risk in report["risks"] if risk["rule"] == "startup_connection"]
        self.assertEqual(warning["entry"], f"settings-1:{REMOTE}")
        self.assertEqual(warning["configured_evidence"], ["true"])
        self.assertIn("unread local settings can turn it off", warning["explanation"])
        self.assertIn(f'"{REMOTE}": false', warning["advice"])
        for fmt in ("markdown", "sarif"):
            text = self.scan(fmt).stdout
            self.assertIn("~/.claude/settings.json", text)
            self.assertIn("unless", text)
            self.assertIn("other devices", text)
        for scope in ("user", "project"):
            self.write_settings({REMOTE: True, DISABLE: scope == "user"}, "user")
            self.write_settings({DISABLE: scope == "project"}, "project")
            self.assertNotIn(REMOTE, self.findings(json.loads(self.scan().stdout)))

    # Why: #1674
    def test_project_true_is_marked_ignored_only_in_known_project_scope(self):
        self.write_settings({REMOTE: True}, "project")
        note = "ignored in terminal sessions"
        self.assertIn(f"`{REMOTE}`: true (configured, {note})", self.scan("markdown").stdout)
        self.assertNotIn(REMOTE, self.findings(json.loads(self.scan().stdout)))
        self.assertNotIn(note, self.scan("markdown", "--config", str(self.project / ".claude/settings.json")).stdout)
        self.write_settings({REMOTE: False}, "project")
        self.assertNotIn(note, self.scan("markdown").stdout)

    # Why: #1674
    def test_selected_files_show_independent_remote_control_values(self):
        self.write_settings({REMOTE: True, DISABLE: False}, "user")
        self.write_settings({REMOTE: False, DISABLE: True}, "local")
        args = ("--config", str(self.home / ".claude/settings.json"),
                "--config", str(self.project / ".claude/settings.local.json"))
        run = self.scan("json", *args)
        self.assertEqual(run.returncode, 0)
        self.assertEqual({e["id"]: e["observations"] for e in json.loads(run.stdout)["catalog"]
                          if e["name"] in (REMOTE, DISABLE)},
                         {f"settings-1:{REMOTE}": ["true"], f"settings-1:{DISABLE}": ["false"],
                          f"settings-2:{REMOTE}": ["false"], f"settings-2:{DISABLE}": ["true"]})
        text = self.scan("markdown", *args).stdout
        for key in (REMOTE, DISABLE):
            for value in ("true", "false"):
                self.assertIn(f"`{key}`: {value}", text)


class ManagedRemoteControlTests(ManagedSettingsCase):
    # Why: #1674
    def test_managed_remote_control_values_keep_the_policy_source(self):
        self.write_config({REMOTE: True})
        for key, value in ((REMOTE, False), (REMOTE, True), (DISABLE, True)):
            with self.subTest(key=key, value=value):
                self.write_managed({key: value})
                report = json.loads(self.scan().stdout)
                self.assertEqual([(e.get("configured_in"), e["observations"]) for e in report["catalog"]
                                  if e["name"] in (REMOTE, DISABLE)],
                                 [(self.system_path(self.managed), [str(value).lower()])])
                warnings = [r for r in report["risks"] if r["rule"] == "startup_connection"]
                if key == REMOTE and value:
                    warning, = warnings
                    self.assertIn(self.system_path(self.managed), warning["explanation"])
                    self.assertIn("managed", warning["explanation"])
                    self.assertIn("administrator", warning["advice"])
                else:
                    self.assertEqual(warnings, [])
                self.assertIn(f"`{key}` = `{str(value).lower()}`", self.scan("markdown").stdout)

    # Why: #1674
    def test_one_managed_warning_respects_project_and_policy_choices(self):
        self.write_config({REMOTE: True})
        self.write_managed({REMOTE: True})
        for user in (False, True):
            self.write_settings({REMOTE: user}, "user")
            warnings = [r for r in json.loads(self.scan().stdout)["risks"] if r["rule"] == "startup_connection"]
            self.assertEqual([r["configured_evidence"] for r in warnings], [["true"]])
            self.assertIn(self.system_path(self.managed), warnings[0]["explanation"])
        self.write_drop_in("10-switch.json", {REMOTE: False})
        self.assertNotIn(REMOTE, self.findings(json.loads(self.scan().stdout)))
        path = self.write_drop_in("20-switch.json", {REMOTE: True})
        self.assertIn(self.system_path(path), self.findings(json.loads(self.scan().stdout))[REMOTE]["explanation"])
        self.write_settings({REMOTE: False}, "project")
        self.assertNotIn(REMOTE, self.findings(json.loads(self.scan().stdout)))
        self.write_settings({DISABLE: True}, "project")
        self.assertNotIn(REMOTE, self.findings(json.loads(self.scan().stdout)))
