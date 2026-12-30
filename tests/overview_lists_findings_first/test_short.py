import json
import os
from pathlib import Path
import re
import subprocess
import sys

from tests.group_claude_report_changes.test_paste import merge
from tests.support import ConfigCase, ROOT, agent_home, fixture_pythonpath, hang_guard


class ShortReport(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                              env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                              capture_output=True, text=True, timeout=hang_guard())

    # Why: #1507
    def test_agreed_screen_expands_combined_approvals_and_keeps_one_backup(self):
        sample = Path(__file__).with_name("sample")
        settings = self.home / ".claude/settings.json"
        for name, target in (("user", settings), ("project", self.project / ".claude/settings.json"),
                             ("local", self.project / ".claude/settings.local.json"), ("mcp", self.project / ".mcp.json")):
            target.parent.mkdir(exist_ok=True)
            target.write_bytes((sample / (name + ".json")).read_bytes())
        first = self.scan()
        self.assertEqual(first.returncode, 2)
        self.assertEqual(first.stdout + first.stderr, (sample / "screen.txt").read_text())
        before = settings.read_bytes()
        if os.name == "posix":
            backup, undo = [line for line in first.stdout.splitlines() if "cp -" in line]
            def apply(command):
                result = subprocess.run(["/bin/sh", "-ec", command], cwd=self.project, text=True, input="y\n",
                                        env={"HOME": str(self.home), "PATH": os.defpath}, capture_output=True, timeout=hang_guard())
                self.assertEqual(result.returncode, 0, result.stderr)
            apply(backup)
        data = json.loads(before)
        merge(data, json.loads(first.stdout.split("```json\n")[1].split("\n```")[0]))
        settings.write_text(json.dumps(data))
        after = self.scan()
        self.assertEqual(after.returncode, 2)
        for action in ("Run any code", "Publish and merge code", "Delete files"):
            self.assertNotIn(action, after.stdout)
        self.assertIn("Not checked: 1 private settings file.", after.stdout)
        if os.name == "posix":
            apply(backup)
            self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
            apply(undo)
            self.assertEqual(settings.read_bytes(), before)

    # Why: #1507
    def test_empty_settings_and_full_access_have_distinct_outcomes(self):
        path = self.config("{}", "settings.json")
        empty = self.scan("--agent", "claude", "--config", str(path))
        self.assertIn("No risky actions without approval found in the settings read.", empty.stdout)
        self.assertIn("6 findings", empty.stdout)
        self.assertNotIn("```json", empty.stdout)
        self.assertNotIn("Read credentials", empty.stdout)
        codex = self.config('approval_policy="never"\nsandbox_mode="danger-full-access"')
        text = self.scan("--config", str(codex)).stdout
        self.assertIn("Run any command anywhere on your computer", text)
        self.assertIn("without asking you", text)
        self.assertNotIn("approval_policy", text)

    # Why: #1507
    def test_typical_screens_count_the_json_findings_and_link_to_full_markdown(self):
        for agents in (("claude",), ("codex",), ("claude", "codex")):
            with self.subTest(agents=agents):
                for agent, name, target in (("claude", "cc-auto.json", "settings.json"),
                                            ("codex", "codex-ww.toml", "config.toml")):
                    path = self.home / ("." + agent) / target
                    if agent in agents:
                        path.parent.mkdir(exist_ok=True)
                        path.write_bytes((ROOT / "tests/report_size_fixtures" / name).read_bytes())
                    elif path.exists():
                        path.unlink()
                        path.parent.rmdir()
                short = self.scan()
                full = self.scan("--full")
                markdown = self.scan("--format", "markdown")
                self.assertEqual((short.returncode, full.returncode, markdown.returncode), (2, 2, 2))
                self.assertEqual((full.stdout, full.stderr), (markdown.stdout, markdown.stderr))
                self.assertIn("configuration diagnostic", full.stdout)
                self.assertIn("See it all: python3 -m stay_safe --full", short.stdout)
                self.assertIn("Not checked:", short.stdout)
                if "claude" in agents:
                    self.assertIn("Edit ~/.claude/settings.json manually", short.stdout)
                    self.assertIn("Undo: restore that file from its first backup", short.stdout)
                else:
                    self.assertNotIn("```json", short.stdout)
                lines = (short.stdout + short.stderr).splitlines()
                self.assertLessEqual(len(lines), 24)
                self.assertLessEqual(max(map(len, lines)), 80)
                rows = re.findall(r"^\d+\. (.+)$", short.stdout, re.M)
                self.assertTrue(0 < len(rows) <= 3)
                if len(agents) == 1:
                    self.assertIn("auto mode" if agents == ("claude",) else "workspace writes", " ".join(rows))
                else:
                    self.assertTrue(all(row.startswith(("Claude:", "Codex:")) for row in rows))
                    self.assertIn("Claude:", " ".join(rows))
                    self.assertIn("Codex:", " ".join(rows))
                total = sum(len(json.loads(self.scan("--agent", agent, "--format", "json").stdout)["risks"])
                            for agent in agents)
                self.assertIn(f"Also found: {total - len(rows)} more.", short.stdout)

    # Why: #1507
    def test_broad_approvals_show_actions_and_keep_the_selected_path_private(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [
            "Bash(python3 *)", "Bash(rm *)", "Bash(private-tool *)"]}}), "private settings.json")
        args = ["--agent", "claude", "--config", str(path), "--fail-on-findings"]
        short = self.scan(*args)
        self.assertEqual(short.returncode, 3)
        self.assertRegex(short.stdout, r"Run any code +you approved every python3 command")
        self.assertRegex(short.stdout, r"Delete files +you approved every rm command")
        self.assertIn("Also found: 1 more.", short.stdout)
        self.assertIn("python3 -m stay_safe --agent claude --config FILE --fail-on-findings --full", short.stdout)
        self.assertNotIn("private", short.stdout + short.stderr)
        self.assertNotIn(str(self.root), short.stdout + short.stderr)
        for output in ("json", "sarif", "markdown"):
            explicit = self.scan(*args, "--format", output)
            full = self.scan(*args, "--format", output, "--full")
            self.assertEqual((explicit.returncode, full.returncode), (3, 3))
            self.assertEqual((explicit.stdout, explicit.stderr), (full.stdout, full.stderr))
            self.assertNotIn("See it all:", explicit.stdout)

    # Why: #1507
    def test_unread_snapshot_keeps_gap_and_private_selection(self):
        short = self.scan("--agent", "claude", "--config", "private-$(oops).json")
        self.assertEqual(short.returncode, 2)
        self.assertIn("0 findings", short.stdout)
        self.assertIn("Not checked:", short.stdout)
        self.assertIn("--agent claude --config FILE --full", short.stdout)
        for hidden in ("private-", "oops", "```json", str(self.root)):
            self.assertNotIn(hidden, short.stdout + short.stderr)

    # Why: #1507
    def test_each_selected_block_names_its_file_and_preserves_the_first_backup(self):
        original = '{"permissions":{"defaultMode":"auto","allow":["Bash(private-tool *)"]}}'
        paths = [self.config(original, name) for name in ("private-one.json", "private-two.json")]
        args = ["--agent", "claude", "--config", str(paths[0]), "--config", str(paths[1])]
        backups = {}
        for number, path in enumerate(paths, 1):
            short = self.scan(*args)
            self.assertEqual(short.returncode, 2)
            self.assertNotIn("private-", short.stdout)
            self.assertNotIn(str(self.root), short.stdout)
            self.assertIn(f"Edit --config file {number}", short.stdout)
            self.assertIn("keep the first backup", short.stdout)
            self.assertIn("Undo: restore that file from its first backup", short.stdout)
            self.assertIn("Rescan: python3 -m stay_safe --agent claude --config FILE1 --config FILE2", short.stdout)
            self.assertEqual(short.stdout.count("```json"), 1)
            block = json.loads(short.stdout.split("```json\n")[1].split("\n```")[0])
            self.assertEqual(path.read_text(), original)
            backups.setdefault(path, path.read_bytes())
            data = json.loads(original)
            full = json.loads(self.scan(*args, "--format", "json").stdout)
            self.assertTrue(full["grouped_changes"]["paste"]["settings"]["sandbox"]["failIfUnavailable"])
            self.assertNotIn("sandbox", block)
            self.assertIn("Bash(git push *)", block["permissions"]["ask"])
            merge(data, block)
            path.write_text(json.dumps(data), encoding="utf-8")
        self.assertNotIn("```json", self.scan(*args).stdout)
        for path in paths:
            path.write_bytes(backups[path])
            self.assertEqual(path.read_text(), original)

    # Why: #1507
    def test_local_prompt_and_both_plugin_skills_offer_full_only_on_request(self):
        prompt = (ROOT / "docs/local-scan-prompt.txt").read_text()
        for phrase in ("Run this once", "unchanged", "short report", "--full", "do not run it", "Don’t open auth files"):
            self.assertIn(phrase, prompt)
        for name, agent in (("stay-safe", "claude"), ("stay-safe-codex", "codex")):
            skill = (ROOT / "plugins" / name / "skills/check/SKILL.md").read_text()
            for command in ("stay-safe", "python3 -I -B -m stay_safe"):
                base = f"{command} --agent {agent} --fetch-data"
                self.assertIn(base + " --full", skill)
                self.assertRegex(skill, re.escape(base) + r"(?=`|\n)")
            for phrase in ("short report", "separate local terminal", "Do not run", "one HTTPS GET"):
                self.assertIn(phrase, skill)
