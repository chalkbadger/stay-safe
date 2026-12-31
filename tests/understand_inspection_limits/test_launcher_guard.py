import json
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tests.project_launch_support import DirectLaunchCase, formatted_scan
from tests.nothing_in_my_setup_changes.process_support import NETWORK, STARTS
from tests.support import fixture_pythonpath, run_home, hang_guard


GUARD = "agent-launch-guard"
INSTALL = ".local/share/agent-launch-guard"
BEGIN = "# >>> agent-launch-guard >>>"
END = "# <<< agent-launch-guard <<<"
PRIVATE = "private-startup-text"
LIMIT = "Launch handling was not checked."
INSTALLER_LINE = (
    r"""case ":$PATH:" in *":SHIM_DIRECTORY:"*) PATH=$(printf %s "$PATH" | tr ':' '\n' | """
    """grep -vxF 'SHIM_DIRECTORY' | paste -sd: -);; esac; export PATH="SHIM_DIRECTORY:$PATH" """
).rstrip()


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
        self.installer_line = INSTALLER_LINE.replace("SHIM_DIRECTORY", f"{self.install}/shims")
        self.block = f"{BEGIN}\n{self.installer_line}\n{END}\n"

    def write_guard(self):
        self.guard.write_text("inert fixture", encoding="utf-8")
        self.guard.chmod(0o700)

    def assert_observation(self, marker_words, unchecked=()):
        expected = f"{GUARD}: {marker_words} found. {LIMIT}" if marker_words else ""
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                status = 2 if unchecked else 0
                markdown = self.scan_project(agent, "markdown", status=status)
                structured = self.scan_project(agent, "json", status=status)
                sarif = self.scan_project(agent, "sarif", status=status)
                plain, html = formatted_scan(self.home, agent, self.project)
                heading = "Your setup" if agent == "codex" else "Claude Code setup"
                setup = markdown.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
                report = json.loads(structured)
                run, = json.loads(sarif)["runs"]
                invocation, = run["invocations"]
                notices = invocation["toolExecutionNotifications"]
                self.assertEqual(invocation["executionSuccessful"], not unchecked)
                self.assertEqual(report["file_inspection"],
                                 "incomplete" if unchecked else "complete for supported fields")
                guard_notes = [entry for entry in report["catalog"]
                               if entry["kind"] == "setup note" and
                               any(word.startswith(GUARD) for word in entry["observations"])]
                self.assertEqual([entry["observations"] for entry in guard_notes],
                                 [[expected]] if expected else [])
                self.assertEqual([note["message"]["text"] for note in notices if note["level"] == "note"
                                  and GUARD in note["message"]["text"]],
                                 [f"local setup: {expected}"] if expected else [])
                for view in (markdown, structured, sarif, plain, html):
                    self.assertNotIn(PRIVATE, view)
                    self.assertNotIn(str(self.install), view)
                    if expected:
                        self.assertEqual(view.count(expected), 1)
                if expected:
                    self.assertIn(f"- {expected}\n", setup)
                else:
                    self.assertNotIn(f"- {GUARD}:", setup)
                self.assertNotIn(GUARD, json.dumps(run["results"]))
                self.assertNotIn(GUARD, json.dumps(report["risks"]))
                gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("Launcher guard markers:")]
                self.assertEqual(len(gaps), bool(unchecked))
                if unchecked:
                    gap, = gaps
                    self.assertEqual(gap, "Launcher guard markers: Could not check " +
                                     ", ".join(f"`~/{name}`" for name in unchecked) + ".")
                    self.assertIn(gap, markdown)
                    self.assertTrue(any(note["level"] == "warning" and gap in note["message"]["text"]
                                        for note in notices))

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
                                capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout.count(GUARD), 2)
        for heading in ("Your setup", "Claude Code setup"):
            setup = result.stdout.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
            self.assertIn(f"- {GUARD}: guard file and startup marker found. {LIMIT}\n", setup)

    # Why: #1868
    def test_linked_startup_needs_a_guard_marker_for_a_gap(self):
        target = self.home / "startup"
        target.write_text(self.block, encoding="utf-8")
        self.bashrc.symlink_to(target)
        self.assert_observation(None)
        (self.home / ".profile").write_text(self.block, encoding="utf-8")
        self.assert_observation("startup marker", (".bashrc",))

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
            "standalone export": f"{BEGIN}\n{self.assignment}\n{END}\n",
            "commented installer line": self.block.replace(self.installer_line, "# " + self.installer_line),
        }
        for case, block in blocks.items():
            with self.subTest(case=case):
                self.bashrc.write_text(block, encoding="utf-8")
                self.assert_observation(None)

    # Why: #1464
    def test_setup_reports_unchecked_candidates_and_keeps_verified_markers(self):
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
        self.assert_observation(None, (f"{INSTALL}/{GUARD}", ".bashrc", ".config/fish/conf.d/agent-launch-guard.fish"))
        self.guard.unlink()
        self.write_guard()
        self.assert_observation("guard file", (".bashrc", ".config/fish/conf.d/agent-launch-guard.fish"))
        self.guard.unlink()
        self.install.rmdir()
        self.install.symlink_to(outside, target_is_directory=True)
        self.bashrc.unlink()
        self.bashrc.write_text(self.block + " " * (1024 * 1024), encoding="utf-8")
        self.fish.parent.unlink()
        self.assert_observation(None, (f"{INSTALL}/{GUARD}", ".bashrc"))
        self.bashrc.write_bytes(b"\xff")
        self.assert_observation(None, (f"{INSTALL}/{GUARD}", ".bashrc"))
        self.bashrc.write_text(self.block, encoding="utf-8")
        self.assert_observation("startup marker", (f"{INSTALL}/{GUARD}",))

    # Why: #1464
    def test_platform_selection_checks_the_two_additional_startup_files_on_macos(self):
        for name in (".zprofile", ".bash_profile"):
            path = self.home / name
            path.write_text(self.block, encoding="utf-8")
            for platform in ("linux", "darwin"):
                with self.subTest(startup_file=name, platform=platform), patch(
                        "stay_safe.launcher_guard.sys", SimpleNamespace(platform=platform)):
                    plain, _ = formatted_scan(self.home, "codex", self.project)
                    expected = f"{GUARD}: startup marker found. {LIMIT}"
                    self.assertEqual(plain.count(expected), int(platform == "darwin"))
            path.unlink()

    # Why: #1464
    def test_hosted_scan_omits_local_guard_markers(self):
        self.write_guard()
        self.bashrc.write_text(self.block, encoding="utf-8")
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text("{}", encoding="utf-8")
        local = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.project)
        hosted = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.project,
                          CLAUDE_CODE_REMOTE="true")
        self.assertEqual((local.returncode, hosted.returncode), (0, 0), (local.stderr, hosted.stderr))
        self.assertIn(f"{GUARD}: guard file", local.stdout)
        self.assertNotIn(GUARD, hosted.stdout)

    # Why: #1464
    def test_selected_configuration_snapshots_omit_local_guard_markers(self):
        self.write_guard()
        self.bashrc.write_text(self.block, encoding="utf-8")
        for agent, config in (("codex", ".codex/config.toml"), ("claude", ".claude/settings.json")):
            report = run_home(self.home, "--agent", agent, "--config", str(self.home / config),
                              "--format", "markdown", cwd=self.project)
            self.assertEqual(report.returncode, 0, report.stderr)
            self.assertNotIn(GUARD, report.stdout)
