import html
import json
import os
import re
import subprocess
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from stay_safe.short_report import short_lines

from tests.support import ROOT, SUBAGENT_LAUNCH, SUBAGENT_NOTIFICATION, ConfigCase, agent_home, fixture_pythonpath, hang_guard, section


YOU = "You decide."
AI = "Another AI decides."
BLOCKED = "Blocked."
UNKNOWN = "We couldn't determine who decides."
SPEND = "Check Claude Code spending: claude.ai/settings/usage or where you pay."
OPENING = "Subagents and dynamic workflows can use your allowance quickly when one request launches many agents."
CLOSING = "Live approvals depend on the session and its other controls."
PLACEHOLDERS = "Use the same paths in the same order for the placeholders below."
HOOK = {"PreToolUse": [{"matcher": "Agent", "hooks": [{"type": "command", "command": "/opt/example/check-agent"}]}]}


def selected(*, ask=(), deny=(), allow=(), **fields):
    permissions = {"defaultMode": "auto"}
    for key, rules in (("ask", ask), ("deny", deny), ("allow", allow)):
        if rules:
            permissions[key] = list(rules)
    return {"permissions": permissions, **fields}


FOUR = {
    "neither": (selected(), AI, UNKNOWN),
    "Agent": (selected(ask=["Agent"]), YOU, UNKNOWN),
    "both": (selected(ask=["Agent", "Workflow"]), YOU, UNKNOWN),
    "Agent + disableWorkflows": (selected(ask=["Agent"], disableWorkflows=True), YOU, BLOCKED),
}


HELPER_LINE = re.compile(r"Claude Code (?:settings-\d+ )?(?:subagents|workflows): .*")


def helper_lines(lines):
    return [line for line in lines if HELPER_LINE.fullmatch(line) or line == SPEND]


class HelperDecisionTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                              env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "PATH": os.defpath, "STAY_SAFE_TEST_NO_NETWORK": "1",
                                   "PYTHONPATH": fixture_pythonpath()},
                              capture_output=True, text=True, timeout=hang_guard())

    def screen(self, *datas):
        paths = [self.config(json.dumps(data), f"selected-{index}.json") for index, data in enumerate(datas, 1)]
        return short_lines([(inspect(paths), {})])[0]

    def answers(self, data):
        return helper_lines(self.screen(data))

    def expect(self, subagents, workflows, label="Claude Code"):
        return [f"{label} subagents: {subagents}", f"{label} workflows: {workflows}"]

    # Why: #1917
    def test_the_four_auto_mode_files_show_their_answers_after_the_counts_and_keep_the_edit(self):
        for name, (data, subagents, workflows) in FOUR.items():
            with self.subTest(file=name):
                path = self.config(json.dumps(data), "settings.json")
                result = self.scan("--agent", "claude", "--config", str(path))
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                lines = result.stdout.splitlines()
                self.assertIn("Your agent can do 6 risky things without asking you:", lines)
                self.assertEqual(re.findall(r"^(\d+)\. ", result.stdout, re.M), ["1", "2", "3"])
                counts = lines.index("3 more like these. Not checked: 2.")
                self.assertEqual(lines[counts + 1:counts + 5], self.expect(subagents, workflows) + [SPEND, PLACEHOLDERS])
                self.assertIn("Edit --config file 1 manually. Append missing rules. Keep the rest.", lines)
                self.assertIn("Undo: restore that file from its first backup.", lines)
                self.assertLessEqual(len(lines), 24, result.stdout)
                self.assertLessEqual(max(map(len, lines)), 80)

    # Why: #1917
    def test_the_typical_auto_screen_keeps_its_edit_and_the_full_report_keeps_the_answers(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_bytes((ROOT / "tests/report_size_fixtures/cc-auto.json").read_bytes())
        short = self.scan()
        self.assertEqual(short.returncode, 2, short.stdout + short.stderr)
        lines = short.stdout.splitlines()
        self.assertEqual(helper_lines(lines), [])
        self.assertIn("Edit ~/.claude/settings.json manually. Append missing rules and keep the rest.", lines)
        self.assertIn("Undo: restore that file from its first backup:", lines)
        self.assertNotIn("To change these, see the steps in --full.", lines)
        self.assertLessEqual(len(lines), 24, short.stdout)
        expected = f"{OPENING} Subagents: {AI} Workflows: {UNKNOWN} "
        full = self.scan("--full")
        encoded = self.scan("--format", "json")
        self.assertEqual((full.returncode, encoded.returncode), (2, 2), full.stderr + encoded.stderr)
        gaps = " ".join(json.loads(encoded.stdout)["inspection_gaps"])
        for text in (full.stdout, gaps):
            self.assertEqual(text.count(expected), 1, text)
            self.assertEqual(text.count(f"{CLOSING} {SPEND}"), 1, text)

    # Why: #1917
    def test_the_full_note_carries_the_same_answers_and_spending_check_in_every_format(self):
        for name, (data, subagents, workflows) in FOUR.items():
            report = inspect([self.config(json.dumps(data), "settings.json")])
            self.assertEqual(helper_lines(short_lines([(report, {})])[0]), self.expect(subagents, workflows) + [SPEND])
            expected = f"{OPENING} Subagents: {subagents} Workflows: {workflows} "
            for output in ("markdown", "json", "html", "sarif"):
                with self.subTest(file=name, output=output):
                    text = render(report, output)
                    if output == "json":
                        text = " ".join(json.loads(text)["inspection_gaps"])
                    elif output == "sarif":
                        text = " ".join(note["message"]["text"] for run in json.loads(text)["runs"]
                                        for note in run["invocations"][0]["toolExecutionNotifications"])
                    elif output == "html":
                        text = html.unescape(re.sub(r"<[^>]+>", "", text))
                    self.assertEqual(text.count(expected), 1, text)
                    self.assertEqual(text.count(f"{CLOSING} {SPEND}"), 1, text)
                    self.assertEqual(text.count(SPEND), 1, text)

    # Why: #1917
    def test_each_agent_rule_spelling_gives_its_documented_subagent_answer(self):
        cases = (
            (dict(deny=["Agent"]), BLOCKED),
            (dict(deny=["Task"]), BLOCKED),
            (dict(deny=["Agent"], ask=["Agent"]), BLOCKED),
            (dict(deny=["Task"], ask=["Agent(Explore)"]), BLOCKED),
            (dict(ask=["Task"]), YOU),
            (dict(ask=["Agent"], deny=["Agent(Explore)"]), YOU),
            (dict(ask=["Agent(Explore)"]), UNKNOWN),
            (dict(deny=["Task(Explore)"]), UNKNOWN),
            (dict(allow=["Agent"]), AI),
            (dict(allow=["Task"], ask=["Workflow"]), AI),
        )
        for rules, subagents in cases:
            with self.subTest(rules=rules):
                self.assertEqual(self.answers(selected(**rules)), self.expect(subagents, UNKNOWN) + [SPEND])

    # Why: #1917
    def test_only_a_workflow_switch_blocks_workflows_and_leaves_the_subagent_answer(self):
        off = claude.WORKFLOW_ENV
        cases = (
            (dict(enableWorkflows=False), BLOCKED),
            (dict(env={off: "1"}), BLOCKED),
            (dict(disableWorkflows=True, enableWorkflows=True), BLOCKED),
            (dict(disableWorkflows="true"), UNKNOWN),
            (dict(env={off: "0"}, enableWorkflows=True), UNKNOWN),
            (dict(ask=["Workflow(deep-research)"]), UNKNOWN),
            (dict(deny=["Workflow"]), UNKNOWN),
        )
        for fields, workflows in cases:
            with self.subTest(fields=fields):
                self.assertEqual(self.answers(selected(**fields)), self.expect(AI, workflows) + [SPEND])
        report = inspect([self.config(json.dumps(selected(disableWorkflows="true")), "invalid.json")])
        self.assertIn("settings-1: disableWorkflows has an invalid boolean; its behavior is unknown.",
                      report["inspection_gaps"])

    # Why: #1917
    def test_several_selected_files_keep_their_own_answers_and_one_spending_line(self):
        lines = self.screen(selected(), {"permissions": {"defaultMode": "default", "ask": ["Agent"]}},
                            selected(deny=["Task"], enableWorkflows=False), selected(ask=["Agent(Explore)"]))
        self.assertEqual(helper_lines(lines), [
            *self.expect(AI, UNKNOWN, "Claude Code settings-1"),
            *self.expect(BLOCKED, BLOCKED, "Claude Code settings-3"),
            *self.expect(UNKNOWN, UNKNOWN, "Claude Code settings-4"),
            SPEND,
        ])
        self.assertLessEqual(max(map(len, lines)), 80)

    # Why: #1917
    def test_the_lines_stay_out_where_there_is_no_auto_mode_note(self):
        for mode in ("default", "plan", "bypassPermissions", "acceptEdits"):
            with self.subTest(mode=mode):
                data = {"permissions": {"defaultMode": mode, "ask": ["Agent"]}, "disableWorkflows": True}
                report = inspect([self.config(json.dumps(data), "settings.json")])
                self.assertEqual(helper_lines(short_lines([(report, {})])[0]), [])
                self.assertNotIn(SPEND, render(report))

    # Why: #1917
    def test_managed_and_project_values_decide_the_answers_in_a_discovery_scan(self):
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"enableWorkflows": False, "permissions": {"deny": ["Task"]}})
        path = self.config(json.dumps(selected(ask=["Agent"], enableWorkflows=True)), "user.json")
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        self.assertEqual(helper_lines(short_lines([(report, {})])[0]), self.expect(BLOCKED, BLOCKED) + [SPEND])

        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_text(json.dumps(selected(enableWorkflows=False)), encoding="utf-8")
        settings = self.project / ".claude" / "settings.json"
        settings.parent.mkdir()
        for data, subagents, workflows in (({}, AI, BLOCKED),
                                           ({"permissions": {"ask": ["Agent"]}}, YOU, BLOCKED),
                                           ({"enableWorkflows": True}, AI, UNKNOWN),
                                           ({"enableWorkflows": True, "disableWorkflows": True}, AI, BLOCKED),
                                           ({"permissions": {"deny": ["Agent"]}, "enableWorkflows": True}, BLOCKED, UNKNOWN)):
            with self.subTest(project=data):
                settings.write_text(json.dumps(data), encoding="utf-8")
                result = self.scan("--agent", "claude", "--format", "json")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                gaps = " ".join(json.loads(result.stdout)["inspection_gaps"])
                self.assertEqual(gaps.count(f"{OPENING} Subagents: {subagents} Workflows: {workflows} "), 1, gaps)

    # Why: #1917
    def test_an_unread_project_file_keeps_the_answers_from_the_files_read(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_text(json.dumps(selected(ask=["Agent"], disableWorkflows=True)), encoding="utf-8")
        settings = self.project / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text("{not json", encoding="utf-8")
        result = self.scan("--agent", "claude")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(helper_lines(result.stdout.splitlines()), self.expect(YOU, BLOCKED) + [SPEND])
        self.assertRegex(result.stdout, r"Not checked: \d+\.")

    # Why: #1917
    def test_a_combined_scan_keeps_its_edit_and_the_codex_goal_budget_separate(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_text(json.dumps(selected(ask=["Agent"])), encoding="utf-8")
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "config.toml").write_text(
            'approval_policy = "never"\nsandbox_mode = "danger-full-access"\ngoals.max_goal_token_budget = 250000\n',
            encoding="utf-8")
        result = self.scan()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertLessEqual(len(lines), 24, result.stdout)
        self.assertLessEqual(max(map(len, lines)), 80, result.stdout)
        self.assertEqual(re.findall(r"^(\d+)\. ", result.stdout, re.M), ["1", "2", "3"])
        self.assertRegex(result.stdout, r"\d+ more like these\.")
        self.assertIn("Edit ~/.claude/settings.json manually. Append missing rules and keep the rest.", lines)
        self.assertEqual(helper_lines(lines), self.expect(YOU, UNKNOWN) + [SPEND])
        self.assertNotRegex(SPEND.lower(), r"token|limit|cap|budget|warn")
        full = self.scan("--full")
        self.assertEqual(full.returncode, 2, full.stderr)
        self.assertIn("Codex Goal token budget (`goals.max_goal_token_budget`): 250,000 tokens configured. "
                      "Account spend limits aren't checked.", full.stdout)
        self.assertIn(f"{OPENING} Subagents: {YOU} Workflows: {UNKNOWN} ", full.stdout)
        self.assertEqual(full.stdout.count(SPEND), 1)

    # Why: #1917
    def test_a_hook_that_could_decide_for_agent_calls_leaves_the_subagent_answer_open(self):
        for rules, hooks, subagents in ((dict(ask=["Agent"]), HOOK, UNKNOWN),
                                        (dict(), HOOK, UNKNOWN),
                                        (dict(deny=["Agent"]), HOOK, BLOCKED),
                                        (dict(ask=["Agent"]), {"PreToolUse": [{"matcher": "Bash", "hooks": [
                                            {"type": "command", "command": "/opt/example/check-bash"}]}]}, YOU)):
            with self.subTest(rules=rules, hooks=hooks):
                report = inspect([self.config(json.dumps(selected(**rules, hooks=hooks)), "settings.json")])
                self.assertEqual(helper_lines(short_lines([(report, {})])[0]),
                                 self.expect(subagents, UNKNOWN) + [SPEND])
                self.assertIn(f"Subagents: {subagents} Workflows: {UNKNOWN}", render(report))

    def managed_report(self, user, policy):
        path = self.config(json.dumps(user), "user.json")
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", policy,
                                          "Could not read the policy." if policy is None else "")
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})

    # Why: #1917
    def test_managed_permission_rules_decide_the_subagent_answer(self):
        for user, policy, subagents in (
                (selected(ask=["Agent"]), {"allowManagedPermissionRulesOnly": True}, AI),
                (selected(deny=["Agent"]), {"allowManagedPermissionRulesOnly": True}, AI),
                (selected(), {"permissions": {"ask": ["Agent"]}}, YOU),
                (selected(ask=["Agent"]), {"allowManagedPermissionRulesOnly": True, "permissions": {"deny": ["Task"]}},
                 BLOCKED)):
            with self.subTest(user=user, policy=policy):
                report = self.managed_report(user, policy)
                note, = [gap for gap in report["inspection_gaps"] if OPENING in gap]
                self.assertIn(f"{OPENING} Subagents: {subagents} Workflows: {UNKNOWN} ", note)
                self.assertEqual(helper_lines(short_lines([(report, {})])[0]), self.expect(subagents, UNKNOWN) + [SPEND])

    # Why: #1917
    def test_the_first_screen_leaves_the_lines_out_when_auto_mode_may_not_apply(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_text(json.dumps(selected(disableAutoMode="disable")), encoding="utf-8")
        short = self.scan("--agent", "claude")
        self.assertEqual(short.returncode, 2, short.stdout + short.stderr)
        self.assertEqual(helper_lines(short.stdout.splitlines()), [])
        encoded = self.scan("--agent", "claude", "--format", "json")
        gaps = json.loads(encoded.stdout)["inspection_gaps"]
        self.assertTrue(any(gap.endswith(": " + claude.DISABLE_AUTO_GAP) for gap in gaps), gaps)
        self.assertEqual(" ".join(gaps).count(f"{OPENING} Subagents: {AI} Workflows: {UNKNOWN} "), 1, gaps)

    # Why: #1917
    def test_the_first_screen_leaves_the_lines_out_for_a_file_claude_may_skip(self):
        path = self.config(json.dumps(selected(disableWorkflows=True, cleanupPeriodDays="invalid")), "settings.json")
        short = self.scan("--agent", "claude", "--config", str(path))
        self.assertEqual(short.returncode, 2, short.stdout + short.stderr)
        self.assertEqual(helper_lines(short.stdout.splitlines()), [])
        report = inspect([path])
        self.assertIn(f"settings-1: {claude.CLEANUP_PERIOD_GAP}", report["inspection_gaps"])
        self.assertIn(f"{OPENING} Subagents: {AI} Workflows: {UNKNOWN} Check `settings-1` (may not load). ", render(report))
        control = inspect([self.config(json.dumps(selected(disableWorkflows=True, cleanupPeriodDays=30)), "control.json")])
        self.assertEqual(helper_lines(short_lines([(control, {})])[0]), self.expect(AI, BLOCKED) + [SPEND])


    # Why: #1917
    def test_the_first_screen_leaves_the_lines_out_when_the_mode_is_uncertain(self):
        asks = ["Agent", "Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
                "Bash(rm *)", "Bash(claude plugin*)"]
        auto = self.config(json.dumps(selected(ask=asks)), "auto.json")
        unset = self.config("{}", "unset.json")
        short = self.scan("--agent", "claude", "--config", str(auto), "--config", str(unset))
        self.assertEqual(short.returncode, 2, short.stdout + short.stderr)
        lines = short.stdout.splitlines()
        self.assertIn("We can't tell which mode Claude Code will use.", lines)
        self.assertEqual(helper_lines(lines), [])
        self.assertLessEqual(len(lines), 16, short.stdout)
        full = self.scan("--agent", "claude", "--config", str(auto), "--config", str(unset), "--full")
        self.assertEqual(full.returncode, 2, full.stderr)
        self.assertEqual(full.stdout.count(f"{OPENING} Subagents: {YOU} Workflows: {UNKNOWN} "), 1, full.stdout)

    # Why: #1917
    def test_a_managed_hook_that_could_decide_for_agent_calls_leaves_the_subagent_answer_open(self):
        bash = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/opt/example/check-bash"}]}]}
        for hooks, subagents in ((HOOK, UNKNOWN), (bash, YOU)):
            with self.subTest(hooks=hooks):
                report = self.managed_report(selected(ask=["Agent"]), {"hooks": hooks})
                note, = [gap for gap in report["inspection_gaps"] if OPENING in gap]
                self.assertIn(f"{OPENING} Subagents: {subagents} Workflows: {UNKNOWN} ", note)
                self.assertEqual(helper_lines(short_lines([(report, {})])[0]), self.expect(subagents, UNKNOWN) + [SPEND])

    # Why: #1917
    def test_a_rule_or_switch_only_in_a_file_that_may_not_load_leaves_its_answer_open(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        settings = self.project / ".claude" / "settings.json"
        settings.parent.mkdir()
        skipped = "Check `.claude/settings.json` (may not load)."
        for user_data, project_data, expected in (
                (selected(), {"cleanupPeriodDays": "x", "permissions": {"deny": ["Agent"]}},
                 f"Subagents: {UNKNOWN} {skipped} Workflows: {UNKNOWN} "),
                (selected(deny=["Task"]), {"cleanupPeriodDays": "x", "permissions": {"deny": ["Agent"]}},
                 f"Subagents: {BLOCKED} Workflows: {UNKNOWN} "),
                (selected(), {"cleanupPeriodDays": "x", "disableWorkflows": True},
                 f"Subagents: {AI} Workflows: {UNKNOWN} {skipped} ")):
            with self.subTest(user=user_data, project=project_data):
                user.write_text(json.dumps(user_data), encoding="utf-8")
                settings.write_text(json.dumps(project_data), encoding="utf-8")
                result = self.scan("--agent", "claude", "--format", "json")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                gaps = " ".join(json.loads(result.stdout)["inspection_gaps"])
                self.assertIn(claude.CLEANUP_PERIOD_GAP, gaps)
                self.assertEqual(gaps.count(f"{OPENING} {expected}"), 1, gaps)

    # Why: #1917
    def test_a_workflow_switch_in_any_file_that_may_not_load_leaves_the_workflow_answer_open(self):
        user = self.home / ".claude" / "settings.json"
        user.parent.mkdir()
        user.write_text(json.dumps(selected(disableWorkflows=True)), encoding="utf-8")
        shared = self.project / ".claude" / "settings.json"
        shared.parent.mkdir()
        shared.write_text(json.dumps({"cleanupPeriodDays": "x", "disableWorkflows": False}), encoding="utf-8")
        (self.project / ".claude" / "settings.local.json").write_text(
            json.dumps({"cleanupPeriodDays": "x", "disableWorkflows": True}), encoding="utf-8")
        result = self.scan("--agent", "claude", "--include-private", "--format", "json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        gaps = " ".join(json.loads(result.stdout)["inspection_gaps"])
        expected = (f"{OPENING} Subagents: {AI} Workflows: {UNKNOWN} "
                    "Check `.claude/settings.json` and `.claude/settings.local.json` (may not load). ")
        self.assertEqual(gaps.count(expected), 1, gaps)

    def launch_sources(self, report):
        return [entry["source"] for entry in report["catalog"]
                if entry["kind"] == "setup note" and entry["observations"] == [SUBAGENT_LAUNCH]]

    # Why: #2011
    def test_manual_launch_advice_is_one_full_setup_note_and_off_the_first_screen(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default"}}), "manual.json")
        args = ("--agent", "claude", "--config", str(path))
        for fmt in ("", "markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                result = self.scan(*args, *(("--format", fmt) if fmt else ()))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count("One request can launch"), int(bool(fmt)))
                if fmt == "markdown":
                    self.assertIn("- " + SUBAGENT_LAUNCH, section(result.stdout, "Claude Code setup").splitlines())
                elif fmt == "json":
                    report = json.loads(result.stdout)
                    self.assertEqual(self.launch_sources(report), ["settings-1"])
                    self.assertEqual(report["risks"], [])
                elif fmt == "sarif":
                    run, = json.loads(result.stdout)["runs"]
                    self.assertEqual(run["results"], [])
                    self.assertIn({"level": "note", "message": {"text": "settings-1: " + SUBAGENT_LAUNCH}},
                                  run["invocations"][0]["toolExecutionNotifications"])

    # Why: #2011
    def test_only_selected_local_manual_and_accept_edits_snapshots_without_blanket_rules_get_advice(self):
        cases = [{"defaultMode": mode} for mode in ("default", "manual", "acceptEdits")]
        cases += [{"defaultMode": "manual", "ask": ["Agent(Explore)"], "deny": ["Task(Explore)"],
                   "allow": ["Agent"]}, {}, *({"defaultMode": mode} for mode in
                                             ("auto", "plan", "dontAsk", "bypassPermissions", "unknown"))]
        cases += [{"defaultMode": "default", key: [tool]} for key in ("ask", "deny") for tool in ("Agent", "Task")]
        paths = [self.config(json.dumps({"permissions": data}), f"{i}.json") for i, data in enumerate(cases)]
        args = [item for path in paths for item in ("--config", str(path))]
        result = self.scan("--agent", "claude", "--format", "json", *args)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(self.launch_sources(json.loads(result.stdout)),
                         ["settings-1", "settings-2", "settings-3", "settings-4"])
        for surface in ({"cloud": True}, {"hosted": True}):
            self.assertEqual(self.launch_sources(inspect(paths[:3], **surface)), [])

    # Why: #2011, #2018
    def test_discovery_uses_the_highest_mode_and_rules_from_applicable_files(self):
        for user, project, local, expected in (
            *[({"defaultMode": mode}, {}, {}, []) for mode in ("auto", "plan", "dontAsk", "bypassPermissions")],
            ({"defaultMode": "acceptEdits"}, {}, {}, ["settings-1"]),
            ({}, {"defaultMode": "auto"}, {}, []),
            ({}, {}, {"defaultMode": "bypassPermissions"}, []),
            ({}, {"ask": ["Task"]}, {}, []),
            ({}, {}, {"deny": ["Agent"]}, []),
            ({}, {"ask": ["Agent(Explore)"]}, {"allow": ["Task"]}, []),
            ({}, {"ask": ["Agent(Explore)"]}, {"allow": ["Task", "Bash(npm test)"]}, ["settings-1"]),
            ({"defaultMode": "manual"}, {}, {}, ["settings-1"]),
            ({"defaultMode": "manual"}, {"defaultMode": "auto"}, {}, []),
            ({"defaultMode": "manual"}, {}, {"defaultMode": "auto"}, []),
            ({"defaultMode": "manual"}, {"defaultMode": "bypassPermissions"}, {}, []),
            ({"defaultMode": "manual"}, {}, {"defaultMode": "bypassPermissions"}, []),
            ({"defaultMode": "plan"}, {"defaultMode": "acceptEdits"}, {}, ["settings-2"]),
            ({"defaultMode": "default"}, {"defaultMode": "plan"}, {}, []),
            ({}, {"defaultMode": "plan"}, {"defaultMode": "manual"}, ["settings-3"]),
            ({"defaultMode": "manual"}, {"defaultMode": "default"}, {"defaultMode": "acceptEdits"}, ["settings-3"]),
            ({"ask": ["Task"]}, {"defaultMode": "default"}, {}, []),
            ({"defaultMode": "default"}, {}, {"deny": ["Agent"]}, []),
        ):
            with self.subTest(user=user, project=project, local=local):
                for root, name, data in ((self.home, "settings", user), (self.project, "settings", project),
                                         (self.project, "settings.local", local)):
                    folder = root / ".claude"
                    folder.mkdir(exist_ok=True)
                    (folder / f"{name}.json").write_text(json.dumps({"permissions": data}), encoding="utf-8")
                result = self.scan("--agent", "claude", "--include-private", "--format", "json")
                self.assertEqual(self.launch_sources(json.loads(result.stdout)), expected)

    # Why: #2011
    def test_managed_mode_and_managed_only_rules_decide_launch_advice(self):
        user = {"permissions": {"defaultMode": "manual", "ask": ["Agent"]}}
        for permissions, expected in (({}, ["settings-1"]), ({"deny": ["Task"]}, []),
                                      ({"defaultMode": "plan"}, []), ({"defaultMode": "default"}, ["managed-policy-1"])):
            with self.subTest(permissions=permissions):
                report = self.managed_report(user, {"allowManagedPermissionRulesOnly": True, "permissions": permissions})
                self.assertEqual(self.launch_sources(report), expected)

    # Why: #2018
    def test_discovery_shows_one_full_launch_note_for_builtin_auto_and_keeps_explicit_advice(self):
        user = self.home / ".claude/settings.json"
        user.parent.mkdir()
        for data, status in ((selected(), 2), ({"permissions": {"defaultMode": "default"}}, 0),
                             ({}, 0), ({"permissions": {"allow": ["Bash(npm test)"]}}, 0), (None, 2)):
            if data is None:
                user.unlink()
            else:
                user.write_text(json.dumps(data), encoding="utf-8")
            for fmt in ("", "markdown", "json", "sarif"):
                with self.subTest(settings=data, format=fmt):
                    result = self.scan("--agent", "claude", *(("--format", fmt) if fmt else ()))
                    self.assertEqual(result.returncode, status, result.stderr)
                    detailed = data == selected()
                    self.assertEqual(result.stdout.count(OPENING), int(bool(fmt) and detailed))
                    self.assertEqual(result.stdout.count(SUBAGENT_LAUNCH), int(bool(fmt) and not detailed))
                    if not detailed:
                        self.assertEqual(helper_lines(result.stdout.splitlines()), [])
                        self.assertNotIn("Add `Workflow`", result.stdout)
                        if fmt == "markdown":
                            self.assertIn("- " + SUBAGENT_LAUNCH, section(result.stdout, "Claude Code setup").splitlines())
                        elif fmt == "json":
                            self.assertEqual(self.launch_sources(json.loads(result.stdout)), ["settings-1"])
                        elif fmt == "sarif":
                            run, = json.loads(result.stdout)["runs"]
                            self.assertIn(SUBAGENT_NOTIFICATION, run["invocations"][0]["toolExecutionNotifications"])

    # Why: #2018
    def test_only_builtin_auto_gets_new_advice_across_launcher_versions(self):
        path = self.config("{}", "user.json")
        for version, expected in (("2.1.227", []), ("2.1.282", []), ("2.1.283", ["settings-1"])):
            with self.subTest(version=version), patch("stay_safe.claude_launcher.inspect", return_value=(version, {}, [])):
                report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"},
                                 check_launcher=True)
                self.assertEqual(self.launch_sources(report), expected)

    # Why: #2018
    def test_discovery_withholds_new_advice_when_mode_inputs_are_invalid_or_unread(self):
        user = self.home / ".claude/settings.json"
        user.parent.mkdir()
        user.write_text("{}", encoding="utf-8")
        project = self.project / ".claude/settings.json"
        project.parent.mkdir()
        for content in ('{"disableAutoMode":true}', '{"permissions":{"defaultMode":"unknown"}}',
                        '{"permissions":false}', '{'):
            with self.subTest(content=content):
                project.write_text(content, encoding="utf-8")
                result = self.scan("--agent", "claude", "--format", "json")
                report = json.loads(result.stdout)
                self.assertTrue(report["inspection_gaps"])
                self.assertEqual(self.launch_sources(report), [])

    # Why: #2018
    def test_builtin_auto_respects_managed_only_launch_rules(self):
        locked = {"allowManagedPermissionRulesOnly": True}
        ask = {"permissions": {"ask": ["Agent"]}}
        for user, policy, expected in (
            (ask, {}, []), (ask, locked, ["settings-1"]),
            (ask, {**locked, "permissions": {"deny": ["Task"]}}, []),
            ({}, ask, []), ({}, None, []), ({}, {"permissions": {"defaultMode": "plan"}}, []),
            ({}, {"disableAutoMode": True}, []), ({}, {"permissions": {"disableAutoMode": True}}, []),
        ):
            with self.subTest(user=user, policy=policy):
                self.assertEqual(self.launch_sources(self.managed_report(user, policy)), expected)
