from html import unescape
import json
import os
import re
import shutil
import subprocess
import sys
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from stay_safe.short_report import short_lines
from tests.claude_scope import ScopeCase
from tests.support import ConfigCase, agent_home, fixture_pythonpath, hang_guard, section

RULE = "global_instructions_writable"
PATH = "~/.claude/CLAUDE.md"
EXACT = f"Edit({PATH})"
TITLE = "Edit tool on global instructions"
YOU = "You decide."
BLOCKED = "Blocked."
UNKNOWN = "We couldn't determine who decides."
BASH_NOTE = "Bash commands that run outside the sandbox can still change the file."
WARNING = f"Claude can rewrite `{PATH}` without asking."
SHELL_ASKS = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
              "Bash(rm *)", "Bash(claude plugin*)"]
SHELL_ROWS = ("Share code", "Delete files", "Install plugins")


def state_line(answer, prefix=""):
    return f"{prefix}{TITLE}  {answer}"


def risky_count(screen):
    found = re.search(r"Your agent can do (\d+) risky things? without asking you", screen)
    return int(found[1]) if found else 0


def numbered(screen):
    return [line for line in screen.splitlines() if re.match(r"\d+\. ", line)]


def state_notes(markdown):
    setup = section(markdown, "Claude Code setup")
    return [line for line in setup.splitlines() if "your global instructions" in line]


def setup_blocks(markdown):
    return section(markdown, "Claude Code setup").split("\n\n")


def catalog_notes(public):
    return [entry for entry in public["catalog"]
            if entry["kind"] == "setup note" and "your global instructions" in entry["observations"][0]]


class GlobalInstructionState(ConfigCase):
    def setUp(self):
        super().setUp()
        config_dir = patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": ""})
        config_dir.start()
        self.addCleanup(config_dir.stop)
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def screen(self, *reports):
        return "\n".join(short_lines([(report, {}) for report in reports])[0])

    def warnings(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def scan(self, *args, env=None):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                              env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "PATH": str(self.home / ".local/bin") + os.pathsep + os.defpath,
                                   "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath(), **(env or {})},
                              capture_output=True, text=True, timeout=hang_guard())

    def assert_note(self, note, rule, key, answer, path=PATH):
        for words in (f"`{rule}`", f"`permissions.{key}`", "your global instructions", f"`{path}`", BASH_NOTE,
                      f"*Who decides:* {answer}"):
            self.assertIn(words, note)

    # Why: #1916
    def test_auto_rules_show_whether_the_edit_tool_asks_or_is_blocked_on_both_screens(self):
        cases = (
            ("none", {}, None, None),
            ("ask", {"ask": [EXACT]}, YOU, "ask"),
            ("deny", {"deny": [EXACT]}, BLOCKED, "deny"),
            ("ask and deny", {"ask": [EXACT], "deny": [EXACT]}, BLOCKED, "deny"),
            ("near miss", {"ask": ["Edit(./CLAUDE.md)"]}, None, None),
        )
        counts = {}
        for name, rules, answer, key in cases:
            with self.subTest(case=name):
                path = self.config(json.dumps({"permissions": {"defaultMode": "auto", **rules}}), "chosen.json")
                short = self.scan("--agent", "claude", "--config", str(path))
                full = self.scan("--agent", "claude", "--config", str(path), "--full")
                for run in (short, full):
                    self.assertEqual(run.returncode, 2, run.stderr)
                lines = short.stdout.splitlines()
                counts[name] = risky_count(short.stdout)
                notes = state_notes(full.stdout)
                findings = section(full.stdout, "Claude Code findings")
                if answer:
                    self.assertEqual([line for line in lines if TITLE in line], [state_line(answer)])
                    self.assertNotIn(WARNING, findings)
                    self.assertEqual(len(notes), 1, full.stdout)
                    self.assert_note(notes[0], EXACT, key, answer)
                    block, = [block for block in setup_blocks(full.stdout) if notes[0] in block]
                    self.assertTrue(block.startswith("**Settings file `settings-1`"), block)
                    self.assertNotIn(PATH, section(full.stdout, "What to change"))
                else:
                    self.assertFalse([line for line in lines if TITLE in line], short.stdout)
                    self.assertIn(WARNING, findings)
                    self.assertEqual(notes, [])
                if name == "near miss":
                    self.assertIn("Rule 1 in permissions.ask was not checked.",
                                  section(full.stdout, "Claude Code not checked"))
        self.assertEqual(counts["ask"], counts["none"] - 1)
        self.assertEqual(counts["deny"], counts["ask"])
        self.assertEqual(counts["ask and deny"], counts["ask"])
        self.assertEqual(counts["near miss"], counts["none"])

    # Why: #1916
    def test_an_explicit_ask_still_says_you_decide_in_bypass_mode(self):
        report = self.selected({"permissions": {"defaultMode": "bypassPermissions", "ask": [EXACT]}})
        self.assertEqual(self.warnings(report), [])
        self.assertIn(state_line(YOU), self.screen(report).splitlines())
        note, = state_notes(render(report, "markdown"))
        self.assert_note(note, EXACT, "ask", YOU)

    # Why: #1916
    def test_a_hook_that_receives_edit_leaves_the_answer_unknown_with_its_check(self):
        hooks = {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "/opt/fictional/guard"}]}]}
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": [EXACT]}, "hooks": hooks})
        screen = self.screen(report).splitlines()
        self.assertIn(state_line(UNKNOWN), screen)
        self.assertIn("Check PreToolUse group 1, hook 1.", screen)
        note, = state_notes(render(report, "markdown"))
        self.assert_note(note, EXACT, "ask", UNKNOWN)
        self.assertIn(f"`{EXACT}` is in `permissions.ask`", note)
        for promise in ("ask before", "makes", "blocks"):
            self.assertNotIn(promise, note)
        self.assertIn("Check PreToolUse: matcher group 1, hook 1.", note)
        other = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/opt/fictional/guard"}]}]}
        report = self.selected({"permissions": {"defaultMode": "auto", "ask": [EXACT]}, "hooks": other})
        self.assertIn(state_line(YOU), self.screen(report).splitlines())

    # Why: #1916, #1905
    def test_unread_plugin_hooks_leave_the_ask_state_open_and_a_deny_still_blocks(self):
        for enabled, key, answer in ((True, "ask", UNKNOWN), (False, "ask", YOU), (True, "deny", BLOCKED)):
            with self.subTest(enabled=enabled, key=key):
                report = self.selected({"permissions": {"defaultMode": "auto", key: [EXACT]},
                                        "enabledPlugins": {"sample@fictional": enabled}})
                self.assertIn(state_line(answer), self.screen(report).splitlines())
                note, = state_notes(render(report, "markdown"))
                self.assert_note(note, EXACT, key, answer)
                self.assertEqual("enabled plugin hooks" in note, answer == UNKNOWN, note)

    # Why: #1916
    def test_contrasting_selected_files_name_their_file_on_the_short_screen(self):
        report = self.selected({"permissions": {"defaultMode": "bypassPermissions", "ask": [EXACT]}},
                               {"permissions": {"defaultMode": "bypassPermissions", "deny": [EXACT]}})
        state = [line for line in self.screen(report).splitlines() if TITLE in line]
        self.assertEqual(state, [f"file 1: {state_line(YOU)}", f"file 2: {state_line(BLOCKED)}"])

    # Why: #1916
    def test_each_route_closes_on_its_own_and_an_unplaced_spelling_keeps_the_warning(self):
        def scan(**rules):
            report = self.selected({"permissions": {"defaultMode": "auto", **rules}})
            return report, self.screen(report), json.loads(render(report, "json"))

        report, screen, public = scan(ask=[EXACT])
        self.assertIn(state_line(YOU), screen.splitlines())
        self.assertEqual(self.warnings(report), [])
        for row in SHELL_ROWS:
            self.assertIn(row, screen)

        report, screen, public = scan(ask=SHELL_ASKS)
        self.assertNotIn(TITLE, screen)
        self.assertEqual(len(self.warnings(report)), 1)
        self.assertEqual(catalog_notes(public), [])
        for row in SHELL_ROWS:
            self.assertNotIn(row, numbered(screen))

        report, screen, public = scan(ask=[EXACT, *SHELL_ASKS])
        self.assertIn(state_line(YOU), screen.splitlines())
        self.assertEqual(self.warnings(report), [])
        self.assertFalse([line for line in numbered(screen) if any(row in line for row in SHELL_ROWS)], screen)

        report, screen, public = scan(deny=[EXACT], allow=["Bash(rm *)"])
        self.assertIn(state_line(BLOCKED), screen.splitlines())
        deletes = [risk for risk in public["risks"] if risk["entry"] == "settings-1:permissions.allow.1"]
        self.assertTrue(deletes, public["risks"])
        self.assertNotIn(BLOCKED, [risk.get("decision") for risk in deletes])

        for spelling in (f"Edit(/{self.home}/.claude/CLAUDE.md)", "Edit(/CLAUDE.md)"):
            with self.subTest(spelling=spelling):
                report, screen, public = scan(ask=[spelling])
                self.assertEqual(len(self.warnings(report)), 1)
                self.assertNotIn(TITLE, screen)
                self.assertEqual(catalog_notes(public), [])
                self.assertIn("settings-1: Rule 1 in permissions.ask was not checked.", public["inspection_gaps"])

    # Why: #1916
    def test_applying_the_printed_advice_to_a_copy_shows_the_state_on_rescan(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps({"permissions": {"defaultMode": "auto"}}), encoding="utf-8")
        before = self.scan("--agent", "claude", "--full")
        self.assertEqual(before.returncode, 2, before.stderr)
        self.assertIn(WARNING, before.stdout)
        steps = section(before.stdout, "What to change")
        block = json.loads(re.search(r"```json\n(.*?)\n```", steps, re.S)[1])
        asks = block["permissions"]["ask"]
        self.assertIn(EXACT, asks)
        copy = self.root / "copy-home"
        shutil.copytree(self.home, copy)
        target = copy / ".claude/settings.json"
        data = json.loads(target.read_text(encoding="utf-8"))
        data["permissions"]["ask"] = asks
        target.write_text(json.dumps(data), encoding="utf-8")
        after = self.scan("--agent", "claude", env={"HOME": str(copy), "USERPROFILE": str(copy)})
        self.assertEqual(after.returncode, 2, after.stderr)
        self.assertIn(state_line(YOU), after.stdout.splitlines())
        self.assertEqual(json.loads(settings.read_text(encoding="utf-8")), {"permissions": {"defaultMode": "auto"}})

    # Why: #1916
    def test_a_discovered_project_rule_shows_the_state_but_a_separate_snapshot_keeps_the_warning(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        project = {"permissions": {"ask": [EXACT]}}
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text(json.dumps(user), encoding="utf-8")
        (self.project / ".claude").mkdir()
        (self.project / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")
        run = self.scan("--agent", "claude")
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertIn(state_line(YOU), run.stdout.splitlines())
        full = self.scan("--agent", "claude", "--full")
        note, = state_notes(full.stdout)
        self.assert_note(note, EXACT, "ask", YOU)
        block, = [block for block in setup_blocks(full.stdout) if note in block]
        self.assertIn(".claude/settings.json", block.splitlines()[0])
        self.assertNotIn(str(self.root), full.stdout)

        report = self.selected(user, project)
        self.assertEqual([risk["entry"] for risk in self.warnings(report)], ["settings-1:permissions.defaultMode"])
        self.assertEqual([entry["source"] for entry in catalog_notes(json.loads(render(report, "json")))], ["settings-2"])

    # Why: #1916
    def test_a_rule_in_a_file_that_may_not_load_leaves_the_state_undetermined(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": {"defaultMode": "auto"}}),
                                                          encoding="utf-8")
        (self.project / ".claude").mkdir()
        project = self.project / ".claude/settings.json"
        check = "Check `.claude/settings.json` (may not load)."
        for invalid, user_deny, answer in ((True, False, UNKNOWN), (False, False, BLOCKED), (True, True, BLOCKED)):
            with self.subTest(invalid=invalid, user_deny=user_deny):
                data = {"permissions": {"deny": [EXACT]}, **({"cleanupPeriodDays": "x"} if invalid else {})}
                project.write_text(json.dumps(data), encoding="utf-8")
                user = {"permissions": {"defaultMode": "auto", **({"deny": [EXACT]} if user_deny else {})}}
                (self.home / ".claude/settings.json").write_text(json.dumps(user), encoding="utf-8")
                short = self.scan("--agent", "claude")
                full = self.scan("--agent", "claude", "--full")
                for run in (short, full):
                    self.assertEqual(run.returncode, 2, run.stderr)
                lines = short.stdout.splitlines()
                self.assertEqual([line for line in lines if TITLE in line], [state_line(answer)], short.stdout)
                note, = state_notes(full.stdout)
                if answer == UNKNOWN:
                    self.assert_note(note, EXACT, "deny", UNKNOWN)
                    self.assertIn(f"`{EXACT}` is in `permissions.deny`", note)
                    for promise in ("ask before", "makes", "blocks"):
                        self.assertNotIn(promise, note)
                    self.assertIn(check, note)
                    self.assertIn("Check `.claude/settings.json`.", lines)
                else:
                    self.assert_note(note, EXACT, "deny", answer)
                    block, = [block for block in setup_blocks(full.stdout) if note in block]
                    place = "~/.claude/settings.json" if user_deny else ".claude/settings.json"
                    self.assertTrue(block.startswith(f"**Settings file `{place}`"), block)
                self.assertNotIn(str(self.root), full.stdout)

    # Why: #1916, #1927
    def test_modes_outside_the_shared_list_give_no_definite_state(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        (self.project / ".claude").mkdir()
        project = self.project / ".claude/settings.json"
        for mode in ("dontAsk", "plan"):
            for key in ("ask", "deny"):
                with self.subTest(mode=mode, key=key, place="alone"):
                    settings.write_text(json.dumps({"permissions": {"defaultMode": mode, key: [EXACT]}}),
                                        encoding="utf-8")
                    project.write_text("{}", encoding="utf-8")
                    chosen = self.config(json.dumps({"permissions": {"defaultMode": mode, key: [EXACT]}}), "chosen.json")
                    for args in (("--agent", "claude"), ("--agent", "claude", "--config", str(chosen))):
                        run = self.scan(*args)
                        self.assertEqual(run.returncode, 0, run.stderr)
                        self.assertNotIn(TITLE, run.stdout)
                if mode == "dontAsk":
                    continue
                with self.subTest(mode=mode, key=key, place="project"):
                    settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", key: [EXACT]}}),
                                        encoding="utf-8")
                    project.write_text(json.dumps({"permissions": {"defaultMode": mode}}), encoding="utf-8")
                    short = self.scan("--agent", "claude")
                    full = self.scan("--agent", "claude", "--full")
                    for run in (short, full):
                        self.assertEqual(run.returncode, 2, run.stderr)
                    lines = short.stdout.splitlines()
                    self.assertEqual([line for line in lines if TITLE in line], [state_line(UNKNOWN)], short.stdout)
                    self.assertIn("Check the permission mode.", lines)
                    note, = state_notes(full.stdout)
                    self.assert_note(note, EXACT, key, UNKNOWN)
                    self.assertIn(f"`{EXACT}` is in `permissions.{key}`", note)
                    for promise in ("ask before", "makes", "blocks"):
                        self.assertNotIn(promise, note)
                    self.assertIn("Check the permission mode.", note)

    # Why: #1916
    def test_a_custom_config_directory_shows_the_state_for_a_whole_edit_rule_only(self):
        private = self.root / "private-config-directory"
        with patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(private)}):
            report = self.selected({"permissions": {"defaultMode": "auto", "deny": ["Edit"]}})
            self.assertIn(state_line(BLOCKED), self.screen(report).splitlines())
            for name in ("markdown", "json", "sarif"):
                self.assertNotIn("private-config-directory", render(report, name))
            note, = state_notes(render(report, "markdown"))
            self.assert_note(note, "Edit", "deny", BLOCKED, path="$CLAUDE_CONFIG_DIR/CLAUDE.md")
            report = self.selected({"permissions": {"defaultMode": "auto", "deny": [EXACT]}})
            self.assertEqual(len(self.warnings(report)), 1)
            self.assertNotIn(TITLE, self.screen(report))

    # Why: #1916
    def test_the_state_appears_once_in_each_export_and_adds_no_sarif_result(self):
        baseline = self.selected({"permissions": {"defaultMode": "auto"}})
        expected = [item for item in json.loads(render(baseline, "sarif"))["runs"][0]["results"] if item["ruleId"] != RULE]
        for key, answer in (("ask", YOU), ("deny", BLOCKED)):
            with self.subTest(key=key):
                report = self.selected({"permissions": {"defaultMode": "auto", key: [EXACT]}})
                run = json.loads(render(report, "sarif"))["runs"][0]
                self.assertEqual(run["results"], expected)
                notes = [item["message"]["text"] for item in run["invocations"][0]["toolExecutionNotifications"]
                         if "your global instructions" in item["message"]["text"]]
                self.assertEqual(len(notes), 1)
                self.assertIn(f"Who decides:* {answer}", notes[0])
                public = json.loads(render(report, "json"))
                entry, = catalog_notes(public)
                self.assertEqual(entry["source"], "settings-1")
                self.assert_note(entry["observations"][0], EXACT, key, answer)
                self.assertEqual(self.warnings(public), [])
                for name in ("markdown", "html"):
                    text = re.sub(r"<[^>]+>|\*", "", unescape(render(report, name)))
                    self.assertEqual(text.count("your global instructions"), 1, name)
                    self.assertEqual(text.count(f"Who decides: {answer}"), 1, name)

    # Why: #1916
    def test_screens_keep_the_count_three_actions_and_overflow_at_24_by_80(self):
        agent_home(self.root, claude="{}", codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        settings = self.home / ".claude/settings.json"
        screens = {}
        for name, rules in (("none", {}), ("ask", {"ask": [EXACT]})):
            settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", **rules}}), encoding="utf-8")
            for args, prefix in ((("--agent", "claude"), ""), ((), "Claude: ")):
                run = self.scan(*args)
                self.assertEqual(run.returncode, 2, run.stderr)
                lines = run.stdout.splitlines()
                self.assertLessEqual(len(lines), 24, run.stdout)
                self.assertLessEqual(max(map(len, lines)), 80, run.stdout)
                screens[name, prefix] = run.stdout
                state = [line for line in lines if TITLE in line]
                self.assertEqual(state, [state_line(YOU, prefix)] if name == "ask" else [], run.stdout)
        for prefix in ("", "Claude: "):
            with self.subTest(prefix=prefix):
                none, ask = screens["none", prefix], screens["ask", prefix]
                self.assertEqual(risky_count(ask), risky_count(none) - 1)
                self.assertEqual(numbered(ask), numbered(none))
                self.assertEqual(len(numbered(ask)), 3)
                self.assertRegex(ask, r"(?m)^(\d+ more like these\.|Also found: \d+ more\.)")
        hooks = {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "exit 2"}]}]}
        settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", "ask": [EXACT]}, "hooks": hooks}),
                            encoding="utf-8")
        for args, prefix in ((("--agent", "claude"), ""), ((), "Claude: ")):
            with self.subTest(hook=True, prefix=prefix):
                run = self.scan(*args)
                self.assertEqual(run.returncode, 2, run.stderr)
                lines = run.stdout.splitlines()
                self.assertLessEqual(len(lines), 24, run.stdout)
                self.assertLessEqual(max(map(len, lines)), 80, run.stdout)
                index = lines.index(state_line(UNKNOWN, prefix))
                self.assertEqual(lines[index + 1].strip(), "Check PreToolUse group 1, hook 1.", run.stdout)


class ManagedOnlyRules(ScopeCase):
    # Why: #1916
    def test_a_managed_lock_keeps_the_warning_and_gives_no_state_for_ordinary_rules(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        project = {"permissions": {"deny": [EXACT]}}
        with patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": ""}):
            for locked in (False, True):
                with self.subTest(locked=locked):
                    report = self.discovered(user, project, {"allowManagedPermissionRulesOnly": locked})
                    screen = "\n".join(short_lines([(report, {})])[0])
                    markdown = render(report, "markdown")
                    warnings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                    if locked:
                        self.assertEqual(len(warnings), 1)
                        self.assertNotIn(TITLE, screen)
                        self.assertEqual(state_notes(markdown), [])
                        self.assertIn("administrator", warnings[0]["advice"])
                    else:
                        self.assertEqual(warnings, [])
                        self.assertIn(state_line(BLOCKED), screen.splitlines())
                        self.assertEqual(len(state_notes(markdown)), 1)
