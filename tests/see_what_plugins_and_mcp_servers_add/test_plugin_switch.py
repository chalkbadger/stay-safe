import json

from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import HOOKS, LABEL, MODULES, PLUGIN, PluginHookCase

STILL_LOAD = "Other parts of a plugin can still load when its hooks are off."
MODULES_OFF = (f"In the settings we checked, `settings-1` turns off the JavaScript listed in the hooks file of {LABEL}. "
               "The JavaScript itself is outside this scan.")
MODULES_STEP = ("Check `.claude/settings.local.json`, any `--settings` you pass when starting Claude Code, "
                "and settings managed by your organization for overrides that could turn the JavaScript back on.")
PLUGIN_FILE = "**Plugin file `hooks/hooks.json (cached copy of convex@seed-market)` (`plugin-1`)**"
SETTINGS_FILES = {"settings-1": "**Settings file `~/.claude/settings.json` (`settings-1`)**",
                  "settings-2": "**Settings file `.claude/settings.json` (`settings-2`)**"}


class PluginSwitchTests(PluginHookCase):
    def run_case(self, name, user, project, hooks=None):
        home, folder, _ = self.case(name, hooks=hooks or {"hooks": HOOKS}, user=user)
        (folder / ".claude").mkdir()
        (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        run, report, _ = self.scan(home, folder)
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        notes = [e["observations"] for e in report["catalog"] if e["source"] == "plugin-1"]
        return report, notes, markdown

    # Why: #545
    def test_disable_all_hooks_decides_whether_plugin_hooks_are_active(self):
        for name, user, project, decider in (
            ("on", {}, {}, None),
            ("user-true", {"disableAllHooks": True}, {}, "settings-1"),
            ("project-true", {}, {"disableAllHooks": True}, "settings-2"),
            ("project-false-wins", {"disableAllHooks": True}, {"disableAllHooks": False}, None),
        ):
            with self.subTest(name=name):
                report, notes, markdown = self.run_case(name, user, project)
                self.assertEqual(len(notes), 4)
                self.assertEqual(bool(report["risks"]), decider is None)
                for entry in notes:
                    self.assertEqual(f"turned off by disableAllHooks in {decider}" in entry, decider is not None)
                listing = markdown.partition(PLUGIN_FILE)[2].partition("\n\n")[0]
                self.assertEqual(listing.count(f"turned off by disableAllHooks in {decider}"), 4 if decider else 0)
                if decider:
                    self.assertIn(SETTINGS_FILES[decider], markdown)
                self.assertEqual("cached hooks file of " + LABEL in markdown, decider is None)
                self.assertEqual("can set it back to `false`" in markdown, decider is not None)
                self.assertEqual(len(report["inspection_gaps"]), 2 if decider else 1)

    # Why: #545
    def test_the_plugin_switch_in_the_project_file_decides_whether_hooks_are_read(self):
        for name, user, project, read in (("project-off", True, False, False), ("project-on", False, True, True)):
            with self.subTest(name=name):
                report, notes, markdown = self.run_case(name, {"enabledPlugins": {PLUGIN: user}},
                                                        {"enabledPlugins": {PLUGIN: project}})
                self.assertEqual(bool(notes), read)
                self.assertEqual(bool(report["risks"]), read)
                self.assertEqual(PLUGIN_FILE in markdown, read)
                self.assertEqual("cached hooks file of " + LABEL in markdown, read)

    # Why: #545
    def test_an_invalid_disable_all_hooks_is_named_and_leaves_plugin_hooks_active(self):
        report, notes, _ = self.run_case("invalid", {}, {"disableAllHooks": "yes"})
        self.assertTrue(report["risks"])
        self.assertIn("settings-2: disableAllHooks has an invalid boolean; its behavior is unknown.",
                      report["inspection_gaps"])

    # Why: #545
    def test_disable_all_hooks_turns_off_a_hooks_module(self):
        both = {"hooks": HOOKS, "modules": ["./register.js"]}
        for name, hooks, project, off, gap_count in (
            ("user-true", both, {}, True, 3),
            ("modules-only", {"modules": ["./register.js"]}, {}, True, 2),
            ("project-false-wins", both, {"disableAllHooks": False}, False, 2),
        ):
            with self.subTest(name=name):
                report, _, markdown = self.run_case(name, {"disableAllHooks": True}, project, hooks)
                self.assertEqual(f"plugin-1: {MODULES_OFF} {MODULES_STEP}" in report["inspection_gaps"], off)
                self.assertEqual(MODULES in report["inspection_gaps"], not off)
                lead = MODULES_OFF.replace("`settings-1`", "`~/.claude/settings.json`")
                self.assertEqual(f"{lead}\n\n*What to do:* {MODULES_STEP}" in markdown, off)
                self.assertEqual("can run JavaScript inside Claude Code" in markdown, not off)
                self.assertEqual(sum(STILL_LOAD in gap for gap in report["inspection_gaps"]), 1)
                self.assertEqual(len(report["inspection_gaps"]), gap_count)
