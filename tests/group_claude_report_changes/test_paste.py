import json
import os
import re
import subprocess
import sys
from html import unescape
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render, plain_markdown, page
from tests.sharing_support import GIT_OPTIONS, PUBLISH
from tests.support import ConfigCase, ROOT, agent_home, run_home, section

AUTO = {"permissions": {"defaultMode": "auto"}}
SANDBOX = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
GITHUB = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)", *GIT_OPTIONS, *PUBLISH]
OTHER = ["Bash(rm *)", "Bash(claude plugin*)"]
EDIT = "Edit(~/.claude/CLAUDE.md)"
HOME_ENV = {"denyRead": ["~/**/.env"]}
ENABLED = {**SANDBOX, "filesystem": HOME_ENV}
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

    # Why: #1933
    def test_npm_cache_with_block_and_after_applying_it(self):
        home = agent_home(self.root, claude="{}")
        project = home / "project"
        project.mkdir()
        (project / ".env").touch()
        manifest = project / "package.json"
        manifest.write_text("{}", encoding="utf-8")

        def scan():
            return run_home(home, "--agent", "claude", cwd=project)

        before = scan()
        self.assertEqual(before.returncode, 0, before.stderr)
        block = self.block(before.stdout)
        self.assertEqual(block["sandbox"], ENABLED)
        (home / ".claude/settings.json").write_text(json.dumps(block), encoding="utf-8")
        after = scan()
        self.assertNotIn("```json", after.stdout)
        for stage, text in (("before", section(before.stdout, "What to change")), ("after", after.stdout)):
            line = [row for row in text.splitlines() if "cache=.npm-cache" in row]
            with self.subTest(stage=stage):
                self.assertEqual(len(line), 1)
                for phrase in ("npm install", "writable cache", "project", ".npmrc"):
                    self.assertIn(phrase, line[0])
        manifest.unlink()
        self.assertNotIn("cache=.npm-cache", scan().stdout)

        # With the sandbox already on, only the filesystem rule needs adding.
        manifest.write_text("{}", encoding="utf-8")
        (home / ".claude/settings.json").write_text(json.dumps({"sandbox": SANDBOX}), encoding="utf-8")
        partial = scan()
        self.assertEqual(self.block(partial.stdout)["sandbox"], {"filesystem": HOME_ENV})
        self.assertEqual(partial.stdout.count("cache=.npm-cache"), 1)

    # Why: #1933
    def test_npm_cache_uses_one_loadable_snapshot(self):
        npm = {"permissions": {"defaultMode": "default", "allow": ["Bash(npm i:*)"]}}
        on = {"sandbox": ENABLED}
        uncertain = {"sandbox": {**ENABLED, "network": {"socksProxyPort": None}}}
        for files, expected in (([on, npm], 0), ([{**npm, **on}, on], 1),
                                ([{**npm, **uncertain}], 0)):
            with self.subTest(expected=expected, count=len(files)):
                paths = [self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(files)]
                text = render(inspect(paths))
                self.assertEqual(text.count("cache=.npm-cache"), expected)

    # Why: #1933
    def test_npm_cache_follows_loadable_project_override(self):
        home = agent_home(self.root, claude="{}")
        project = home / "project"
        (project / ".claude").mkdir(parents=True)
        (project / "package.json").write_text("{}", encoding="utf-8")

        def settings(enabled, uncertain=False):
            sandbox = {**ENABLED, "enabled": enabled}
            if uncertain:
                sandbox["network"] = {"socksProxyPort": None}
            return json.dumps({"permissions": {"defaultMode": "default"}, "sandbox": sandbox})

        for enabled in (True, False):
            (home / ".claude/settings.json").write_text(settings(not enabled), encoding="utf-8")
            for uncertain in (False, True):
                with self.subTest(enabled=enabled, uncertain=uncertain):
                    path = project / ".claude/settings.json"
                    path.write_text(settings(enabled, uncertain), encoding="utf-8")
                    text = run_home(home, "--agent", "claude", cwd=project).stdout
                    self.assertEqual("may not load" in text, uncertain)
                    expected = not enabled if uncertain else enabled
                    self.assertEqual(text.count("cache=.npm-cache"), int(expected))

    # Why: #1718
    def test_merge_auto_and_rescan(self):
        fixture = ROOT / "tests/report_size_fixtures/cc-auto.json"
        data = json.loads(fixture.read_text(encoding="utf-8"))
        path = self.config(json.dumps(data), "private-name.json")
        before = inspect([path])
        text = render(before)
        edits = self.block(text)
        self.assertEqual(edits, {"sandbox": ENABLED, "permissions": {"deny": [SSH, AWS], "ask": GITHUB + OTHER}})
        for word in ("append", "keep", "same options", "pause unattended", "tools or connections",
                     "#let-claude-push-feature-branches", "Ask each time", "manually"):
            self.assertIn(word, section(text, "What to change"))
        self.assertEqual(text.count("#check-github-branch-rules"), 1)
        self.assertNotIn("private-name", text)
        self.assertIn(".env.example", text)
        self.assertNotIn(".env.*", text)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), data)
        merge(data, edits)
        self.assertEqual(data["permissions"]["allow"], ["Bash(npm test:*)"])
        path.write_text(json.dumps(data), encoding="utf-8")
        after = inspect([path])
        rules = {risk["rule"] for risk in after["risks"]}
        self.assertTrue(rules.isdisjoint({"auto_mode_pushes", "unsandboxed_reads", "unsandboxed_processes"}))
        self.assertTrue(rules.isdisjoint({"auto_mode_deletes", "auto_mode_plugin_installs"}))
        self.assertNotIn("```json", render(after))
        self.assertNotRegex(section(render(after), "What to change"), r"(?m)^.*Add .*<settings-1>")
        self.assertEqual(rules - {risk["rule"] for risk in before["risks"]}, {"auto_mode_sandbox_hosts", "read_tool_env"})
        self.assertIn("strictAllowlist", render(after))
        self.assertIn("required hosts", section(render(after), "What to change"))
        self.assertIn("crossSessionInbound", render(after))
        self.assertIn(EDIT, render(after))

    # Why: #1718
    def test_merge_auto_with_sandbox_already_on_and_rescan(self):
        data = json.loads((ROOT / "tests/report_size_fixtures/cc-auto.json").read_text(encoding="utf-8"))
        data["sandbox"] = SANDBOX.copy()
        path = self.config(json.dumps(data), "already-on.json")
        before = render(inspect([path]))
        edits = self.block(before)
        self.assertEqual(edits["sandbox"], {"filesystem": HOME_ENV})
        self.assertEqual(edits["permissions"], {"ask": GITHUB + ["Bash(rm *)"], "deny": [SSH, AWS]})
        for text in (before, render(inspect([path]), "plain")):
            self.assertIn(".env.example", text)
            self.assertNotIn("Sandboxing can stop tools or connections", text)
            self.assertEqual(text.count("~/**/.env"), 1)
        merge(data, edits)
        self.assertEqual(data["sandbox"], ENABLED)
        self.assertEqual(data["permissions"]["allow"], ["Bash(npm test:*)"])
        path.write_text(json.dumps(data), encoding="utf-8")
        report = inspect([path])
        after = render(report)
        self.assertNotIn("```json", after)
        self.assertFalse([e for e in report["grouped_changes"]["edits"] if e["file"] == "settings-1"])
        self.assertNotIn("~/**/.env", section(after, "What to change"))
        self.assertIn("blocks `.env` files in your home folder", after)
        self.assertIn("required hosts", section(after, "What to change"))

    # Why: #1718
    def test_broad_read_rules_keep_missing_sandbox_denies_in_the_block(self):
        for broad in ("Read(~/**)", "Read"):
            for enabled in (True, False):
                with self.subTest(rule=broad, enabled=enabled):
                    data = json.loads((ROOT / "tests/report_size_fixtures/cc-auto.json").read_text(encoding="utf-8"))
                    data["permissions"]["deny"] = [broad]
                    if enabled:
                        data["sandbox"] = SANDBOX.copy()
                    path = self.config(json.dumps(data), "broad.json")
                    before = render(inspect([path]))
                    edits = self.block(before)
                    self.assertEqual(edits["permissions"].get("deny"), [SSH, AWS])
                    self.assertNotIn(ENV, edits["permissions"]["deny"])
                    self.assertNotIn("`permissions.deny` blocks sandboxed commands", before)
                    if enabled:
                        self.assertIn("doesn't block sandboxed commands from reading `~/.ssh`, `~/.aws`", before)
                    for rule in (SSH, AWS):
                        self.assertEqual(section(before, "What to change").count(rule), 1)
                    merge(data, edits)
                    self.assertEqual(data["permissions"]["deny"], [broad, SSH, AWS])
                    path.write_text(json.dumps(data), encoding="utf-8")
                    after = render(inspect([path]))
                    self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.ssh` and `~/.aws`", after)
                    self.assertNotIn("```json", after)
                    for rule in (SSH, AWS):
                        self.assertNotIn(rule, section(after, "What to change"))

    # Why: #1718
    def test_already_on_home_rule_stays_with_its_snapshot(self):
        second = self.config(json.dumps({**AUTO, "sandbox": SANDBOX}), "second.json")
        for filesystem in (HOME_ENV, {"allowRead": ["~/.aws/key"]}, {"denyRead": "bad"}):
            data = {**AUTO, "sandbox": {**SANDBOX, "filesystem": filesystem}}
            first = self.config(json.dumps(data), "first.json")
            text = render(inspect([first, second]))
            self.assertNotIn("filesystem", self.block(text).get("sandbox", {}))
            self.assertNotIn(".env.example", section(text, "What to change"))
            self.assertIn("Merge into `<settings-1>`", text)
            self.assertRegex(text, r"`settings-2` turns .*~\/\*\*/\.env` to `sandbox.filesystem.denyRead`")
            if filesystem.get("denyRead") == "bad":
                self.assertIn("Correct `sandbox.filesystem.denyRead` manually in `<settings-1>`", text)

    # Why: #1718
    def test_discovered_asks_and_costs(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        text = run_home(home, "--agent", "claude", cwd=self.root).stdout
        area = section(text, "What to change")
        self.assertEqual(self.block(text)["permissions"]["ask"], [EDIT] + GITHUB + OTHER)
        for rule in [EDIT] + GITHUB + OTHER:
            self.assertEqual(area.count(rule), 1)
        costs = ["tools or connections", "SSH", "test or dev", "pause unattended"]
        lines = [line for line in area.splitlines() if any(word in line for word in costs)]
        self.assertEqual(len(lines), 4, lines)
        for word in costs:
            self.assertEqual(sum(word in line for line in lines), 1)
        self.assertIn(".env.example", area)
        self.assertIn("outside the sandbox allowlist", area)

    # Why: #1718
    def test_sandbox_on_coverage_before_enabling(self):
        for filesystem, expected in (({"denyRead": ["~/**/.env"]}, [AWS]),
                                     ({"allowRead": ["~/.aws/key"]}, []),
                                     ({"denyRead": "bad"}, [AWS])):
            data = {"permissions": {"defaultMode": "auto", "deny": [SSH]}, "sandbox": {"filesystem": filesystem}}
            text = render(inspect([self.config(json.dumps(data))]))
            block = self.block(text)
            self.assertEqual(block["permissions"].get("deny", []), expected)
            self.assertNotIn("filesystem", block["sandbox"])
            self.assertNotIn(".env.example", section(text, "What to change"))
            if filesystem.get("denyRead") == "bad":
                self.assertIn("sandbox.filesystem.denyRead", section(text, "What to change"))
                self.assertIn("manually", section(text, "What to change"))

    # Why: #1718
    def test_mixed_project_keeps_user_asks_manual(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        (self.root / ".claude").mkdir()
        self.config('{"sandbox":{"enabled":false}}', ".claude/settings.json")
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertEqual(self.block(run.stdout), {"sandbox": ENABLED, "permissions": {"deny": [SSH, AWS, ENV]}})
        area = section(run.stdout, "What to change")
        self.assertIn("Merge into `.claude/settings.json`", area)
        self.assertNotIn("```sh", area)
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
                self.assertNotIn("-settings-backup", text)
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
        self.assertEqual(edits["permissions"], {"ask": [GITHUB[1], GITHUB[3], *PUBLISH] + OTHER, "deny": [SSH]})
        self.assertNotIn("failIfUnavailable", edits.get("sandbox", {}))
        area = section(text, "What to change")
        self.assertIn("Merge into `<settings-1>`", area)
        self.assertIn("`<settings-2>`", area)
        self.assertIn("manually", area)
        self.assertIn("open", area)
        self.assertIn("publish", area)
        merge(data, edits)
        self.assertEqual(data["permissions"]["ask"], ["Bash(git:*)", "Bash(gh pr merge:*)", GITHUB[1], GITHUB[3], *PUBLISH] + OTHER)
        conflict = {"permissions": {"defaultMode": "auto", "ask": {}, "deny": 1}, "sandbox": []}
        manual = render(inspect([self.config(json.dumps(conflict))]))
        self.assertNotIn("```json", manual)
        self.assertNotIn("pause unattended", manual)
        self.assertIn("manually", manual)

    # Why: #1734
    def test_bare_edit_cost_precedes_the_custom_directory_paste_block(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        folder = self.root / "private-config"
        folder.mkdir()
        path = self.config(json.dumps(AUTO), "private-config/settings.json")
        cost = "asks before every file edit"
        for mode in ("auto", "bypassPermissions", "default"):
            with self.subTest(mode=mode):
                path.write_text(json.dumps({"permissions": {"defaultMode": mode}}), encoding="utf-8")
                text = run_home(home, "--agent", "claude", cwd=self.root, CLAUDE_CONFIG_DIR=str(folder)).stdout
                if mode == "default":
                    self.assertNotIn('"Edit"', text)
                else:
                    self.assertIn("Edit", self.block(text)["permissions"]["ask"])
                for output in (text, plain_markdown(text)):
                    self.assertNotIn("private-config", output)
                    if mode == "default":
                        self.assertNotIn(cost, output)
                    else:
                        before, marker, _ = output.partition('"Edit"')
                        self.assertTrue(marker)
                        self.assertIn(cost, before)
                        self.assertEqual(output.count(cost), 1)
        normal = run_home(home, "--agent", "claude", cwd=self.root).stdout
        self.assertIn(EDIT, self.block(normal)["permissions"]["ask"])
        self.assertNotIn(cost, normal)

    # Why: #1718
    def test_custom_directory_and_managed_rules(self):
        home = agent_home(self.root)
        folder = self.root / "private-config"
        folder.mkdir()
        path = self.config(json.dumps({"sandbox": SANDBOX, "permissions": {"defaultMode": "default"}}), "private-config/settings.json")
        text = run_home(home, "--agent", "claude", cwd=self.root, CLAUDE_CONFIG_DIR=str(folder)).stdout
        self.assertEqual(self.block(text), {"permissions": {"deny": [SSH, AWS]}, "sandbox": {"filesystem": HOME_ENV}})
        self.assertNotIn("```sh", text)
        self.assertIn("Before you edit, copy `$CLAUDE_CONFIG_DIR/settings.json`", text)
        self.assertNotIn("private-config", text)
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"allowManagedPermissionRulesOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "~/.claude/settings.json"})
            path.write_text(json.dumps(AUTO), encoding="utf-8")
            off = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "~/.claude/settings.json"})
        for snapshot in (report, off):
            area = render(snapshot).split("stay-safe read", 1)[0]
            self.assertRegex(area, r"Ask your administrator[^\n]*Read\(~/.ssh/\*\*\)[^\n]*Read\(~/.aws/\*\*\)")
            self.assertNotIn("use rules such as", area)
            self.assertNotIn("permissions", snapshot["grouped_changes"].get("paste", {}).get("settings", {}))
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
        self.assertIn(json.dumps(edits, indent=1, separators=(",", ":")), render(report, "plain"))
        exported = json.loads(render(report, "json"))["grouped_changes"]["paste"]
        self.assertEqual(exported, {"file": "settings-1", "settings": edits})
        for fmt in ("json", "sarif"):
            self.assertNotIn("-settings-backup", render(report, fmt))
        home = agent_home(self.root, codex="", claude=json.dumps(AUTO))
        both = run_home(home, cwd=self.root).stdout
        self.assertEqual(self.block(both), {**edits, "permissions": {**edits["permissions"], "ask": [EDIT] + GITHUB + OTHER}})
        self.assertNotIn("-settings-backup", both.split("# Claude Code configuration diagnostic")[0])

    # Why: #1817
    def test_plain_copy_backs_up_and_restores_user_settings(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        path, saved = home / ".claude/settings.json", home / "claude-settings-backup.json"
        area = section(run_home(home, "--agent", "claude", cwd=self.root).stdout, "What to change")
        backup, undo = re.findall(r"```sh\n(.*?)\n```", area, re.S)
        self.assertEqual(backup, "cp -i ~/.claude/settings.json ~/claude-settings-backup.json")
        self.assertEqual(undo, "cp ~/claude-settings-backup.json ~/.claude/settings.json")
        if sys.platform == "win32":
            return

        def run(command, answer=""):
            return subprocess.run(["sh", "-c", command], env={"HOME": str(home), "PATH": os.defpath}, cwd=self.root,
                                  input=answer, capture_output=True, text=True, timeout=10)
        original = path.read_bytes()
        self.assertEqual(run(backup).returncode, 0)
        path.write_bytes(b"edited")
        self.assertIn("overwrite", run(backup, "n\n").stderr)
        self.assertEqual(saved.read_bytes(), original)
        self.assertEqual(run(undo).returncode, 0)
        self.assertEqual(path.read_bytes(), original)

    # Why: #1817
    def test_project_settings_name_the_file_to_copy_without_a_command(self):
        home = agent_home(self.root, claude=json.dumps(AUTO))
        (self.root / ".claude").mkdir()
        self.config('{"sandbox":{"enabled":false}}', ".claude/settings.json")
        area = section(run_home(home, "--agent", "claude", cwd=self.root).stdout, "What to change")
        self.assertIn("Before you edit, copy `.claude/settings.json`.", area)
        self.assertIn("Rescan. To undo, copy your backup over `.claude/settings.json`.", area)
        self.assertNotIn("```sh", area)

    # Why: #1817
    def test_backup_and_undo_name_their_file_in_readable_formats(self):
        path = self.config(json.dumps(AUTO))
        for fmt in ("markdown", "plain", "html"):
            with self.subTest(fmt=fmt):
                text = unescape(render(inspect([path]), fmt))
                self.assertRegex(text, r"Before you edit, copy .{0,8}<settings-1>")
                self.assertRegex(text, r"Rescan with the same options\. To undo, copy your backup over .{0,8}<settings-1>")
        pair = render(inspect([path, self.config(json.dumps(AUTO), "other.json")]))
        self.assertIn("Rescan each file separately. To undo, copy your backup over `<settings-1>`.", pair)

    # Why: #1796
    def test_separate_user_edit_leaves_the_selected_scan_unchanged(self):
        home = agent_home(self.root, claude="{}")
        path = self.config(json.dumps(AUTO))
        first = run_home(home, "--agent", "claude", "--config", str(path), cwd=self.root).stdout
        (home / ".claude/settings.json").write_text(json.dumps(AUTO), encoding="utf-8")
        self.assertEqual(run_home(home, "--agent", "claude", "--config", str(path), cwd=self.root).stdout, first)

    # Why: #1718
    def test_missing_settings_command_in_terminal_and_html(self):
        home = agent_home(self.root)
        text = run_home(home, "--agent", "claude", cwd=self.root).stdout
        command = "python3 -m stay_safe --agent claude --config ./settings.json"
        self.assertIn(command, plain_markdown(text).splitlines())
        self.assertNotIn("`sh", plain_markdown(text))
        self.assertIn(f"<pre><code>{command}</code></pre>", page(None, text=text))

    # Why: #1718
    def test_startup_and_merge_instructions_before_paste(self):
        report = inspect([self.config(json.dumps(AUTO))])
        for text in (render(report), render(report, "plain"), unescape(render(report, "html"))):
            prefix = text.split('"failIfUnavailable":true')[0]
            for term in ("Claude Code won't start", "Linux", "WSL2", "bubblewrap", "socat", "Ubuntu", "AppArmor",
                         "native Windows", "omit", "code.claude.com/docs/en/sandbox-setup"):
                self.assertIn(term, prefix[-550:])
            for term in ("Merge objects", "append missing", "replace shown values", "keep the rest",
                         "other steps manually", "private settings", "out of Git", "delete it"):
                self.assertIn(term, text)
        self.assertNotIn("bubblewrap", render(inspect([self.config(json.dumps({**AUTO, "sandbox": SANDBOX}))])))

    # Why: #1718
    def test_direct_asks_leave_saved_approvals_to_remove(self):
        for grant in ("WebFetch", "Bash(*)"):
            with self.subTest(grant=grant):
                data = {"permissions": {"allow": [grant, "Bash(npm install *)", "Bash(python3 *)", GITHUB[0]]}}
                path = self.config(json.dumps(data))
                before = render(inspect([path]))
                step = next(line for line in section(before, "What to change").splitlines() if "ask rules below" in line)
                with self.subTest(check="links"):
                    self.assertIn("See [finding 1](#claude-code-finding-1).", step)
                    self.assertIn("Covers findings [4](#claude-code-finding-4), [5](#claude-code-finding-5) "
                                  "and [6](#claude-code-finding-6).", step)
                    self.assertNotIn("Covers [finding 1]", step)
                with self.subTest(check="approvals"):
                    self.assertIn("prompt", step)
                    self.assertIn("Remove", step)
                    self.assertIn(grant, step)
                    self.assertIn("script", step)
                    self.assertIn("install", step)
                    self.assertNotIn("WebFetch" if grant == "Bash(*)" else "Bash(*)", step)
                edits = self.block(before)
                self.assertIn(GITHUB[0], edits["permissions"]["ask"])
                merge(data, edits)
                path.write_text(json.dumps(data), encoding="utf-8")
                after = render(inspect([path]))
                self.assertIn("could still push", after)
                for rule in ("auto_mode_pushes", "auto_mode_deletes", "auto_mode_plugin_installs"):
                    self.assertIn(rule, before)
                    self.assertNotIn(rule, after)

    # Why: #1718
    def test_whole_paste_replaces_bypass_only_in_target(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        path = self.config(json.dumps(bypass), "private.json")
        first = self.config(json.dumps(AUTO), "other.json")
        mixed = render(inspect([first, path]))
        self.assertIn("Merge into `<settings-1>`", mixed)
        self.assertNotIn("defaultMode", self.block(mixed)["permissions"])
        self.assertIn("Leave bypass mode", mixed)
        cost = "- Leaving bypass can prompt for commands and edits."
        self.assertNotIn(cost, mixed)
        report = inspect([path])
        edits = self.block(render(report))
        self.assertEqual(edits["permissions"].get("defaultMode"), "default")
        self.assertIn(cost, render(report).splitlines())
        self.assertEqual(json.loads(render(report, "json"))["grouped_changes"]["paste"]["settings"], edits)
        merge(bypass, edits)
        path.write_text(json.dumps(bypass), encoding="utf-8")
        self.assertNotIn("commands_without_prompts", render(inspect([path])))

    # Why: #1718
    def test_backup_merge_rescan_and_undo_selected_settings(self):
        for permissions, cleared in (({"defaultMode": "auto"}, "auto_mode_pushes"),
                                     ({"defaultMode": "bypassPermissions"}, "commands_without_prompts"),
                                     ({"allow": ["WebFetch", "Bash(npm install *)", "Bash(python3 *)", GITHUB[0]]},
                                      "auto_mode_pushes")):
            with self.subTest(rule=cleared):
                data = {"permissions": permissions, "language": "English"}
                original = json.dumps(data)
                path = self.config(original, "Sam's private settings.json")
                text = render(inspect([path]))
                self.assertEqual(path.read_text(encoding="utf-8"), original)
                self.assertNotIn(path.name, text)
                self.assertIn(cleared, text)
                self.assertNotIn("```sh", section(text, "What to change"))
                self.assertIn("Before you edit, copy `<settings-1>`", text)
                self.assertIn("copy your backup over `<settings-1>`", text)
                merge(data, self.block(text))
                self.assertEqual(data["language"], "English")
                path.write_text(json.dumps(data), encoding="utf-8")
                after = render(inspect([path]))
                self.assertNotIn(cleared, after)
                if "allow" in permissions:
                    self.assertIn("Remove all-site WebFetch grants", after)
                path.write_text(original, encoding="utf-8")
                self.assertIn(cleared, render(inspect([path])))


    def managed_process_report(self, user, policy):
        path = self.config(json.dumps({"permissions": {"defaultMode": "auto", **user}}))
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json", policy)
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            return inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "~/.claude/settings.json"})

    # Why: #1789
    def test_only_plain_kill_remains_in_process_edits_and_paste(self):
        denies = ["Bash(pkill *)", "Bash(killall *)"]
        policy = {"sandbox": {"enabled": False}, "permissions": {"deny": denies}}
        report = self.managed_process_report({}, policy)
        changes = json.loads(render(report, "json"))["grouped_changes"]
        process, = self.findings_for_rule(report, "unsandboxed_processes")
        number = report["risks"].index(process) + 1
        edit, = [item for item in changes["edits"] if number in item["findings"]]
        self.assertEqual(edit["setting"], "permissions.ask")
        self.assertEqual(edit["findings"].count(number), 1)
        for rules in (edit["rules"], changes["paste"]["settings"]["permissions"]["ask"],
                      self.block(render(report))["permissions"]["ask"]):
            self.assertEqual(rules.count("Bash(kill *)"), 1)
        for item in changes["edits"]:
            if "rules" in item:
                self.assertTrue(item["rules"])
                self.assertTrue(set(denies).isdisjoint(item["rules"]))
        for block in (changes["paste"]["settings"], self.block(render(report))):
            self.assertTrue(set(denies).isdisjoint(block["permissions"]["ask"]))
            self.assertTrue(set(denies + ["Bash(kill *)"]).isdisjoint(block["permissions"].get("deny", [])))
        ask = {"ask": ["Bash(kill *)"]}
        self.assert_no_finding(self.managed_process_report(ask, policy), "unsandboxed_processes")
        locked = self.managed_process_report(ask, dict(policy, allowManagedPermissionRulesOnly=True))
        process, = self.findings_for_rule(locked, "unsandboxed_processes")
        self.assertIn("Ask your administrator", process["advice"])
        self.assertIn("Bash(kill *)", process["advice"])
        self.assertNotIn("Bash(kill *)", json.dumps(locked["grouped_changes"].get("paste")))

    # Why: #1748
    def test_managed_sandbox_off_keeps_process_ask_and_denies_separate(self):
        report = self.managed_process_report({}, {"sandbox": {"enabled": False}})
        changes = json.loads(render(report, "json"))["grouped_changes"]
        edits = {item["setting"].split(".")[-1]: item["rules"] for item in changes["edits"]
                 if item["file"] == "settings-1" and "rules" in item}
        for rules in (edits, changes["paste"]["settings"]["permissions"], self.block(render(report))["permissions"]):
            self.assertIn("Bash(kill *)", rules["ask"])
            self.assertNotIn("Bash(kill *)", rules["deny"])
            for deny in ("Bash(pkill *)", "Bash(killall *)"):
                self.assertIn(deny, rules["deny"])
                self.assertNotIn(deny, rules["ask"])

    # Why: #1748
    def test_managed_kill_ask_leaves_only_the_process_denies(self):
        for managed, sandbox_off in ((True, False), (True, True), (False, True)):
            with self.subTest(managed=managed, sandbox_off=sandbox_off):
                data = {"sandbox": {"enabled": False}} if sandbox_off else {}
                user = {"defaultMode": "auto"}
                if managed:
                    data["permissions"] = {"ask": ["Bash(kill:*)"]}
                else:
                    user["ask"] = ["Bash(kill *)"]
                report = self.managed_process_report(user, data)
                process, = self.findings_for_rule(report, "unsandboxed_processes")
                for deny in ("Bash(pkill *)", "Bash(killall *)"):
                    self.assertIn(deny, process["advice"])
                self.assertNotIn("Bash(kill *)", process["advice"])
                if not sandbox_off:
                    continue
                changes = json.loads(render(report, "json"))["grouped_changes"]
                edits = {item["setting"].split(".")[-1]: item["rules"] for item in changes["edits"]
                         if item["file"] == "settings-1" and "rules" in item}
                for rules in (edits, changes["paste"]["settings"]["permissions"], self.block(render(report))["permissions"]):
                    self.assertNotIn("Bash(kill *)", rules["ask"])
                    self.assertIn("Bash(pkill *)", rules["deny"])
                    self.assertIn("Bash(killall *)", rules["deny"])

    # Why: #1774
    def test_approval_only_has_backup_and_undo_without_paste(self):
        home = agent_home(self.root)
        (self.root / ".claude").mkdir()
        path = self.config('{"permissions":{"defaultMode":"acceptEdits","allow":["Bash(python3 *)"]}}', ".claude/settings.json")
        for folder, label in ((None, ".claude/settings.json"), (home / "private-home", "$CLAUDE_CONFIG_DIR/settings.json")):
            with self.subTest(label=label):
                if folder:
                    folder.mkdir()
                    path.rename(folder / "settings.json")
                options = {"CLAUDE_CONFIG_DIR": str(folder)} if folder else {}
                text = run_home(home, "--agent", "claude", cwd=self.root, **options).stdout
                self.assertIn("saved_approval", text)
                area = section(text, "What to change")
                self.assertNotIn("private-home", text)
                self.assertNotIn("```json", area)
                self.assertIn(f"Before you edit, copy `{label}`", area)
                self.assertIn(f"To undo, copy your backup over `{label}`", area)
                self.assertIn("Rescan", area)

    # Why: #1774, #1798
    def test_selection_order_precedes_the_first_step_without_paths(self):
        home = agent_home(self.root)
        first = self.config(json.dumps(AUTO), "private-a.json")
        last = self.config(json.dumps(AUTO), "private-b.json")
        for args in (("--config", first.name), ("--config=" + str(first),),
                     ("--config", first.name, "--config=" + str(last))):
            with self.subTest(args=args):
                text = run_home(home, "--agent", "claude", *args, cwd=self.root).stdout
                self.assertNotIn("private-", text)
                start = text.split("## What to change")[0]
                self.assertIn("`<settings-1>`", start)
                self.assertIn("first `--config` file", start)
                if len(args) == 3:
                    self.assertIn("in argument order", start)
                    self.assertIn("`<settings-2>`", text)
                self.assertIn("Before you edit, copy `<settings-1>`", text)

    # Why: #1774, #1797, #1803
    def test_paste_points_to_manual_approval_and_separate_user_recovery(self):
        path = self.config('{"permissions":{"allow":["Bash(python3 *)"]}}', "private-a.json")
        for custom in ("", "private-home"):
            with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": custom}):
                report = inspect([path])
                for fmt in ("markdown", "plain", "html"):
                    with self.subTest(custom=custom, fmt=fmt):
                        text = unescape(render(report, fmt)).replace("`", "")
                        prefix = text.split('"failIfUnavailable":true')[0]
                        self.assertNotIn("private-", text)
                        self.assertIn("first ", prefix.split("Before you edit")[0])
                        self.assertIn("saved approvals", prefix)
                        self.assertIn("manually", prefix)
                        self.assertIn("step 1", prefix)
                        self.assertIn("$CLAUDE_CONFIG_DIR/settings.json" if custom else "~/.claude/settings.json", prefix)
                        for phrase in ("copy it first", "restore", "delete only", "check it separately", "--config",
                                       "selected scan"):
                            self.assertIn(phrase, prefix)

    # Why: #1774, #1797, #1798, #1803
    def test_private_rescan_keeps_user_edit_separate_and_approval_until_removed(self):
        home = agent_home(self.root, codex="")
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        subprocess.run(["git", "init", "--quiet", "--template="], cwd=project, check=True)
        self.config('{"permissions":{"defaultMode":"acceptEdits"}}', "project/.claude/settings.json")
        user = home / ".claude/settings.json"
        user.parent.mkdir()
        for existing in (False, True):
            with self.subTest(existing=existing):
                if existing:
                    user.write_bytes(b'{ "language": "English" }\n')
                path = self.config('{"permissions":{"allow":["Bash(python3 *)"]},"language":"English"}',
                                   "project/.claude/settings.local.json")
                original = path.read_bytes()
                saved = user.read_bytes() if existing else None
                discovery = run_home(home, cwd=project)
                self.assertEqual(discovery.returncode, 2)
                args = ("--agent", "claude", "--config", ".claude/settings.local.json")
                self.assertIn("--full --include-private", discovery.stdout)
                selected = run_home(home, *args, cwd=project)
                self.assertEqual(selected.returncode, 0)
                data = json.loads(original)
                merge(data, self.block(selected.stdout))
                self.assertEqual(data["language"], "English")
                self.assertEqual(data["permissions"]["allow"], ["Bash(python3 *)"])
                path.write_text(json.dumps(data), encoding="utf-8")
                pasted = run_home(home, *args, cwd=project)
                self.assertEqual(pasted.returncode, 2)
                self.assertIn("saved_approval", pasted.stdout)
                data["permissions"]["allow"].remove("Bash(python3 *)")
                path.write_text(json.dumps(data), encoding="utf-8")
                removed = run_home(home, *args, cwd=project).stdout
                self.assertNotIn("saved_approval", removed)
                self.assertIn("global_instructions_writable", removed)
                separate = (*args[:3], str(user))
                settings = json.loads(saved or b"{}")
                user.write_text(json.dumps(settings), encoding="utf-8")
                self.assertIn("global_instructions_writable", run_home(home, *separate, cwd=project).stdout)
                merge(settings, {"permissions": {"ask": [EDIT]}})
                user.write_text(json.dumps(settings), encoding="utf-8")
                checked = run_home(home, *separate, cwd=project)
                self.assertEqual(checked.returncode, 0)
                self.assertNotIn("global_instructions_writable", checked.stdout)
                self.assertEqual(run_home(home, *args, cwd=project).stdout, removed)
                area = section(selected.stdout, "What to change")
                self.assertIn("Before you edit, copy `<settings-1>`", area)
                self.assertIn("To undo, copy your backup over `<settings-1>`.", area)
                self.assertIn("--config ~/.claude/settings.json", area)
                path.write_bytes(original)
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(run_home(home, *args, cwd=project).stdout, selected.stdout)
                self.assertEqual(run_home(home, *separate, cwd=project).stdout, checked.stdout)
                if existing:
                    self.assertIn("restore the copy", area)
                    user.write_bytes(saved)
                    self.assertEqual(user.read_bytes(), saved)
                else:
                    self.assertIn("delete only if new", area)
                    user.unlink()
                    self.assertFalse(user.exists())
                self.assertEqual(run_home(home, cwd=project).stdout, discovery.stdout)
                self.assertIn("check it separately", section(selected.stdout, "What to change"))

    # Why: #1774, #1798
    def test_recovery_names_only_selected_files_with_edits_in_argument_order(self):
        home = agent_home(self.root, claude="{}")
        first = self.config('{"permissions":{"allow":["Bash(python3 *)"]}}', "private-a.json")
        second = home / ".claude/settings.json"
        accept = {"defaultMode": "acceptEdits"}
        for data, expected in (
            ({"permissions": accept}, "accept_edits"),
            ({"theme": "dark", "sandbox": {**SANDBOX, "autoAllowBashIfSandboxed": False}}, "auto_mode_pushes"),
            ({"permissions": {**accept, "allow": ["Bash(node *)"]}}, "saved_approval"),
            ({"permissions": {"defaultMode": "default"}}, None),
        ):
            second.write_text(json.dumps(data), encoding="utf-8")
            for fmt in ("markdown", "plain", "html"):
                with self.subTest(expected=expected, fmt=fmt):
                    report = inspect([first, second])
                    rules = [risk["rule"] for risk in report["risks"] if risk["entry"].startswith("settings-2:")]
                    if expected:
                        self.assertIn(expected, rules)
                    else:
                        self.assertFalse(rules)
                    text = unescape(re.sub(r"<[^>]+>", "", render(report, fmt)) if fmt == "html" else render(report, fmt))
                    text = text.replace("`", "")
                    self.assertNotIn("private-a", text)
                    self.assertNotIn(str(home), text)
                    backup = text.split("Before you edit, copy ")[1].split(".")[0]
                    self.assertEqual(backup, "<settings-1> and <settings-2>" if expected else "<settings-1>")
                    self.assertIn("Rescan each file separately. To undo, copy your backup over <settings-1>.", text)
                    self.assertEqual("Restore <settings-2> from its own copy." in text, bool(expected))
                    self.assertIn("Claude Code combines settings from multiple files.", text)
        second.write_text(json.dumps({"permissions": accept}), encoding="utf-8")
        reverse = render(inspect([second, first]))
        self.assertIn("Before you edit, copy `<settings-1>` and `<settings-2>`", reverse)
        self.assertIn("Merge into `<settings-2>`", reverse)
        self.assertIn("Restore `<settings-2>` from its own copy.", reverse)

    # Why: #1774, #1797
    def test_web_approval_alone_gets_user_recovery_without_selected_scope_in_discovery(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        (self.root / ".claude").mkdir()
        path = self.config('{"permissions":{"defaultMode":"default","allow":["Bash(curl:*)"]}}',
                           ".claude/settings.json")
        for args in ((), ("--config", str(path))):
            with self.subTest(args=args):
                text = run_home(home, "--agent", "claude", *args, cwd=self.root).stdout
                area = section(text, "What to change")
                self.assertIn("strictAllowlist", area)
                self.assertIn("copy it first", area)
                self.assertIn("restore", area)
                self.assertIn("delete only", area)
                self.assertIn("--config ~/.claude/settings.json", area)
                self.assertEqual("selected scan" in area, bool(args))
