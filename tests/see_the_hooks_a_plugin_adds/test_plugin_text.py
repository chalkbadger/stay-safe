import json
import re

from tests.support import ROOT
from tests.see_the_hooks_a_plugin_adds.test_plugin_hooks import HOOKS, LABEL, PLUGIN, PluginHookCase

LEAD = "Claude Code plugins: stay-safe reads no more than the hooks of "
PARTS = LEAD + "{0}. It didn't read anything else in that plugin."
OTHER = "other@seed-market"
FILES = {"plugins/installed_plugins.json", "hooks/hooks.json", ".claude-plugin/plugin.json"}


class PluginTextTests(PluginHookCase):
    def parts(self, home, folder):
        return [gap for gap in self.scan(home, folder)[1]["inspection_gaps"] if gap.startswith(LEAD)]

    def test_each_plugin_that_is_on_says_which_parts_stay_safe_did_not_read(self):
        for name, hooks in (("hooks", {"hooks": HOOKS}), ("none", None)):
            with self.subTest(name=name):
                home, folder, _ = self.case(name, hooks=hooks)
                run, report, _ = self.scan(home, folder)
                self.assertEqual(report["inspection_gaps"].count(PARTS.format(LABEL)), 1)
        home, folder, install = self.case("two", user={"enabledPlugins": {PLUGIN: True, OTHER: True}})
        record = home / ".claude" / "plugins" / "installed_plugins.json"
        other = install.parents[1] / "other" / "1.0.0"
        other.mkdir(parents=True)
        data = json.loads(record.read_text(encoding="utf-8"))
        data["plugins"][OTHER] = [{"scope": "user", "installPath": str(other)}]
        record.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.parts(home, folder), [PARTS.format(LABEL), PARTS.format(f"the plugin `{OTHER}`")])
        home, folder, _ = self.case("off", user={"enabledPlugins": {PLUGIN: False}})
        self.assertEqual(self.scan(home, folder)[1]["inspection_gaps"], [])
        home, folder, _ = self.case("project-off")
        (folder / ".claude").mkdir()
        (folder / ".claude" / "settings.json").write_text(json.dumps({"enabledPlugins": {PLUGIN: False}}),
                                                          encoding="utf-8")
        self.assertEqual(self.parts(home, folder), [])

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
