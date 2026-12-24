import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render
from tests.startup_config import StartupConfigCase
from tests.support import chdir, full_scope, section


DISABLE = "CLAUDE_CODE_DISABLE_AUTO_MEMORY"
DIRECTORY = "autoMemoryDirectory"
ENABLED = "autoMemoryEnabled"


class ClaudeAutoMemorySettingsTests(StartupConfigCase):
    # Why: #1018
    def test_setup_explains_unprompted_memory_edits_even_when_configured_off(self):
        advice = ("While auto memory is on, Claude edits its auto memory files without asking, "
                  "so to control a command, use a permissions.ask or permissions.deny rule that matches "
                  "the command as written, such as Bash(git commit *), rather than a rule kept in memory.")
        for project, user in (({}, {}), ({ENABLED: False}, {}), ({}, {DIRECTORY: "~/memory"})):
            self.write_settings(project, "project")
            self.write_settings(user, "user")
            with chdir(self.project), patch.dict(os.environ, {"HOME": str(self.home)}, clear=True):
                (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
            self.assertEqual(report["risks"], [])
            self.assertEqual(report["inspection_gaps"], [])
            for fmt in ("markdown", "plain", "html", "json"):
                with self.subTest(project=project, user=user, format=fmt):
                    output = render(report, fmt, files)
                    if fmt == "markdown":
                        output = section(output, "Claude Code setup")
                    if fmt == "json":
                        output = json.dumps(json.loads(output)["auto_memory"])
                    self.assertIn(advice, output.replace("`", "").replace("<code>", "").replace("</code>", ""))

    # Why: #488
    def test_local_setup_names_the_documented_default_and_per_project_folder(self):
        plain = self.scan("markdown")
        self.assertEqual((plain.returncode, plain.stderr), (0, ""))
        setup = section(plain.stdout, "Claude Code setup")
        report = json.loads(self.scan().stdout)
        self.assertIn("on by default in local sessions", setup)
        self.assertIn("auto_memory", report)
        for output in (setup, json.dumps(report["auto_memory"])):
            self.assertIn("on by default in local sessions", output)
            self.assertIn("~/.claude/projects/<project>/memory/", output)
        self.assertFalse(any(entry["name"] in (ENABLED, DIRECTORY, DISABLE) for entry in report["catalog"]))

    # Why: #488
    def test_setup_keeps_the_configured_boolean_and_environment_values_with_their_sources(self):
        self.write_settings({ENABLED: False, "env": {DISABLE: "1"}}, "user")
        self.write_settings({ENABLED: False, "env": {DISABLE: "0"}}, "project")
        run = self.scan("markdown", **{DISABLE: "1"})
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        user, project = section(run.stdout, "Claude Code setup").split("**Settings file `.claude/settings.json`", 1)
        for block, value in ((user, "1"), (project, "0")):
            self.assertIn("Auto memory switch (`autoMemoryEnabled`): configured as `false`", block)
            self.assertIn(f"Auto memory environment switch (`{DISABLE}`): configured as `{value}`", block)
        self.assertIn(f"Environment variable `{DISABLE}` is set to `1`", user)
        report = json.loads(self.scan(**{DISABLE: "1"}).stdout)
        self.assertEqual(report["auto_memory"]["sources"], {"settings-1": "~/.claude/settings.json",
                                                           "settings-2": ".claude/settings.json"})
        for name, expected in (
            (ENABLED, [("settings-1", ["false"]), ("settings-2", ["false"])]),
            (f"env.{DISABLE}", [("settings-1", ["1"]), ("settings-2", ["0"])]),
            (DISABLE, [("environment", ["1"])]),
        ):
            self.assertEqual([(entry["source"], entry["observations"]) for entry in report["catalog"]
                              if entry["name"] == name], expected)
        self.assertIn("on by default", report["auto_memory"]["default"])
        self.assertNotIn("enabled", report["auto_memory"])

    # Why: #488
    def test_user_settings_name_a_directory_without_a_finding(self):
        self.write_settings({DIRECTORY: "~/Downloads/private-memory-location-488"}, "user")
        report = json.loads(self.scan().stdout)
        self.assertIn("auto_memory", report)
        self.assertEqual(report["auto_memory"]["directory"],
                         {"source": "settings-1", "place": "~/Downloads"})
        self.assertNotIn(DIRECTORY, self.findings(report))
        setup = section(self.scan("markdown").stdout, "Claude Code setup")
        self.assertIn("Auto memory directory (`autoMemoryDirectory`): points to a folder in `~/Downloads`", setup)
        self.assertIn("Highest-priority directory in the files checked: a folder in `~/Downloads`", setup)
        self.assertIn("`~/.claude/settings.json`", setup)

    # Why: #488
    def test_setup_names_the_highest_directory_from_the_files_read(self):
        self.write_settings({DIRECTORY: "~/Downloads/private-user-memory-488"}, "user")
        self.write_settings({DIRECTORY: str(self.project / "private-project-memory-488")}, "project")
        report = json.loads(self.scan().stdout)
        self.assertIn("auto_memory", report)
        self.assertEqual(report["auto_memory"]["directory"],
                         {"source": "settings-2", "place": "this project"})
        setup = section(self.scan("markdown").stdout, "Claude Code setup")
        self.assertIn("Highest-priority directory in the files checked", setup)
        self.assertIn("`.claude/settings.json`", setup)

    # Why: #1073
    def test_setup_places_a_memory_directory_reached_through_a_symlink_in_this_project(self):
        alias = self.root / "linked-work"
        alias.symlink_to(self.project, target_is_directory=True)
        self.project = alias
        self.write_settings({DIRECTORY: str(alias / "memory")}, "project")

        report = json.loads(self.scan().stdout)
        self.assertEqual(report["auto_memory"]["directory"]["place"], "this project")

    # Why: #488
    def test_unrecognized_values_leave_a_gap_without_showing_private_values(self):
        self.write_settings({DIRECTORY: "private-relative-488", ENABLED: "private-switch-488",
                             "env": {DISABLE: "private-env-file-488"}}, "project")
        run = self.scan(**{DISABLE: "private-env-shell-488"})
        self.assertEqual(run.returncode, 2)
        report = json.loads(run.stdout)
        for key in (DIRECTORY, ENABLED, DISABLE):
            self.assertTrue(any(key in gap for gap in report["inspection_gaps"]))
        self.assertFalse(report["risks"])
        self.assertNotIn("private-", run.stdout + run.stderr)

    # Why: #488
    def test_selected_settings_keep_the_files_switch_and_ignore_the_scanners_environment(self):
        self.write_settings({"env": {DISABLE: "0"}}, "user")
        selected = self.home / ".claude" / "settings.json"
        for value in ("1", "true"):
            with self.subTest(value=value):
                run = self.scan("json", "--config", str(selected), **{DISABLE: value})
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertEqual([(entry["source"], entry["name"], entry["observations"]) for entry in report["catalog"]
                                  if entry["name"].endswith(DISABLE)], [("settings-1", f"env.{DISABLE}", ["0"])])

    # Why: #488, #1344
    def test_local_file_hint_appears_when_discovery_leaves_that_file_unchecked(self):
        hint = "select the file with `--agent claude --config .claude/settings.local.json`"
        self.assertNotIn(hint, self.scan("markdown").stdout)
        self.assertNotIn(hint, " ".join(json.loads(self.scan("json").stdout)["scope"]))
        self.write_settings({ENABLED: False}, "local")
        markdown = self.scan("markdown").stdout
        self.assertIn("docs/report.md#full-scope)", section(markdown, "What the Claude Code report can't see"))
        self.assertNotIn(hint, markdown)
        self.assertIn(hint, " ".join(json.loads(self.scan("json").stdout)["scope"]))
        self.assertIn(hint, " ".join(full_scope().split()))
        for output in ("markdown", "json"):
            with self.subTest(output=output):
                selected = self.scan(output, "--config", ".claude/settings.local.json")
                self.assertEqual((selected.returncode, selected.stderr), (0, ""))
                self.assertNotIn(hint, selected.stdout)
