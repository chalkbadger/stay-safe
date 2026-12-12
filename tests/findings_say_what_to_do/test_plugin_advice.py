import json

from tests.plugin_advice_support import HIDDEN, SHOWN, PluginSwitchCase

KEEP = "Keep this plugin on if you trust what its hooks do. To stop them, "
COSTS = (" The highest-priority value for this plugin decides whether the whole plugin loads, including its skills, "
         "commands and agents, not only its hooks.")
SET = 'set `"convex@seed-market": false` under `enabledPlugins` in `{}` using a text editor.'
FIND = "find the plugin under `enabledPlugins` in `{}` and set it to `false` using a text editor."


class PluginAdviceTests(PluginSwitchCase):
    def test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs(self):
        for plugin, edit in ((SHOWN, SET), (HIDDEN, FIND)):
            for place, file in (("user", "~/.claude/settings.json"), ("project", ".claude/settings.json")):
                with self.subTest(plugin=plugin, place=place):
                    risk, markdown = self.run_case(f"{len(plugin)}-{place}", plugin, place)
                    advice = KEEP + edit.format(file) + COSTS
                    self.assertEqual(risk["advice"], advice)
                    self.assertIn(f"*What to do:* {advice}", markdown)
                    self.assertNotIn("ask Claude Code", markdown + json.dumps(risk))
                    self.assertNotIn("seed-private", markdown + json.dumps(risk))
