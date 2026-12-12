import json
import re

from tests.support import ROOT
from tests.see_the_hooks_a_plugin_adds.test_plugin_hooks import HOOKS, PLUGIN, PluginHookCase

SCOPE = ("settings-1: Plugins your settings turn on can add hooks, MCP servers and other components. "
         "stay-safe checks only the cached plugin hooks it supports, and other plugin components can still load with "
         "hooks off. `.claude/settings.local.json`, managed settings and `--settings` can also turn plugins on or off, "
         "and stay-safe doesn't read them.")
OTHER = "other@seed-market"
HIDDEN = ("hidden plugin@seed-market", "another hidden plugin@seed-market")
FILES = {"plugins/installed_plugins.json", "hooks/hooks.json", ".claude-plugin/plugin.json"}


class PluginTextTests(PluginHookCase):
    def two_plugins(self, name, plugins):
        first, other = plugins
        home, folder, install = self.case(name, user={"enabledPlugins": {first: True, other: True}}, plugin=first)
        record = home / ".claude" / "plugins" / "installed_plugins.json"
        folders = install.parents[1] / "other" / "1.0.0"
        folders.mkdir(parents=True)
        data = json.loads(record.read_text(encoding="utf-8"))
        data["plugins"][other] = [{"scope": "user", "installPath": str(folders)}]
        record.write_text(json.dumps(data), encoding="utf-8")
        return home, folder

    def test_enabled_plugins_share_one_scope_gap_for_the_settings_file(self):
        for name, hooks in (("hooks", {"hooks": HOOKS}), ("none", None)):
            with self.subTest(name=name):
                home, folder, _ = self.case(name, hooks=hooks)
                self.assert_one_scope_gap(home, folder)
        for name, plugins in (("two", (PLUGIN, OTHER)), ("two-withheld", HIDDEN)):
            with self.subTest(name=name):
                self.assert_one_scope_gap(*self.two_plugins(name, plugins))
        home, folder, _ = self.case("off", user={"enabledPlugins": {PLUGIN: False}})
        self.assertEqual(self.scan(home, folder)[1]["inspection_gaps"], [])
        home, folder, _ = self.case("project-off")
        (folder / ".claude").mkdir()
        (folder / ".claude" / "settings.json").write_text(json.dumps({"enabledPlugins": {PLUGIN: False}}),
                                                          encoding="utf-8")
        self.assertEqual(self.scan(home, folder)[1]["inspection_gaps"], [])

    def assert_one_scope_gap(self, home, folder):
        _, report, _ = self.scan(home, folder)
        self.assertEqual(report["inspection_gaps"], [SCOPE])

    def test_the_meanings_table_and_the_list_of_plugin_files_match(self):
        meanings = (ROOT / "harnesses" / "claude-code.md").read_text(encoding="utf-8")
        cells = [line.split("|")[1] for line in meanings.splitlines() if line.startswith("| ")]
        named = {name for cell in cells for name in re.findall(r"`([^`]+\.json)`", cell)
                 if name.startswith(("plugins/", "hooks/", ".claude-plugin/"))}
        self.assertEqual(named, FILES)
        usage = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
        listed = re.search(r"When a settings file turns a plugin on, discovery also reads (.*?`)\. ", usage)
        self.assertIsNotNone(listed)
        self.assertEqual(set(re.findall(r"`([^`]+)`", listed.group(1))), FILES)
        self.assertNotIn("plugin contents are outside discovery", usage)
