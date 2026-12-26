import json
import os
import subprocess
import sys
from pathlib import Path

from tests.support import without_bold, with_claude_finding_titles
from tests.support import ROOT, ConfigCase, agent_home

CODEX = 'approval_policy = "never"\nsandbox_mode = "read-only"\n'
CLAUDE = '{"permissions":{"defaultMode":"bypassPermissions"}}'


class NativeReaderTests(ConfigCase):
    def scan(self, fmt, *args):
        home = self.root / "home"
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "PYTHONPATH": str(ROOT),
               "CLAUDE_CODE_REMOTE": "false", "PYTHONIOENCODING": "utf-8"}
        for key in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
            env.pop(key, None)
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--format", fmt, *args],
                              cwd=self.root, env=env, capture_output=True, text=True,
                              encoding="utf-8", timeout=15)

    # Why: #989, #1287, #1345
    def test_fixture_home_reports_both_agents_in_markdown_and_json(self):
        agent_home(self.root, codex=CODEX, claude=CLAUDE)
        markdown, structured = self.scan("markdown"), self.scan("json")
        for run in (markdown, structured):
            self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
        codex, claude = json.loads(structured.stdout)["reports"]
        self.assertEqual((codex["harness"], claude["harness"]), ("Codex", "Claude Code"))
        self.assertIn("commands_without_prompts", {risk["rule"] for risk in codex["risks"]})
        self.assertIn("unsandboxed_reads", {risk["rule"] for risk in claude["risks"]})
        self.assertIn("# Codex configuration diagnostic", markdown.stdout)
        self.assertIn("# Claude Code configuration diagnostic", markdown.stdout)
        self.assertIn("With these settings, Codex runs commands without asking you.", markdown.stdout)
        finding = claude["risks"][0]
        self.assertEqual(finding["title"], "Claude can skip permission prompts.")
        opening = finding["explanation"].removesuffix(" This file selects bypassPermissions.")
        expected = f"{finding['title']} {opening}"
        self.assertIn(expected, without_bold(with_claude_finding_titles(markdown.stdout)))
        for report in (codex, claude):
            self.assertEqual(report["inspection_gaps"], [])
        if output := os.environ.get("STAY_SAFE_PLATFORM_REPORTS"):
            folder = Path(output)
            folder.mkdir(exist_ok=True, parents=True)
            (folder / "depth.txt").write_text(str(len(Path.cwd().parents)), encoding="ascii")
            (folder / "fixture.md").write_bytes(markdown.stdout.encode("utf-8"))
            (folder / "fixture.json").write_bytes(structured.stdout.encode("utf-8"))

    # Why: #989
    def test_linked_settings_are_reported_as_unread_in_both_formats(self):
        agent_home(self.root)
        target = self.root / "target"
        target.mkdir()
        config = target / "sub" / "settings.json"
        config.parent.mkdir()
        config.write_text(CLAUDE, encoding="utf-8")
        linked_file = self.root / "linked.json"
        linked_file.symlink_to(config)
        paths = [linked_file]
        if os.name == "nt":
            junction = self.root / "junction"
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(target)],
                           capture_output=True, check=True, timeout=10)
            self.addCleanup(junction.rmdir)
            paths.append(junction / config.relative_to(target))
        for path in paths:
            with self.subTest(path=path.name):
                markdown, structured = (self.scan(fmt, "--agent", "claude", "--config", str(path))
                                        for fmt in ("markdown", "json"))
                for run in (markdown, structured):
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertIn("1 thing not checked", run.stderr)
                report = json.loads(structured.stdout)
                self.assertEqual((report["catalog"], report["risks"], report["sources_read"]), ([], [], []))
                gap, = report["inspection_gaps"]
                self.assertIn("symlink", gap)
                self.assertIn("Not checked: the settings file", markdown.stdout)
                self.assertIn("stay-safe found no settings to list.", markdown.stdout)
