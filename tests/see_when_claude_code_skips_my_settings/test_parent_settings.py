import html
import json
import os
import re
import subprocess
import sys

from tests.support import (ConfigCase, REPORT, agent_home, closing_line, copy_checkout, fixture_pythonpath,
                           run_home, hang_guard)


SCAN = """
import os
import sys
from pathlib import Path
from unittest.mock import patch

from stay_safe.cli import main

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if path.name == "settings.local.json" or (
                path.name == "settings.json" and path != Path.home().resolve() / ".claude/settings.json"):
            raise AssertionError("opened a settings file outside the user settings")

lstat = Path.lstat

def checked_lstat(path):
    if str(path) == os.environ.get("UNCHECKED_SETTINGS"):
        raise PermissionError("fixture")
    return lstat(path)

sys.addaudithook(guard)
with patch.object(Path, "lstat", checked_lstat):
    raise SystemExit(main(sys.argv[1:]))
"""


class ParentSettingsTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.workspace = self.home / "private-workspace-name"
        self.repo = self.workspace / "private-repo-name"
        self.start = self.repo / "private-subfolder-name"
        self.start.mkdir(parents=True)
        self.source = copy_checkout(self.root / "scanner")

    def scan(self, folder, *args, unchecked=""):
        return subprocess.run([sys.executable, "-B", "-c", SCAN, "--agent", "claude", *(args or ("--full",))],
                              cwd=folder, env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                               "PYTHONPATH": fixture_pythonpath(self.source),
                                               "UNCHECKED_SETTINGS": str(unchecked.resolve()) if unchecked else ""},
                              capture_output=True, text=True, timeout=hang_guard())

    def place(self, folder, *names):
        settings = folder / ".claude"
        settings.mkdir(exist_ok=True)
        for name in names:
            (settings / name).write_text('{"fixture": "private-setting-value"}', encoding="utf-8")

    # Why: #1031
    def test_identity_bb87e1_names_unloaded_settings_privately_in_each_report(self):
        self.place(self.workspace, "settings.json", "settings.local.json")
        self.place(self.home, "settings.local.json")
        shared = ".claude/settings.json"
        local = ".claude/settings.local.json"

        def check_reports(folder, paths, root_gap=False):
            for args in ((), ("--save",), ("--format", "json")):
                with self.subTest(folder=folder.name, args=args):
                    run = self.scan(folder, *args)
                    self.assertEqual(run.returncode, 2 if root_gap else 0, run.stderr)
                    self.assertEqual(run.stderr, closing_line(run.stdout) if root_gap else "")
                    if root_gap:
                        self.assertIn("at the repository root", run.stdout)
                    if args == ("--format", "json"):
                        report = json.loads(run.stdout)
                        self.assertEqual(report["risks"], [])
                        output = run.stdout
                        setup = report.get("unloaded_parent_settings", "").replace("`", "")
                    elif args == ("--save",):
                        output = (self.source / REPORT).read_text(encoding="utf-8")
                        setup = html.unescape(re.sub(r"<[^>]*>", "", output))
                        setup = setup.split("Claude Code setup", 1)[1].split("Claude Code sources", 1)[0]
                    else:
                        output = run.stdout
                        setup = output.split("## Claude Code setup", 1)[1].split("\n## ", 1)[0].replace("`", "")
                    self.assertEqual(re.findall(r"(?:\.\./)+\.claude/settings(?:\.local)?\.json", setup), paths)
                    self.assertIn("Claude Code doesn't load", setup)
                    self.assertIn("sessions started here", setup)
                    self.assertIn("~/.claude/settings.json", setup)
                    for private in (self.workspace.name, self.repo.name, self.start.name, str(self.home),
                                    "private-setting-value"):
                        self.assertNotIn(private, output + run.stdout + run.stderr)

        check_reports(self.start, ["../../" + shared, "../../" + local])
        git = self.repo / ".git"
        git.mkdir()
        (git / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        check_reports(self.repo, ["../" + shared, "../" + local])
        self.place(self.repo, "settings.json", "settings.local.json")
        root_gap = sys.platform != "win32"
        paths = ["../" + shared]
        if not root_gap:
            paths.append("../" + local)
        check_reports(self.start, paths + ["../../" + shared, "../../" + local], root_gap)

    # Why: #1031, #1467
    def test_unknown_repository_root_leaves_parent_local_settings_under_the_location_gap(self):
        self.place(self.repo, "settings.json", "settings.local.json")
        (self.repo / ".git").write_text("gitdir: missing\n", encoding="utf-8")
        run = self.scan(self.start, "--format", "json")
        root_unknown = sys.platform != "win32"
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        report = json.loads(run.stdout)
        note = report["unloaded_parent_settings"]
        self.assertIn("../.claude/settings.json", note)
        gaps = report["inspection_gaps"]
        self.assertIn("Project launch check for `../.git`: Git hooks were not checked because Git metadata "
                      "indirection is outside this check.", gaps)
        self.assertEqual(len(gaps), 2 if root_unknown else 1, gaps)
        if root_unknown:
            self.assertTrue(any("The location of .claude/settings.local.json could not be checked" in gap
                                for gap in gaps), gaps)
            self.assertNotIn("settings.local.json", note)
        else:
            self.assertIn("../.claude/settings.local.json", note)

    # Why: #1031
    def test_parent_config_directory_supplies_user_settings(self):
        config = self.repo / ".claude"
        config.mkdir()
        (config / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.start,
                       CLAUDE_CONFIG_DIR=str(config))
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(run.stdout)
        self.assertEqual(report["sources_read"], ["settings-1"])
        self.assertNotIn("unloaded_parent_settings", report)

    # Why: #1031
    def test_unreadable_parent_settings_path_is_an_inspection_gap(self):
        path = self.workspace / ".claude" / "settings.json"
        run = self.scan(self.repo, "--format", "json", unchecked=path)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        report = json.loads(run.stdout)
        gap, = report["inspection_gaps"]
        self.assertIn("../.claude/settings.json", gap)
        self.assertIn("couldn't check", gap)
        self.assertNotIn("doesn't load", run.stdout)
        self.assertNotIn(self.workspace.name, run.stdout + run.stderr)
