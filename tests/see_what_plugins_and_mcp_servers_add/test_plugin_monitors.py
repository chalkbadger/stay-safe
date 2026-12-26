import json

from tests.support import without_bold, with_claude_finding_titles
from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import LABEL, PluginHookCase

LOG = {"name": "error-log", "command": "tail -F ./seed-private.log", "description": "seed-description"}
DEPLOY = {"name": "deploy-status", "command": "seed-poll-command", "description": "Deploy",
          "when": "on-skill-invoke:deploy"}
RUNS = ("Claude Code runs its command in the background with your user permissions and outside the sandbox until the "
        "session ends, and what it prints reaches Claude. It doesn't start in `claude -p` runs. Managed settings "
        "can stop monitors from plugins they don't force-enable.")
UNREAD = ("plugin-1-monitors: stay-safe couldn't read the cached monitors file of " + LABEL + ", so that plugin's "
          "monitors stay unchecked. It must be a regular file of at most 1 MiB that holds a JSON array, with no "
          "symbolic link on the way.")
BAD_ENTRY = ("plugin-1-monitors: The cached monitors file of " + LABEL + " has an entry stay-safe can't read. Each "
             "entry needs a `name` and a `command`, and `when` must be `always` or `on-skill-invoke:` followed by a "
             "skill name.")
MANIFEST = ("plugin-1-monitors: The cached manifest of " + LABEL + " declares monitors under `experimental.monitors`, which "
            "Claude Code reads instead of `monitors/monitors.json`, and stay-safe doesn't read them.")
MANIFEST_UNREAD = ("plugin-1-monitors: stay-safe couldn't read the cached manifest of " + LABEL + ", so it can't tell "
                   "whether Claude Code reads that plugin's monitors from `monitors/monitors.json` or from the manifest, "
                   "and reports none of them.")


class PluginMonitorCase(PluginHookCase):
    def monitor_case(self, name, content=None, manifest=None, user=None, plugin=None):
        extra = {"plugin": plugin} if plugin else {}
        home, folder, install = self.case(name, manifest=manifest, user=user, **extra)
        if content is not None:
            (install / "monitors").mkdir()
            text = content if isinstance(content, str) else json.dumps(content)
            (install / "monitors" / "monitors.json").write_text(text, encoding="utf-8")
        return home, folder, install

    def monitors(self, report):
        return [(e["source"], e["name"], e["observations"]) for e in report["catalog"] if e["kind"] == "monitor"]


class PluginMonitorTests(PluginMonitorCase):
    # Why: #469, #1345
    def test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command(self):
        home, folder, install = self.monitor_case("monitor", [LOG])
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [])
        risk, = report["risks"]
        title = f"The cached monitors file of {LABEL} starts the `error-log` monitor at session start."
        self.assertEqual((risk["rule"], risk["entry"], risk["explanation"]),
                         ("configured_program", "plugin-1-monitors:monitors.1", f"{title} {RUNS} If that command or this file were changed, Claude Code could run code you didn't intend."))
        self.assertIn('set `"convex@seed-market": false` under `enabledPlugins`', risk["advice"])
        self.assertRegex(risk["advice"],
                         r"Turning the plugin off doesn't stop a monitor (?:that is|that's) already running"
                         r"; it stops when that session ends, so exit any Claude Code session that is running\.\Z")
        self.assertEqual(self.monitors(report), [("plugin-1-monitors", "monitors.1",
                                                  ["monitor error-log", "starts at session start",
                                                   "command withheld"])])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn(without_bold(f"**{title}** {RUNS}"), without_bold(with_claude_finding_titles(markdown)))
        self.assertIn("**Plugin file `monitors/monitors.json (cached copy of convex@seed-market)` "
                      "(`plugin-1-monitors`)**", markdown)
        self.assertIn("- Monitor `error-log`: starts at session start, command withheld", markdown)
        self.assertIn("= `monitor error-log; starts at session start; command withheld`*", markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-private", "seed-description", str(install)):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #469
    def test_a_monitor_that_waits_for_a_skill_says_which_skill_starts_it(self):
        home, folder, _ = self.monitor_case("skill", [DEPLOY, {**LOG, "when": "always"}])
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [])
        self.assertEqual([r["explanation"].partition(" Claude Code runs")[0] for r in report["risks"]], [
            f"The cached monitors file of {LABEL} starts the `deploy-status` monitor the first time the `deploy` "
            "skill runs.",
            f"The cached monitors file of {LABEL} starts the `error-log` monitor at session start."])

    # Why: #469
    def test_a_manifest_monitors_key_gives_one_gap_and_no_monitors_json_entries(self):
        for number, value in enumerate(([DEPLOY], [], "./other-monitors.json")):
            with self.subTest(value=value):
                home, folder, _ = self.monitor_case(f"manifest-{number}", [LOG],
                                                    manifest={"experimental": {"monitors": value}})
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.monitors(report), report["risks"], gaps), ([], [], [MANIFEST]))

    # Why: #469
    def test_a_plugin_that_is_installed_but_turned_off_shows_no_monitors(self):
        home, folder, _ = self.monitor_case("off", [LOG], user={"enabledPlugins": {"convex@seed-market": False}})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.monitors(report), report["risks"], gaps), ([], [], []))

    # Why: #469
    def test_an_unusable_monitors_file_gives_one_gap(self):
        cases = {"invalid": "[", "object": json.dumps({"monitors": [LOG]}),
                 "large": json.dumps([{**LOG, "command": "x" * (1024 * 1024)}])}
        for name, content in cases.items():
            with self.subTest(name=name):
                home, folder, _ = self.monitor_case(f"unusable-{name}", content)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.monitors(report), report["risks"], gaps), ([], [], [UNREAD]))

    # Why: #469
    def test_an_entry_without_a_name_or_command_gives_one_gap_and_the_others_stay(self):
        bad = [{"command": "seed-a", "description": "d"}, {"name": "no-command", "description": "d"},
               {**LOG, "command": ""}, {**LOG, "when": "sometimes"}, {**LOG, "when": None},
               {**LOG, "when": "on-skill-invoke:"}, "seed-text"]
        home, folder, _ = self.monitor_case("entries", [*bad, LOG])
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [BAD_ENTRY])
        self.assertEqual([r["entry"] for r in report["risks"]], ["plugin-1-monitors:monitors.8"])

    # Why: #469
    def test_a_symlinked_monitors_file_or_folder_is_not_read(self):
        for name in ("file", "folder"):
            with self.subTest(name=name):
                home, folder, install = self.monitor_case(f"link-{name}")
                outside = self.root / f"outside-{name}"
                outside.mkdir()
                (outside / "monitors.json").write_text(json.dumps([LOG]), encoding="utf-8")
                if name == "folder":
                    (install / "monitors").symlink_to(outside)
                else:
                    (install / "monitors").mkdir()
                    (install / "monitors" / "monitors.json").symlink_to(outside / "monitors.json")
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.monitors(report), report["risks"], gaps), ([], [], [UNREAD]))

    # Why: #469
    def test_a_withheld_plugin_id_hides_the_monitor_and_skill_names(self):
        plugin = "seed-private@seed-private@seed-market"
        home, folder, _ = self.monitor_case("withheld", [DEPLOY], plugin=plugin)
        run, report, gaps = self.scan(home, folder)
        risk, = report["risks"]
        self.assertTrue(risk["explanation"].startswith(
            "The cached monitors file of a plugin whose name stay-safe withholds starts monitor 1 the first time a "
            "skill runs."))
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-private", "deploy-status", "`deploy`"):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #469
    def test_a_name_outside_the_shareable_rule_is_withheld(self):
        home, folder, _ = self.monitor_case("odd-name", [{**DEPLOY, "name": "seed private/name",
                                                         "when": "on-skill-invoke:seed private"}])
        run, report, _ = self.scan(home, folder)
        risk, = report["risks"]
        self.assertTrue(risk["explanation"].startswith(
            f"The cached monitors file of {LABEL} starts monitor 1 the first time a skill runs."))
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            self.assertNotIn("seed private", shown.stdout + shown.stderr)

    # Why: #469
    def test_an_unreadable_manifest_gives_one_gap_and_no_monitors_json_entries(self):
        home, folder, _ = self.monitor_case("manifest-unread", [LOG], manifest='{"experimental": {"monitors": [')
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.monitors(report), report["risks"]), ([], []))
        self.assertIn(MANIFEST_UNREAD, gaps)
