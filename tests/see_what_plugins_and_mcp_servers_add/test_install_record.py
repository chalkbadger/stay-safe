import copy
import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude
from stay_safe.cli import main
from tests.support import ConfigCase, agent_home, cached_installs, run_home

PLUGIN = "convex@claude-plugins-official"
OTHER = "other@claude-plugins-official"
SETTINGS = {"permissions": {"defaultMode": "default"}, "enabledPlugins": {PLUGIN: True}}
RECORD = {"version": 2, "plugins": {PLUGIN: [{"scope": "user", "installPath": "/seed-install-home/convex"}]}}
TAIL = "and those plugins' hooks stay unchecked."
MISSING = ("Claude Code plugins: stay-safe couldn't find {0}, so it can't tell where the plugins your settings turn on "
           "are installed, " + TAIL + " If you installed plugins, check that this file exists in that folder.")
UNREADABLE = ("Claude Code plugins: stay-safe couldn't read {0}, so it can't tell where the plugins your settings "
              "turn on are installed, " + TAIL + " Check that your user can read the file.")
SYMLINK = ("Claude Code plugins: {0} is a symbolic link, and stay-safe doesn't follow symbolic links, so it can't tell "
           "where the plugins your settings turn on are installed, " + TAIL + " Replace the link with the regular file.")
LARGE = ("Claude Code plugins: {0} is larger than 1 MiB, so stay-safe didn't read it and can't tell where the plugins "
         "your settings turn on are installed, " + TAIL + " Check what made the file this large.")
NOT_JSON = ("Claude Code plugins: {0} isn't valid JSON, so stay-safe can't tell where the plugins your settings turn "
            "on are installed, " + TAIL + " Fix the file's JSON syntax.")
SHAPE = ("Claude Code plugins: {0} doesn't have the shape stay-safe expects: an object whose `plugins` field maps each "
         "plugin ID to a list of records with `scope` and `installPath`. stay-safe didn't evaluate it, " + TAIL)
BAD_ENTRIES = ("Claude Code plugins: {0} has {1} that don't match the expected shape, so stay-safe ignored {2}. Each "
               "plugin ID must map to a list of records with `scope` and `installPath`.")
CACHE = ("Claude Code plugins: CLAUDE_CODE_PLUGIN_CACHE_DIR is set, so Claude Code keeps plugins in a folder stay-safe "
         "doesn't read, " + TAIL)
FILE = "~/.claude/plugins/installed_plugins.json"
LOCAL = ("This scan checks supported hooks in your plugins' cached copies. "
         "Other parts of a plugin can still load when its hooks are off.")
LOCAL_STEP = ("Check `.claude/settings.local.json`, any `--settings` you pass when starting Claude Code, "
              "and settings managed by your organization for overrides.")
UNREAD_PLUGINS = f"settings-1: {LOCAL} {LOCAL_STEP}"
LIMITED = "This scan checks your settings."
LIMITED_STEP = "To check your installed plugin hooks, run stay-safe on your computer without `--config`."
UNREAD_PLUGINS_EXPLICIT = f"settings-1: {LIMITED} {LIMITED_STEP}"


class InstallRecordTests(ConfigCase):
    def case(self, name, settings=SETTINGS, record=None, project=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(settings))
        folder = root / "repo"
        folder.mkdir()
        if record is not None:
            (home / ".claude" / "plugins").mkdir()
            if isinstance(record, dict) and isinstance(record.get("plugins"), dict):
                record = copy.deepcopy(record)
                cached_installs(home, record["plugins"])
            text = record if isinstance(record, str) else json.dumps(record)
            (home / ".claude" / "plugins" / "installed_plugins.json").write_text(text, encoding="utf-8")
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments, **env):
        run = run_home(home, "--format", "json", *arguments, cwd=folder, **env)
        return run, json.loads(run.stdout)

    def scan_with_open_inputs(self, home, folder, *arguments, **env):
        output = io.StringIO()
        with patch.dict(os.environ, {"HOME": str(home), **env}, clear=True), \
                patch.object(claude, "open_input", wraps=claude.open_input) as opened, \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            previous = os.getcwd()
            os.chdir(folder)
            try:
                main(["--format", "json", *arguments])
            finally:
                os.chdir(previous)
        return output.getvalue(), [Path(call.args[0]) for call in opened.call_args_list]

    def gaps(self, report):
        return [gap for gap in report["inspection_gaps"] if not gap.endswith(UNREAD_PLUGINS.partition(": ")[2])]

    # Why: #542
    def test_a_valid_record_adds_no_gap_and_keeps_every_private_path_out(self):
        home, folder = self.case("valid", record=RECORD)
        for arguments in ((), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(arguments=arguments):
                run = run_home(home, *arguments, cwd=folder)
                self.assertNotIn("seed-install-home", run.stdout + run.stderr)
        run, report = self.scan(home, folder)
        self.assertEqual(report["inspection_gaps"], [UNREAD_PLUGINS])

    # Why: #542
    def test_each_way_the_record_can_fail_gives_exactly_one_gap(self):
        for label, record, expected in (
            ("missing", None, MISSING.format(FILE)),
            ("not json", "{not json", NOT_JSON.format(FILE)),
            ("nan", '{"plugins": NaN}', NOT_JSON.format(FILE)),
            ("not utf-8", None, NOT_JSON.format(FILE)),
            ("list", [], SHAPE.format(FILE)),
            ("no plugins field", {"version": 2}, SHAPE.format(FILE)),
            ("plugins is a list", {"plugins": []}, SHAPE.format(FILE)),
            ("null", "null", SHAPE.format(FILE)),
        ):
            with self.subTest(label=label):
                home, folder = self.case("fail-" + label.replace(" ", "-"), record=record)
                if label == "not utf-8":
                    (home / ".claude" / "plugins").mkdir()
                    (home / ".claude" / "plugins" / "installed_plugins.json").write_bytes(b"\xff\xfe{}")
                run, report = self.scan(home, folder)
                self.assertEqual(self.gaps(report), [expected])
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("seed-install-home", run.stdout)

    # Why: #542
    def test_a_record_larger_than_one_mebibyte_is_not_read(self):
        padding = " " * (1024 * 1024 + 1)
        home, folder = self.case("large", record='{"plugins": {}}' + padding)
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [LARGE.format(FILE)])

    # Why: #542
    def test_an_unreadable_record_and_a_folder_in_its_place_give_one_gap(self):
        home, folder = self.case("unreadable", record=RECORD)
        path = home / ".claude" / "plugins" / "installed_plugins.json"
        path.unlink()
        path.mkdir()
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [UNREADABLE.format(FILE)])
        path.rmdir()
        path.write_text(json.dumps(RECORD), encoding="utf-8")
        path.chmod(0)
        self.addCleanup(path.chmod, 0o600)
        if os.access(path, os.R_OK):
            self.skipTest("this account can read a file with no permissions")
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [UNREADABLE.format(FILE)])

    # Why: #542
    def test_a_symlinked_record_is_never_opened_and_its_target_is_never_read(self):
        home, folder = self.case("link")
        target = self.root / "outside.json"
        target.write_text(json.dumps(RECORD), encoding="utf-8")
        (home / ".claude" / "plugins").mkdir()
        record = home / ".claude" / "plugins" / "installed_plugins.json"
        record.symlink_to(target)
        opened = []
        original = claude.open_input

        def spy(path, **kwargs):
            descriptor = original(path, **kwargs)
            opened.append(Path(path))
            return descriptor

        output = io.StringIO()
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True), patch("stay_safe.claude.open_input", spy), \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            previous = os.getcwd()
            os.chdir(folder)
            try:
                main(["--format", "json"])
            finally:
                os.chdir(previous)
        report = json.loads(output.getvalue())
        self.assertEqual(self.gaps(report), [SYMLINK.format(FILE)])
        self.assertNotIn(record, opened)
        self.assertNotIn("seed-install-home", output.getvalue())

    # Why: #542
    def test_a_plugin_with_a_bad_record_is_one_gap_and_the_other_plugins_still_count(self):
        settings = {**SETTINGS, "enabledPlugins": {PLUGIN: True, OTHER: True, "third@market": True}}
        record = {"plugins": {PLUGIN: [{"scope": "user", "installPath": "/seed-install-home/a"}],
                              OTHER: "not a list",
                              "third@market": [{"scope": "user"}]}}
        home, folder = self.case("partial", settings=settings, record=record)
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [BAD_ENTRIES.format(FILE, "2 plugin entries", "them")])
        self.assertEqual(run.returncode, 2, run.stderr)
        records = claude.install_records(home / ".claude", "~/.claude")[0]
        self.assertEqual([plugin for plugin, found in records.items() if found], [PLUGIN])

    # Why: #542
    def test_a_record_with_a_wrong_shape_inside_a_list_is_one_bad_entry(self):
        for number, bad in enumerate((
            {"installPath": "/seed-install-home/a"},
            {"scope": "user"},
            {"scope": 1, "installPath": "/seed-install-home/a"},
            {"scope": "user", "installPath": ""},
            "text",
            None,
        ), 1):
            with self.subTest(bad=bad):
                home, folder = self.case(f"bad-{number}", record={"plugins": {PLUGIN: [bad]}})
                run, report = self.scan(home, folder)
                self.assertEqual(self.gaps(report), [BAD_ENTRIES.format(FILE, "1 plugin entry", "it")])

    # Why: #542
    def test_a_project_record_with_a_project_path_is_valid(self):
        folder = os.path.realpath(self.root / "project-record" / "repo")
        record = {"plugins": {PLUGIN: [{"scope": "project", "installPath": "/seed-install-home/a",
                                        "projectPath": folder}, {"scope": "local",
                                        "installPath": "/seed-install-home/b", "projectPath": "/seed-project"}]}}
        home, folder = self.case("project-record", record=record)
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [])

    # Why: #542
    def test_no_plugin_turned_on_means_the_record_is_never_opened_and_adds_no_gap(self):
        for label, settings in (("absent", {}), ("off", {"enabledPlugins": {PLUGIN: False}}),
                                ("overridden off", {"enabledPlugins": {PLUGIN: True}})):
            with self.subTest(label=label):
                project = {"enabledPlugins": {PLUGIN: False}} if label == "overridden off" else None
                home, folder = self.case("none-" + label.replace(" ", "-"),
                                         settings={"permissions": {"defaultMode": "default"}, **settings}, project=project)
                output, opened = self.scan_with_open_inputs(home, folder)
                self.assertNotIn("installed_plugins.json", [path.name for path in opened])
                self.assertEqual(self.gaps(json.loads(output)), [])

    # Why: #542
    def test_a_project_file_that_turns_a_plugin_on_triggers_the_read(self):
        home, folder = self.case("project-on", settings={"permissions": {"defaultMode": "default"}},
                                 project={"enabledPlugins": {PLUGIN: True}})
        run, report = self.scan(home, folder)
        self.assertEqual(self.gaps(report), [MISSING.format(FILE)])

    # Why: #542
    def test_claude_config_dir_chooses_the_folder_and_the_label(self):
        home, folder = self.case("override", record=RECORD)
        elsewhere = self.root / "elsewhere"
        (elsewhere / "plugins").mkdir(parents=True)
        (elsewhere / "settings.json").write_text(json.dumps(SETTINGS), encoding="utf-8")
        run, report = self.scan(home, folder, CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertEqual(self.gaps(report), [MISSING.format("$CLAUDE_CONFIG_DIR/plugins/installed_plugins.json")])
        self.assertNotIn(str(elsewhere), run.stdout)
        installed = elsewhere / "plugins" / "cache" / "convex"
        installed.mkdir(parents=True)
        moved = {"plugins": {PLUGIN: [{"scope": "user", "installPath": str(installed)}]}}
        (elsewhere / "plugins" / "installed_plugins.json").write_text(json.dumps(moved), encoding="utf-8")
        run, report = self.scan(home, folder, CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertEqual(self.gaps(report), [])

    # Why: #542
    def test_a_plugin_cache_folder_gives_one_gap_and_nothing_under_it_is_opened(self):
        home, folder = self.case("cache", record=RECORD)
        cache = self.root / "cache-folder"
        (cache / "plugin").mkdir(parents=True)
        (cache / "plugin" / "hooks.json").write_text("{}", encoding="utf-8")
        output, opened = self.scan_with_open_inputs(home, folder, CLAUDE_CODE_PLUGIN_CACHE_DIR=str(cache))
        self.assertEqual(self.gaps(json.loads(output)), [CACHE])
        self.assertEqual([path for path in opened if str(cache) in str(path)], [])
        self.assertNotIn(str(cache), output)

    # Why: #542
    def test_a_cloud_run_with_a_plugin_on_gives_one_skipped_discovery_gap(self):
        home, folder = self.case("cloud", record=RECORD, project=SETTINGS)
        output, opened = self.scan_with_open_inputs(home, folder, "--agent", "claude", CLAUDE_CODE_REMOTE="true")
        self.assertEqual(json.loads(output)["inspection_gaps"], [UNREAD_PLUGINS_EXPLICIT])
        self.assertNotIn("installed_plugins.json", [path.name for path in opened])
        self.assertNotIn(str(home), output)
        shown = run_home(home, "--agent", "claude", cwd=folder, CLAUDE_CODE_REMOTE="true")
        self.assertIn(f"{LIMITED}\n\n*What to do:* {LIMITED_STEP}", shown.stdout)

    # Why: #542
    def test_explicit_config_files_with_a_plugin_on_give_one_skipped_discovery_gap(self):
        home, folder = self.case("explicit", record=RECORD)
        path = self.config(json.dumps(SETTINGS), "chosen.json")
        output, opened = self.scan_with_open_inputs(home, folder, "--agent", "claude", "--config", str(path))
        self.assertEqual(json.loads(output)["inspection_gaps"], [UNREAD_PLUGINS_EXPLICIT])
        self.assertEqual(opened, [path])
        shown = run_home(home, "--agent", "claude", "--config", str(path), cwd=folder)
        self.assertIn(f"{LIMITED}\n\n*What to do:* {LIMITED_STEP}", shown.stdout)
