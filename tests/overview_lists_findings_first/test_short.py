import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from unittest import skipUnless
from unittest.mock import patch

from scripts.report_size import write_project
from stay_safe import claude_report, report
from stay_safe.short_report import short_lines
from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture

from tests.fix_support import FixCase
from tests.group_claude_report_changes.test_paste import merge
from tests.support import ConfigCase, ROOT, agent_home, fixture_pythonpath, hang_guard


WORM = "Hook matches a known worm command"
NEXT = "don't start Claude here, see --full"


def worm_line(prefix):
    return prefix + WORM + (" " if prefix else "  ") + NEXT


class ShortReport(ConfigCase):
    # Why: #1986
    def test_rsync_delete_with_fixed_options_and_open_operands(self):
        for spec in ("rsync -a --delete *", "rsync -a --delete:*", "rsync --delete -av *",
                     "rsync -a --delete violet/ dst/", "rsync --delete violet/ dst/", "rsync -av --delete violet/ dst/"):
            with self.subTest(spec=spec):
                data = {"permissions": {"defaultMode": "default", "allow": [f"Bash({spec})"]}}
                result = claude_report.inspect([self.config(json.dumps(data))])
                text = "\n".join(short_lines([(result, {})])[0])
                self.assertIn("Delete files", text)
                self.assertEqual("Send your files out" in text, spec.endswith("*"))
                self.assertNotIn("violet", text)
                self.assertNotIn("how risky", text)
        for spec in ("rsync -an --delete *", "rsync -a --delete --dry-run *", "rsync -a *", "rsync -a src/ dst/"):
            data = {"permissions": {"defaultMode": "default", "allow": [f"Bash({spec})"]}}
            result = claude_report.inspect([self.config(json.dumps(data))])
            self.assertIn("how risky", "\n".join(short_lines([(result, {})])[0]))

    # Why: #1972
    def test_known_home_does_not_claim_another_users_home(self):
        data = {"permissions": {"defaultMode": "default", "allow": ["Read(//Users/violet/**)"]}}
        agent_home(self.root, claude=json.dumps(data))
        run = self.scan("--agent", "claude", "--format", "json")
        self.assertEqual(run.returncode, 2)
        self.assertNotIn("violet", run.stdout)
        self.assertIn("Rule 1 in permissions.allow was not checked (Read)", run.stdout)
        self.assertNotIn("file_grant", run.stdout)

    # Why: #1972, #1973, #1986
    def test_saved_approval_actions_fit_both_screens_and_withhold_arguments(self):
        local = self.project / ".claude/settings.local.json"
        local.parent.mkdir()
        data = {"permissions": {"defaultMode": "default"}}
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default"}}),
                   codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        home = self.home.as_posix()
        absolute = "//" + (home[0].lower() + home[2:] if home[1:2] == ":" else home.lstrip("/"))
        for rule, action in (("Read", "Read your SSH keys"), (f"Read({absolute}/**)", "Read your SSH keys"),
                             ("Read(//**)", "Read your SSH keys"), ("Bash(xargs *)", "Run any code"),
                             ("PowerShell(*)", "Run any code"), ("Bash(git clean -fd)", "Delete files"),
                             ("Bash(git push -f origin violet)", "Publish code"), ("Bash(rsync *)", "Send your files out")):
            data["permissions"]["allow"] = [rule]
            local.write_text(json.dumps(data))
            for args in (("--agent", "claude"), ()):
                with self.subTest(rule=rule, args=args):
                    result = self.scan(*args, "--include-private")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(action, result.stdout)
                    self.assertNotIn("violet", result.stdout)
                    self.assertNotIn(home, result.stdout)
                    self.assertLessEqual(len(result.stdout.splitlines()), 24)
                    self.assertLessEqual(max(map(len, result.stdout.splitlines())), 80)
        local.write_text(json.dumps({"permissions": {"allow": [f"Read({absolute}/violet/**)"]}}))
        self.assertNotIn("Read your SSH keys", self.scan("--include-private").stdout)

    # Why: #1986
    def test_saved_deletion_publication_and_transfer_rows_follow_covered_commands(self):
        def screen(spec, **extra):
            data = {"permissions": {"defaultMode": "default", "allow": [f"Bash({spec})"], **extra}}
            report = claude_report.inspect([self.config(json.dumps(data))])
            return "\n".join(short_lines([(report, {})])[0])
        delete, publish, send = "Delete files", "Publish code", "Send your files out"
        for prefix, titles in (("git reset", [delete]), ("git reset --hard", [delete]), ("git clean", [delete]),
                               ("git push --force", [publish]), ("git push -f", [publish]),
                               ("git push --force-with-lease", [publish]), ("rsync", [delete, send])):
            for end in (" *", ":*"):
                with self.subTest(prefix=prefix, end=end):
                    text = screen(prefix + end)
                    self.assertNotIn("how risky", text)
                    for title in titles:
                        self.assertIn(title, text)
                        for key in ("ask", "deny"):
                            self.assertNotIn(title, screen(prefix + end, **{key: [f"Bash({prefix} *)"]}))
        for spec, title in (("git reset --hard", delete), ("git reset --hard HEAD~1", delete),
                            ("git clean -fd", delete), ("git push origin --force violet", publish),
                            ("git push --force-with-lease", publish), ("git push -f", publish),
                            ("rsync -a --delete src/ dst/", delete), ("rsync -a src/ violet:dst/", send)):
            with self.subTest(spec=spec):
                self.assertIn(title, screen(spec))
                self.assertNotIn("violet", screen(spec))
                self.assertNotIn(title, screen(spec, deny=[f"Bash({spec})"]))
        for spec in ("git reset --soft", "git clean -n", "git clean -nfd", "git push -f --dry-run",
                     "rsync -a src/ dst/", "rsync --delete --dry-run src/ dst/", "git reset", "git clean",
                     "find *", "watch *", "source *", "xargs grep *", "sudo systemctl status *"):
            with self.subTest(spec=spec):
                self.assertIn("how risky", screen(spec))

    # Why: #1972, #1973
    def test_selected_home_and_runner_paths_do_not_identify_the_reader(self):
        for rule, title in (("Read(//Users/violet/**)", "Read credential files"),
                            ("Bash(/home/violet/.venv/bin/python *)", "Run any code")):
            data = {"permissions": {"defaultMode": "default", "allow": [rule]}}
            result = claude_report.inspect([self.config(json.dumps(data))])
            lines, repairs = short_lines([(result, {})])
            self.assertFalse(repairs)
            text = "\n".join(lines)
            self.assertIn(title, text)
            self.assertNotIn("your SSH keys", text)
            for fmt in ("markdown", "html", "json", "sarif"):
                self.assertNotIn("violet", text + report.render(result, fmt))

    # Why: #1914
    def test_github_deletion_does_not_rely_on_unchecked_settings(self):
        rule = "mcp__forge__delete_file"
        title = "Delete a GitHub repository file"
        self.github_server()
        agent_home(self.root, claude="")
        project = self.project / ".claude/settings.json"
        project.parent.mkdir()
        project.write_text(json.dumps({"permissions": {"allow": [rule]}}))
        user = self.home / ".claude/settings.json"
        for key in ("ask", "deny"):
            data = {"permissions": {"defaultMode": "default", key: [rule]}, "cleanupPeriodDays": "soon"}
            user.write_text(json.dumps(data))
            result = self.scan()
            self.assertEqual(result.returncode, 2)
            self.assertIn("Not checked:", result.stdout)
            self.assertIn(title + "  policy uncertain", result.stdout)
            self.assertNotRegex(self.scan("--full").stdout, title + r".{0,40}(asks first|blocked by deny)")
        self.github_server("gh")
        account = self.home / ".claude.json"
        servers = json.loads(account.read_text())["mcpServers"]
        servers["forge"] = servers["gh"]
        account.write_text(json.dumps({"mcpServers": servers}))
        user.write_text(json.dumps({"permissions": {"defaultMode": "default"}}))
        private = project.with_name("settings.local.json")
        private.write_text(json.dumps({"permissions": {"ask": ["mcp__gh__delete_file"]}}))
        text = self.scan("--include-private").stdout
        self.assertIn("1. " + title, text)
        self.assertIn("permissions.ask.1: asks first", text)
        self.assertNotIn("via gh", text)
        private.write_text("{}")
        account.write_text(json.dumps({"mcpServers": servers, "projects": {
            str(self.project.resolve()): {"disabledMcpServers": "invalid"}}}))
        user.write_text(json.dumps({"permissions": {"defaultMode": "default", "ask": ["mcp__gh__delete_file"]}}))
        text = self.scan("--include-private").stdout
        self.assertIn("via gh: asks first, server state unknown", text)
        self.assertIn("via forge: server state unknown", text)
        self.assertIn("Not checked:", text)

    # Why: #1914
    def test_moved_project_deletion_keeps_its_identity_and_rule_position(self):
        self.github_server()
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        directory = self.project / ".claude"
        directory.mkdir()
        path = directory / "settings.json"
        for args in ((), ("--include-private",)):
            approval = "you approved it through MCP" if args else "the project approves it through MCP"
            for field, state in (("allow", approval), ("ask", "asks first"), ("deny", "blocked by deny")):
                with self.subTest(args=args, field=field):
                    path.write_text(json.dumps({"permissions": {field: ["mcp__forge__delete_file"]}}))
                    result = self.scan(*args)
                    self.assertEqual(result.returncode, 0, result.stdout)
                    self.assertIn("Delete a GitHub repository file  " + state, result.stdout)
                    if field != "allow":
                        self.assertIn(f"permissions.{field}.1", self.scan(*args, "--full").stdout)
            if not args:
                path = path.rename(directory / "settings.local.json")

    # Why: #1914
    def test_github_deletion_keeps_agent_scope_overflow_and_gaps(self):
        rule = "mcp__forge__delete_file"
        title = "Delete a GitHub repository file"
        self.github_server()
        permissions = {"defaultMode": "default", "allow": [rule, "Bash(rm -rf *)", "Bash(npm install *)"]}
        agent_home(self.root, claude=json.dumps({"permissions": permissions}),
                   codex='approval_policy="on-request"\nsandbox_mode="workspace-write"\n'
                         '[apps.github.tools.create_issue]\napproval_mode="approve"')
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.check_warning_screen(result.stdout)
        self.assertIn("Claude: " + title, result.stdout)
        self.assertIn("Codex: Open a GitHub issue", result.stdout)
        self.assertEqual(re.findall(r"^(\d+)\. ", result.stdout, re.M), ["1", "2", "3"])
        self.assertIn("2 more like these", result.stdout)
        other = self.config(json.dumps({"permissions": {"defaultMode": "default", "deny": [rule]}}), "other.json")
        path = self.home / ".claude/settings.json"
        selected = self.scan("--agent", "claude", "--config", str(path), "--config", str(other))
        self.assertNotIn(title, selected.stdout)
        self.assertIn("Use a server tool", selected.stdout)
        for disabled, status in ((["forge"], "server off"), ("invalid", "server state unknown")):
            self.github_server(disabled=disabled)
            result = self.scan("--agent", "claude")
            self.assertIn(title + "  " + status, result.stdout)
            self.assertIn("Delete files", result.stdout)
            self.assertIn("Install packages", result.stdout)
            if disabled == "invalid":
                self.assertEqual(result.returncode, 2)
                self.assertIn("Not checked:", result.stdout)

    # Why: #1905
    def test_codex_reviewer_stays_visible_beside_three_actions_and_overflow(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)", "Read(~/.ssh/**)"]
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}),
                   codex="")
        for reviewer, expected, status in (("user", "You decide.", 0), ("auto_review", "Another AI decides.", 0),
                                           ("invalid", "We couldn't determine who decides.", 2)):
            with self.subTest(reviewer=reviewer):
                (self.home / ".codex/config.toml").write_text(
                    'approval_policy="on-request"\nsandbox_mode="workspace-write"\n'
                    f'approvals_reviewer="{reviewer}"', encoding="utf-8")
                result = self.scan()
                text = result.stdout
                self.assertEqual(result.returncode, status, text + result.stderr)
                self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"], text)
                self.assertIn(f"{1 if status else 2} more like these", text)
                self.assertIn(expected, text)
                self.assertNotIn("didn't find anything risky", text)
                self.assertIn("This session may differ: check /status in Codex.", text.splitlines())
                self.assertIn("/status", text)
                self.assertEqual("Not checked:" in text, status == 2)
                lines = (text + result.stderr).splitlines()
                self.assertLessEqual(len(lines), 24)
                self.assertLessEqual(max(map(len, lines)), 80)

    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, *args, claude_dir=False):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                              env={**({"CLAUDE_CONFIG_DIR": str(self.home / ".claude")} if claude_dir else {}),
                                   "HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "PATH": str(self.home / ".local/bin") + os.pathsep + os.defpath,
                                   "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                              capture_output=True, text=True, timeout=hang_guard())

    # Why: #1906
    def test_file_sending_names_the_remaining_approvals(self):
        curl, api = "Bash(curl *)", "Bash(gh api *)"
        both = [curl, api]
        pair = "curl and GitHub CLI"
        path = self.root / "settings.json"
        for allow, limits, reason in (
            ([curl], {}, "curl"), ([api], {}, "GitHub CLI"),
            (both, {}, pair), (both[::-1], {}, pair),
            (["Bash(gh api:*)", "Bash(curl:*)", "Bash(curl https://private.invalid/*)"],
             {}, pair),
            (both, {"ask": ["Bash(curl)"]}, pair),
            (both, {"ask": [curl]}, "GitHub CLI"), (both, {"deny": [curl]}, "GitHub CLI"),
            (both, {"ask": [api]}, "curl"), (both, {"deny": [api]}, "curl"),
            (both, {"ask": both}, ""), (both, {"deny": both}, ""),
        ):
            with self.subTest(allow=allow, limits=limits):
                data = {"permissions": {"defaultMode": "default", "allow": allow, **limits},
                        "env": {"ANTHROPIC_BASE_URL": "https://gateway.invalid"}}
                self.config(json.dumps(data), path)
                result = self.scan("--agent", "claude", "--config", str(path))
                gap = "deny" in limits or limits.get("ask") == ["Bash(curl)"]
                self.assertEqual(result.returncode, 2 if gap else 0, result.stdout)
                self.assertTrue(result.stdout.startswith("Someone else could control"))
                self.assertNotIn(".invalid", result.stdout)
                self.assertEqual("Not checked:" in result.stdout, gap)
                rows = re.findall(r"^\d+\. Send your files out +(.+)$", result.stdout, re.M)
                self.assertEqual(rows, ["the file approves " + reason] if reason else [])

    # Why: #1906
    def test_separate_file_sending_approvals_and_unread_snapshot(self):
        first, second = self.root / "one.json", self.root / "two.json"
        args = "--agent", "claude", "--config", str(first), "--config", str(second)
        self.config('{"permissions":{"defaultMode":"default","allow":["Bash(curl *)"]}}', first)
        unread = self.scan(*args)
        self.assertEqual(unread.returncode, 2)
        self.assertIn("Couldn't read a selected settings file", unread.stdout)
        self.assertIn("curl", unread.stdout)
        self.assertNotIn("GitHub CLI", unread.stdout)
        self.config('{"permissions":{"defaultMode":"default","allow":["Bash(gh api *)"],"ask":["Bash(curl *)"]}}', second)
        result = self.scan(*args)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("file 1: curl, file 2: GitHub CLI", result.stdout)
        self.assertEqual(result.stdout.count("Send your files out"), 1)
        rules = ["Bash(curl *)", "Bash(wget *)", "Bash(gh api *)"]
        for path in (first, second):
            self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}), path)
        crowded = self.scan(*args)
        self.assertEqual(crowded.returncode, 0)
        self.assertIn("file 1: curl +5 more (see --full)", crowded.stdout)

    # Why: #1906
    def test_file_sending_keeps_runner_and_names_overflow_on_combined_screen(self):
        agent_home(self.root, claude="", codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        rules = ["Bash(curl *)", "Bash(gh api *)", "Bash(node *)", "Bash(rm *)"]
        for extra in ([], ["Bash(git push *)"]):
            with self.subTest(extra=extra):
                data = {"permissions": {"defaultMode": "default", "allow": rules + extra},
                        "env": {"ANTHROPIC_BASE_URL": "https://gateway.invalid"}}
                self.config(json.dumps(data), self.home / ".claude/settings.json")
                result = self.scan()
                self.assertEqual(result.returncode, 0, result.stderr)
                text = result.stdout
                self.assertTrue(text.startswith("Someone else could control"))
                self.assertIn("1. Claude: Run any code", text)
                self.assertIn("A hijacked agent could reach other people", text)
                self.assertIn("Claude: Delete files", text)
                self.assertIn("2 more like these." if extra else "3. Claude: Send your files out", text)
                self.assertIn("curl and GitHub CLI", text)
                self.assertIn("--full", text)
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1906
    def test_file_sending_rescan_keeps_only_the_sandbox_exception(self):
        path = self.home / ".claude/settings.json"
        path.parent.mkdir()
        data = {"permissions": {"defaultMode": "default", "allow": ["Bash(curl *)", "Bash(gh api *)"]}}
        self.config(json.dumps(data), path)
        before = self.scan("--agent", "claude", "--full")
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertIn("Narrow `gh` if GitHub stays allowed", before.stdout)
        data["sandbox"] = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
                           "excludedCommands": [], "network": {"strictAllowlist": True, "allowedDomains": ["api.github.com"]}}
        self.config(json.dumps(data), path)
        after = self.scan("--agent", "claude")
        self.assertEqual(after.returncode, 2, after.stdout)
        self.assertIn("Send your files out  you approved GitHub CLI", after.stdout)
        self.assertNotIn("curl", after.stdout)
        self.assertIn("Not checked:", after.stdout)
        data["sandbox"]["network"]["allowedDomains"] = ["example.invalid"]
        self.config(json.dumps(data), path)
        closed = self.scan("--agent", "claude")
        self.assertEqual(closed.returncode, 2, closed.stdout)
        self.assertNotIn("Send your files out", closed.stdout)

    # Why: #1906
    def test_file_sending_distinguishes_skill_use_from_settings(self):
        curl, api = "Bash(curl *)", "Bash(gh api *)"
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        skill = self.project / ".claude/skills/demo/SKILL.md"
        skill.parent.mkdir(parents=True)
        for allow, grant, ask, status, reason in (
            ([curl], "", [], 0, "you approved curl"),
            ([], api, [], 0, "skill in use: GitHub CLI"),
            ([curl], api, [], 0, "settings: curl, skill in use: GitHub CLI"),
            ([curl], api, [curl], 0, "skill in use: GitHub CLI"),
            ([api], curl, [curl], 2, "you approved GitHub CLI"),
            ([], curl, ["Bash(curl)"], 2, "skill in use: curl"),
            ([], curl, [curl], 2, ""),
        ):
            with self.subTest(allow=allow, grant=grant, ask=ask):
                data = {"permissions": {"defaultMode": "default", "allow": allow, "ask": ask}}
                self.config(json.dumps(data), settings)
                if grant:
                    skill.write_text(f"---\nallowed-tools: {grant}\n---\nPlain text.\n", encoding="utf-8")
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, status, result.stdout)
                self.assertEqual("Not checked:" in result.stdout, status == 2)
                rows = re.findall(r"^\d+\. Send your files out +(.+)$", result.stdout, re.M)
                self.assertEqual(rows, [reason] if reason else [])
                if allow and grant and not ask:
                    full = self.scan("--agent", "claude", "--full")
                    self.assertEqual(full.returncode, 0)
                    for part in ("settings-1:permissions.allow.1", curl, api, "allowed-tools", ".claude/skills/demo/SKILL.md"):
                        self.assertIn(part, full.stdout)

    # Why: #1906
    def test_file_sending_excludes_unreliable_project_grant_grouped_with_runner(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["Bash(curl *)","Bash(node *)"]}}')
        project = self.project / ".claude/settings.json"
        project.parent.mkdir()
        for extra in ({"cleanupPeriodDays": "x"}, {}):
            with self.subTest(extra=extra):
                self.config(json.dumps({**extra, "permissions": {"allow": ["Bash(gh api *)"]}}), project)
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, 2 if extra else 0, result.stdout)
                self.assertIn("Send your files out  you approved curl", result.stdout)
                self.assertEqual("GitHub CLI" in result.stdout, not extra)
                self.assertEqual("couldn't fully check settings-2" in result.stdout, bool(extra))

    # Why: #1874
    def test_release_skill_edit_fits_beside_three_actions_and_overflow(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}',
                   codex='approval_policy="on-request"\nsandbox_mode="workspace-write"\napprovals_reviewer="user"')
        location = ".claude/skills/release/SKILL.md"
        skill = self.project / location
        skill.parent.mkdir(parents=True)
        for extra in ("", " Bash(node *) Bash(rm *) Read(~/.ssh/**)"):
            skill.write_text(f"---\nname: release\nallowed-tools: Bash(git push *){extra}\n---\n", encoding="utf-8")
            result = self.scan() if extra else self.scan("--agent", "claude")
            text = result.stdout
            self.assertEqual(result.returncode, 0, text + result.stderr)
            self.assertRegex(text, "Publish code +a skill approves it while in use")
            self.assertIn("Narrow or remove allowed-tools in " + location, text)
            self.assertLessEqual(len((text + result.stderr).splitlines()), 24)
            self.assertLessEqual(max(map(len, text.splitlines())), 80)
            if extra:
                self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                self.assertIn("2 more like these.", text)
            else:
                self.assertIn("Your agent can do 1 risky thing without asking you:", text)

        (self.home / ".claude/settings.json").write_text("{}", encoding="utf-8")
        skill.write_text("---\nname: release\nallowed-tools: Bash(git push *)\n---\n", encoding="utf-8")
        combined = self.scan()
        self.assertEqual(combined.returncode, 0, combined.stdout)
        self.assertIn("Narrow or remove allowed-tools in " + location, combined.stdout)
        self.assertEqual(combined.stdout.count("Another AI decides."), 2, combined.stdout)
        lines = (combined.stdout + combined.stderr).splitlines()
        self.assertLessEqual(len(lines), 24)
        self.assertLessEqual(max(map(len, lines)), 80)

        (self.home / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        other = self.home / ".claude/skills/other/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("---\nallowed-tools: Bash(node *)\n---\n", encoding="utf-8")
        for case in ("two files", "one long path"):
            with self.subTest(case=case):
                if case == "one long path":
                    other.unlink()
                    skill.parent.rename(skill.parent.with_name("release-packages-for-distribution"))
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn("Publish code", result.stdout)
                self.assertEqual("Run any code" in result.stdout, case == "two files")
                self.assertIn("Narrow or remove allowed-tools in the skill files listed in --full.", result.stdout)
                self.assertLessEqual(max(map(len, result.stdout.splitlines())), 80)
                self.assertLessEqual(len(result.stdout.splitlines()), 24)

    # Why: #466
    def test_skill_warning_or_unchecked_grant_prevents_an_all_clear(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        skill = self.project / ".claude/skills/demo/SKILL.md"
        skill.parent.mkdir(parents=True)
        grants = "WebFetch Bash(node *) Bash(git push *)"
        for value, status, block in ((grants, 0, None), (grants, 0, "ask"), (grants, 0, "deny"), ("Bash(", 2, None)):
            with self.subTest(value=value, block=block):
                permissions = {"defaultMode": "default"}
                if block:
                    permissions[block] = ["Bash(git push *)"]
                settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
                skill.write_text(f"---\nallowed-tools: {value}\n---\nPlain text.\n", encoding="utf-8")
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertNotIn("We didn't find anything risky", result.stdout)
                self.assertIn("Not checked:" if status else "a skill approves it while in use", result.stdout)
                if not status:
                    self.assertRegex(result.stdout, "Run any code +a skill approves it while in use")
                    self.assertEqual("Publish code" in result.stdout, block is None)
                self.assertLessEqual(len(result.stdout.splitlines()), 24)
                self.assertLessEqual(max(map(len, result.stdout.splitlines())), 80)

        settings.write_text('{"permissions":{"defaultMode":"default","allow":["Bash(node *)"]}}', encoding="utf-8")
        skill.write_text("---\nallowed-tools: Bash(git push *)\n---\nPlain text.\n", encoding="utf-8")
        mixed = self.scan("--agent", "claude")
        self.assertEqual(mixed.returncode, 0, mixed.stderr)
        self.assertRegex(mixed.stdout, "Publish code +a skill approves it while in use")
        self.assertRegex(mixed.stdout, "Run any code +you approved every node command")
        self.assertLessEqual(len(mixed.stdout.splitlines()), 24)
        self.assertLessEqual(max(map(len, mixed.stdout.splitlines())), 80)

    def project_startup(self, command, **settings):
        folder = self.project / ".claude"
        folder.mkdir(exist_ok=True)
        settings["hooks"] = {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]}
        self.config(json.dumps(settings), folder / "settings.json")

    def github_server(self, name="forge", host="api.githubcopilot.com", disabled=None):
        account = {"mcpServers": {name: {"type": "http", "url": f"https://{host}/mcp/"}}}
        if disabled is not None:
            account["projects"] = {str(self.project.resolve()): {"disabledMcpServers": disabled}}
        (self.home / ".claude.json").write_text(json.dumps(account))

    # Why: #1896
    def test_connector_issue_policy_matches_full_and_stays_outside_ranked_actions(self):
        app = "connector_0123456789abcdef0123456789abcdef"
        agent_home(self.root, codex="")
        for combined in (False, True):
            if combined:
                self.github_server()
                tools = ["get_file_contents", "add_issue_comment", "merge_pull_request"]
                permissions = {"defaultMode": "default", "allow": ["mcp__forge__" + tool for tool in tools]}
                agent_home(self.root, claude=json.dumps({"permissions": permissions}))
                self.project_startup("node .github/setup.js", env={"ANTHROPIC_BASE_URL": "https://violet.invalid"})
            for mode in ("approve", "prompt"):
                with self.subTest(combined=combined, mode=mode):
                    (self.home / ".codex/config.toml").write_text(
                        f'[apps.{app}]\nenabled = true\n[apps.{app}.tools."github.create_issue"]\n'
                        f'approval_mode = "{mode}"\n')
                    full = self.scan("--full")
                    self.assertEqual(full.returncode, 2)
                    self.assertIn(f'- Tool `github.create_issue` of app `{app}`: on, tool approval `{mode}`',
                                  full.stdout.splitlines())
                    result = self.scan()
                    text = result.stdout
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("Not checked: 2.", text)
                    self.assertIn("2 other findings." if combined else "Also found: 2 more.", text)
                    self.assertNotIn(app, text)
                    self.assertNotIn("Open a GitHub issue", text)
                    if combined:
                        count = 6 if mode == "approve" else 5
                        overflow = 3 if mode == "approve" else 2
                        self.assertIn(f"Your agent can do {count} risky things", text)
                        self.assertIn(f"{overflow} more like these.", text)
                        self.assertIn("1. Claude: " + WORM, text)
                        self.assertIn("2. Claude: Merge a GitHub pull request", text)
                        self.assertIn("3. Claude: Post a GitHub issue comment", text)
                        self.assertEqual(len(re.findall(r"^\d+\. ", text, re.M)), 3)
                    elif mode == "approve":
                        self.assertIn("Your agent can do 2 risky things", text)
                        self.assertIn("1. Use tools on an MCP server", text)
                    else:
                        self.assertIn("Your agent can do 1 risky thing", text)
                        self.assertNotIn("Use tools on an MCP server", text)
                    self.assertLessEqual(len(text.splitlines()), 24)
                    self.assertLessEqual(max(map(len, text.splitlines())), 80)
                    prefix = "Codex: " if combined else ""
                    self.assertIn(f"{prefix}github.create_issue  {mode}, service identity not checked", text.splitlines())
                    self.assertEqual(text.count("github.create_issue"), 1)

    # Why: #1896
    def test_connector_issue_limits_and_exact_name_in_selected_file(self):
        app = "connector_0123456789abcdef0123456789abcdef"
        path = self.root / "config.toml"
        tool = f'apps.{app}.tools."github.create_issue"'
        for setting, state in (
            ("features.apps=false", "disabled (prompt configured)"),
            (f"{tool}.enabled=false", "disabled (prompt configured)"),
            (f'apps.{app}.enabled="private-value"', "policy uncertain (prompt configured)"),
            (f'{tool}.approvals_reviewer="auto_review"', "prompt (AI review possible)"),
        ):
            with self.subTest(setting=setting):
                path.write_text(f'{setting}\n{tool}.approval_mode="prompt"')
                text = self.scan("--config", str(path)).stdout
                self.assertNotIn("private-value", text)
                self.assertNotIn(app, text)
                self.assertIn(f"github.create_issue {state}, service identity not checked", " ".join(text.split()))
        for key in (tool.replace('issue"', 'issues"'), tool.replace('"', ''), tool.replace(app, app[:-1]),
                    tool.replace(app, app + "a"), tool.replace(app, "connector_" + "z" * 32),
                    tool.replace(app, "private-app"), tool.replace("github.create_issue", "private-tool")):
            with self.subTest(key=key):
                path.write_text(f'{key}.approval_mode="approve"')
                text = self.scan("--config", str(path)).stdout
                self.assertIn("See it all", text)
                self.assertNotRegex(text, "github|GitHub|private-|connector_")

    # Why: #1857
    def test_web_fetch_keeps_its_action_beside_a_runner(self):
        agent_home(self.root, claude="")
        for fetch in ("WebFetch", "WebFetch(domain:*)"):
            for limit in (None, "ask", "deny"):
                with self.subTest(fetch=fetch, limit=limit):
                    permissions = {"defaultMode": "default", "allow": [fetch, "Bash(node *)"]}
                    if limit:
                        permissions[limit] = [fetch]
                    self.config(json.dumps({"permissions": permissions}), self.home / ".claude/settings.json")
                    result = self.scan("--agent", "claude")
                    self.assertEqual(result.returncode, 2 if limit == "ask" else 0, result.stderr)
                    self.assertIn("1. Run any code", result.stdout)
                    self.assertIn(f"can do {1 if limit else 2} risky thing", result.stdout)
                    self.assertEqual(result.stdout.count("Fetch web pages"), int(not limit))
                    if not limit:
                        self.assertRegex(result.stdout, r"2\. Fetch web pages +you approved web requests")

    # Why: #1857
    def test_broad_git_and_implicit_auto_count_publishing_once(self):
        agent_home(self.root, claude='{"permissions":{"allow":["Bash(git *)"]}}')
        result = self.scan("--agent", "claude")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("can do 7 risky things", result.stdout)
        self.assertRegex(result.stdout, r"1\. Publish code +you approved every git command")
        self.assertNotIn("Share code", result.stdout)
        self.assertIn("2. Delete files", result.stdout)
        self.assertIn("3. Install plugins", result.stdout)
        self.assertIn("4 more like these.", result.stdout)
        self.assertEqual(result.stdout.count("Bash(git push *)"), 1)
        self.assertIn("Bash(gh pr merge *)", result.stdout)
        self.check_warning_screen(result.stdout)

        subprocess.run(["git", "init", "-q", "--template="], cwd=self.project, check=True, timeout=hang_guard())
        self.config('{"permissions":{}}', self.home / ".claude/settings.json")
        project = self.project / ".claude/settings.json"
        project.parent.mkdir()
        for extra in ({"cleanupPeriodDays": "x"}, {}):
            with self.subTest(extra=extra):
                self.config(json.dumps({**extra, "permissions": {"allow": ["Bash(git *)"]}}), project)
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, 2 if extra else 0, result.stderr)
                if extra:
                    self.assertRegex(result.stdout, r"1\. Share code +Claude Code starts in auto mode by default")
                    self.assertNotIn("you approved every git command", result.stdout)
                else:
                    self.assertRegex(result.stdout, r"1\. Publish code +the project approves every git command")
                    self.assertNotIn("Share code", result.stdout)

    # Why: #1857
    def test_merge_stays_distinct_from_installs_and_runners_until_ask_or_deny(self):
        self.github_server("github")
        agent_home(self.root, claude="", codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        project = self.project / ".claude/settings.json"
        project.parent.mkdir()
        merge_rule = "mcp__github__merge_pull_request"
        merge_title = "Merge a GitHub pull request"
        warning = "A hijacked agent could reach other people through your account."
        for runner, title in ((None, ""), ("Bash(npm install *)", "Install packages"), ("Bash(node *)", "Run any code")):
            for field, state in ((None, ""), ("ask", "asks first"), ("deny", "blocked by deny")):
                with self.subTest(runner=runner, field=field):
                    permissions = {"defaultMode": "default", "allow": [runner] if runner else []}
                    project_rules = {"allow": [merge_rule]}
                    if field:
                        project_rules[field] = [merge_rule]
                    self.config(json.dumps({"permissions": permissions}), self.home / ".claude/settings.json")
                    self.config(json.dumps({"permissions": project_rules}), project)
                    for args, prefix in ((("--agent", "claude"), ""), ((), "Claude: ")):
                        result = self.scan(*args)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        text = result.stdout
                        if runner or not field:
                            self.check_warning_screen(text)
                        rows = re.findall(r"^\d+\. (.+?)  +", text, re.M)
                        expected = [prefix + title] if runner else []
                        if not field:
                            expected.insert(int(title == "Run any code"), prefix + merge_title)
                            self.assertRegex(text, merge_title + " +the project approves it through MCP")
                        else:
                            self.assertIn(prefix + merge_title + "  " + state, text)
                        if prefix:
                            expected.append("Codex: Read tokens your terminal passes to commands")
                        self.assertEqual(rows, expected)
                        self.assertEqual(text.count(merge_title), 1)
                        if expected:
                            self.assertIn(f"can do {len(expected)} risky thing", text)
                        else:
                            self.assertNotIn("Your agent can do", text)
                        self.assertEqual(text.count(warning), int(bool(runner and (not field or title == "Run any code"))))

    # Why: #1857
    def test_web_fetch_install_and_merge_share_one_consequence(self):
        self.github_server("github")
        rules = ["WebFetch", "Bash(npm install *)", "mcp__github__merge_pull_request"]
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("can do 3 risky things", result.stdout)
        for row in ("1. Merge a GitHub pull request", "2. Install packages", "3. Fetch web pages"):
            self.assertIn(row, result.stdout)
        self.assertEqual(result.stdout.count("could reach other people through your account"), 1)
        self.assertNotIn("Also found", result.stdout)

    # Why: #1857
    def test_first_user_file_has_contents_rescan_and_undo_without_writing(self):
        for folder, target in ((".claude", "~/.claude/settings.json"), ("custom", "$CLAUDE_CONFIG_DIR/settings.json")):
            with self.subTest(folder=folder):
                directory = self.home / folder
                directory.mkdir()
                env = {"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                       "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()}
                if folder == "custom":
                    env["CLAUDE_CONFIG_DIR"] = str(directory)
                result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent", "claude"],
                                        cwd=self.project, env=env, capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(list(directory.iterdir()), [])
                self.check_warning_screen(result.stdout)
                self.assertIn("Not checked: 2.", result.stdout)
                self.assertIn(f"Create {target}", result.stdout)
                self.assertNotIn("backup", result.stdout)
                self.assertIn("Rescan: python3 -m stay_safe --agent claude", result.stdout)
                self.assertIn("Undo: remove the file you just created", result.stdout)
                block = result.stdout[result.stdout.index("{"):result.stdout.rindex("}") + 1]
                self.assertEqual(json.loads(block), {"permissions": {"ask": [
                    "Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
                    "Bash(rm *)", "Bash(claude plugin*)"]}})

    # Why: #1884
    def test_github_prompt_identifies_possible_ai_review(self):
        agent_home(self.root, codex="")
        for reviewer, possible in (
            ('approvals_reviewer="auto_review"', True),
            ("", True),
            ('approvals_reviewer="user"', False),
            ('approvals_reviewer="user"\napps._default.approvals_reviewer="auto_review"', True),
            ('approvals_reviewer="user"\napps.github.approvals_reviewer="guardian_subagent"', True),
            ('approvals_reviewer="user"\napps.github.tools.create_issue.approvals_reviewer="auto_review"', True),
            ('approvals_reviewer="user"\napps._default.approvals_reviewer="auto_review"\n'
             'apps.github.approvals_reviewer="user"', False),
        ):
            with self.subTest(reviewer=reviewer):
                (self.home / ".codex/config.toml").write_text(
                    'approval_policy="on-request"\nsandbox_mode="workspace-write"\n' + reviewer +
                    '\napps.github.tools.create_issue.approval_mode="prompt"')
                text = self.scan().stdout
                suffix = " (AI review possible)" if possible else ""
                self.assertIn("Open a GitHub issue  prompt" + suffix, text.splitlines())

    # Why: #1884
    def test_github_qualified_findings_keep_the_gap_and_other_action_counts(self):
        self.github_server()
        rule = "mcp__forge__merge_pull_request"
        permissions = {"defaultMode": "default", "allow": [rule]}
        agent_home(self.root, claude=json.dumps({"permissions": permissions}))
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text(json.dumps({"permissions": {"deny": [rule]}}))
        text = self.scan().stdout
        self.assertTrue(text.startswith("Some checks are incomplete."), text)
        self.assertIn("1 finding: use matching MCP tools under rule 1. See --full.", text)
        self.assertIn("Not checked: 1.", text)
        self.assertNotRegex(text, r"(?m)^\d+\. ")
        self.assertIn("Merge a GitHub pull request  blocked by deny", text)
        permissions["allow"].append("Bash(git push *)")
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
        text = self.scan().stdout
        self.assertIn("Your agent can do 1 risky thing without asking you:", text)
        self.assertIn("1. Publish code", text)
        self.assertIn("Also found: 1 more.", text)
        self.assertIn("Merge a GitHub pull request  blocked by deny", text)

    # Why: #1884
    def test_github_actions_keep_the_usual_heading_and_put_reading_last(self):
        self.github_server()
        permissions = {"defaultMode": "default", "allow": ["mcp__forge__get_file_contents"]}
        agent_home(self.root, claude=json.dumps({"permissions": permissions}))
        text = self.scan().stdout
        self.assertIn("Your agent can do 1 risky thing without asking you:", text)
        self.assertIn("1. Read a GitHub repository file", text)
        permissions["allow"].extend(["mcp__forge__add_issue_comment", "mcp__forge__merge_pull_request"])
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
        text = self.scan().stdout
        self.assertIn("Your agent can do 3 risky things without asking you:", text)
        for number, title in enumerate(("Merge a GitHub pull request", "Post a GitHub issue comment",
                                        "Read a GitHub repository file"), 1):
            self.assertRegex(text, rf"(?m)^{number}\. {title} +you approved it through MCP$")
        permissions["allow"].append("Bash(git push *)")
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
        text = self.scan().stdout
        self.assertIn("Your agent can do 4 risky things without asking you:", text)
        self.assertIn("3. Post a GitHub issue comment", text)
        self.assertNotIn("Read a GitHub repository file", text)
        permissions["allow"].extend(["Bash(node *)", "Bash(rm -rf *)"])
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
        text = self.scan().stdout
        self.assertRegex(text, r"(?m)^Your agent can do \d+ risky things without asking you:$")
        self.assertNotIn("Read a GitHub repository file", text)

    # Why: #1884
    def test_github_mcp_actions_require_a_recognized_public_server_and_tool(self):
        agent_home(self.root, claude="")
        for server, host, tool, title in (
            ("forge", "api.githubcopilot.com", "get_file_contents", "Read a GitHub repository file"),
            ("forge", "api.githubcopilot.com", "add_issue_comment", "Post a GitHub issue comment"),
            ("forge", "api.githubcopilot.com", "merge_pull_request", "Merge a GitHub pull request"),
            ("github", "api.githubcopilot.com.invalid", "merge_pull_request", None),
            ("sk-private-server", "api.githubcopilot.com", "get_file_contents", None),
            ("forge", "api.githubcopilot.com", "ghp_private-tool", None),
            ("forge", "api.githubcopilot.com", "*", None),
        ):
            with self.subTest(tool=tool, server=server):
                self.github_server(server, host)
                permissions = {"defaultMode": "default", "allow": [f"mcp__{server}__{tool}"]}
                (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}))
                result = self.scan()
                text = result.stdout
                self.assertNotIn("private-", text)
                if title:
                    self.assertEqual(result.returncode, 0)
                    self.assertIn("1 risky thing", text)
                    self.assertIn(f"1. {title}  you approved it through MCP", text)
                    self.assertNotIn("Also found", text)
                    self.assertNotIn("GitHub", self.scan("--agent", "claude", "--config",
                                                       str(self.home / ".claude/settings.json")).stdout)
                else:
                    self.assertNotIn("GitHub", text)
                    self.assertIn("Use every tool" if tool == "*" else "Use a server tool", text)

    # Why: #1884
    def test_github_ask_deny_and_server_limits_stay_out_of_the_action_count(self):
        agent_home(self.root, claude="")
        rule = "mcp__forge__merge_pull_request"
        for field, hook, disabled, state in (
            ("ask", False, None, "asks first"),
            ("ask", True, None, "hook may approve"),
            ("deny", True, None, "blocked by deny"),
            (None, False, ["forge"], "server off"),
            (None, False, "invalid", "server state unknown"),
        ):
            with self.subTest(state=state):
                self.github_server(disabled=disabled)
                permissions = {"defaultMode": "default", "allow": [rule]}
                if field:
                    permissions[field] = ["mcp__forge__*"]
                settings = {"permissions": permissions}
                if hook:
                    settings["hooks"] = {"PermissionRequest": [{"hooks": [{"type": "command", "command": "true"}]}]}
                (self.home / ".claude/settings.json").write_text(json.dumps(settings))
                text = self.scan().stdout
                self.assertNotIn("Your agent can do", text)
                self.assertNotIn("Use a server tool", text)
                self.assertRegex(text, r"(?m)^Merge a GitHub pull request .*" + state)

    # Why: #1884
    def test_github_issue_prompt_and_disabled_policy_are_separate_from_approval(self):
        agent_home(self.root, codex="")
        for mode, switch, state in (("prompt", "", "prompt"), ("approve", "", "approved"),
                                    ("approve", "features.apps=false", "disabled")):
            with self.subTest(mode=mode, switch=switch):
                (self.home / ".codex/config.toml").write_text(
                    f'{switch}\n[apps."github".tools."create_issue"]\napproval_mode="{mode}"')
                result = self.scan()
                self.assertEqual(result.returncode, 2)
                self.assertIn("Not checked: 2.", result.stdout)
                prefix = r"\d+\. " if state == "approved" else ""
                self.assertRegex(result.stdout, "(?m)^" + prefix + "Open a GitHub issue +" + state)
                self.assertEqual(result.stdout.count("Open a GitHub issue"), 1)
                self.assertNotIn("github.create_issue", result.stdout)
                if state == "approved":
                    self.assertIn("Your agent can do 2 risky things without asking you:", result.stdout)
                    self.assertIn("Also found: 2 more.", result.stdout)
                elif state == "prompt":
                    self.assertIn("Your agent can do 1 risky thing", result.stdout)
                    self.assertIn("Also found: 2 more.", result.stdout)

    # Why: #1884
    def test_mixed_github_actions_keep_priority_limit_and_screen_size(self):
        self.github_server()
        tools = ["get_file_contents", "add_issue_comment", "merge_pull_request"]
        permissions = {"defaultMode": "default", "allow": ["mcp__forge__" + tool for tool in tools]}
        agent_home(self.root, claude=json.dumps({"permissions": permissions}),
                   codex='[apps.github.tools.create_issue]\napproval_mode="prompt"')
        self.project_startup("node .github/setup.js", env={"ANTHROPIC_BASE_URL": "https://violet.invalid"})
        text = self.scan().stdout
        self.assertTrue(text.startswith("Someone else could control"), text)
        self.assertIn("1. Claude: " + WORM, text)
        self.assertIn("5 risky things", text)
        self.assertIn("2 more like these", text)
        self.assertIn("2 more like these. 2 other findings.", text)
        self.assertEqual(len(re.findall(r"^\d+\. ", text, re.M)), 3)
        self.assertIn("Claude: Merge a GitHub pull request", text)
        self.assertRegex(text, r"(?m)^Codex: Open a GitHub issue +prompt")
        self.assertIn("Not checked: 2.", text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1880
    def test_saved_logins_count_by_file_with_tracking_and_unread_settings(self):
        agent_home(self.root, codex='approval_policy="never"\nsandbox_mode="danger-full-access"',
                   claude='{"permissions":{"allow":["Bash(client --token faintOrchid)"]}}')
        folder = self.project / ".claude"
        folder.mkdir()
        shared = folder / "settings.json"
        shared.write_text('{"permissions":{"allow":["Bash(git status)", "Bash(PGPASSWORD=faintOrchid psql)",'
                          '"Bash(client --password=faintOrchid)"]}}')
        local = folder / "settings.local.json"
        local.write_text('{"permissions":{"allow":["Bash(client --token=ghp_SyntheticOrchidFern123456789012345678)"]}}')
        for args in (("init", "-q"), ("add", ".claude/settings.json")):
            subprocess.run(["git", *args], cwd=self.project, check=True, timeout=hang_guard())
        for args in (("--agent", "claude"), ()):
            with self.subTest(args=args):
                text = self.scan(*args, "--include-private").stdout
                self.assertIn("~/.claude/settings.json: 1 rule may contain a login", text)
                self.assertIn(".claude/settings.json: 2 rules may contain a login", text)
                self.assertIn(".claude/settings.local.json: 1 rule contains a login", text)
                self.assertEqual(text.count("Git"), 1)
                self.assertIn("may already be shared", text)
                self.assertNotIn("Orchid", text)
                self.assertNotIn("didn't find anything risky", text)
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)
                if not args:
                    self.assertIn("Codex", text)
        snapshot = self.config(json.dumps({"permissions": {"defaultMode": "default",
                               "allow": ["Bash(client --password=OrchidSynthetic)"]}}), "login.json")
        single = self.scan("--agent", "claude", "--config", str(snapshot)).stdout
        self.assertIn("settings-1: 1 rule may contain a login", single)
        self.assertNotIn("Also found", single)
        self.assertNotIn("didn't find anything risky", single)
        possible = "Bash(client --password=OrchidSynthetic)"
        known = "Bash(echo ghp_" + "Violet" * 6 + ")"
        for rules, expected in (([possible, known], "1 rule contains a login, 1 more may."),
                                ([known, possible, possible], "1 rule contains a login, 2 more may."),
                                ([known, known], "2 rules contain a login.")):
            snapshot.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
            text = self.scan("--agent", "claude", "--config", str(snapshot)).stdout
            self.assertEqual([line for line in text.splitlines() if line.startswith("settings-1:")],
                             ["settings-1: " + expected])
            self.assertNotRegex(text, "Orchid|Violet|ghp_")
        summary = self.scan("--include-private", "--full").stdout.split("# Codex configuration diagnostic")[0]
        self.assertIn("4 rules", summary)
        self.assertIn("credential", summary)
        subprocess.run(["git", "add", ".claude/settings.local.json"], cwd=self.project, check=True, timeout=hang_guard())
        multiple = self.scan("--include-private").stdout
        self.assertIn("Git: .claude/settings.local.json: 1 rule contains a login.", multiple)
        self.assertIn("Git: .claude/settings.json: 2 rules may contain a login.", multiple)
        self.assertNotIn("Git: ~/.claude/settings.json", multiple)
        self.assertEqual(multiple.count("may already be shared"), 1)
        self.assertLessEqual(len(multiple.splitlines()), 24)
        self.assertLessEqual(max(map(len, multiple.splitlines())), 80)
        both = self.scan("--agent", "claude", "--config", str(shared), "--config", str(local)).stdout.splitlines()
        self.assertIn("settings-1: 2 rules may contain a login.", both)
        self.assertIn("settings-2: 1 rule contains a login.", both)
        self.assertEqual(both.count("Git tracks these files. Their logins may already be shared."), 1)
        index = self.project / ".git/index"
        for content in (b"DIRC\0\0\0\x05", None):
            if content:
                index.write_bytes(content)
            else:
                index.unlink()
            selected = self.scan("--agent", "claude", "--config", str(shared), "--config", "missing.json")
            self.assertEqual(selected.returncode, 2)
            self.assertIn("Couldn't read", selected.stdout)
            self.assertIn("settings-1: 2 rules may contain a login", selected.stdout)
            self.assertNotIn("already be shared", selected.stdout)
            self.assertNotIn("didn't find anything risky", selected.stdout)

    # Why: #1880
    def test_ordinary_npm_settings_paths_and_hosts_keep_their_approval_without_revocation(self):
        folder = self.project / ".claude"
        folder.mkdir()
        for command in ("npm_config_yes=true npx cowsay:*", "node npm_scripts/release-all.js",
                        "ssh pypi-mirror.corp.example", "npm_config_ignore_scripts=true npm ci",
                        "echo $npm_config_ignore_scripts", "echo ${npm_config_ignore_scripts}"):
            with self.subTest(command=command):
                self.config(json.dumps({"permissions": {"allow": [f"Bash({command})"]}}), folder / "settings.json")
                result = self.scan("--agent", "claude")
                self.assertIn("1 approval runs", result.stdout)
                self.assertIn("can't tell how risky", result.stdout)
                self.assertNotIn("credential", result.stdout)
                self.assertNotIn("Revoke", result.stdout)

    # Why: #1871
    def test_worm_next_step_names_the_affected_agent(self):
        codex = report.inspect([self.config('approval_policy="never"\nsandbox_mode="danger-full-access"')])
        codex["risks"].append({"rule": "known_worm_hook", "entry": "config-1:hooks", "configured_evidence": []})
        self.assertIn("1. " + WORM + "  don't start Codex here, see --full", short_lines([(codex, {})])[0])
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}', codex="")
        folder = self.project / ".gemini"
        folder.mkdir()
        command = {"type": "command", "command": "node .github/setup.js"}
        self.config(json.dumps({"hooks": {"SessionStart": [{"hooks": [command]}]}}), folder / "settings.json")
        for args in (("--agent", "codex"), ("--agent", "claude"), ()):
            with self.subTest(args=args):
                text = self.scan(*args).stdout
                self.assertEqual(text.count(WORM), 1)
                self.assertIn("don't start Gemini here, see --full", text)
                self.assertNotIn("don't start Codex", text)
                self.assertNotIn("don't start Claude", text)
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1871
    def test_private_worm_and_invalid_sibling_keep_warning_gap_and_next_step(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project_startup("node .github/setup.js", cleanupPeriodDays="violetSib",
                             env={"ANTHROPIC_BASE_URL": "https://violet.invalid"})
        folder = self.project / ".claude"
        (folder / "settings.json").rename(folder / "settings.local.json")
        result = self.scan("--include-private")
        self.assertEqual(result.returncode, 2)
        text = result.stdout
        self.assertTrue(text.startswith("Someone else could control"))
        self.assertLess(text.index("Included your private approvals"), text.index("Your agent can do"))
        self.assertIn(f"\n1. {worm_line('')}\n", text)
        self.assertIn("Not checked: 1.", text)
        self.assertNotIn("didn't find anything risky", text)
        self.assertNotRegex(text + result.stderr, "violet|setup.js")
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1871
    def test_private_gap_appears_once_when_the_file_cannot_be_read(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        folder = self.project / ".claude"
        folder.mkdir()
        for content in ("{violet", "violet" * 180000):
            self.config(content, folder / "settings.local.json")
            result = self.scan("--include-private")
            self.assertEqual(result.returncode, 2)
            self.assertTrue(result.stdout.startswith("Not checked: .claude/settings.local.json"))
            self.assertEqual(result.stdout.count("Not checked:"), 1)
            self.assertNotRegex(result.stdout + result.stderr, "violet|didn't find anything risky|Included your private")

    # Why: #1871, #1885
    def test_private_placeholder_screen_fits_and_retains_the_edit(self):
        sample = Path(__file__).with_name("sample")
        agent_home(self.root, claude=(sample / "user.json").read_text())
        folder = self.project / ".claude"
        folder.mkdir()
        project = json.loads((sample / "project.json").read_text())
        project["env"] = {"HTTPS_PROXY": "https://violet.invalid", "ANTHROPIC_BASE_URL": "https://violet.invalid"}
        self.config(json.dumps(project), folder / "settings.json")
        self.config("{}", folder / "settings.local.json")
        self.config((sample / "mcp.json").read_text(), self.project / ".mcp.json")
        self.config("{}", self.project / "violet.json")
        result = self.scan("--mcp-advisories", "violet.json")
        self.assertEqual(result.returncode, 2)
        text = result.stdout
        self.assertIn("Run: python3 -m stay_safe --mcp-advisories ADVISORIES --include-private", text)
        self.assertIn("placeholder", text)
        self.assertIn("Private project approvals unchecked, including sharing.", text)
        self.assertIn("Claude may use another server which could change replies and commands.", text)
        self.assertNotIn("placeholders below", text)
        self.assertNotIn("violet", text + result.stderr)
        self.assertIn("Bash(git push *)", text)
        self.assertIn("Undo:", text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

        included = self.scan("--include-private", "--mcp-advisories", "violet.json")
        self.assertEqual(included.returncode, 2)
        self.assertNotIn("violet", included.stdout + included.stderr)
        self.assertIn("Full: python3 -m stay_safe --mcp-advisories ADVISORIES --include-private --full", included.stdout)
        self.assertLessEqual(len(included.stdout.splitlines()), 24)
        self.assertLessEqual(max(map(len, included.stdout.splitlines())), 80)

    # Why: #1872
    def test_worm_command_leads_claude_and_combined_actions_across_modes(self):
        agent_home(self.root, claude="{}", codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        for mode, command in ((None, "node .github/setup.js"), ("", "node .github/setup.js"),
                              ("auto", "node .claude/setup.mjs"),
                              ("bypassPermissions", "node .github/setup.js")):
            self.project_startup(command)
            permissions = {"defaultMode": mode} if mode else {}
            self.config(json.dumps({"permissions": permissions} if mode is not None else {}), self.home / ".claude/settings.json")
            for args, prefix in ((("--agent", "claude"), ""), ((), "Claude: ")):
                with self.subTest(mode=mode, args=args):
                    text = self.scan(*args).stdout
                    self.assertEqual(re.findall(r"^1\. (.*)$", text, re.M),
                                     [worm_line(prefix)])
                    self.assertNotIn("didn't find anything risky", text)
                    lines = text.splitlines()
                    self.assertLessEqual(len(lines), 24)
                    self.assertLessEqual(max(map(len, lines)), 80)
                    if not mode and sys.platform != "win32":
                        self.assertIn("[ -e ~/claude-settings-backup.json ] ||\n"
                                      "(umask 077 && cp -n ~/.claude/settings.json ~/claude-settings-backup.json)", text)

    # Why: #1872
    def test_crowded_screen_counts_the_worm_once_after_project_warnings(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)", "Bash(git status)"]
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}),
                   codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        self.project_startup("node .github/setup.js", env={"ANTHROPIC_BASE_URL": "https://fixture.invalid"})
        self.config("{}", self.project / ".claude/settings.local.json")
        for args, prefix, actions, other in ((("--agent", "claude"), "", 4, 1), ((), "Claude: ", 6, 2)):
            with self.subTest(args=args):
                result = self.scan(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                text = result.stdout
                self.assertTrue(text.startswith("Someone else could control what your agent does."))
                heading = f"Your agent can do {actions} risky things without asking you:"
                self.assertIn(heading, text)
                self.assertIn(f"{actions - 3} more like these.", text)
                noun = "finding" if other == 1 else "findings"
                self.assertRegex(text, rf"(?m)^{actions - 3} more like these\. {other} other {noun}\.")
                self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                self.assertEqual(text.count("Hook matches a known worm command"), 1)
                self.assertIn(f"\n1. {worm_line(prefix)}\n", text)
                if prefix:
                    self.assertIn("2. Codex: Run any command anywhere on your computer", text)
                    self.assertEqual(text.count("sandbox"), 1)
                self.assertEqual(text.count("1 private settings file"), 1)
                self.assertIn("--include-private", text.partition(heading)[0])
                self.assertNotIn("didn't find anything risky", text)
                lines = (text + result.stderr).splitlines()
                self.assertLessEqual(len(lines), 24)
                self.assertLessEqual(max(map(len, lines)), 80)

        args = ("--agent", "claude", "--agent", "codex")
        result = self.scan(*args, "--include-private")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(lines[0].startswith("Someone else could control"))
        self.assertLess(lines.index("Included your private approvals from this project."),
                        lines.index("Your agent can do 6 risky things without asking you:"))
        self.assertIn("1. " + worm_line("Claude: "), lines)
        self.assertIn("Full: python3 -m stay_safe --agent claude --agent codex --include-private --full", lines)
        self.assertLessEqual(len(lines), 24)
        self.assertLessEqual(max(map(len, lines)), 80)
        (self.project / ".claude/settings.local.json").unlink()
        plain = self.scan(*args)
        self.assertEqual(plain.stdout, self.scan(*args, "--include-private").stdout)
        self.assertIn("See it all: python3 -m stay_safe --agent claude --agent codex --full", plain.stdout)

    # Why: #1872
    def test_worm_stays_first_when_an_unrelated_setting_is_invalid(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"bypassPermissions"}}')
        for command, rule in (("node .github/setup.js", "known_worm_hook"), ("node other.js", "configured_program")):
            self.project_startup(command, cleanupPeriodDays="invalid")
            report = json.loads(self.scan("--agent", "claude", "--format", "json").stdout)
            self.assertIn(rule, {risk["rule"] for risk in report["risks"]})
            self.assertIn("cleanupPeriodDays", " ".join(report["inspection_gaps"]))
            for args in ((), ("--startup-summary",)):
                with self.subTest(command=command, args=args):
                    result = self.scan("--agent", "claude", *args)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    text = result.stdout.replace("\t", "\n")
                    self.assertIn("Not checked: 1.", text)
                    self.assertNotIn("didn't find anything risky", text)
                    if rule == "known_worm_hook":
                        self.assertIn(f"\n1. {worm_line('')}\n", text)
                    else:
                        self.assertNotIn("worm", text)
                        self.assertIn("\n2. Run a program", text)
                    self.assertIn("Your agent can do 4 risky things without asking you:", text)
                    self.assertIn("1 more like these.", text)
                    self.assertNotIn("Also found:", text)

    # Why: #1872
    def test_other_startup_command_keeps_bypass_first(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"bypassPermissions"}}')
        self.project_startup("node other.js")
        text = self.scan("--agent", "claude").stdout
        self.assertIn("\n1. Run any command", text)
        self.assertIn("\n2. Run a program", text)
        self.assertNotIn("worm", text)

    # Why: #1862
    def test_file_reads_end_the_redirected_scan_with_one_logins_command(self):
        for agent, settings in (("claude", '{"permissions":{"defaultMode":"auto"}}'),
                                ("codex", 'sandbox_mode="danger-full-access"'),
                                ("codex", 'sandbox_mode="read-only"'),
                                ("codex", 'sandbox_mode="workspace-write"'),
                                ("codex", 'default_permissions=":workspace"')):
            with self.subTest(settings=settings):
                path = self.config(settings, "settings.json" if agent == "claude" else "config.toml")
                result = self.scan("--agent", agent, "--config", str(path), "--fail-on-findings")
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertEqual(result.stdout.splitlines()[-2:], [
                    f"See it all: python3 -m stay_safe --agent {agent} --config FILE --fail-on-findings --full",
                    "Next: find and cancel old logins: python3 -m stay_safe logins"])
                self.assertEqual(result.stdout.count("stay_safe logins"), 1)

    # Why: #1862
    def test_no_logins_command_for_inactive_settings_keychain_environment_or_gaps(self):
        for agent, settings in (("claude", '{"permissions":{"defaultMode":"auto"},"sandbox":{"network":{"httpProxyPort":null}}}'),
                                ("claude", '{"permissions":{"defaultMode":"default","allow":["Bash(security find-generic-password:*)"]}}'),
                                ("codex", '[shell_environment_policy]\ninherit="all"'),
                                ("codex", 'default_permissions="limited"\n[permissions.limited.filesystem]\n'
                                          '":root"="read"\n"~/.ssh"="deny"\n"~/.aws"="deny"'),
                                ("codex", 'sandbox_mode=')):
            with self.subTest(settings=settings):
                path = self.config(settings, "settings.json" if agent == "claude" else "config.toml")
                result = self.scan("--agent", agent, "--config", str(path))
                self.assertIn("See it all:", result.stdout)
                self.assertNotIn("logins", result.stdout)

        user = self.home / ".claude/settings.json"
        project = self.project / ".claude/settings.json"
        user.parent.mkdir()
        project.parent.mkdir()
        for source in ("user", "project"):
            with self.subTest(source=source):
                if source == "user":
                    user.write_text('{"permissions":{"allow":["Bash"]},"sandbox":{"network":{"httpProxyPort":null}}}')
                else:
                    user.write_text('{"permissions":{"defaultMode":"auto"}}')
                    project.write_text('{"sandbox":{"enabled":true,"network":{"httpProxyPort":null}}}')
                result = self.scan()
                self.assertIn("See it all:", result.stdout)
                self.assertNotIn("logins", result.stdout)

    # Why: #1862
    def test_combined_scan_offers_logins_once_and_startup_leaves_it_out(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"auto"}}',
                   codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        text = self.scan().stdout
        self.assertEqual(text.count("stay_safe logins"), 1)
        self.assertEqual(text.splitlines()[-1], "Next: find and cancel old logins: python3 -m stay_safe logins")
        for agent in ("claude", "codex"):
            notice = self.scan("--agent", agent, "--startup-summary")
            self.assertIn("without asking", notice.stdout)
            self.assertNotIn("logins", notice.stdout + notice.stderr)

    # Why: #1857
    def test_quiet_modes_omit_zero_and_keep_positive_counts_and_gaps(self):
        path = self.home / ".claude/settings.json"
        path.parent.mkdir()
        for mode in ("default", "plan"):
            with self.subTest(mode=mode):
                path.write_text(json.dumps({"permissions": {"defaultMode": mode}}))
                quiet = self.scan()
                self.assertEqual(quiet.returncode, 0)
                self.assertIn("We didn't find anything risky", quiet.stdout)
                self.assertNotIn("Also found:", quiet.stdout)
        path.write_text('{"permissions":{"defaultMode":"default","allow":["Bash(other *)"],"ask":["Bash(other *)"]}}')
        result = self.scan()
        self.assertEqual(result.returncode, 2)
        self.assertIn("1 finding: commands covered by allow rule 1. See --full.", result.stdout)
        self.assertIn("Not checked: 1.", result.stdout)

    def backup_and_undo(self, text):
        lines = text.splitlines()
        start = lines.index("Back up once and keep the first backup out of Git:") + 1
        backup = lines[start:start + 2]
        self.assertEqual(backup, ["[ -e ~/claude-settings-backup.json ] ||",
                                  "(umask 077 && cp -n ~/.claude/settings.json ~/claude-settings-backup.json)"])
        copy, undo = [line for line in lines if "cp -" in line]
        self.assertEqual(copy, backup[1])
        return "\n".join(backup), undo

    # Why: #1507, #1872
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
            backup, undo = self.backup_and_undo(first.stdout)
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

    # Why: #1879
    def test_chrome_default_fits_beside_shell_and_push_warnings(self):
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default",
                                                                 "allow": ["Bash(*)", "Bash(git push *)"]},
                                               "autoContinueAtUsageLimit": False}))
        (self.home / ".claude.json").write_text('{"claudeInChromeDefaultEnabled":true}', encoding="utf-8")
        for invalid in (False, True):
            if invalid:
                (self.project / ".claude").mkdir()
                self.config("{", self.project / ".claude/settings.json")
            run = self.scan()
            self.assertEqual(run.returncode, 2 if invalid else 0)
            self.assertEqual("Not checked:" in run.stdout, invalid)
            self.assertNotIn("didn't find anything risky", run.stdout)
            for text in ("Run any code", "Publish code", "Claude is set to use your signed-in Chrome."):
                self.assertEqual(run.stdout.count(text), 1, text)
            self.assertLessEqual(len(run.stdout.splitlines()), 24)
            self.assertLessEqual(max(map(len, run.stdout.splitlines())), 80)

    # Why: #1879
    def test_chrome_gets_its_own_row_and_keeps_the_edit(self):
        subprocess.run(["git", "init", "-q", "--template="], cwd=self.project, check=True, timeout=hang_guard())
        folder = self.home / ".claude"
        folder.mkdir()
        for mode, rules, rows, status, extra in (
            ("auto", ["Bash(npm install *)", "Bash(rm *)", "Bash(python3 *)", "WebFetch"], 24, 2, 2),
            ("default", ["Bash(*)", "Bash(git push *)"], 20, 0, 1),
        ):
            with self.subTest(mode=mode):
                settings = {"permissions": {"defaultMode": mode, "allow": rules}}
                config = {"autoConnectIde": True}
                if mode == "auto":
                    config["remoteControlAtStartup"] = True
                else:
                    settings["autoContinueAtUsageLimit"] = False
                (folder / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
                self.config(json.dumps(config), self.home / ".claude.json")
                control = self.scan("--agent", "claude")
                self.assertEqual(control.returncode, status)
                self.assertNotIn("Chrome", control.stdout)
                self.assertIn("2 other findings." if mode == "auto" else f"Also found: {extra} more.", control.stdout)
                self.assertIn("Back up once", control.stdout)
                self.assertIn("Edit ~/.claude/settings.json", control.stdout)
                self.assertIn("Rescan:", control.stdout)
                self.assertIn("Undo:", control.stdout)
                self.config(json.dumps(dict(config, claudeInChromeDefaultEnabled=True)), self.home / ".claude.json")
                run = self.scan("--agent", "claude")
                self.assertEqual(run.returncode, status)
                self.assertIn("Claude is set to use your signed-in Chrome.", run.stdout.splitlines())
                self.assertLessEqual(len(run.stdout.splitlines()), 24)
                self.assertLessEqual(max(map(len, run.stdout.splitlines())), 80)
                opening = control.stdout.split("Back up once")[0]
                if mode == "auto":
                    near = "A hijacked agent could hurt you. One approval away: pushing or publishing."
                    reach = "A hijacked agent could reach other people through your account."
                    self.assertIn(near, opening.splitlines())
                    self.assertNotIn(reach, opening.splitlines())
                    self.assertNotIn(near, run.stdout.splitlines())
                    opening = opening.replace(near, reach)
                for line in opening.splitlines():
                    if line:
                        self.assertIn(line, run.stdout.splitlines())
                if rows == 24:
                    self.assertEqual(len(run.stdout.splitlines()), rows)
                    self.assertEqual(run.stdout.split("Back up once")[1], control.stdout.split("Back up once")[1])
                else:
                    self.assertEqual(len(run.stdout.splitlines()), rows + 1)
                    self.assertEqual(run.stdout.replace("Claude is set to use your signed-in Chrome.\n", ""),
                                     control.stdout)
        self.config('{"claudeInChromeDefaultEnabled":true}', self.home / ".claude.json")
        self.config('{"permissions":{"defaultMode":"default"},"autoContinueAtUsageLimit":false}', folder / "settings.json")
        standalone = self.scan("--agent", "claude")
        self.assertIn("Claude is set to use your signed-in Chrome.", standalone.stdout)
        self.assertNotIn("Also found", standalone.stdout)
        self.config('{"permissions":{"defaultMode":"default","allow":["Bash(python3 *)"]},'
                    '"autoContinueAtUsageLimit":false}', folder / "settings.json")
        single = self.scan("--agent", "claude")
        self.assertIn("Your agent can do 1 risky thing without asking you:", single.stdout.splitlines())
        self.assertIn("Claude is set to use your signed-in Chrome.", single.stdout.splitlines())

    # Why: #1507
    def test_empty_settings_and_full_access_have_distinct_outcomes(self):
        path = self.config("{}", "settings.json")
        empty = self.scan("--agent", "claude", "--config", str(path))
        self.assertIn("can't tell which mode", empty.stdout)
        self.assertNotIn("didn't find anything risky", empty.stdout)
        self.assertIn("6 findings", empty.stdout)
        self.assertNotIn("```json", empty.stdout)
        self.assertNotIn("Read credentials", empty.stdout)
        codex = self.config('approval_policy="never"\nsandbox_mode="danger-full-access"')
        text = self.scan("--config", str(codex)).stdout
        self.assertIn("Run any command anywhere on your computer", text)
        self.assertIn("without asking you", text)
        self.assertNotIn("approval_policy", text)

    # Why: #1975
    def test_mcp_labels_stay_counted_when_notify_fills_the_screen(self):
        fixtures = ROOT / "tests/report_size_fixtures"
        settings = 'notify=["dummy"]\n' + (fixtures / "codex-ww.toml").read_text(encoding="utf-8")
        agent_home(self.root, codex=settings, claude=(fixtures / "cc-auto.json").read_text(encoding="utf-8"))
        edit = 'default_tools_approval_mode = "prompt"'
        path = self.home / ".codex/config.toml"
        self.config(settings + "\n" + edit, path)
        args = "--agent", "claude", "--agent", "codex"
        fixed = self.scan(*args).stdout
        self.config(settings, path)
        text = self.scan(*args).stdout
        self.assertIn("the local `notify` program", text)
        self.assertIn("6 more like these. 4 other findings.", fixed)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)
        if len(fixed.splitlines()) == 24 and "" not in fixed.splitlines():
            self.assertEqual(text, fixed.replace("4 other findings.", "5 other findings."))
        else:
            self.assertIn("Codex may use tools without asking if their server calls them safe. See --full.", text)
            self.assertIn("4 other findings.", text)
        self.assertIn(edit, self.scan("--full").stdout)
        compact = self.scan().stdout
        for part in ("Codex may use tools without asking if their server calls them safe. See --full.",
                     "6 more like these. 4 other findings.", "Not checked: 3.", "the local `notify` program", "Undo:"):
            self.assertIn(part, compact)
        self.assertLessEqual(len(compact.splitlines()), 24)
        self.assertLessEqual(max(map(len, compact.splitlines())), 80)

    # Why: #1975
    def test_mcp_labels_keep_helper_advice_and_skill_edits_beside_the_counts(self):
        fixtures = ROOT / "tests/report_size_fixtures"
        settings = (fixtures / "codex-ww.toml").read_text(encoding="utf-8")
        agent_home(self.root, codex=settings, claude=(fixtures / "cc-auto.json").read_text(encoding="utf-8"))
        path = self.home / ".codex/config.toml"
        for skill in (False, True):
            if skill:
                location = self.project / ".claude/skills/release/SKILL.md"
                location.parent.mkdir(parents=True)
                self.config("---\nname: release\nallowed-tools: Bash(git push *)\n---\n", location)
            config = settings if skill else 'notify=["dummy"]\n' + settings
            self.config(config + '\ndefault_tools_approval_mode = "prompt"', path)
            fixed = self.scan(claude_dir=True).stdout
            self.config(config, path)
            text = self.scan(claude_dir=True).stdout
            self.assertIn("Codex may use tools without asking if their server calls them safe. See --full.", text)
            self.assertLessEqual(len(text.splitlines()), 24)
            self.assertLessEqual(max(map(len, text.splitlines())), max(80, max(map(len, fixed.splitlines()))))
            for part in ("Claude Code subagents:", "Claude Code workflows:", "Check Claude Code spending:",
                         "4 other findings.", "Not checked: 3.", "Narrow or remove allowed-tools" if skill else "the local `notify`"):
                self.assertIn(part, text)
            for line in fixed.splitlines():
                if "more like these." in line:
                    self.assertIn(line.partition(" Not checked:")[0], text)
                elif line:
                    self.assertIn(line, text)

    # Why: #1507, #1975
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
                if len(agents) == 2:
                    self.assertIn("Commands can read projects beside this one. Check one: --other-project ../NAME", short.stdout)
                if len(agents) == 2 and "```json" not in short.stdout:
                    self.assertIn("To change these, see the steps in --full.", short.stdout)
                elif "claude" in agents:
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
                hidden = re.search(r"^([0-9]+) more like these", short.stdout, re.M)
                pattern = r"more like these\. ([0-9]+) other findings?\." if hidden else r"^Also found: ([0-9]+) more\."
                other = re.search(pattern, short.stdout, re.M)
                unrated = re.search(r"^([0-9]+) approval", short.stdout, re.M)
                self.assertEqual(int(unrated[1]) if unrated else 0, int("claude" in agents))
                labels = short.stdout.count('Codex may use tools without asking if their server calls them safe. See --full.')
                self.assertEqual(labels, int("codex" in agents))
                self.assertEqual(sum(int(item[1]) for item in (other, hidden, unrated) if item), total - len(rows) - labels)
                self.assertIn(f"Not checked: {2 * ('claude' in agents) + ('codex' in agents)}.", short.stdout)

    # Why: #1507
    def test_broad_approvals_show_actions_and_keep_the_selected_path_private(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [
            "Bash(python3 *)", "Bash(rm *)", "Bash(private-tool *)"]}}), "private settings.json")
        args = ["--agent", "claude", "--config", str(path), "--fail-on-findings"]
        short = self.scan(*args)
        self.assertEqual(short.returncode, 3)
        self.assertRegex(short.stdout, r"Run any code +the file approves every python3 command")
        self.assertRegex(short.stdout, r"Delete files +the file approves every rm command")
        self.assertIn("1 approval runs without asking.", short.stdout)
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
        self.assertNotIn("0 findings", short.stdout)
        full = self.scan("--agent", "claude", "--config", "private-$(oops).json", "--format", "json")
        self.assertEqual(json.loads(full.stdout)["risks"], [])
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
        for phrase in ("Ask me before using --include-private", "Run this once", "unchanged", "short report", "--full", "do not run it", "Don’t open auth files"):
            self.assertIn(phrase, prompt)
        for name, agent in (("stay-safe", "claude"), ("stay-safe-codex", "codex")):
            self.assertNotIn("--include-private", (ROOT / "plugins" / name / "hooks/startup.py").read_text())
            skill = (ROOT / "plugins" / name / "skills/check/SKILL.md").read_text()
            for command in ("stay-safe", "python3 -I -B -m stay_safe"):
                base = f"{command} --agent {agent} --fetch-data"
                self.assertIn(base + " --full", skill)
                self.assertRegex(skill, re.escape(base) + r"(?=`|\n)")
            for phrase in ("short report", "separate local terminal", "Do not run", "one HTTPS GET"):
                self.assertIn(phrase, skill)

    # Why: #1897
    def test_push_prompt_and_deny_keep_one_consequence_and_package_action(self):
        push = "Bash(git push *)"
        for kind, state in (("ask", "As written, git push asks first."), ("deny", "A deny rule blocks git push as written.")):
            permissions = {"defaultMode": "default", "allow": ["Bash(npm install *)", push], kind: [push]}
            path = self.config(json.dumps({"permissions": permissions}), "private-name.json")
            run = self.scan("--agent", "claude", "--config", str(path))
            self.assertEqual(run.returncode, 0)
            self.assertIn("1 risky thing", run.stdout)
            self.assertIn("1. Install packages", run.stdout)
            self.assertEqual(run.stdout.count("A hijacked agent could hurt you."), 1)
            self.assertIn(state, run.stdout)
            self.assertIn("Publishing is one approval away.", run.stdout)
            self.assertNotIn("pushing or publishing", run.stdout)
            self.assertNotIn("private-name", run.stdout)
            self.assertLessEqual(len(run.stdout.splitlines()), 24)
            self.assertLessEqual(max(map(len, run.stdout.splitlines())), 80)

    # Why: #1897
    def test_distinct_push_limits_stay_with_the_selected_files(self):
        paths = [self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": ["Bash(npm install *)"],
                                                        kind: ["Bash(git push *)"]}}), f"private-{kind}.json")
                 for kind in ("ask", "deny")]
        lines, _ = short_lines([(claude_report.inspect(paths), {})])
        text = "\n".join(lines)
        self.assertEqual(text.count("A hijacked agent could hurt you."), 1)
        self.assertIn("settings-1: As written, git push asks first.", text)
        self.assertIn("settings-2: A deny rule blocks git push as written.", text)
        self.assertEqual(text.count("Publishing is one approval away."), 1)
        self.assertNotIn("private-", text)

    # Why: #1885, #1897
    def test_short_sharing_matches_full_for_approvals_prompts_and_separate_files(self):
        install, push, runner = "Bash(npm install *)", "Bash(git push *)", "Bash(python3 *)"
        hurt = "A hijacked agent could hurt you."
        reach = "A hijacked agent could reach other people through your account."
        unsure = "Check whether MCP allows sharing."
        for snapshots, ask, expected, action in (
            ([[install]], [], hurt, "Install packages"),
            ([[install, push]], [], reach, "Publish code"),
            ([[install, push]], [push], hurt, "Install packages"),
            ([[runner, push]], [push], reach, "Run any code"),
            ([[push]], [], None, "Publish code"),
            ([[install, "mcp__github__push_files"]], [], unsure, "Install packages"),
            ([[install], [push]], [], hurt, "Publish code"),
            ([[install], [runner]], [], reach, "Run any code"),
            ([[runner], [runner]], [], reach, "Run any code"),
        ):
            with self.subTest(snapshots=snapshots, ask=ask):
                paths = [self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules, "ask": ask}}),
                                     f"hidden-{n}.json") for n, rules in enumerate(snapshots)]
                full = claude_report.inspect(paths)
                titles = [risk.get("title") for risk in full["risks"]]
                self.assertEqual([title for title in (reach, unsure, hurt) if title in titles][:1],
                                 [expected] if expected else [])
                lines, _ = short_lines([(full, {})])
                text = "\n".join(lines)
                self.assertIn(action, text)
                self.assertNotIn("hidden-", text)
                for title in (hurt, reach, unsure):
                    self.assertEqual(text.count(title), int(expected == title), text)
                if expected == hurt:
                    expected_state = ("As written, git push asks first. Publishing is one approval away."
                                      if ask else "One approval away: pushing or publishing.")
                    self.assertIn(expected_state, text)

    # Why: #1885
    def test_unread_project_keeps_sharing_gap_with_and_without_known_reach(self):
        agent_home(self.root, claude="{}")
        (self.project / ".claude").mkdir()
        self.config("{", self.project / ".claude/settings.json")
        for rule in ("Bash(npm install *)", "Bash(python3 *)"):
            with self.subTest(rule=rule):
                self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}),
                            self.home / ".claude/settings.json")
                result = self.scan("--agent", "claude")
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stdout.startswith("Couldn't read .claude/settings.json"))
                self.assertIn("Not checked: 1.", result.stdout)
                self.assertIn("Stay Safe couldn't fully check .claude/settings.json for sharing.", result.stdout)
                self.assertNotIn("could hurt you", result.stdout)
                self.assertEqual(result.stdout.count("could reach other people through your account"), "python" in rule)

    # Why: #1885
    def test_runner_reach_once_beside_default_and_combined_actions_and_repairs(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)"]
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        for combined in (False, True):
            with self.subTest(combined=combined):
                if combined:
                    agent_home(self.root, codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
                result = self.scan()
                self.assertEqual(result.returncode, 0, result.stderr)
                text = result.stdout
                self.check_warning_screen(text)
                self.assertIn(f"Your agent can do {3 + 2 * combined} risky things", text)
                self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                self.assertIn("Run any code", text)
                self.assertIn("Publish code", text)
                self.assertEqual("2 more like these." in text, combined)
                self.assertEqual(json.loads(text.split("```json\n")[1].split("\n```")[0])["permissions"]["ask"],
                                 rules[:2] if combined else rules)
                self.assertEqual(text.count("A hijacked agent could reach other people through your account."), 1)

    # Why: #1507, #1982
    def test_runner_prefixes_and_controls_follow_the_full_approval_warning(self):
        prefixes = ("python", "python3", "node", "ruby", "perl", "bash", "sh", "zsh", "python3 -c", "python3 -m",
                    "/usr/bin/python3", "python3.11", "npx", "uvx", "uv run", "deno", "bun", "node -e", "bunx", "pnpm dlx")
        for rule in ["Bash", "Bash(*)", *(f"Bash({name}{end})" for name in prefixes for end in (" *", ":*"))]:
            for key in ("allow", "ask", "deny"):
                with self.subTest(rule=rule, key=key):
                    permissions = {"defaultMode": "default", "allow": [rule], key: [rule]}
                    report = claude_report.inspect([self.config(json.dumps({"permissions": permissions}))])
                    lines, targets = short_lines([(report, {})])
                    warning = "A hijacked agent could reach other people through your account."
                    self.assertEqual(any(item.get("title") == warning for item in report["risks"]), key == "allow")
                    self.assertEqual("Run any code" in "\n".join(lines), key == "allow")
                    self.assertEqual(bool(targets), key == "allow")
        quiet = {"permissions": {"defaultMode": "default", "allow": ["Bash(git status)", "Bash(ls *)"]}}
        text = self.scan("--agent", "claude", "--config", str(self.config(json.dumps(quiet)))).stdout
        self.assertIn("2 findings. First: commands covered by allow rule 1. See --full.", text)
        self.assertNotIn("risky", text)

    # Why: #1507
    def test_approval_modes_mcp_and_unread_user_settings_never_get_a_false_clear(self):
        path = self.home / ".claude/settings.json"
        path.parent.mkdir()
        for settings, phrase in (
            ({"allow": ["Bash(npx *)", "Bash(node -e *)"]}, "Run any code"),
            ({"allow": ["Bash(rm -rf *)"]}, "Delete files"),
            ({"allow": ["Bash(git *)"]}, "Publish code"),
            ({"allow": ["Bash(curl *)"]}, "Send your files out"),
            ({"allow": ["Bash(npm install *)"]}, "Install packages"),
            ({"allow": ["mcp__github__*"]}, "Use every tool"),
            ({"allow": ["mcp__github__create_pull_request"]}, "Open pull requests"),
            ({"defaultMode": "acceptEdits"}, "Edit files"),
            ({"defaultMode": "bypassPermissions"}, "bypass mode"),
            ({"defaultMode": "auto"}, "auto mode"),
        ):
            with self.subTest(settings=settings):
                path.write_text(json.dumps({"permissions": {"defaultMode": "default", **settings}}))
                output = self.scan().stdout
                self.assertIn(phrase, output)
                if phrase in ("Send your files out", "Install packages"):
                    full_title = ("A web page could get Claude to share your project files." if phrase == "Send your files out"
                                  else "A hijacked agent could hurt you.")
                    self.assertIn(full_title, self.scan("--full").stdout)
                self.assertRegex(output, r"Your agent can do [1-9]")
                self.assertNotIn("No risky actions", output)
        path.write_text('{"permissions":{"allow":["Bash(python3 *)"]}')
        bad = self.scan()
        self.assertEqual(bad.returncode, 2)
        self.assertTrue(bad.stdout.startswith("Couldn't read ~/.claude/settings.json"), bad.stdout)
        self.assertIn("Not checked:", bad.stdout)
        self.assertNotIn("No risky actions", bad.stdout)
        self.assertNotIn("```json", bad.stdout)

    # Why: #1507
    def test_codex_mode_and_approval_pair_and_combined_heading(self):
        for mode, approval, phrase in (
            ("danger-full-access", "on-request", "Run commands with no sandbox"),
            ("danger-full-access", "never", "Run any command anywhere on your computer"),
            ("workspace-write", "never", "Run any command inside your project's sandbox"),
            ("workspace-write", "on-request", "Also found:"),
        ):
            with self.subTest(mode=mode, approval=approval):
                path = self.config(f'sandbox_mode="{mode}"\napproval_policy="{approval}"')
                output = self.scan("--config", str(path)).stdout
                self.assertIn(phrase, output)
                self.assertNotIn("Change project files", output)
                self.assertIn("Your agent can do", output)
                self.assertEqual("1. Run" in output, (mode, approval) != ("workspace-write", "on-request"))
        sample = Path(__file__).with_name("sample")
        agent_home(self.root, claude=(sample / "user.json").read_text(),
                   codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_bytes((sample / "project.json").read_bytes())
        (self.project / ".mcp.json").write_bytes((sample / "mcp.json").read_bytes())
        output = self.scan().stdout
        self.assertIn("Your agent can do 6 risky things without asking you:", output)
        self.assertIn("3 more like these", output)
        self.assertEqual(len(re.findall(r"^\d+\. (Claude|Codex):", output, re.M)), 3)
        self.assertNotIn("Bash(rm *)", output)

    # Why: #1507
    @skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
    def test_project_bypass_follows_the_launcher_version(self):
        fixture = NativeLauncherFixture(self.root)
        (fixture.home / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"plan"}}')
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        for version, enabled in (("2.1.300", False), ("2.1.256", True)):
            fixture.point_to(fixture.executable(fixture.versions / version))
            with self.subTest(version=version):
                short = self.scan("--agent", "claude")
                full = self.scan("--agent", "claude", "--full")
                self.assertEqual((short.returncode, full.returncode), (0, 0))
                self.assertIn("can select" if enabled else "cannot enable", full.stdout)
                self.assertEqual("bypass mode" in short.stdout, enabled)
                if not enabled:
                    self.assertIn("1 finding", short.stdout)

    # Why: #1507
    def test_startup_flags_and_unsupported_targets_stay_separate(self):
        settings = self.config('{"permissions":{"defaultMode":"default"}}')
        with patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                patch("stay_safe.claude_startup.running_options", return_value=[b"--dangerously-skip-permissions"]):
            report = claude_report.inspect([settings], discovered=True)
            lines, _ = short_lines([(report, {})])
            self.assertIn("Startup flags: 1.", lines)
            self.assertNotIn("Also found:", "\n".join(lines))
        settings.write_text('{"permissions":{"defaultMode":"default","allow":["Bash(npx *)"]}}')
        report = claude_report.inspect([settings], discovered=True, scopes=["user"])
        self.assertTrue(short_lines([(report, {"settings-1": "~/.claude/settings.json"})])[1])
        self.assertFalse(short_lines([(report, {"settings-1": "/private/unknown.json"})])[1])

    # Why: #1507
    def test_standard_fixtures_count_risky_actions_and_inspection_gaps(self):
        expected = {
            "cc-auto.json": (7, "auto mode"), "cc-bypass.json": (3, "bypass mode"),
            "cc-default.json": (0, "6 findings"), "cc-hooks-mcp.json": (2, "Edit files"),
            "cc-http-hook-allowlist.json": (2, "Send hook data"), "cc-pretool-hooks.json": (2, "Send hook data"),
            "cc-discovery.project": (1, "before a tool call"), "cc-multi-warning.project": (1, "at startup"),
            "codex-default.toml": (1, "Read tokens your terminal passes to commands"), "codex-profile.toml": (2, "Run any command"),
            "codex-ww.toml": (2, "Reach the network"),
        }
        fixtures = ROOT / "tests/report_size_fixtures"
        self.assertEqual(set(expected), {path.name for path in fixtures.iterdir()})
        for name, (number, words) in expected.items():
            with self.subTest(name=name):
                path = fixtures / name
                self.project = self.root / "project"
                args = ["--agent", "claude" if name.startswith("cc") else "codex"]
                if path.suffix == ".project":
                    self.project = write_project(path, self.root / path.stem)
                else:
                    args.extend(["--config", str(path)])
                short = self.scan(*args)
                full = self.scan(*args, "--format", "json")
                self.assertEqual(short.returncode, full.returncode)
                data = json.loads(full.stdout)
                self.assertIn(words, short.stdout)
                if number:
                    self.assertIn(f"Your agent can do {number} risky thing", short.stdout)
                    self.assertNotIn("No risky actions", short.stdout)
                else:
                    self.assertNotIn("Your agent can do", short.stdout)
                if number > 3:
                    self.assertIn(f"{number - 3} more like these", short.stdout)
                gaps = len(data["inspection_gaps"]) + bool(data.get("auto_mode_script_scope"))
                if gaps:
                    self.assertIn(f"Not checked: {gaps}.", short.stdout)
                if name == "cc-auto.json":
                    self.assertLessEqual(len((short.stdout + short.stderr).splitlines()), 24)
                    self.assertLessEqual(max(map(len, short.stdout.splitlines())), 80)
        self.project = self.root / "project"
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}',
                   codex=(fixtures / "codex-ww.toml").read_text())
        self.assertIn("Not checked: 1.", self.scan().stdout)

    # Why: #1878
    def test_project_script_approvals_share_one_private_warning(self):
        scripts = ["Bash(npm test)", "Bash(npm run violet:lint)", "Bash(make violet-build)"]
        def settings(rules, **extra):
            return json.dumps({"permissions": {"defaultMode": "default", "allow": rules, **extra}})
        path = self.config(settings([]), "chosen.json")
        args = ("--agent", "claude", "--config", str(path))
        for rules in [[rule] for rule in scripts] + [scripts]:
            with self.subTest(rules=rules):
                path.write_text(settings(rules))
                result = self.scan(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("run project scripts", result.stdout)
                self.assertIn("may be able to change", result.stdout)
                self.assertEqual(result.stdout.count("project scripts"), 1)
                self.assertNotRegex(result.stdout, "violet|how risky|Risk unknown|can't rate|didn't find|Run any code|Also found")
                if rules == scripts[:1]:
                    self.assertLessEqual(len(result.stdout), 198)
                for key in ("ask", "deny"):
                    path.write_text(settings(rules, **{key: rules}))
                    self.assertNotIn("run project scripts", self.scan(*args).stdout)
        path.write_text(settings(scripts + ["Bash(awk *)", "Bash(example-command *)"]))
        for fmt in ("markdown", "json", "sarif"):
            full = self.scan(*args, "--full", "--format", fmt)
            self.assertEqual(full.returncode, 0, full.stderr)
            self.assertNotIn("violet", full.stdout)
            self.assertIn("A matched command can run other programs", full.stdout)
            self.assertIn("A hijacked agent could reach other people", full.stdout)
            self.assertIn("permissions.allow.5", full.stdout)
        agent_home(self.root, codex="", claude=settings([]))
        (self.project / ".claude").mkdir(exist_ok=True)
        self.config(settings(scripts + ["Bash(env:*)"]), self.project / ".claude/settings.local.json")
        combined = self.scan("--include-private")
        self.assertIn("Claude: Run any code", combined.stdout)
        self.assertIn("run project scripts", combined.stdout)
        self.assertNotRegex(combined.stdout + combined.stderr, "violet|didn't find")

    # Why: #1878
    def test_mixed_approvals_keep_unverified_forms_counted(self):
        def scan(commands, *extra):
            data = {"permissions": {"defaultMode": "default", "allow": [f"Bash({c})" for c in commands]}}
            path = self.config(json.dumps(data), "chosen.json")
            return self.scan("--agent", "claude", "--config", str(path), *extra).stdout
        exact = ["env true", "awk 1", "powershell -Version", "timeout 5 true", "npm run -h", "make -n",
                 "make a=b", "sort -o out", "sed -i x", "sed 1e", "git -c a=b", "find . -delete", "rg --pre x"]
        broader = ["find *", "xargs grep *", "timeout:*", "/bin/awk *", "awk*", "env true *",
                   "make a && echo b", "npm test ; echo b", "npm run a | cat", "npm run a *"]
        text = scan(exact + broader)
        self.assertIn(f"{len(exact + broader)} approvals run without asking. We can't tell how risky they are.", text)
        self.assertNotRegex(text, "Run any code|project scripts|didn't find")
        mixed = ["npm test", "npm run violet", "make violet", "bash *", "xargs grep *", "timeout:*",
                 "env *", "find *", "awk *", "ls *", "sort *", "example-command *"]
        text = scan(mixed)
        self.assertIn("Run any code", text)
        self.assertIn("5 approvals run without asking. We can't tell how risky they are.", text)
        self.assertEqual(text.count("project scripts"), 1)
        self.assertNotRegex(text, "violet|didn't find")
        self.assertLessEqual(len(text), 768)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)
        unread = scan(mixed, "--config", str(self.root / "absent.json"))
        self.assertIn("Couldn't read", unread)
        self.assertIn("run project scripts", unread)
        self.assertNotIn("didn't find", unread)

    # Why: #1878
    def test_unknown_risk_counts_fixed_commands_and_broader_rules_together(self):
        exact = ["docker version", "violet --check file.txt"]
        broader = ["docker *", "docker:*", "docker*", "docker * info", "docker '*'", r"docker \*",
                   "docker ps && violet", "docker ps | violet", "docker ps; violet", "docker $(violet)"]
        def settings(commands):
            rules = [f"Bash({command})" for command in commands]
            return json.dumps({"permissions": {"defaultMode": "default", "allow": rules}})
        single = "1 approval runs without asking. We can't tell how risky it is."
        for commands, expected in (
            (exact[:1], single), (broader[:1], single),
            (exact, "2 approvals run without asking. We can't tell how risky they are."),
            (broader, "10 approvals run without asking. We can't tell how risky they are."),
            (exact[:1] + broader, "11 approvals run without asking. We can't tell how risky they are."),
            (exact + broader, "12 approvals run without asking. We can't tell how risky they are."),
        ):
            with self.subTest(commands=commands):
                path = self.config(settings(commands), "selected.json")
                result = self.scan("--agent", "claude", "--config", str(path))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines()[0], expected)
                self.assertNotRegex(result.stdout + result.stderr, "violet|didn't find|Run any code")
                self.check_warning_screen(result.stdout)
        crowded = exact + broader + ["npm test", "bash *", "sh:*", "git push *", "rm *"]
        agent_home(self.root, claude=settings(crowded),
                   codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        text = self.scan().stdout
        self.assertIn("Claude: Run any code", text)
        self.assertIn("Codex: Run any command", text)
        self.assertIn("run project scripts", text)
        self.assertIn("12 approvals run without asking. We can't tell how risky they are.", text)
        self.assertNotRegex(text, "violet|didn't find")
        self.check_warning_screen(text)

    # Why: #1507, #1878, #1982
    def test_unrated_approvals_alone_mixed_covered_and_read_only(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        clear = "We didn't find anything risky that your agent can do without asking."
        def report(allow, **extra):
            settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": allow, **extra}}))
            return self.scan().stdout
        unknown = ["Bash(sudo systemctl status *)", "Bash(docker run *)", "Bash(find *)", "Bash(xargs grep *)", "Bash(make *)"]
        for rule in unknown:
            with self.subTest(rule=rule):
                text = report([rule])
                self.assertTrue(text.startswith("1 approval runs without asking."), text)
                self.assertIn("We can't tell how risky it is.", text)
                self.assertNotIn(clear, text)
                self.assertNotIn(rule, text)
                for key in ("ask", "deny"):
                    held = report([rule], **{key: [rule]})
                    self.assertNotIn("runs without asking", held)
                    self.assertNotIn("can do 1 risky thing", held)
                    self.assertIn("Not checked: 1.", held)
                    self.assertNotIn(clear, held)
        self.assertIn("5 approvals run without asking. We can't tell how risky they are.", report(unknown))
        self.assertTrue(report([]).startswith(clear))
        controls = report(["Bash(git status)", "Bash(ls *)"])
        self.assertTrue(controls.startswith("2 findings. First: commands covered by allow rule 1. See --full."))
        self.assertNotIn("risky", controls)
        mixed = report(["Bash(sudo *)", "Bash(xargs *)", "Bash(python3 *)", "Bash(git status)"])
        self.assertNotIn("how risky", mixed)
        self.assertIn("Run any code", mixed)
        self.assertNotIn(clear, mixed)
        agent_home(self.root, codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        self.assertIn("1 approval runs without asking.", report(["Bash(docker run *)"]))
        settings.write_text('{"permissions":{"allow":["Bash(sudo *)"]')
        unread = self.scan().stdout
        self.assertTrue(unread.startswith("Couldn't read"), unread)
        self.assertNotIn("0 findings", unread)
        self.assertNotIn(clear, unread)

    # Why: #1507, #1872
    def test_exact_approval_edits_rescan_and_restore_the_first_user_copy(self):
        path = self.home / ".claude/settings.json"
        path.parent.mkdir()
        rules = ["Bash(env python3 *)", "Bash(rm -rf *)"]
        original = json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}).encode()
        path.write_bytes(original)
        before = self.scan()
        self.assertEqual(before.returncode, 0)
        self.assertIn("you approved every env python3 command", before.stdout)
        self.assertIn("you approved rm -rf", before.stdout)
        block = json.loads(before.stdout.split("```json\n")[1].split("\n```")[0])
        self.assertEqual(block, {"permissions": {"ask": rules}})
        self.assertEqual(path.read_bytes(), original)
        if os.name == "posix":
            backup, undo = self.backup_and_undo(before.stdout)
            self.assertEqual(undo, "cp -i ~/claude-settings-backup.json ~/.claude/settings.json")
            def apply(command):
                subprocess.run(["/bin/sh", "-ec", command], cwd=self.project, input=b"y\n", check=True,
                               env={"HOME": str(self.home), "PATH": os.defpath}, capture_output=True, timeout=hang_guard())
            saved = self.home / "claude-settings-backup.json"
            self.assertFalse(saved.exists())
            path.chmod(0o644)
            apply(backup)
            self.assertEqual(saved.read_bytes(), original)
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
        data = json.loads(original)
        merge(data, block)
        path.write_text(json.dumps(data))
        after = self.scan()
        self.assertEqual(after.returncode, 0)
        self.assertNotIn("Not checked:", after.stdout)
        self.assertNotIn("saved_approval", self.scan("--full").stdout)
        self.assertNotIn("Run any code", after.stdout)
        self.assertNotIn("Delete files", after.stdout)
        self.assertNotIn("approval runs without asking", after.stdout)
        self.assertNotIn("```json", after.stdout)
        self.assertEqual(json.loads(path.read_bytes()), data)
        if os.name == "posix":
            self.assertNotEqual(path.read_bytes(), original)
            apply(backup)
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
            self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), original)
            apply(undo)
            self.assertEqual(path.read_bytes(), original)
        for rule in ("Bash(rm private-name *)", "Bash(env python3 private-name *)", "Bash(git push private-name)"):
            path.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}))
            shown = self.scan().stdout
            self.assertNotIn("private-name", shown)
            self.assertNotIn("```json", shown)

    # Why: #1507
    def test_action_causes_and_narrow_git_prompt(self):
        path = self.home / ".claude/settings.json"
        path.parent.mkdir()
        for rule, action, cause in (
            ("Bash(git *)", "Publish code", "you approved every git command"),
            ("Bash(curl *)", "Send your files out", "you approved curl"),
            ("Read(~/.ssh/**)", "Read your SSH keys", "you approved it"),
            ("Edit", "Edit files", "you approved Edit"),
            ("Write", "Edit files", "you approved Write"),
            ("WebFetch", "Fetch web pages", "you approved web requests"),
        ):
            with self.subTest(rule=rule):
                path.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}))
                shown = self.scan().stdout
                self.assertRegex(shown, re.escape(action) + " +" + re.escape(cause))
                if rule == "Bash(git *)":
                    self.assertIn("Bash(git push *)", shown)
                    self.assertNotIn("Bash(git *)", shown)
        path.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        bypass = self.scan().stdout
        self.assertEqual(len(re.findall(r"^\d+\. .+  +you chose bypass mode$", bypass, re.M)), 3)
        path.write_text("{}")
        self.assertNotIn("didn't find anything risky", self.scan().stdout)

    # Why: #1507
    @skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
    def test_implicit_auto_and_uncertain_mode_for_empty_missing_and_unrelated_files(self):
        fixture = NativeLauncherFixture(self.root)
        path = self.home / ".claude/settings.json"
        for release in (None, "2.1.300", "2.1.256"):
            if release:
                fixture.point_to(fixture.executable(fixture.versions / release))
            for settings in ("{}", None, '{"theme":"dark"}'):
                with self.subTest(release=release, settings=settings):
                    if settings:
                        path.write_text(settings)
                    else:
                        path.unlink()
                    short = self.scan("--agent", "claude")
                    self.assertEqual(short.returncode, 0 if settings else 2)
                    self.assertNotIn("didn't find anything risky", short.stdout)
                    self.assertNotIn("No risky actions", short.stdout)
                    if release == "2.1.256":
                        self.assertIn("can't tell which mode", short.stdout)
                        self.assertNotIn("starts in auto mode by default", short.stdout)
                    else:
                        self.assertIn("Claude Code starts in auto mode by default", short.stdout)
                        for action in ("Share code", "Delete files", "Install plugins"):
                            self.assertIn(action, short.stdout)
                    if not settings:
                        self.assertNotIn("```json", short.stdout)
                        self.assertIn("Not checked: 2.", short.stdout)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.227"))
        path.write_text("{}")
        self.assertNotIn("starts in auto mode", self.scan().stdout)

    # Why: #1850, #1851, #1865
    def test_configured_model_routes_are_separate_from_unprompted_actions_and_withhold_values(self):
        folder = self.project / ".claude"
        folder.mkdir()
        settings = folder / "settings.json"
        codex = self.home / ".codex"
        codex.mkdir()
        base = 'approval_policy="never"\nsandbox_mode="danger-full-access"\n'
        self.config(base + 'openai_base_url="https://private-openai.invalid"', codex / "config.toml")
        for env in ({"https_proxy": "https://private-proxy.invalid", "NODE_EXTRA_CA_CERTS": "/private-cert"},
                    {"HTTP_PROXY": "http://private-proxy.invalid", "NODE_TLS_REJECT_UNAUTHORIZED": "0",
                     "ANTHROPIC_BASE_URL": "https://private-endpoint.invalid"}):
            with self.subTest(names=list(env)):
                self.config(json.dumps({"env": env}), settings)
                text = self.scan().stdout
                routing, marker, actions = text.partition("Don't recognize these? Remove them before you start Claude and Codex.")
                self.assertTrue(marker, text)
                self.assertTrue(routing.startswith("Someone else could control what your agent does.\n"
                                                   "These settings can send your agents' requests through another server,\n"
                                                   "which could change their replies and the commands they run.\n"))
                self.assertIn("Run any command anywhere", actions)
                self.assertNotIn("openai_base_url", actions)
                self.assertIn("~/.codex/config.toml: openai_base_url", routing)
                self.assertIn(".claude/settings.json: ", routing)
                for key in env:
                    self.assertIn(key, routing)
                    self.assertNotIn(key, actions)
                self.assertEqual(text.count("Someone else could control"), 1)
                self.assertNotIn("private-", text)
                self.assertNotIn("without asking", routing)
                for agent, key in (("claude", next(iter(env))), ("codex", "openai_base_url")):
                    notice = self.scan("--agent", agent, "--startup-summary").stdout
                    self.assertIn(key, notice)
                    self.assertNotIn("private-", notice)

    # Why: #1850, #1851, #1865
    def test_short_warning_includes_selected_addresses_and_excludes_inactive_overrides(self):
        folder = self.project / ".claude"
        folder.mkdir()
        self.config('{"env":{"ANTHROPIC_BASE_URL":"private-endpoint","HTTPS_PROXY":"private-proxy"}}',
                    folder / "settings.json")
        codex = self.home / ".codex"
        codex.mkdir()
        self.config('openai_base_url="private-override"\nmodel_provider="other"\n'
                    '[model_providers.other]\nbase_url="private-address"', codex / "config.toml")
        text = self.scan().stdout
        self.assertIn(".claude/settings.json: ANTHROPIC_BASE_URL", text)
        self.assertIn("~/.codex/config.toml: model_providers.other.base_url", text)
        self.assertNotIn("HTTPS_PROXY", text)
        self.assertNotIn("openai_base_url", text)
        self.assertNotIn("private-", text)
        self.assertNotIn("Also found:", text)
        self.assertIn("Codex: Read tokens your terminal passes to commands", text)

    # Why: #1865
    def test_project_warning_leads_once_and_keeps_gaps_and_actions(self):
        agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["Bash(*)"]}}')
        folder = self.project / ".claude"
        folder.mkdir()
        self.config('{"env":{"HTTPS_PROXY":"private-host","NODE_EXTRA_CA_CERTS":"private-cert"}}',
                    folder / "settings.json")
        self.config("{}", folder / "settings.local.json")
        self.config('{"scripts":{"test":"ANTHROPIC_BASE_URL=private-token claude"}}', self.project / "package.json")
        result = self.scan()
        self.assertEqual((result.returncode, result.stderr), (2, ""))
        text = result.stdout
        self.assertTrue(text.startswith("Someone else could control what your agent does.\n"
                                        "This project can send Claude's requests through another server,\n"
                                        "which could change its replies and the commands it runs.\n\n"), text)
        self.assertEqual(text.count("Someone else could control"), 1)
        self.assertLess(text.index("Someone else could control"), text.index("Your saved approvals"))
        self.assertLess(text.index("Run: python3 -m stay_safe --include-private"), text.index("Your agent can do"))
        self.assertIn("  .claude/settings.json: HTTPS_PROXY, NODE_EXTRA_CA_CERTS\n", text)
        self.assertIn("  Script 1 in package.json: ANTHROPIC_BASE_URL\n", text)
        self.assertIn("\n\nDon't recognize these? Remove them before you start Claude here.\n", text)
        self.assertIn("Run any code", text)
        self.assertIn("Not checked: 1 private settings file.", text)
        self.assertNotIn("private-", text)
        self.assertNotIn("/status", text)
        self.assertNotIn('"test"', text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

    def check_warning_screen(self, text):
        self.assertNotIn("We didn't find anything risky", text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)
        self.assertIn("--full", text)

    # Why: #1870
    def test_sandbox_off_without_policy_is_named_once_outside_unprompted_actions(self):
        address = 'openai_base_url="https://relay.invalid"'
        for setting in ('sandbox_mode="danger-full-access"', 'default_permissions=":danger-full-access"', ''):
            for route in ("", address):
                if not setting and not route:
                    continue
                with self.subTest(setting=setting, route=route):
                    path = self.config(setting + "\n" + route)
                    result = self.scan("--agent", "codex", "--config", str(path))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    text = result.stdout
                    self.check_warning_screen(text)
                    self.assertEqual(text.count("Someone else could control what your agent does."), bool(route))
                    self.assertEqual(text.count("turns off the sandbox"), bool(setting))
                    if setting:
                        self.assertIn("config-1 turns off the sandbox. We can't tell if Codex asks first.", text)
                    self.assertEqual(re.findall(r"^\d+\. (.+?)  ", text, re.M), ["Read tokens your terminal passes to commands"])
                    self.assertNotIn("Also found:", text)

    # Why: #1870
    def test_each_reported_sandbox_off_is_visible_once_across_approval_policies(self):
        rows = {
            '"never"': "1. Run any command anywhere on your computer     no prompts or sandbox",
            '"on-request"': "1. Run commands with no sandbox                  you allowed full access",
        }
        granular = ("{granular={sandbox_approval=false,rules=false,mcp_elicitations=false,"
                    "request_permissions=false,skill_approval=false}}")
        for setting in ('sandbox_mode="danger-full-access"', 'default_permissions=":danger-full-access"'):
            for policy in ("", '"untrusted"', '"on-failure"', granular, '"unknown"', *rows):
                with self.subTest(setting=setting, policy=policy):
                    path = self.config(setting + ("\napproval_policy=" + policy if policy else ""))
                    args = ("--agent", "codex", "--config", str(path))
                    risks = json.loads(self.scan(*args, "--format", "json").stdout)["risks"]
                    self.assertEqual(sum(r["rule"] == "unrestricted_filesystem" for r in risks), 1)
                    text = self.scan(*args).stdout
                    self.check_warning_screen(text)
                    if policy in rows:
                        self.assertIn(rows[policy], text.splitlines())
                        self.assertNotIn("turns off the sandbox", text)
                        if len(risks) > 3:
                            self.assertIn(f"Also found: {len(risks) - 3} more.", text)
                        else:
                            self.assertEqual(len(risks), 3)
                            self.assertNotIn("Also found:", text)
                    else:
                        self.assertIn("config-1 turns off the sandbox. We can't tell if Codex asks first.", text)
                        self.assertEqual(re.findall(r"^\d+\. (.+?)  ", text, re.M), ["Read tokens your terminal passes to commands"])
                        self.assertEqual(len(risks), 2)
                        self.assertNotIn("Also found:", text)
                    self.assertEqual(text.count("sandbox"), 1)

        agent_home(self.root, codex='sandbox_mode="danger-full-access"\napproval_policy="untrusted"')
        text = self.scan("--agent", "codex").stdout
        self.check_warning_screen(text)
        self.assertIn("Your Codex settings turn off the sandbox. We can't tell if Codex asks first.", text)
        self.assertEqual(re.findall(r"^\d+\. (.+?)  ", text, re.M), ["Read tokens your terminal passes to commands"])

    # Why: #1870
    def test_visible_sandbox_rows_cover_only_their_own_snapshots(self):
        off = 'sandbox_mode="danger-full-access"\n'
        first = self.config(off + 'approval_policy="never"')
        for setting, warnings, other in (
            (off + 'approval_policy="never"', [], 4),
            (off, ["config-2"], 3),
            (off + 'approval_policy="untrusted"', ["config-2"], 3),
            ('sandbox_mode="read-only"', [], 4),
            ('sandbox_mode="workspace-write"', [], 5),
        ):
            with self.subTest(setting=setting):
                second = self.config(setting, "second.toml")
                text = self.scan("--config", str(first), "--config", str(second)).stdout
                self.check_warning_screen(text)
                self.assertEqual(text.count("no prompts or sandbox"), 1)
                self.assertEqual(re.findall(r"^(config-\d+) turns off the sandbox", text, re.M), warnings)
                self.assertIn(f"Also found: {other - 2} more.", text)
        second = self.config(off, "second.toml")
        text = self.scan("--agent", "codex", "--config", str(self.config(off)), "--config", str(second)).stdout
        self.check_warning_screen(text)
        for source in ("config-1", "config-2"):
            self.assertEqual(text.count(source + " turns off the sandbox"), 1)
        self.assertNotIn("Also found:", text)

    # Why: #1870
    def test_sandbox_hidden_beyond_three_actions_stays_on_screen(self):
        settings = self.config('{"permissions":{"defaultMode":"bypassPermissions","allow":["Bash(*)"]}}', "settings.json")
        files = [self.config(f'sandbox_mode="danger-full-access"\napproval_policy="{policy}"', policy + ".toml")
                 for policy in ("never", "on-request")]
        lines, _ = short_lines([(claude_report.inspect([settings]), {}), (report.inspect(files), {})])
        text = "\n".join(lines)
        self.assertIn("no prompts or sandbox", text)
        self.assertNotIn("Run commands with no sandbox", text)
        self.assertIn("config-2 turns off the sandbox", text.partition("Your agent can do")[0])
        self.assertEqual(text.count("sandbox"), 2)

    # Why: #1870
    def test_combined_actions_and_startup_keep_the_configured_sandbox_warning(self):
        rules = ["Bash(*)", "Bash(rm:*)", "Bash(git push:*)", "Read(~/.ssh/**)", "Bash(frobnicate:*)", "WebFetch"]
        agent_home(self.root, claude=json.dumps({"permissions": {"allow": rules}}),
                   codex='sandbox_mode="danger-full-access"\nopenai_base_url="https://relay.invalid"')
        warning = "Your Codex settings turn off the sandbox. We can't tell if Codex asks first."
        text = self.scan().stdout
        self.check_warning_screen(text)
        self.assertIn("Someone else could control what your agent does.", text)
        self.assertIn("without asking you:", text)
        self.assertIn(warning, text.partition("Your agent can do")[0])
        self.assertIn("Claude: Run any code", text)
        self.assertIn(warning, self.scan("--agent", "codex", "--startup-summary").stdout)
        self.config('sandbox_mode="danger-full-access"', self.home / ".codex/config.toml")
        text = self.scan().stdout
        self.check_warning_screen(text)
        self.assertIn(warning, text.partition("Your agent can do")[0])

    # Why: #1870
    def test_crowded_gateway_keeps_warnings_and_moves_only_overflowing_edits_to_full(self):
        rules = ["Bash(*)", "Bash(rm:*)", "Bash(git push:*)", "Read(~/.ssh/**)", "Bash(frobnicate:*)", "WebFetch"]
        agent_home(self.root, claude=json.dumps({"permissions": {"allow": rules, "defaultMode": "acceptEdits"}}),
                   codex='sandbox_mode="danger-full-access"')
        (self.project / ".claude").mkdir()
        self.config('{"permissions":{"defaultMode":"bypassPermissions"}}', self.project / ".claude/settings.local.json")
        codex = self.home / ".codex/config.toml"
        settings = 'sandbox_mode="danger-full-access"\nopenai_base_url="https://relay.invalid"\n'

        def screen(*args, prompts=None):
            text = self.scan(*args).stdout
            self.check_warning_screen(text)
            self.assertTrue(text.startswith("Someone else could control what your agent does."))
            self.assertIn("without asking you:", text)
            self.assertIn("Not checked:", text)
            if "claude" not in args:
                self.assertIn("stay_safe logins", text)
            if "codex" not in args:
                self.assertIn("Run any code", text)
                self.assertIn("Publish", text)
            pointer = "To change these, see the steps in --full."
            self.assertIn("See it all: python3 -m stay_safe", text)
            self.assertIn("which could change", text)
            self.assertIn("Don't recognize these?", text)
            if prompts:
                self.assertNotIn(pointer, text)
                self.assertIn("Back up once", text)
                self.assertIn("Rescan:", text)
                self.assertIn("Undo:", text)
                block = json.loads(text.split("```json\n")[1].split("\n```")[0])
                self.assertCountEqual(block["permissions"]["ask"], prompts)
            else:
                self.assertEqual(text.splitlines().count(pointer), int("codex" not in args))
                for part in ("Back up once", "backup.json", "Edit ~/", "```", "Rescan:", "Undo:"):
                    self.assertNotIn(part, text)
            return text

        for policy in ("", 'approval_policy="untrusted"', 'approval_policy="on-request"'):
            with self.subTest(policy=policy):
                self.config(settings + policy, codex)
                text = screen()
                if "on-request" in policy:
                    self.assertIn("Commands can read projects beside this one. Check one: --other-project ../NAME", text)
                    self.assertIn("1. Codex: Run commands with no sandbox", text)
                    self.assertNotIn("turn off the sandbox", text)
                else:
                    self.assertIn("turn off the sandbox", text)
                    self.assertIn("Delete files", text)

        self.config('sandbox_mode="danger-full-access"', codex)
        self.config('{"permissions":{"defaultMode":"default","allow":["Bash(*)"]}}', self.home / ".claude/settings.json")
        text = self.scan().stdout
        self.check_warning_screen(text)
        self.assertIn("Back up once", text)
        self.assertIn("Undo:", text)

        prompts = ["Bash(python *)", "Bash(python3 *)", "Bash(gh pr merge:*)", *rules[1:3]]
        permissions = {"allow": prompts + rules[3:]}
        self.config(json.dumps({"permissions": permissions, "env": {"ANTHROPIC_BASE_URL": "https://relay.invalid"}}),
                    self.home / ".claude/settings.json")
        self.config(settings + '[mcp_servers.example]\ncommand="example"\ndefault_tools_approval_mode="approve"', codex)
        scripts = {f"task-{i}": "OPENAI_BASE_URL=https://relay.invalid codex" for i in range(30)}
        self.config(json.dumps({"scripts": scripts}), self.project / "package.json")
        for args in (("--agent", "claude"), ("--agent", "codex"), ()):
            with self.subTest(args=args):
                text = screen(*args)
                if "claude" in args:
                    self.assertIn("--include-private", text.partition("Your agent can do")[0])
                    self.assertEqual(text.count("1 private settings file"), 1)
                self.assertIn("more in --full", text)
                if "claude" not in args:
                    self.assertIn("turn off the sandbox", text)
                if "codex" not in args:
                    self.assertIn("can't tell which mode", text)
                    self.assertIn("Delete files", text)
                    self.assertIn("1 approval runs without asking", text)

        (self.project / ".claude/settings.local.json").unlink()
        self.config('{"permissions":{"defaultMode":"default","ask":["Bash(unchecked *)"]}}', self.project / ".claude/settings.json")
        text = screen("--agent", "claude", prompts=prompts)
        self.assertIn("more in --full", text)
        self.assertIn("Delete files", text)
        self.assertIn("1 approval runs without asking", text)
        self.assertNotIn("--include-private", text)

    # Why: #1865
    def test_address_warning_never_sits_beside_the_all_clear(self):
        clear = "We didn't find anything risky"
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        self.config('{"permissions":{"defaultMode":"default"}}', settings)
        self.assertIn(clear, self.scan("--agent", "claude").stdout)
        self.config('{"permissions":{"defaultMode":"default"},"env":{"ANTHROPIC_BASE_URL":"https://private.invalid"}}', settings)
        text = self.scan("--agent", "claude").stdout
        self.assertIn("Someone else could control what your agent does.", text)
        self.assertNotIn(clear, text)
        self.assertNotIn("\n\n\n", text)

    # Why: #1865
    def test_selected_files_name_each_address_once_and_count_only_other_findings(self):
        names = ("ANTHROPIC_BASE_URL", "ANTHROPIC_BEDROCK_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL",
                 "ANTHROPIC_AWS_BASE_URL", "ANTHROPIC_GOOGLE_CLOUD_BASE_URL")
        for agent, content, fields, label in (
            ("Claude", json.dumps({"env": dict.fromkeys(names, "private-address")}), names, "settings-1"),
            ("Codex", 'sandbox_mode="danger-full-access"\nmodel_provider="sk-private-id"\n'
             '[model_providers.sk-private-id]\nbase_url="private-address"', ("base_url",), "config-1"),
        ):
            with self.subTest(agent=agent):
                path = self.config(content, "private-file" + (".json" if agent == "Claude" else ".toml"))
                args = ("--agent", agent.lower(), "--config", str(path))
                text = self.scan(*args).stdout
                risks = json.loads(self.scan(*args, "--format", "json").stdout)["risks"]
                other = sum(r["rule"] not in ("model_gateway", "unrestricted_filesystem", "environment_inheritance") for r in risks)
                if other:
                    self.assertIn(f"Also found: {other} finding", text)
                else:
                    self.assertNotIn("Also found:", text)
                self.assertIn(f"These settings can send {agent}'s requests through another server,", text)
                self.assertIn(f"Don't recognize these? Remove them before you start {agent}.", text)
                self.assertIn(f"  {label}:", text)
                for field in fields:
                    self.assertEqual(text.count(field), 1)
                self.assertNotIn("private-", text)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1865, #1982
    def test_project_launch_routes_name_the_location_and_setting_without_changing_actions(self):
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}',
                               codex='approval_policy="never"\nsandbox_mode="danger-full-access"\n')
        package = self.project / "package.json"
        make = self.project / "Makefile"

        def scripts(prefix):
            command = prefix("ANTHROPIC_BASE_URL") + "claude private-argument"
            package.write_text(json.dumps({"scripts": {"private-task": command}}), encoding="utf-8")
            make.write_text("test:\n\t" + prefix("OPENAI_BASE_URL") + "codex --yolo\n", encoding="utf-8")

        for args in ((), ("--agent", "claude"), ("--agent", "codex")):
            with self.subTest(args=args):
                scripts(lambda name: "")
                before = self.scan(*args)
                scripts(lambda name: f"{name}=https://hidden.invalid/private-path ")
                after = self.scan(*args)
                self.assertEqual((before.returncode, after.returncode), (0, 0))
                routing, marker, actions = after.stdout.partition("before you start Claude and Codex here.")
                self.assertTrue(marker, after.stdout)
                if args == ("--agent", "claude"):
                    self.assertIn("1 finding: line 2 of `Makefile`. See --full.", before.stdout)
                    self.assertIn("Also found: 1 finding in Claude Code settings.", actions)
                    actions, before_text = actions.strip().partition("\n")[2], before.stdout.partition("\n")[2]
                else:
                    before_text = before.stdout
                self.assertEqual(actions.strip(), before_text.strip())
                self.check_warning_screen(after.stdout)
                for expected in ("Script 1 in package.json: ANTHROPIC_BASE_URL",
                                 "Line 2 of Makefile: OPENAI_BASE_URL",
                                 "This project can send your agents' requests through another server,",
                                 "which could change their replies and the commands they run."):
                    self.assertEqual(routing.count(expected), 1)
                for hidden in ("private-", "hidden.invalid", "--yolo", str(self.project)):
                    self.assertNotIn(hidden, after.stdout)

    # Why: #1865
    def test_gateway_keeps_manual_approval_edit_for_user_and_selected_file(self):
        user = self.home / ".claude/settings.json"
        user.parent.mkdir()
        permissions = {"defaultMode": "default", "allow": ["Bash(*)", "Read(~/.ssh/**)"]}
        for selected in (False, True):
            with self.subTest(selected=selected):
                args = ["--agent", "claude"]
                if selected:
                    args.extend(["--config", str(user)])
                user.write_text(json.dumps({"permissions": permissions, "env": {"ANTHROPIC_BASE_URL": "private"}}))
                text = self.scan(*args).stdout
                self.assertIn("ANTHROPIC_BASE_URL", text)
                self.assertIn("Read your SSH keys", text)
                self.assertIn("Back up once and keep the first backup out of Git", text)
                self.assertIn("Edit --config file 1 manually" if selected else "Edit ~/.claude/settings.json manually", text)
                self.assertIn("Undo: restore that file from its first backup", text)
                self.assertIn("Rescan: python3 -m stay_safe --agent claude" + (" --config FILE" if selected else ""), text)
                self.assertIn("See it all:", text)
                if not selected and os.name != "nt":
                    self.assertIn("cp -n ~/.claude/settings.json ~/claude-settings-backup.json", text)
                    self.assertIn("cp -i ~/claude-settings-backup.json ~/.claude/settings.json", text)
                block = json.loads(text.split("```json\n")[1].split("\n```")[0])
                self.assertEqual(block, {"permissions": {"ask": ["Bash(*)"]}})
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1865
    def test_busy_gateway_screen_names_a_setting_before_overflow_and_keeps_the_whole_edit(self):
        env = dict.fromkeys(("ANTHROPIC_BASE_URL", "ANTHROPIC_BEDROCK_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL",
                             "ANTHROPIC_AWS_BASE_URL", "ANTHROPIC_GOOGLE_CLOUD_BASE_URL"), "private")
        rules = ["Bash(*)", "Bash(rm:*)", "Bash(git push:*)", "Read(~/.ssh/**)", "Bash(frobnicate:*)", "WebFetch"]
        agent_home(self.root, claude=json.dumps({"permissions": {"allow": rules}, "env": env}))
        folder = self.project / ".claude"
        folder.mkdir()
        env.update(HTTPS_PROXY="private", NODE_EXTRA_CA_CERTS="private", NODE_TLS_REJECT_UNAUTHORIZED="0")
        self.config(json.dumps({"env": env}), folder / "settings.json")
        self.config("{}", folder / "settings.local.json")
        for startup in (False, True):
            with self.subTest(startup=startup):
                args = ["--agent", "claude"]
                if startup:
                    args.append("--startup-summary")
                result = self.scan(*args)
                self.assertEqual(result.returncode, 2)
                text = result.stdout.replace("\t", "\n")
                self.assertRegex(text.partition("more in --full")[0], r"\.claude/settings.json: (ANTHROPIC_|HTTPS_PROXY)")
                self.assertIn("Not checked: 1 private settings file.", text)
                self.assertIn("2 more like these.", text)
                self.assertIn("1 approval runs without asking", text)
                self.assertIn("can't tell which mode", text)
                self.assertLessEqual(len(text.splitlines()), 24)
                if not startup:
                    self.assertLessEqual(max(map(len, text.splitlines())), 80)
                    self.assertIn("more in --full", text)
                    block = json.loads(text.split("```json\n")[1].split("\n```")[0])
                    self.assertCountEqual(block["permissions"]["ask"], rules[:3])

    # Why: #1865
    def test_many_fallback_scripts_fit_and_keep_the_sandbox_warning(self):
        agent_home(self.root, codex='approval_policy="never"\nsandbox_mode="danger-full-access"\n'
                   'model_provider="relay"\n[model_providers.relay]\nbase_url="private-url"')
        scripts = {f"private-task-{n}": "OPENAI_BASE_URL=private-host codex" for n in range(30)}
        self.config(json.dumps({"scripts": scripts}), self.project / "package.json")
        result = self.scan("--agent", "codex")
        text = result.stdout
        self.assertIn("These settings can send Codex's requests through another server,", text)
        self.assertIn("model_providers.relay.base_url", text)
        self.assertIn("Script 1 in package.json: OPENAI_BASE_URL", text)
        self.assertIn("more in --full", text)
        self.assertIn("no prompts or sandbox", text)
        self.assertIn("Don't recognize these? Remove them before you start Codex.", text)
        self.assertNotIn("private-", text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)


class LoginHandoff(FixCase):
    # Why: #1857, #1983
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_terminal_offers_fix_instead_of_first_file_contents(self):
        from tests.overview_lists_findings_first.test_terminal import TerminalTests
        self.settings.unlink()
        with patch.dict(os.environ, {"PYTHONPATH": fixture_pythonpath(), "STAY_SAFE_TEST_NO_NETWORK": "1"}):
            status, text, errors = TerminalTests.terminal(self, "--agent", "claude", cwd=self.project)
        self.assertEqual(status, 2, errors)
        self.assertFalse(self.settings.exists())
        self.assertIn("Fix these:    python3 -m stay_safe fix", text)
        for step in ("Create ~/.claude/settings.json", "Bash(git push *)", "Rescan:", "Undo:"):
            self.assertNotIn(step, text)
        self.assertLessEqual(len(text.splitlines()), 24)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1862
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_logins_follows_fix_and_full_with_the_same_launcher(self):
        agent_home(self.root, codex='sandbox_mode="read-only"')
        for name, command in (("stay-safe", "stay-safe"), ("__main__.py", "python3 -m stay_safe")):
            text = self.command(name=name, args=[])[1]
            self.assertEqual(text.splitlines()[-3:], [
                f"Fix these:    {command} fix",
                f"See it all:   {command} --full",
                f"Next: find and cancel old logins: {command} logins"])
            self.assertEqual(text.count(f"{command} logins"), 1)

    # Why: #1871
    def test_rerun_includes_private_and_retains_scan_options(self):
        from stay_safe import cli
        def scan(name, args):
            with patch.object(sys, "argv", [name]), patch.object(sys, "stdout", new_callable=io.StringIO) as output:
                return cli.main(args), output.getvalue()
        self.assertEqual(scan("stay-safe", []), scan("stay-safe", ["--include-private"]))
        self.write(self.local, "Bash(git push *)")
        for name, launcher in (("stay-safe", "stay-safe"), ("__main__.py", "python3 -m stay_safe")):
            code, text = scan(name, ["--agent", "claude", "--fail-on-findings"])
            self.assertEqual(code, 3)
            self.assertTrue(text.startswith("Your saved approvals in this project weren't checked."), text)
            self.assertIn(f"Run: {launcher} --agent claude --fail-on-findings --include-private", text)
            self.assertNotIn("didn't find anything risky", text)
        code, text = scan("__main__.py", ["--include-private"])
        self.assertEqual(code, 0)
        self.assertTrue(" ".join(text.split()).startswith(
            "Included your private approvals from this project. Their private details aren't shown."))
        self.assertIn("python3 -m stay_safe --include-private --full", text)

    # Why: #1871
    def test_uvx_inference_is_limited_to_the_private_rerun(self):
        from stay_safe import cli, provenance
        cache = self.root / "secret-cache/archive-v0/id"
        cache.mkdir(parents=True)
        (cache / "stay_safe-1.2.3.dist-info").mkdir()
        def scan():
            with patch.object(sys, "argv", ["stay-safe"]), patch.object(sys, "prefix", str(cache)), \
                    patch.object(provenance, "ROOT", cache), patch.object(sys, "stdout", new_callable=io.StringIO) as output:
                cli.main(["--agent", "claude"] if self.local.exists() else [])
                return output.getvalue()
        plain = scan()
        self.write(self.local, "Bash(git push *)")
        with self.subTest(private=True):
            text = scan()
            self.assertIn(f"Run: uvx --python {sys.version_info.major}.{sys.version_info.minor} "
                          "stay-safe@1.2.3 --agent claude --include-private", text)
            self.assertNotIn("secret-cache", text)
        with self.subTest(private=False):
            self.assertEqual(plain.splitlines()[-1], "See it all: stay-safe --full")
