import json
import os
import subprocess
import sys
import unittest

from tests.project_launch_support import DirectLaunchCase, formatted_scan
from tests.nothing_in_my_setup_changes.process_support import NETWORK, STARTS
from tests.support import fixture_pythonpath, run_home


GUARD = "agent-launch-guard"
INSTALL = ".local/share/agent-launch-guard"
BEGIN = "# >>> agent-launch-guard >>>"
END = "# <<< agent-launch-guard <<<"
PRIVATE = "private-startup-text"
LIMIT = "Launch handling was not checked."


@unittest.skipUnless(os.name == "posix", "The default installer uses Unix shell startup files")
class LauncherGuardTests(DirectLaunchCase):
    def setUp(self):
        super().setUp()
        self.install = self.home / INSTALL
        self.install.mkdir(parents=True)
        self.guard = self.install / GUARD
        self.bashrc = self.home / ".bashrc"
        self.fish = self.home / ".config/fish/conf.d/agent-launch-guard.fish"
        self.fish.parent.mkdir(parents=True)
        self.assignment = f'export PATH="{self.install}/shims:$PATH"'
        self.block = f"{BEGIN}\n{self.assignment}\n{END}\n"

    def write_guard(self):
        self.guard.write_text("inert fixture", encoding="utf-8")
        self.guard.chmod(0o700)

    def assert_observation(self, marker_words):
        expected = f"{GUARD}: {marker_words} found. {LIMIT}" if marker_words else ""
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                markdown = self.scan_project(agent, "markdown")
                structured = self.scan_project(agent, "json")
                sarif = self.scan_project(agent, "sarif")
                plain, html = formatted_scan(self.home, agent, self.project)
                heading = "Your setup" if agent == "codex" else "Claude Code setup"
                setup = markdown.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
                for view in (markdown, structured, sarif, plain, html):
                    self.assertNotIn(PRIVATE, view)
                    self.assertNotIn(str(self.install), view)
                    self.assertEqual(view.count(GUARD), bool(expected))
                    if expected:
                        self.assertIn(expected, view)
                if expected:
                    self.assertIn(f"- {expected}\n", setup)
                    run, = json.loads(sarif)["runs"]
                    self.assertNotIn(GUARD, json.dumps(run["results"]))
                    self.assertNotIn(GUARD, json.dumps(json.loads(structured)["risks"]))

    # Why: #1464
    def test_setup_names_the_markers_found_and_the_launch_check_limit(self):
        self.assert_observation(None)
        self.write_guard()
        self.assert_observation("guard file")
        self.bashrc.write_text(f"# {PRIVATE}\n{self.block}", encoding="utf-8")
        self.fish.write_text(f"fish_add_path --move --path {self.install}/shims\n", encoding="utf-8")
        self.assert_observation("guard file and startup marker")
        self.guard.unlink()
        self.bashrc.unlink()
        self.assert_observation("startup marker")
        self.fish.unlink()
        for name in (".bashrc", ".zshrc", ".profile"):
            with self.subTest(startup_file=name):
                path = self.home / name
                path.write_text(self.block, encoding="utf-8")
                self.assert_observation("startup marker")
                path.unlink()

    # Why: #1464
    def test_reporting_a_guard_file_does_not_open_it_or_start_anything(self):
        self.write_guard()
        self.bashrc.write_text(self.block, encoding="utf-8")
        script = """
import os
import sys


def trap(event, args):
    if event in %r or (event == "open" and isinstance(args[0], (str, bytes))
                       and not args[2] & os.O_DIRECTORY
                       and os.path.basename(os.fsdecode(args[0])) == "agent-launch-guard"):
        raise RuntimeError("unexpected action: " + event)


sys.addaudithook(trap)
from stay_safe.cli import main
raise SystemExit(main(["--format", "markdown"]))
""" % (STARTS + NETWORK,)
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=self.project,
                                env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout.count(GUARD), 2)
        for heading in ("Your setup", "Claude Code setup"):
            setup = result.stdout.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
            self.assertIn(f"- {GUARD}: guard file and startup marker found. {LIMIT}\n", setup)

    # Why: #1464
    def test_setup_omits_lookalikes_and_markers_outside_the_default_layout(self):
        self.write_guard()
        self.guard.chmod(0o600)
        (self.home / ".bash_login").write_text(self.block, encoding="utf-8")
        self.fish.write_text(f"# fish_add_path --move --path {self.install}/shims\n", encoding="utf-8")
        blocks = {
            "loose assignment": self.assignment,
            "missing closing marker": f"{BEGIN}\n{self.assignment}",
            "wrong install path": self.block.replace("/shims:", "/other:"),
            "inexact boundary": self.block.replace(BEGIN, BEGIN + " suffix"),
            "commented assignment": self.block.replace(self.assignment, "# " + self.assignment),
        }
        for case, block in blocks.items():
            with self.subTest(case=case):
                self.bashrc.write_text(block, encoding="utf-8")
                self.assert_observation(None)

    # Why: #1464
    def test_setup_omits_symlinks_and_oversized_startup_files(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / GUARD).touch(mode=0o700)
        self.guard.symlink_to(outside / GUARD)
        startup = outside / "startup"
        startup.write_text(self.block, encoding="utf-8")
        self.bashrc.symlink_to(startup)
        (outside / self.fish.name).write_text(f"fish_add_path --move --path {self.install}/shims\n",
                                             encoding="utf-8")
        self.fish.parent.rmdir()
        self.fish.parent.symlink_to(outside, target_is_directory=True)
        self.assert_observation(None)
        self.guard.unlink()
        self.install.rmdir()
        self.install.symlink_to(outside, target_is_directory=True)
        self.bashrc.unlink()
        self.bashrc.write_text(self.block + " " * (1024 * 1024), encoding="utf-8")
        self.assert_observation(None)

    # Why: #1464
    def test_selected_configuration_snapshots_omit_local_guard_markers(self):
        self.write_guard()
        self.bashrc.write_text(self.block, encoding="utf-8")
        for agent, config in (("codex", ".codex/config.toml"), ("claude", ".claude/settings.json")):
            report = run_home(self.home, "--agent", agent, "--config", str(self.home / config),
                              "--format", "markdown", cwd=self.project)
            self.assertEqual(report.returncode, 0, report.stderr)
            self.assertNotIn(GUARD, report.stdout)
