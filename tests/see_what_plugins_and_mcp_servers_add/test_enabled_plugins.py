import json

from tests.agent_selection_support import ClaudeHookReportCase
from tests.support import agent_home, cached_installs, closing_line, run_home

USER = {"permissions": {"defaultMode": "default"}}
W = "a plugin whose name stay-safe withholds"
PRIVATE = "seed-private-plugin@seed-private-market@seed-x"
OTHER = "seed-other-plugin@seed-other-market@seed-x"
UNREAD_PLUGINS = ("{}: This scan checks supported hooks in your plugins' cached copies. "
                  "Other parts of a plugin can still load when its hooks are off. "
                  "Check `.claude/settings.local.json`, any `--settings` you pass when starting Claude Code, "
                  "and settings managed by your organization for overrides.")
NOT_AN_OBJECT = ("{}: enabledPlugins is not an object of plugin IDs, so stay-safe did not evaluate it. Make it an "
                 "object that maps each plugin ID to true or false, or remove it.")
NOT_A_BOOLEAN = ("{}: enabledPlugins entry {} is not true or false; stay-safe did not evaluate it. Set it to true or "
                 "false, or remove it.")


class EnabledPluginTests(ClaudeHookReportCase):
    def case(self, name, user, project=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({**USER, **user}))
        (home / ".claude" / "plugins").mkdir()
        installed = {plugin: [{"scope": "user", "installPath": "/seed-install-home/a"}] for plugin in (PRIVATE, OTHER)}
        (home / ".claude" / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": cached_installs(home, installed)}),
                                                                              encoding="utf-8")
        folder = root / "repo"
        folder.mkdir()
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        return home, folder

    def plugins(self, report):
        return {(entry["source"], entry["name"]): entry["observations"]
                for entry in report["catalog"] if entry["name"].startswith("enabledPlugins")}

    # Why: #541
    def test_no_enabled_plugins_setting_adds_no_entry_and_no_gap(self):
        home, folder = self.case("absent", {})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (0, "", "Claude Code", [], []))
        self.assertEqual(self.plugins(report), {})

    # Why: #541
    def test_a_turned_on_plugin_is_an_entry_with_one_gap_and_its_id_stays_out_of_every_format(self):
        home, folder = self.case("on", {"enabledPlugins": {PRIVATE: True}})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (2, closing_line(run.stdout), "Claude Code", [], [UNREAD_PLUGINS.format("settings-1")]))
        self.assertEqual(self.plugins(report), {("settings-1", "enabledPlugins.1"): ["on", W]})
        for arguments in ((), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(arguments=arguments):
                shown = run_home(home, *arguments, cwd=folder)
                self.assertNotIn("seed-private", shown.stdout + shown.stderr)
                self.assertNotIn("enabledPlugins\":", shown.stdout)

    # Why: #541
    def test_a_turned_off_plugin_is_an_entry_with_no_gap(self):
        home, folder = self.case("off", {"enabledPlugins": {PRIVATE: False}})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (0, "", "Claude Code", [], []))
        self.assertEqual(self.plugins(report), {("settings-1", "enabledPlugins.1"): ["off", W]})

    # Why: #541
    def test_the_project_file_decides_whichever_way_it_points(self):
        for name, user, project, expected, gaps in (
            ("project-off", True, False, {"settings-1": ["on", W, "overridden by settings-2"], "settings-2": ["off", W]}, []),
            ("project-on", False, True, {"settings-1": ["off", W, "overridden by settings-2"], "settings-2": ["on", W]},
             [UNREAD_PLUGINS.format("settings-2")]),
        ):
            with self.subTest(name=name):
                home, folder = self.case(name, {"enabledPlugins": {PRIVATE: user}}, {"enabledPlugins": {PRIVATE: project}})
                run, report = self.run_json(home, folder)
                self.assertEqual(self.catalog(report, "enabledPlugins.1"), expected)
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertNotIn("seed-private", run.stdout)

    # Why: #541
    def test_a_file_that_does_not_mention_a_plugin_leaves_the_other_files_value(self):
        home, folder = self.case("different", {"enabledPlugins": {PRIVATE: True}}, {"enabledPlugins": {OTHER: False}})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.catalog(report, "enabledPlugins.1"), {"settings-1": ["on", W], "settings-2": ["off", W]})

    # Why: #541
    def test_explicit_files_are_independent_snapshots(self):
        home = agent_home(self.root)
        first = self.config(json.dumps({**USER, "enabledPlugins": {PRIVATE: True}}), "first.json")
        second = self.config(json.dumps({**USER, "enabledPlugins": {PRIVATE: False}}), "second.json")
        run = run_home(home, "--agent", "claude", "--config", str(first), "--config", str(second), "--format", "json")
        report = json.loads(run.stdout)
        self.assertEqual(self.plugins(report), {("settings-1", "enabledPlugins.1"): ["on", W],
                                                ("settings-2", "enabledPlugins.1"): ["off", W]})

    # Why: #541
    def test_a_value_that_is_not_true_or_false_names_the_entry_and_is_never_the_default(self):
        for number, value in enumerate(("yes", None, 1, {}, [], "true"), 1):
            with self.subTest(value=value):
                home, folder = self.case(f"bad-{number}", {"enabledPlugins": {PRIVATE: True, OTHER: value}})
                run, report = self.run_json(home, folder)
                self.assertEqual(report["inspection_gaps"],
                                 [NOT_A_BOOLEAN.format("settings-1", 2), UNREAD_PLUGINS.format("settings-1")])
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertEqual(self.plugins(report), {("settings-1", "enabledPlugins.1"): ["on", W]})
                self.assertNotIn("seed-", run.stdout)

    # Why: #541
    def test_enabled_plugins_that_is_not_an_object_is_one_gap(self):
        for number, value in enumerate(([PRIVATE], PRIVATE, None, True, 1), 1):
            with self.subTest(value=value):
                home, folder = self.case(f"shape-{number}", {"enabledPlugins": value})
                run, report = self.run_json(home, folder)
                self.assertEqual(report["inspection_gaps"], [NOT_AN_OBJECT.format("settings-1")])
                self.assertEqual(self.plugins(report), {})
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("seed-", run.stdout)

    # Why: #541
    def test_enabled_plugins_is_no_longer_listed_as_outside_reader_coverage(self):
        home, folder = self.case("covered", {"enabledPlugins": {PRIVATE: False}, "extraKnownMarketplaces": {}})
        run, report = self.run_json(home, folder)
        self.assertEqual(report["inspection_gaps"],
                         ["settings-1: Settings outside reader coverage were not evaluated: extraKnownMarketplaces."])
