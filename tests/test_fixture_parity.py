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


ROOT = Path(__file__).resolve().parents[1]
DETAIL = ("With this fix, the sandbox applies `Read` deny rules to commands (Windows: WSL2 only), "
          "and Claude Code can't retry outside it or start without it.")
OLD_DETAIL = ("the sandbox applies your `Read` deny rules to commands. Claude can't retry "
              "outside it, and Claude Code stops when the sandbox can't start.")
GUARD = ["~/.local/share/agent-launch-guard/agent-launch-guard", "~/.bashrc", "~/.zshrc",
         "~/.profile", "~/.config/fish/conf.d/agent-launch-guard.fish"]
PROJECT = ["package.json", "Makefile", ".vscode/tasks.json", "GEMINI.md", ".gemini/settings.json"]


def inventory(names):
    return [{"source": name, "status": "read" if name in ("~/.codex/config.toml", "~/.claude/settings.json")
             else "missing"} for name in names]


def fixture(windows, depth=None):
    hooks = ["~/.codex/hooks.json", "/etc/codex/hooks.json", "~/.codex/environments.toml"]
    legacy = "/etc/codex/managed_config.toml"
    start = [*hooks, legacy] if windows else ["/etc/codex/requirements.toml", legacy, *hooks]
    codex = inventory([*start, "~/.codex/config.toml", "~/.codex/rules/default.rules",
                       "Codex home: AGENTS.override.md", "Codex home: AGENTS.md",
                       "Current folder: AGENTS.override.md", "Current folder: AGENTS.md", *PROJECT])
    if depth is None:
        depth = 6 if windows else 2
    parents = ["../" * n for n in range(1, depth + 1)]
    settings = [".claude/settings.json", ".claude/settings.local.json"]
    instructions = ["CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md"]
    claude = inventory([*settings, ".mcp.json", *(p + ".mcp.json" for p in parents),
                        *(p + s for p in parents for s in settings),
                        *(p + s for p in ["", *parents] for s in instructions),
                        *PROJECT, "~/.claude/settings.json", "~/.claude.json", "managed-settings.json"])
    if windows:
        claude.extend(inventory(["HKLM managed settings", "HKCU managed settings"]))
    else:
        codex.extend(inventory(GUARD))
        claude.extend(inventory(["managed-mcp.json"]))
        claude.append({"source": "Claude Code launcher version", "status": "skipped",
                       "reason": "Could not identify a native launcher version."})
        claude.extend(inventory(GUARD))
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
    def compare(self, linux, windows, depths=(2, 6)):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
        job = workflow.split("\n  fixture-parity:\n")[1].split("\n  old-python:")[0]
        step = textwrap.dedent(job.split("        run: |\n")[1])
        with tempfile.TemporaryDirectory() as tmp:
            for name, (markdown, data), depth in zip(("linux", "windows"), (linux, windows), depths):
                folder = Path(tmp) / "reports" / f"fixture-{name}"
                folder.mkdir(parents=True)
                if depth is not None:
                    (folder / "depth.txt").write_text(str(depth), encoding="ascii")
                (folder / "fixture.md").write_text(markdown, encoding="utf-8")
                (folder / "fixture.json").write_text(json.dumps(data), encoding="utf-8")
            return subprocess.run(["bash", "-e", "-c", step.replace("python3 ", shlex.quote(sys.executable) + " ")],
                                  cwd=tmp, env={**os.environ, "PYTHONPATH": str(ROOT)},
                                  capture_output=True, timeout=15)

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

    # Why: #1587
    def test_source_order_status_and_contents_and_unrelated_json_are_checked(self):
        for platform, agent, change in (
            ("linux", 0, lambda rows: rows.pop(0)),
            ("linux", 1, lambda rows: rows[-6].update(reason="private-canary")),
            ("linux", 0, lambda rows: rows.pop()),
            ("windows", 0, lambda rows: rows.insert(0, rows.pop(3))),
            ("windows", 1, lambda rows: rows.reverse()),
            ("windows", 1, lambda rows: rows.insert(-1, rows.pop())),
            ("windows", 1, lambda rows: rows[-1].update(status="read")),
            ("windows", 1, lambda rows: rows.pop(8)),
            ("windows", 0, lambda rows: rows.append({"source": "private-canary", "status": "missing"})),
            ("linux", 0, lambda rows: rows[5].update(status="missing")),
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

    # Why: #1587
    def test_matching_wrong_platform_values_fail_even_when_the_reports_agree(self):
        linux, windows = fixture(False), fixture(True)
        for _, data in (linux, windows):
            for entry in data["reports"][0]["sources"]:
                if entry["source"] == ".gemini/settings.json":
                    entry["status"] = "read"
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

    # Why: #1587
    def test_parent_inventories_match_each_captured_depth(self):
        for linux, windows in ((5, 3), (4, 4), (1, 8)):
            with self.subTest(linux=linux, windows=windows):
                result = self.compare(fixture(False, linux), fixture(True, windows), (linux, windows))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        for depth in (3, 5):
            with self.subTest(actual=depth):
                result = self.compare(fixture(False, depth), fixture(True), (4, 6))
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"linux fixture.json: Claude Code source inventory differs", result.stderr)
        for case in ("missing", "extra", "status"):
            with self.subTest(case=case):
                markdown, data = fixture(True, 4)
                rows = data["reports"][1]["sources"]
                index = next(i for i, row in enumerate(rows) if row["source"] == "../../.claude/settings.json")
                if case == "missing":
                    rows.pop(index)
                elif case == "extra":
                    rows.insert(index, rows[index])
                else:
                    rows[index]["status"] = "read"
                result = self.compare(fixture(False), (markdown, data), (2, 4))
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"windows fixture.json: Claude Code source inventory differs", result.stderr)

    # Why: #1587
    def test_missing_or_invalid_depth_fails_without_printing_the_input(self):
        for depth in (None, "private-canary", -1, 0, 999999999):
            with self.subTest(depth=depth):
                result = self.compare(fixture(False), fixture(True), (depth, 6))
                self.assertEqual(result.returncode, 1)
                self.assertNotIn(b"private-canary", result.stdout + result.stderr)
