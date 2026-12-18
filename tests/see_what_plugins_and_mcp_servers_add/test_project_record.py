import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe import claude_report
from stay_safe.cli import main
from tests.support import ConfigCase, agent_home, cached_installs, copy_checkout, run_checkout, run_home

PLUGIN = "convex@claude-plugins-official"
LABEL = "the plugin `convex@claude-plugins-official`"
FILE = "~/.claude/plugins/installed_plugins.json"
SETTINGS = {"permissions": {"defaultMode": "default"}, "enabledPlugins": {PLUGIN: True}}
TAIL = "and that plugin's hooks stay unchecked."
NONE = ("Claude Code plugins: stay-safe found no install of {0} for this project, " + TAIL + " Check " + FILE +
        " for a record of it with scope `user`, or with this folder as its `projectPath`.")
MANY = ("Claude Code plugins: stay-safe found more than one install record of {0} for this project, so it can't tell "
        "which copy Claude Code loads, " + TAIL + " Check the plugin's records in " + FILE + ".")
UNPLACED = ("Claude Code plugins: stay-safe can't tell whether every install record of {0} applies to this project: "
            "{1}. It used none of them, " + TAIL + " Check the plugin's records in " + FILE + ".")


def record(scope="user", name="a", **extra):
    return {"scope": scope, "installPath": f"/seed-install-home/{name}", **extra}


class ProjectRecordTests(ConfigCase):
    def case(self, name, records, settings=SETTINGS, plugin=PLUGIN):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(settings))
        for folder in ("seed-project-a", "seed-project-b"):
            (root / folder).mkdir()
        a, b = (os.path.realpath(root / folder) for folder in ("seed-project-a", "seed-project-b"))
        plugins = {plugin: records(a, b)}
        (home / ".claude" / "plugins").mkdir()
        cached_installs(home, plugins)
        (home / ".claude" / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": plugins}),
                                                                              encoding="utf-8")
        return home, a, b

    def gaps(self, home, folder):
        run = run_home(home, "--format", "json", cwd=folder)
        report = json.loads(run.stdout)
        return [gap for gap in report["inspection_gaps"] if gap.startswith("Claude Code plugins: ")]

    def used(self, home, folder):
        chosen = []
        original = claude_report.evaluate

        def spy(entries):
            cache = str(home / ".claude" / "plugins" / "cache")
            for entry in entries:
                if "plugin" in entry["facts"]:
                    found = entry["facts"].get("install_record")
                    chosen.append(found and {**found, "installPath": found["installPath"].replace(cache, "")})
            return original(entries)

        previous = os.getcwd()
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True), patch("stay_safe.claude_report.evaluate", spy), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            os.chdir(folder)
            try:
                main(["--format", "json"])
            finally:
                os.chdir(previous)
        return chosen

    # Why: #543
    def test_scanning_project_b_uses_project_bs_record(self):
        for scope in ("project", "local"):
            with self.subTest(scope=scope):
                home, a, b = self.case(scope, lambda a, b: [record(scope, "a", projectPath=a),
                                                            record(scope, "b", projectPath=b)])
                self.assertEqual(self.gaps(home, b), [])
                self.assertEqual(self.used(home, b), [record(scope, "b", projectPath=b)])
                self.assertEqual(self.used(home, a), [record(scope, "a", projectPath=a)])

    # Why: #543
    def test_only_another_projects_record_gives_a_gap_and_uses_nothing(self):
        for label, records in (("other", lambda a, b: [record("project", projectPath=a)]),
                               ("empty", lambda a, b: []),
                               ("parent", lambda a, b: [record("project", projectPath=os.path.dirname(b))]),
                               ("child", lambda a, b: [record("project", projectPath=b + "/inner")]),
                               ("relative", lambda a, b: [record("project", projectPath="seed-project-b")])):
            with self.subTest(label=label):
                home, a, b = self.case(label, records)
                self.assertEqual(self.gaps(home, b), [NONE.format(LABEL)])
                self.assertEqual(self.used(home, b), [None])

    # Why: #543
    def test_a_plugin_missing_from_the_record_gives_a_gap(self):
        settings = {**SETTINGS, "enabledPlugins": {"absent@market": True}}
        home, a, b = self.case("absent", lambda a, b: [record()], settings=settings)
        self.assertEqual(self.gaps(home, b), [NONE.format("the plugin `absent@market`")])

    # Why: #543
    def test_two_withheld_plugins_without_an_install_give_one_gap(self):
        settings = {**SETTINGS, "enabledPlugins": {"seed-x@seed-y@seed-z": True, "seed-q@seed-r@seed-s": True}}
        home, a, b = self.case("withheld", lambda a, b: [], settings=settings)
        self.assertEqual(self.gaps(home, b), [NONE.format("a plugin whose name stay-safe withholds")])

    # Why: #543
    def test_a_user_record_applies_in_every_project(self):
        home, a, b = self.case("user", lambda a, b: [record()])
        for folder in (a, b):
            self.assertEqual(self.gaps(home, folder), [])
            self.assertEqual(self.used(home, folder), [record()])

    # Why: #543
    def test_two_applicable_records_give_a_gap_and_use_neither(self):
        for label, records in (("user and project", lambda a, b: [record(), record("project", "b", projectPath=b)]),
                               ("two users", lambda a, b: [record(), record(name="b")]),
                               ("project and local", lambda a, b: [record("project", projectPath=b),
                                                                    record("local", "b", projectPath=b)])):
            with self.subTest(label=label):
                home, a, b = self.case(label.replace(" ", "-"), records)
                self.assertEqual(self.gaps(home, b), [MANY.format(LABEL)])
                self.assertEqual(self.used(home, b), [None])
        home, a, b = self.case("only-user-here", lambda a, b: [record(), record("project", "b", projectPath=b)])
        self.assertEqual(self.gaps(home, a), [])
        self.assertEqual(self.used(home, a), [record()])

    # Why: #543
    def test_a_trailing_slash_does_not_stop_a_match(self):
        home, a, b = self.case("slash", lambda a, b: [record("project", projectPath=b + "/")])
        self.assertEqual(self.gaps(home, b), [])
        self.assertEqual(self.used(home, b), [record("project", projectPath=b + "/")])

    # Why: #543
    def test_a_symlinked_project_folder_matches_only_the_real_path(self):
        link = self.root / "link"
        home, a, b = self.case("symlink", lambda a, b: [record("project", projectPath=b)])
        link.symlink_to(b)
        self.assertEqual(self.gaps(home, link), [])
        home, a, b = self.case("symlink-record", lambda a, b: [record("project", projectPath=str(self.root / "to-b"))])
        (self.root / "to-b").symlink_to(b)
        self.assertEqual(self.gaps(home, self.root / "to-b"), [NONE.format(LABEL)])

    # Why: #543
    def test_a_record_stay_safe_cannot_place_gives_one_gap_that_names_the_scope(self):
        for label, bad, words in (
            ("managed", record("managed"), "a record has scope `managed`"),
            ("synced", record("synced"), "a record has scope `synced`"),
            ("unknown", record("sk-seed-secret-scope"), "a record has a scope stay-safe doesn't recognize"),
            ("project", record("project"), "a record has scope `project` and no `projectPath`"),
            ("local", record("local"), "a record has scope `local` and no `projectPath`"),
            ("empty path", record("project", projectPath=""), "a record has scope `project` and no `projectPath`"),
            ("number path", record("local", projectPath=3), "a record has scope `local` and no `projectPath`"),
        ):
            with self.subTest(label=label):
                home, a, b = self.case(label.replace(" ", "-"), lambda a, b: [record(name="ok"), bad])
                self.assertEqual(self.gaps(home, b), [UNPLACED.format(LABEL, words)])
                self.assertEqual(self.used(home, b), [None])
        home, a, b = self.case("both", lambda a, b: [record("synced"), record("managed"), record("synced")])
        self.assertEqual(self.gaps(home, b),
                         [UNPLACED.format(LABEL, "a record has scope `synced` and a record has scope `managed`")])

    # Why: #543
    def test_an_unavailable_current_folder_matches_no_project_record(self):
        entries = [{"facts": {"plugin": PLUGIN}}]
        found = {PLUGIN: [record("project", projectPath="/seed-project")]}
        with patch("stay_safe.claude_report.Path.resolve", side_effect=FileNotFoundError):
            problems = claude_report.match_installs(entries, found, self.root, "~/.claude", {})
        self.assertEqual(problems, [NONE.format(LABEL)])
        self.assertIsNone(entries[0]["facts"]["install_record"])

    # Why: #543
    def test_a_plugin_with_a_bad_entry_gets_only_the_bad_entry_gap(self):
        local = {"extraKnownMarketplaces": {"seed-market": {"source": {"source": "directory", "path": "/seed-private"}}}}
        for plugin, extra, entry in ((PLUGIN, {}, "not a list"), ("thing@synced", {}, ["not-an-object"]),
                                     ("convex@seed-market", local, ["not-an-object"])):
            with self.subTest(plugin=plugin, entry=entry):
                settings = {**SETTINGS, "enabledPlugins": {plugin: True}, **extra}
                home, a, b = self.case(f"bad-entry-{plugin}", lambda a, b: entry, settings, plugin)
                gaps = self.gaps(home, b)
                self.assertEqual(len(gaps), 1, gaps)
                self.assertIn("1 plugin entry that don't match", gaps[0])

    # Why: #543
    def test_a_scan_with_a_gap_exits_incomplete_and_no_format_shows_a_project_path(self):
        home, a, b = self.case("private", lambda a, b: [record("project", projectPath=a)])
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=b, env={"HOME": str(home)})
        page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
        runs = [run_home(home, *arguments, cwd=b)
                for arguments in ((), ("--format", "json"), ("--format", "markdown"), ("--format", "sarif"))]
        self.assertIn("found no install of", page)
        for text in [page + saved.stderr] + [run.stdout + run.stderr for run in runs]:
            self.assertNotIn("seed-project", text)
            self.assertNotIn("seed-install-home", text)
        for run in runs:
            self.assertEqual(run.returncode, 2, run.stderr)
