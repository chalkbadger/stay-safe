import json

from tests.support import REPORT, ConfigCase, agent_home, copy_checkout, full_scope, run_checkout, run_home, section

USER = {"permissions": {"defaultMode": "default"}}
WITHHELD = "a plugin whose name stay-safe withholds"
SAFE = "convex@claude-plugins-official"
LONGEST = "a" * 49 + "@" + "b" * 50
WITHHELD_IDS = {
    "second at sign": "seed-a@seed-b@seed-c",
    "no at sign": "seed-private-plugin",
    "space": "seed plugin@seed-market",
    "double quote": 'seed"plugin@seed-market',
    "newline": "seed-plugin@seed\nmarket",
    "one hundred and one characters": "a" * 50 + "@" + "b" * 50,
    "empty name": "@seed-market",
    "empty marketplace": "seed-plugin@",
    "slash": "seed/plugin@seed-market",
    "non-ASCII letter": "seed-plügin@seed-market",
}
REMINDER = "Plugin and marketplace names"


class PluginNameTests(ConfigCase):
    def home_for(self, name, plugins):
        root = self.root / name
        root.mkdir()
        return agent_home(root, claude=json.dumps({**USER, "enabledPlugins": plugins})), root

    def entry_text(self, report):
        return [entry["observations"] for entry in report["catalog"] if entry["name"].startswith("enabledPlugins")]

    # Why: #546
    def test_a_safe_plugin_id_is_shown_in_the_terminal_and_json(self):
        for number, plugin in enumerate((SAFE, LONGEST, "a.b_c-1@d.e_f-2"), 1):
            with self.subTest(plugin=plugin):
                home, root = self.home_for(f"safe-{number}", {plugin: True})
                shown = run_home(home, cwd=root)
                self.assertIn(f"`enabledPlugins.1`: on, the plugin `{plugin}`", shown.stdout)
                report = json.loads(run_home(home, "--format", "json", cwd=root).stdout)
                self.assertEqual(self.entry_text(report), [["on", f"the plugin `{plugin}`"]])

    # Why: #546
    def test_each_unsafe_plugin_id_is_withheld_in_every_format(self):
        for label, plugin in WITHHELD_IDS.items():
            with self.subTest(label=label):
                home, root = self.home_for("withheld-" + label.replace(" ", "-"), {plugin: False})
                marker = "seed"
                plain = run_home(home, cwd=root)
                structured = run_home(home, "--format", "json", cwd=root)
                sarif = run_home(home, "--format", "sarif", cwd=root)
                for run in (plain, structured, sarif):
                    self.assertNotIn(marker, run.stdout + run.stderr)
                self.assertIn(f"`enabledPlugins.1`: off, {WITHHELD}", plain.stdout)
                self.assertEqual(self.entry_text(json.loads(structured.stdout)), [["off", WITHHELD]])

    # Why: #546
    def test_the_saved_page_shows_a_safe_id_and_withholds_an_unsafe_one(self):
        for label, plugin, shown in (("safe", SAFE, True), ("unsafe", "seed-a@seed-b@seed-c", False)):
            with self.subTest(label=label):
                checkout = copy_checkout(self.root / f"checkout-{label}")
                home, root = self.home_for(f"save-{label}", {plugin: True})
                run = run_checkout(checkout, "--agent", "claude", "--save", cwd=root, env={"HOME": str(home)})
                page = (checkout / REPORT).read_text(encoding="utf-8")
                self.assertEqual(SAFE in page, shown, run.stderr)
                self.assertEqual(WITHHELD in page, not shown)
                self.assertNotIn("seed", page + run.stderr)

    # Why: #546
    def test_the_marker_in_a_plugin_id_stays_out_even_beside_a_valid_one(self):
        home, root = self.home_for("both", {SAFE: True, "seed-private@seed-private@seed-x": True})
        for arguments in ((), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(arguments=arguments):
                run = run_home(home, *arguments, cwd=root)
                self.assertNotIn("seed", run.stdout + run.stderr)
                if not arguments or arguments == ("--format", "json"):
                    self.assertIn(SAFE, run.stdout)

    # Why: #546
    def test_an_invalid_value_still_names_only_the_position(self):
        home, root = self.home_for("invalid", {"seed-private@seed-market": "yes"})
        run = run_home(home, cwd=root)
        self.assertIn("enabledPlugins entry 1 is not true or false", run.stdout)
        self.assertNotIn("seed", run.stdout + run.stderr)

    # Why: #546, #1344
    def test_the_sharing_reminder_covers_plugin_and_marketplace_names_in_markdown_and_json(self):
        home, root = self.home_for("reminder", {SAFE: True})
        markdown = run_home(home, "--agent", "claude", cwd=root).stdout
        limits = section(markdown, "What the Claude Code report can't see")
        self.assertIn("Plugin, marketplace, MCP server and package names", limits)
        self.assertIn(REMINDER, " ".join(full_scope().split()))
        report = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=root).stdout)
        self.assertTrue(any(REMINDER in line for line in report["scope"]))
