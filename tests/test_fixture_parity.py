import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest

from stay_safe.claude_launcher import UNKNOWN
from stay_safe.claude_report import WINDOWS_SANDBOX
from tests.support import hang_guard


ROOT = Path(__file__).resolve().parents[1]
DETAIL = ("With this fix, the sandbox applies `Read` deny rules to commands (Windows: WSL2 only), "
          "and Claude Code can't retry outside it or start without it.")
OLD_DETAIL = ("the sandbox applies your `Read` deny rules to commands. Claude can't retry "
              "outside it, and Claude Code stops when the sandbox can't start.")


def fixture(windows):
    codex = [{"source": "~/.codex/config.toml", "status": "read"}]
    claude = [{"source": "~/.claude/settings.json", "status": "read"}]
    if not windows:
        claude.append({"source": "Claude Code launcher version", "status": "skipped",
                       "reason": "Could not identify a native launcher version."})
    setting = ("In WSL2, set" if windows else "Set") + " `sandbox.enabled`"
    explanation = "The sandbox applies these rules to the files commands open."
    if windows:
        explanation += " " + WINDOWS_SANDBOX
    markdown = (f"## What to change\n\n1. First\n2. {setting}. Covers [finding 2](#claude-code-finding-2).\n"
                f"\n## Claude Code findings\n\n### Claude Code finding 2\n\n{explanation}\n\n"
                f"*What to do:* {DETAIL}\n\n### Claude Code finding 3\n\nOther text\n")
    report = {"scope": [], "sources": claude, "risks": [
        {"rule": "unsandboxed_reads", "explanation": explanation, "advice": setting}]}
    if not windows:
        markdown += f"- {UNKNOWN}\n"
        report["launcher_version_note"] = UNKNOWN
    return markdown, {"reports": [{"scope": [], "sources": codex}, report]}


class FixtureParityTests(unittest.TestCase):
    def compare(self, linux, windows):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
        job = workflow.split("\n  fixture-parity:\n")[1].split("\n  old-python:")[0]
        step = textwrap.dedent(job.split("        run: |\n")[1])
        with tempfile.TemporaryDirectory() as tmp:
            for name, (markdown, data) in zip(("linux", "windows"), (linux, windows)):
                folder = Path(tmp) / "reports" / f"fixture-{name}"
                folder.mkdir(parents=True)
                (folder / "fixture.md").write_text(markdown, encoding="utf-8")
                (folder / "fixture.json").write_text(json.dumps(data), encoding="utf-8")
            return subprocess.run(["bash", "-e", "-c", step.replace("python3 ", shlex.quote(sys.executable) + " ")],
                                  cwd=tmp, env={**os.environ, "PYTHONPATH": str(ROOT)},
                                  capture_output=True, timeout=hang_guard(15))

    # Why: #1587
    def test_expected_platform_reports_pass_and_both_diffs_run_on_shared_drift(self):
        linux = fixture(False)
        markdown, data = fixture(True)
        result = self.compare(linux, (markdown, data))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        data["reports"][1]["risks"][0]["title"] = "private-canary"
        result = self.compare(linux, (markdown + "private-canary", data))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, b"Markdown reports differ\nJSON reports differ\n")
        self.assertEqual(result.stdout, b"")

    # Why: #1587
    def test_only_the_expected_guidance_in_the_overview_and_finding_two_passes(self):
        markdown, data = fixture(True)
        line = "*What to do:* " + DETAIL
        for case, changed in (
            ("missing", markdown.replace(" (Windows: WSL2 only)", "")),
            ("changed", markdown.replace("WSL2 only", "WSL1 only")),
            ("misplaced", markdown.replace(line, "") + line + "\n"),
            ("overview", markdown.replace("In WSL2, set", "Set")),
            ("advice", markdown.replace(DETAIL, "private-canary")),
            ("unrelated", markdown + "private-canary"),
        ):
            with self.subTest(case=case):
                result = self.compare(fixture(False), (changed, data))
                self.assertEqual(result.returncode, 1)
                self.assertNotIn(b"private-canary", result.stdout + result.stderr)

    # Why: #1587, #1604
    def test_source_order_status_and_contents_and_unrelated_json_are_checked(self):
        for platform, agent, change in (
            ("linux", 0, lambda rows: rows.pop(0)),
            ("linux", 1, lambda rows: rows[-1].update(reason="private-canary")),
            ("linux", 1, lambda rows: rows.pop()),
            ("linux", 1, lambda rows: rows.reverse()),
            ("windows", 1, lambda rows: rows.append(rows[0])),
            ("windows", 1, lambda rows: rows[0].update(status="skipped")),
            ("windows", 1, lambda rows: rows.pop()),
            ("windows", 0, lambda rows: rows.append({"source": "private-canary", "status": "missing"})),
            ("linux", 0, lambda rows: rows[0].update(status="missing")),
            ("windows", 1, lambda rows: rows[0].update(extra="private-canary")),
        ):
            with self.subTest(platform=platform, agent=agent, line=change.__code__.co_firstlineno):
                pair = {"linux": fixture(False), "windows": fixture(True)}
                change(pair[platform][1]["reports"][agent]["sources"])
                result = self.compare(**pair)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"source inventory differs", result.stderr)
                self.assertNotIn(b"private-canary", result.stdout + result.stderr)
        markdown, data = fixture(True)
        data["reports"][0]["other"] = "private-canary"
        result = self.compare(fixture(False), (markdown, data))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, b"", b"JSON reports differ\n"))

    # Why: #1587, #1604
    def test_matching_wrong_platform_values_fail_even_when_the_reports_agree(self):
        linux, windows = fixture(False), fixture(True)
        for _, data in (linux, windows):
            data["reports"][0]["sources"].append({"source": ".gemini/settings.json", "status": "read"})
        result = self.compare(linux, windows)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr.count(b"Codex source inventory differs"), 2)
        pair = []
        for windows in (False, True):
            markdown, data = fixture(windows)
            pair.append((markdown.replace(DETAIL, "In WSL2, " + OLD_DETAIL), data))
        result = self.compare(*pair)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"linux fixture.md: sandbox guidance differs", result.stderr)
        self.assertIn(b"windows fixture.md: sandbox guidance differs", result.stderr)

    # Why: #1602
    def test_the_previous_platform_specific_details_fail_even_as_a_pair(self):
        linux, unix_data = fixture(False)
        windows, win_data = fixture(True)
        result = self.compare((linux.replace(DETAIL, "With these settings, " + OLD_DETAIL), unix_data),
                              (windows.replace(DETAIL, "In WSL2, " + OLD_DETAIL), win_data))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr.count(b"sandbox guidance differs"), 2)

    # Why: #1602
    def test_a_second_copy_of_the_advice_after_finding_two_fails_even_when_reports_match(self):
        pair = []
        for windows in (False, True):
            markdown, data = fixture(windows)
            pair.append((markdown + "\n*What to do:* " + DETAIL + "\n", data))
        result = self.compare(*pair)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr.count(b"sandbox guidance differs"), 2)

    # Why: #1587
    def test_moving_both_details_to_finding_three_fails_before_comparison(self):
        pair = []
        for windows in (False, True):
            markdown, data = fixture(windows)
            before, detail = markdown.split("*What to do:* ")
            line, after = detail.split("\n", 1)
            pair.append((before + after + "*What to do:* " + line + "\n", data))
        result = self.compare(*pair)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr.count(b"sandbox guidance differs"), 2)

    # Why: #1587
    def test_windows_json_advice_requires_wsl2(self):
        markdown, data = fixture(True)
        risk = data["reports"][1]["risks"][0]
        risk["advice"] = risk["advice"].replace("In WSL2, set", "Set")
        result = self.compare(fixture(False), (markdown, data))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"windows fixture.json: sandbox guidance differs", result.stderr)

    # Why: #1587
    def test_windows_json_explanation_requires_the_native_windows_warning(self):
        markdown, data = fixture(True)
        risk = data["reports"][1]["risks"][0]
        risk["explanation"] = risk["explanation"].replace(" " + WINDOWS_SANDBOX, "")
        result = self.compare(fixture(False), (markdown, data))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"windows fixture.json: sandbox guidance differs", result.stderr)

    # Why: #1587
    def test_windows_markdown_requires_the_native_windows_warning_in_finding_two(self):
        markdown, data = fixture(True)
        stripped = markdown.replace(" " + WINDOWS_SANDBOX, "")
        for changed in (stripped, stripped + " " + WINDOWS_SANDBOX):
            with self.subTest(moved=changed != stripped):
                result = self.compare(fixture(False), (changed, data))
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"windows fixture.md: sandbox guidance differs", result.stderr)
