import json

from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import LABEL, PluginHookCase

LEAD = "- Names in `bin/`, which Claude Code adds to the Bash tool's PATH while the plugin is on: "
LINE = LEAD + "`fmt-all`, `lint.sh`"
UNREAD = ("plugin-1-bin: stay-safe couldn't list the `bin` folder in the cached copy of " + LABEL + ", so the names "
          "in it stay unlisted. Check that `bin` is a folder you can read and not a symbolic link.")


class PluginProgramCase(PluginHookCase):
    def bin_case(self, name, programs=(), user=None, plugin=None):
        extra = {"plugin": plugin} if plugin else {}
        home, folder, install = self.case(name, user=user, **extra)
        if programs is not None:
            (install / "bin").mkdir()
            for program in programs:
                (install / "bin" / program).write_text("#!/bin/sh\necho seed-private\n", encoding="utf-8")
                (install / "bin" / program).chmod(0o755)
        return home, folder, install

    def programs(self, report):
        return [(e["source"], e["name"], e["kind"], e["observations"]) for e in report["catalog"]
                if e["source"].endswith("-bin")]


class PluginProgramTests(PluginProgramCase):
    # Why: #470
    def test_two_programs_are_one_entry_naming_the_plugin_and_both_programs_with_no_finding(self):
        home, folder, install = self.bin_case("two", ("lint.sh", "fmt-all"))
        servers = {"mcpServers": {"docs": {"type": "http", "url": "https://seed-private.example/mcp"}}}
        (install / ".mcp.json").write_text(json.dumps(servers), encoding="utf-8")
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((report["risks"], gaps), ([], []))
        self.assertEqual(self.programs(report), [("plugin-1-bin", "bin", "plugin bin folder",
                                                  ["names: fmt-all, lint.sh"])])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn("**Plugin file `bin/ (cached copy of convex@seed-market)` (`plugin-1-bin`)**\n" + LINE + "\n",
                      markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-private", str(install)):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #470
    def test_a_name_that_is_not_safe_to_show_is_counted_as_withheld(self):
        home, folder, _ = self.bin_case("withheld", ("fmt-all", "seed private name", "seed$secret", "x" * 101))
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(self.programs(report), [("plugin-1-bin", "bin", "plugin bin folder",
                                                  ["names: fmt-all", "3 names withheld"])])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn(LEAD + "`fmt-all`, and 3 names stay-safe withholds\n", markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed private", "secret", "x" * 101):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #470
    def test_a_plugin_that_is_installed_but_turned_off_lists_no_programs(self):
        home, folder, _ = self.bin_case("off", ("fmt-all",), user={"enabledPlugins": {"convex@seed-market": False}})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.programs(report), gaps), ([], []))

    # Why: #470
    def test_a_missing_or_empty_bin_folder_lists_nothing_and_gives_no_gap(self):
        for name, programs in (("missing", None), ("empty", ())):
            with self.subTest(name=name):
                home, folder, _ = self.bin_case(name, programs)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.programs(report), gaps), ([], []))

    # Why: #470
    def test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it(self):
        for name in ("link", "file"):
            with self.subTest(name=name):
                home, folder, install = self.bin_case(name, None)
                if name == "link":
                    outside = self.root / "outside-bin"
                    outside.mkdir()
                    (outside / "fmt-all").write_text("seed", encoding="utf-8")
                    (install / "bin").symlink_to(outside)
                else:
                    (install / "bin").write_text("fmt-all", encoding="utf-8")
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.programs(report), report["risks"], gaps), ([], [], [UNREAD]))
                markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
                self.assertNotIn("fmt-all", markdown)

    # Why: #470
    def test_a_withheld_plugin_id_hides_the_names_and_counts_them(self):
        home, folder, _ = self.bin_case("withheld-id", ("seed-acme-deploy", "fmt-all"),
                                        plugin="seed-private@seed-private@seed-market")
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(self.programs(report), [("plugin-1-bin", "bin", "plugin bin folder", ["2 names withheld"])])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn(LEAD + "2 names stay-safe withholds\n", markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-private", "seed-acme", "fmt-all"):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #470
    def test_a_bin_folder_stay_safe_cannot_list_gives_one_gap(self):
        home, folder, install = self.bin_case("unreadable", ("fmt-all",))
        (install / "bin").chmod(0)
        self.addCleanup((install / "bin").chmod, 0o755)
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.programs(report), gaps), ([], [UNREAD]))
