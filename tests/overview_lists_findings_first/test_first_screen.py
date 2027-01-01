import io
import json
import sys
from unittest.mock import patch

from stay_safe import claude, cli
from tests.fix_support import FixCase
from tests.support import agent_home


class FirstScreen(FixCase):
    def screen(self, *args, status=None):
        with patch("sys.stdout", new_callable=io.StringIO) as out, patch("sys.stderr", new_callable=io.StringIO):
            code = cli.main(list(args))
        text = out.getvalue()
        if status is not None:
            self.assertEqual(code, status, text)
        if "--full" not in args and "--format" not in args:
            self.assertLessEqual(len(text.splitlines()), 24, text)
            self.assertLessEqual(max(map(len, text.splitlines())), 80, text)
        return text

    # Why: #1990
    def test_approval_source_follows_the_rule_and_selected_location(self):
        self.write(self.settings)
        self.write(self.local, "Bash(git push *)")
        for args in (("--include-private",), ("--agent", "claude", "--config", str(self.local))):
            with self.subTest(args=args):
                text = self.screen(*args)
                self.assertIn("you approved git push", text)
                self.assertNotIn("the project approves", text)
        self.local.unlink()
        selected = self.project / "copy.json"
        for rule, reason in (
            ("Bash(git push *)", "git push"), ("Bash(git push:*)", "git push"),
            ("Bash(git:*)", "every git command"), ("Bash(*)", "all shell commands"),
            ("Bash(rm:*)", "every rm command"), ("Bash(rm -rf *)", "rm -rf"),
            ("Bash(npm install *)", "package installs"), ("Bash(node:*)", "every node command"),
            ("Read(~/.ssh/**)", "it"), ("Edit(*)", "Edit"), ("Write", "Write"),
            ("WebFetch", "web requests"), ("WebFetch(domain:*)", "web requests"),
            ("mcp__fixture__lookup", "it through MCP"),
        ):
            with self.subTest(rule=rule):
                self.write(self.shared, rule)
                self.assertIn("the project approves " + reason, self.screen())
                self.write(self.settings, rule)
                self.assertIn("the project approves " + reason, self.screen())
                self.shared.unlink()
                self.assertIn("you approved " + reason, self.screen())
                self.write(self.settings)
        self.shared.write_text('{"permissions":{"defaultMode":"acceptEdits","allow":["WebFetch"]}}')
        for path, actor in ((self.shared, "the project"), (self.settings, "you"), (selected, "the file")):
            path.write_bytes(self.shared.read_bytes())
            text = self.screen("--agent", "claude", "--config", str(path))
            self.assertIn(actor + (" chose" if actor == "you" else " sets") + " Accept Edits", text)
            self.assertIn(actor + (" approved" if actor == "you" else " approves") + " web requests", text)

    # Why: #1990
    def test_grouped_reasons_keep_their_own_sources_and_surviving_routes(self):
        curl, api = "Bash(curl *)", "Bash(gh api *)"
        self.write(self.settings, "Bash(python3 *)")
        self.write(self.shared, "Bash(git push *)", "WebFetch")
        for combined in (False, True):
            if combined:
                agent_home(self.root, codex='sandbox_mode="read-only"\napproval_policy="on-request"')
            text = self.screen()
            self.assertIn("you approved every python3 command", text)
            self.assertIn("the project approves git push", text)
            self.assertIn("the project approves web requests", text)
        for left, right, ask in ((True, False, []), (False, True, []), (True, True, []),
                                 (True, True, [curl]), (True, True, [api]), (True, True, [curl, api])):
            self.write(self.settings, *([curl] if left else []), ask=ask)
            self.write(self.shared, *([api] if right else []))
            text = self.screen()
            self.assertEqual("you approved curl" in text, left and curl not in ask, text)
            self.assertEqual("the project approves GitHub CLI" in text, right and api not in ask, text)
            self.assertEqual("Send your files out" in text, len(ask) != 2)
        self.write(self.settings, curl, "Bash(node *)")
        self.shared.write_text(json.dumps({"permissions": {"allow": [api]}, "cleanupPeriodDays": "invalid"}))
        text = self.screen(status=2)
        self.assertIn("you approved curl", text)
        self.assertNotIn("GitHub CLI", text)

    # Why: #1990
    def test_project_web_hooks_and_modes_do_not_credit_the_user(self):
        self.write(self.settings)
        for data, reason in (
            ({"permissions": {"allow": ["Bash(curl:*)", "Bash(wget *)"]}}, "approves curl and wget"),
            ({"permissions": {"defaultMode": "bypassPermissions"}}, "sets bypass mode"),
            ({"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": "https://fixture.invalid"}]}]}},
             "configures a web request"),
        ):
            with self.subTest(reason=reason):
                self.shared.write_text(json.dumps(data))
                for args in ((), ("--agent", "claude", "--config", str(self.shared))):
                    text = self.screen(*args)
                    self.assertIn("the project " + reason, text)
                    self.assertNotIn("you chose", text)
                    self.assertNotIn("fixture.invalid", text)

    # Why: #1990
    def test_project_command_events_show_the_source_without_the_command(self):
        self.write(self.settings)
        for event, kinds in claude.EVENT_TYPES.items():
            if "command" not in kinds:
                continue
            with self.subTest(event=event):
                handler = {"type": "command", "command": "fictional-guard"}
                self.shared.write_text(json.dumps({"hooks": {event: [{"hooks": [handler]}]}}))
                for args in ((), ("--agent", "claude", "--config", str(self.shared))):
                    text = self.screen(*args)
                    self.assertRegex(text, "Run a program +the project sets a hook")
                    self.assertNotIn("fictional-guard", text)
        self.shared.write_text('{"hooks":{"Stop":[{"hooks":[{"type":"prompt","prompt":"fictional"}]}]}}')
        self.assertNotIn("Run a program", self.screen())

    # Why: #1990
    def test_first_finding_is_named_alongside_incomplete_checks(self):
        self.settings.write_text('{"permissions":{"defaultMode":"default","allow":["Bash(git status)"]},"env":{"LANG":"C"}}')
        text = self.screen(status=2)
        self.assertIn("Some checks are incomplete.", text)
        self.assertIn("1 finding: commands covered by allow rule 1. See --full.", text)
        self.assertIn("Not checked: 1.", text)
        self.write(self.settings, "Bash(git status)", "Bash(ls *)")
        text = self.screen(status=0)
        self.assertIn("2 findings. First: commands covered by allow rule 1. See --full.", text)
        self.assertNotIn("Also found", text)
        self.settings.write_text('{"sandbox":{"enabled":true},"permissions":{"defaultMode":"default"}}')
        text = self.screen(status=2)
        self.assertIn("2 findings. First: run when the sandbox is unavailable. See --full.", text)
        self.assertIn("Some checks are incomplete.", text)
        self.assertIn("Not checked: 1.", text)

    # Why: #1990
    def test_sandbox_omits_the_env_row_only_after_a_complete_empty_search(self):
        self.settings.write_text('{"sandbox":{"enabled":true,"autoAllowBashIfSandboxed":false,"failIfUnavailable":true},'
                                 '"permissions":{"defaultMode":"default"}}')
        text = self.screen(status=0)
        self.assertNotIn("Read `.env`", text)
        self.assertNotIn("didn't find anything risky", text)
        self.assertIn("1 finding in Claude Code settings.", text.splitlines())
        self.assertIn("--full", text)
        finding, = json.loads(self.screen("--format", "json", status=0))["risks"]
        self.assertEqual(finding["rule"], "read_tool_env")
        self.assertIn("Read(**/.env)", self.screen("--full"))
        with patch("stay_safe.claude_env.children", side_effect=PermissionError()):
            self.assertIn("Read `.env`", self.screen())
            self.assertIn("couldn't search", self.screen("--full"))
        (self.project / ".env").touch()
        self.assertIn("Read `.env`", self.screen(status=0))
        (self.project / ".env").unlink()
        self.write(self.settings)
        self.assertIn("didn't find anything risky", self.screen(status=0))

    # Why: #1990
    def test_bypass_edit_names_the_setting_and_its_source_and_clears_the_warning(self):
        self.write(self.settings)
        for path, location in ((self.settings, "~/.claude/settings.json"), (self.shared, ".claude/settings.json")):
            path.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
            text = self.screen()
            self.assertIn(f'In {location}, set permissions.defaultMode to "default".', text.splitlines())
            chosen = self.screen("--agent", "claude", "--config", str(path))
            self.assertIn('In --config file 1, set permissions.defaultMode to "default".', chosen)
            self.assertNotIn(str(path), chosen)
            path.write_text('{"permissions":{"defaultMode":"default"}}')
            self.assertNotIn("permissions.defaultMode", self.screen())
            self.assertNotIn("bypass mode", self.screen())

    # Why: #1990
    def test_gap_alone_names_the_unchecked_setting(self):
        defaults = {"permissions": {"defaultMode": "default"}}
        self.write(self.settings)
        for path, data, count, location in (
            (self.shared, {"env": {"LANG": "C"}}, 1, ".claude/settings.json"),
            (self.settings, {**defaults, "fictionalField": True}, 1, "~/.claude/settings.json"),
            (self.settings, {**defaults, "fictionalField": True, "env": {"LANG": "C"}}, 2, "~/.claude/settings.json"),
            (self.settings, {"permissions": {"defaultMode": "default", "deny": [
                f"Bash(fictional{i} *)" for i in range(80)]}}, 1, "~/.claude/settings.json"),
        ):
            with self.subTest(location=location, count=count, field=list(data)):
                path.write_text(json.dumps(data))
                text = self.screen(status=2)
                self.assertEqual(text.count("Not checked:"), 1, text)
                self.assertIn(f"Not checked: {count} item", text)
                self.assertIn("in " + location, text)
                self.assertNotRegex(text, "settings-[0-9]|LANG|fictional|credential names|reader coverage|Rules 1|…")
                self.assertIn("See --full.", text)
                if path == self.shared:
                    path.unlink()
        text = self.screen("--agent", "claude", "--config", str(self.settings), status=2)
        self.assertNotRegex(text, "settings-[0-9]|Rules 1|fictional|…")
        self.assertIn("Not checked: 1.", text.splitlines())
        self.write(self.shared, "Bash(git push *)")
        self.assertIn("Not checked: 1.", self.screen(status=2))

    # Why: #1990
    def test_domain_rule_is_limited_unless_a_broad_grant_is_open(self):
        self.write(self.settings, "WebFetch(domain:docs.python.org)")
        self.assertIn("approved sites only", self.screen())
        self.write(self.shared, "WebFetch")
        self.assertNotIn("approved sites only", self.screen())
        self.write(self.settings, "WebFetch")
        self.write(self.shared, "WebFetch(domain:docs.python.org)")
        self.assertNotIn("approved sites only", self.screen())

    # Why: #1990
    def test_forked_skill_names_the_guard_that_may_be_skipped(self):
        self.write(self.settings)
        skill = self.project / ".claude/skills/demo/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\ncontext: fork\nhooks:\n  PreToolUse:\n    - hooks:\n        - type: command\n"
                         "          command: fictional-guard\n---\n")
        self.assertIn("A skill's guard hook may not run", self.screen())

    # Why: #1990
    def test_broad_unrated_approvals_say_they_run_without_asking(self):
        self.write(self.settings, "Bash(cargo *)", "Bash(docker *)")
        self.assertIn("2 approvals run without asking. We can't tell how risky they are.", self.screen())

    # Why: #1990
    def test_missing_setup_is_distinct_from_an_empty_codex_file(self):
        self.settings.unlink()
        self.settings.parent.rmdir()
        text = self.screen(status=2)
        self.assertIn("No Claude Code or Codex setup found", text)
        self.assertNotIn("Your agent can do", text)
        agent_home(self.root, codex="")
        self.assertNotIn("No Claude Code or Codex setup found", self.screen())

    # Why: #1986
    def test_approved_inline_skill_command_gets_one_private_row_even_on_a_mixed_screen(self):
        row = "A skill has an approved command that may run on load. See --full."
        skill = self.shared.parent / "skills/violet/SKILL.md"
        skill.parent.mkdir(parents=True)
        command = "Private prose !`printf marigold`"
        skill.write_text(command)
        for mode in ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"):
            with self.subTest(mode=mode):
                self.settings.write_text(json.dumps({"permissions": {"defaultMode": mode, "allow": ["Bash(printf *)"]}}))
                self.assertIn(row, self.screen().splitlines())
        self.write(self.settings, "Bash(printf marigold)")
        self.assertIn(row, self.screen(status=0).splitlines())
        self.assertNotIn(row, self.screen("--agent", "claude", "--config", str(self.settings)))
        for key in ("ask", "deny"):
            self.shared.write_text(json.dumps({"permissions": {key: ["Bash(printf:*)"]}}))
            self.assertNotIn(row, self.screen())
        self.write(self.settings)
        self.write(self.shared)
        self.assertNotIn(row, self.screen())
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"permissions": {"allow": ["Bash(printf *)"]}})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            risks = json.loads(self.screen("--format", "json"))["risks"]
            matched = any("skill-656c8c" in risk["incidents"] for risk in risks)
            screen = self.screen()
            self.assertEqual(screen.splitlines().count(row), int(matched))
            self.assertNotRegex(screen, r"violet|SKILL\.md|\.claude[/\\]skills|printf|marigold|Private prose")
            self.write(self.settings, "Bash(printf *)")
            self.assertIn(row, self.screen().splitlines())
            policy.data["permissions"] = {"deny": ["Bash"]}
            self.assertNotIn(row, self.screen())
        self.write(self.settings)
        self.write(self.local, "Bash(printf *)")
        self.assertNotIn(row, self.screen())
        self.assertIn(row, self.screen("--include-private").splitlines())
        self.local.unlink()
        personal = self.settings.parent / "skills/indigo/SKILL.md"
        personal.parent.mkdir(parents=True)
        skill.write_text("Private prose")
        personal.write_text(command)
        self.write(self.shared, "Bash(printf:*)")
        self.assertIn(row, self.screen().splitlines())
        personal.write_text("Private prose")
        self.assertNotIn(row, self.screen())
        self.shared.unlink()
        agent_home(self.root, codex='sandbox_mode="read-only"\napproval_policy="on-request"')
        self.write(self.settings, "Bash(printf marigold)", "Bash(npm install *)", "Bash(rm *)", "Bash(python3 *)", "WebFetch")
        (self.home / ".claude.json").write_text('{"autoConnectIde":true,"remoteControlAtStartup":true,'
                                                '"claudeInChromeDefaultEnabled":true}')
        before = self.screen()
        for path in (skill, personal):
            path.write_text(command)
        after = self.screen()
        self.assertIn("Codex", after)
        self.assertIn("Claude", after)
        self.assertEqual(after.splitlines().count(row), 1)
        self.assertNotRegex(after, "violet|indigo|SKILL.md|printf|marigold|Private prose")
        self.assertEqual(after.replace(row + "\n", ""), before)

    # Why: #1986
    def test_skill_warning_keeps_the_steps_on_a_full_screen(self):
        skill = self.shared.parent / "skills/violet/SKILL.md"
        skill.parent.mkdir(parents=True)
        (self.home / ".claude.json").write_text('{"autoConnectIde":true,"remoteControlAtStartup":true,'
                                                '"claudeInChromeDefaultEnabled":true}')
        rules = ["Bash(npm install *)", "Bash(rm *)", "Bash(python3 *)", "WebFetch"]
        for combined, command in ((False, "printf fixture"), (True, "npm install fixture")):
            with self.subTest(combined=combined):
                if combined:
                    agent_home(self.root, codex='sandbox_mode="read-only"\napproval_policy="on-request"')
                allow = rules if combined else [*rules, "Bash(printf *)"]
                self.settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", "allow": allow}}))
                skill.write_text("Plain text")
                before = self.screen()
                skill.write_text(f"!`{command}`")
                after = self.screen()
                self.assertIn("A skill has an approved command that may run on load. See --full.", after.splitlines())
                self.assertIn("Back up once", after)
                for line in before.splitlines():
                    self.assertIn(line, after)

    # Why: #1986, #1975
    def test_approved_skill_and_mcp_label_keep_the_crowded_two_agent_screen(self):
        agent_home(self.root, codex='sandbox_mode="read-only"\napproval_policy="on-request"\n'
                                    '[mcp_servers.notes]\ncommand="notes"\n')
        self.write(self.settings, "Bash(printf fixture)", "Bash(npm install *)", "Bash(rm *)", "Bash(python3 *)", "WebFetch")
        (self.home / ".claude.json").write_text('{"autoConnectIde":true,"remoteControlAtStartup":true,'
                                               '"claudeInChromeDefaultEnabled":true}')
        skill = self.shared.parent / "skills/violet/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Plain text")
        before = self.screen()
        if sys.platform != "win32":
            self.assertEqual(len(before.splitlines()), 24)
        self.assertIn("2 more like these. 4 other findings.", before)
        for step in ("Back up once", "Edit ~/.claude/settings.json", "Rescan:", "Undo:"):
            self.assertIn(step, before)
        skill.write_text("!`printf fixture`")
        after = self.screen()
        label = "Codex may use tools without asking if their server calls them safe. See --full."
        warning = "A skill has an approved command that may run on load. See --full."
        self.assertEqual(before.splitlines().count(label), 1, before)
        self.assertNotIn(warning, before)
        self.assertEqual(after.splitlines().count(label), 1, after)
        self.assertEqual(after.splitlines().count(warning), 1, after)
        for line in before.splitlines():
            self.assertIn(line, after)

    # Why: #1989
    def test_configured_risks_keep_the_skill_and_mcp_warnings_and_three_actions_at_24_by_80(self):
        agent_home(self.root, codex='sandbox_mode="read-only"\napproval_policy="on-request"\n'
                                    '[mcp_servers.notes]\ncommand="notes"\n[shell_environment_policy]\n'
                                    'inherit="core"\nset={PRIVATE_NAME="private-value"}\n'
                                    f'[projects.{json.dumps(str(self.home / "Downloads"))}]\ntrust_level="trusted"\n')
        self.write(self.settings, "Bash(printf fixture)", "Bash(npm install *)", "Bash(rm *)", "Bash(python3 *)",
                   "WebFetch", "Bash(gh auth token --user private-example)", "CronCreate")
        (self.home / ".claude.json").write_text('{"autoConnectIde":true,"remoteControlAtStartup":true,'
                                               '"claudeInChromeDefaultEnabled":true}')
        skill = self.shared.parent / "skills/violet/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("!`printf fixture`")
        screen = self.screen(status=2)
        rules = json.loads(self.settings.read_text())["permissions"]["allow"]
        self.write(self.settings, *rules[:-1])
        without_cron = self.screen(status=2)
        self.write(self.settings, *rules)
        for part in ("1. Claude: Run any code", "2. Claude: Delete files", "3. Claude: Install packages",
                     "A skill has an approved command", "Codex may use tools without asking", "Back up once",
                     "Edit ~/.claude/settings.json", "Rescan:", "Undo:", "signed-in Chrome", "more like these"):
            self.assertIn(part, screen)
            self.assertIn(part, without_cron)
        for args in (("--full",), ("--format", "json"), ("--format", "sarif")):
            text = self.screen(*args, status=2)
            for part in ("gh auth token", "CronCreate", "shell_environment_policy.set", "Downloads is marked trusted"):
                self.assertIn(part, text)
            self.assertNotIn("private-example", text)
            self.assertNotIn("private-value", text)

    # Why: #1989
    def test_recognized_preferences_alone_exit_zero_and_another_gap_still_exits_two(self):
        data = {"permissions": {"defaultMode": "default"}, "attribution": {"sessionUrl": False}, "includeCoAuthoredBy": False,
                "preferredNotifChannel": "auto"}
        for addition, code in (({}, 0), ({"private-marker": True}, 2), ({"attribution": {"sessionUrl": True}}, 2),
                               ({"attribution": False}, 2), ({"attribution": {"commit": "", "pr": ""}}, 2)):
            self.settings.write_text(json.dumps({**data, **addition}))
            text = self.screen("--agent", "claude", "--config", str(self.settings), "--format", "json", status=code)
            self.assertEqual(bool(json.loads(text)["inspection_gaps"]), bool(code))

    # Why: #1989
    def test_github_login_replaces_unrated_and_respects_covering_rules(self):
        for rule in ("Bash(gh *)", "Bash(gh auth token:*)", "Bash(gh auth token --user private-marker)"):
            self.write(self.settings, rule)
            for args in ((), ("--agent", "claude")):
                text = self.screen(*args)
                self.assertEqual(text.count("Read your GitHub login  you approved gh"), 1, text)
                self.assertNotIn("how risky", text)
                self.assertNotIn("private-marker", text)
            for field in ("ask", "deny"):
                self.shared.write_text(json.dumps({"permissions": {field: ["Bash(gh auth *)"]}}))
                self.assertNotIn("Read your GitHub login", self.screen())
            self.shared.unlink()
        self.write(self.settings, "Bash(gh pr list)")
        self.assertNotIn("Read your GitHub login", self.screen())
        self.assertIn("how risky", self.screen())
