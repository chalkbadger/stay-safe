import json

from tests.plugin_advice_support import HIDDEN, SHOWN, PluginSwitchCase

KEEP = "Keep this plugin on if you trust what it does. To turn it off, "
NEXT_STEP = " If the plugin still loads, check which settings enable it."
SET = 'set `"convex@seed-market": false` under `enabledPlugins` in `{}`.'
FIND = "set the plugin's entry under `enabledPlugins` to `false` in `{}`."


class PluginAdviceTests(PluginSwitchCase):
    # Why: #646
    def test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs(self):
        for plugin, edit in ((SHOWN, SET), (HIDDEN, FIND)):
            for place, file in (("user", "~/.claude/settings.json"), ("project", ".claude/settings.json")):
                with self.subTest(plugin=plugin, place=place):
                    risk, markdown = self.run_case(f"{len(plugin)}-{place}", plugin, place)
                    advice = KEEP + edit.format(file) + NEXT_STEP
                    self.assertEqual(risk["advice"], advice)
                    self.assertIn(f"*What to do:* {advice}", markdown)
                    self.assertNotIn("ask Claude Code", markdown + json.dumps(risk))
                    self.assertNotIn("seed-private", markdown + json.dumps(risk))
