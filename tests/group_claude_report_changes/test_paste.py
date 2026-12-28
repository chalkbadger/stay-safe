import json
import re
import subprocess
import sys
from html import unescape
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, ROOT, agent_home, run_home, section

AUTO = {"permissions": {"defaultMode": "auto"}}
SANDBOX = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
GITHUB = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)"]
AWS = "Read(~/.aws/**)"
SSH = "Read(~/.ssh/**)"
ENV = "Read(**/.env)"


def merge(settings, edits):
    for key, value in edits.items():
        if isinstance(value, dict):
            merge(settings.setdefault(key, {}), value)
        elif isinstance(value, list):
            existing = settings.setdefault(key, [])
            existing.extend(item for item in value if item not in existing)
        else:
            settings[key] = value


class Paste(ConfigCase):
    def block(self, text):
        self.assertEqual(text.count("```json"), 1)
        area = section(text, "What to change")
        return json.loads(area.split("```json\n")[1].split("\n```")[0])

    # Why: #1718
    def test_merge_auto_and_rescan(self):
        fixture = ROOT / "tests/report_size_fixtures/cc-auto.json"
        data = json.loads(fixture.read_text(encoding="utf-8"))
        path = self.config(json.dumps(data), "private-name.json")
        before = inspect([path])
        text = render(before)
        edits = self.block(text)
        self.assertEqual(edits, {"sandbox": SANDBOX, "permissions": {"deny": [AWS], "ask": GITHUB}})
        for word in ("append", "keep", "same options", "pause unattended", "tools or connections",
                     "#let-claude-push-feature-branches", "Ask each time", "manually"):
            self.assertIn(word, section(text, "What to change"))
        self.assertEqual(text.count("#check-github-branch-rules"), 1)
        self.assertNotIn("private-name", text)
        self.assertNotIn(".env.example", text)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), data)
        merge(data, edits)
        self.assertEqual(data["permissions"]["allow"], ["Bash(npm test:*)"])
        path.write_text(json.dumps(data), encoding="utf-8")
        after = inspect([path])
        rules = {risk["rule"] for risk in after["risks"]}
        self.assertTrue(rules.isdisjoint({"auto_mode_pushes", "unsandboxed_reads", "unsandboxed_processes"}))
        self.assertIn("auto_mode_deletes", rules)
        self.assertIn("Bash(rm *)", render(after))

    # Why: #1718
    def test_mixed_project_keeps_user_asks_manual(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        (self.root / ".claude").mkdir()
        self.config('{"sandbox":{"enabled":false}}', ".claude/settings.json")
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual(self.block(run.stdout), {"sandbox": SANDBOX, "permissions": {"deny": [AWS]}})
        area = section(run.stdout, "What to change")
        self.assertIn("Merge into `.claude/settings.json`", area)
        self.assertIn("`~/.claude/settings.json`", area)
        self.assertIn("Bash(git push *)", area)
        self.assertIn("replace", area)
        self.assertNotIn("pause unattended", area)

    # Why: #1718
    def test_project_rule_and_exception(self):
        home = agent_home(self.root, claude=json.dumps({"sandbox": SANDBOX, "permissions": {"defaultMode": "default", "deny": [SSH, AWS]}}))
        (self.root / ".claude").mkdir()
        for rules in ([], ["Read(./**/.env)"], [ENV, "Read(!public/.env)"]):
            path = self.config(json.dumps({"permissions": {"deny": rules}}), ".claude/settings.json")
            text = run_home(home, "--agent", "claude", cwd=self.root).stdout
            if rules:
                self.assertNotIn("```json", text)
                self.assertNotIn("mktemp", text)
                if len(rules) > 1:
                    self.assertIn("Remove or narrow", text)
            else:
                edits = self.block(text)
                self.assertEqual(edits, {"permissions": {"deny": [ENV]}})
                for word in (".env.example", ".env.local", "test or dev", "Merge into `.claude/settings.json`"):
                    self.assertIn(word, text)
                self.assertNotIn("pause unattended", text)
                path.write_text(json.dumps(edits), encoding="utf-8")
                self.assertIn("blocks sandboxed commands from reading", run_home(home, "--agent", "claude", cwd=self.root).stdout)

    # Why: #1718
    def test_project_instruction_uses_its_grouped_deny_before_unrelated_read_advice(self):
        home = agent_home(self.root, claude=json.dumps({"sandbox": SANDBOX, "permissions": {"defaultMode": "default"}}))
        (self.root / ".claude").mkdir()
        self.config("Never read .env files.", "CLAUDE.md")
        settings = {"sandbox": {"filesystem": {"denyRead": ["**/.env"]}}}
        path = self.config(json.dumps(settings), ".claude/settings.json")
        text = run_home(home, "--agent", "claude", cwd=self.root).stdout
        self.assertIn("unenforced_env_instruction", text)
        edits = self.block(text)
        self.assertEqual(edits, {"permissions": {"deny": [ENV]}})
        self.assertIn("Merge into `.claude/settings.json`", text)
        self.assertIn("Read(~/.ssh/**)", text)
        merge(settings, edits)
        path.write_text(json.dumps(settings), encoding="utf-8")
        after = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertIn(after.returncode, (0, 2), after.stderr)
        self.assertNotIn("unenforced_env_instruction", after.stdout)

    # Why: #1718
    def test_selected_snapshots_and_conflicts(self):
        data = {"permissions": {"defaultMode": "auto", "ask": ["Bash(git:*)", "Bash(gh pr merge:*)"],
                                "deny": [AWS]}, "sandbox": {"failIfUnavailable": "bad"}}
        path = self.config(json.dumps(data), "private-one.json")
        text = render(inspect([path, self.config(json.dumps(AUTO))]))
        edits = self.block(text)
        self.assertEqual(edits["permissions"], {"ask": [GITHUB[1], GITHUB[3]]})
        self.assertNotIn("failIfUnavailable", edits.get("sandbox", {}))
        area = section(text, "What to change")
        self.assertIn("Merge into `<settings-1>`", area)
        self.assertIn("`<settings-2>`", area)
        self.assertIn("manually", area)
        self.assertIn("open", area)
        self.assertIn("publish", area)
        merge(data, edits)
        self.assertEqual(data["permissions"]["ask"], ["Bash(git:*)", "Bash(gh pr merge:*)", GITHUB[1], GITHUB[3]])
        conflict = {"permissions": {"defaultMode": "auto", "ask": {}, "deny": 1}, "sandbox": []}
        manual = render(inspect([self.config(json.dumps(conflict))]))
        self.assertNotIn("```json", manual)
        self.assertNotIn("pause unattended", manual)
        self.assertIn("manually", manual)

    # Why: #1718
    def test_custom_directory_and_managed_rules(self):
        home = agent_home(self.root)
        folder = self.root / "private-config"
        folder.mkdir()
        path = self.config(json.dumps({"sandbox": SANDBOX, "permissions": {"defaultMode": "default"}}), "private-config/settings.json")
        text = run_home(home, "--agent", "claude", cwd=self.root, CLAUDE_CONFIG_DIR=str(folder)).stdout
        self.assertEqual(self.block(text), {"permissions": {"deny": [SSH, AWS]}})
        self.assertIn('"$CLAUDE_CONFIG_DIR/settings.json"', text)
        self.assertNotIn("private-config", text)
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"allowManagedPermissionRulesOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "~/.claude/settings.json"})
        self.assertNotIn("```json", render(report))
        self.assertIn("administrator", render(report))
        self.assertNotIn("add `Read(~/.ssh/**)`", render(report))
        self.assertIn("managed", render(report))

    # Why: #1718
    def test_formats_agree(self):
        path = self.config(json.dumps(AUTO))
        report = inspect([path])
        edits = self.block(render(report))
        page = render(report, "html")
        code, = re.findall(r"<pre><code>(\{.*?)</code></pre>", page, re.S)
        self.assertEqual(json.loads(unescape(code)), edits)
        self.assertIn(json.dumps(edits, indent=2), render(report, "plain"))
        exported = json.loads(render(report, "json"))["grouped_changes"]["paste"]
        self.assertEqual(exported, {"file": "settings-1", "settings": edits})
        for fmt in ("json", "sarif"):
            self.assertNotIn("mktemp", render(report, fmt))
        home = agent_home(self.root, codex="", claude=json.dumps(AUTO))
        both = run_home(home, cwd=self.root).stdout
        self.assertEqual(self.block(both), edits)
        self.assertNotIn("mktemp", both.split("# Claude Code configuration diagnostic")[0])

    # Why: #1718
    def test_backup_restore_and_quiet_failure(self):
        path = self.config(json.dumps(AUTO), "Sam's private file.json")
        text = render(inspect([path]))
        self.assertNotIn(path.name, text)
        commands = re.findall(r"```sh\n(.*?)\n```", section(text, "What to change"), re.S)
        self.assertEqual(len(commands), 2)
        backup, restore = commands
        if sys.platform == "win32":
            return
        def shell(script, *paths):
            result = subprocess.run(["sh", "-c", script], input="".join(f"{p}\n" for p in paths),
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual((result.stdout, result.stderr), ("", ""))
            return result.returncode
        self.assertNotEqual(shell(restore), 0)
        self.assertEqual(shell(f'{backup} && echo second > "$f" && {backup} && echo third > "$f" && {restore}',
                               path, path), 0)
        self.assertEqual(path.read_text(), "second\n")
        self.assertCountEqual([p.read_text() for p in path.parent.glob(path.name + ".*")], [json.dumps(AUTO), "second\n"])
        self.assertNotEqual(shell(f'{backup}; {backup}; {restore}', path, self.root / "missing/private"), 0)
