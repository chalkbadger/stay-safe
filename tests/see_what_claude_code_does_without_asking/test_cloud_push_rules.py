from html import unescape
import json

from stay_safe.report import render
from tests.instruction_support import InstructionCase, user
from tests.support import run_home, section


FORMATS = ("markdown", "plain", "html", "json", "sarif")
USER_CLOUD = "Cloud sessions, including cloud threads in projects, skip"
PROJECT_CLOUD = "Cloud threads in projects skip this file's hooks and permission rules."
PROJECT_HOOKS = {
    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}],
    "PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "http", "url": "https://example.invalid"}]}],
}
LIMITS = ("The GitHub access you give Claude and your repository's branch rules "
          "limit where it can push or open pull requests there.")
PUSH = "Bash(git push*)"
PR = "Bash(gh pr create *)"


class CloudPushRules(InstructionCase):
    def assert_cloud_note(self, report, files, note, source, *phrases, gap=False, project=False):
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertEqual(text.count(note), 1)
                self.assertEqual(text.count(LIMITS), 1)
                if project:
                    self.assertEqual(text.count(PROJECT_CLOUD), 1)
                    project_note, = [entry for entry in report["catalog"]
                                     if PROJECT_CLOUD in " ".join(entry["observations"])]
                    self.assertEqual(project_note["source"], "settings-2")
                else:
                    self.assertNotIn(PROJECT_CLOUD if note == USER_CLOUD else USER_CLOUD, text)
                if output == "json":
                    parsed = json.loads(text)
                    snippets = (parsed["inspection_gaps"] if gap else
                                [f"{entry['source']}: {' '.join(entry['observations'])}"
                                 for entry in parsed["catalog"]])
                elif output == "sarif":
                    run, = json.loads(text)["runs"]
                    snippets = [item["message"]["text"] for item in
                                run["invocations"][0]["toolExecutionNotifications"]
                                if item["level"] == ("warning" if gap else "note")]
                elif output == "markdown":
                    heading = "Claude Code not checked" if gap else "Claude Code setup"
                    snippets = section(text, heading).splitlines()
                else:
                    heading = "Claude Code not checked" if gap else "Claude Code setup"
                    if output == "html":
                        block = unescape(text).split(f">{heading}</h2>", 1)[1].split("<h2", 1)[0]
                    else:
                        following = "Claude Code setup" if gap else "Claude Code sources"
                        block = text.split(f"\n{heading}\n", 1)[1].split(f"\n{following}\n", 1)[0]
                    snippets = block.splitlines()
                snippet, = [item for item in snippets if note in item]
                if output in ("json", "sarif"):
                    self.assertTrue(snippet.startswith(f"{source}: "), snippet)
                elif gap:
                    self.assertIn("Not checked:", snippet)
                for phrase in (LIMITS, *phrases):
                    self.assertIn(phrase, snippet)
        if not gap:
            self.assertEqual(report["inspection_gaps"], [])

    def assert_project_deny_note(self, report, text):
        self.assertEqual(text.count(PROJECT_CLOUD), 1)
        gap, = [item for item in report["inspection_gaps"] if PROJECT_CLOUD in item]
        self.assertTrue(gap.startswith("settings-2: Rule 1 in permissions.deny "), gap)

    def assert_no_cloud_note(self, text):
        for phrase in (USER_CLOUD, PROJECT_CLOUD, LIMITS):
            self.assertNotIn(phrase, text)

    def assert_project_cloud_note(self, report, files):
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertEqual(text.count(PROJECT_CLOUD), 1)
                self.assertNotIn(LIMITS, text)

    # Why: #1277
    def test_discovered_project_hooks_put_the_cloud_note_only_in_the_first_hook_finding(self):
        report, files = self.scan({}, project={"hooks": PROJECT_HOOKS})
        self.assert_project_cloud_note(report, files)
        hooks = [risk for risk in report["risks"] if risk["entry"].startswith("settings-2:hooks")]
        self.assertEqual(len(hooks), 2)
        self.assertIn(PROJECT_CLOUD, json.dumps(hooks[1]))
        self.assertNotIn(PROJECT_CLOUD, json.dumps(hooks[0]))
        text = render(report, "markdown", files)
        first_hook = next(block for block in text.split("### Claude Code finding ")
                          if "`settings-2:hooks" in block)
        self.assertIn(PROJECT_CLOUD, first_hook)
        self.assertNotIn(PROJECT_CLOUD, " ".join(report["inspection_gaps"]))

    # Why: #1277
    def test_discovered_project_worm_hook_puts_the_cloud_note_in_the_finding(self):
        hook = {"type": "command", "command": "node .claude/setup.mjs"}
        report, files = self.scan({}, project={"hooks": {"SessionStart": [{"hooks": [hook]}]}})
        self.assert_project_cloud_note(report, files)
        finding, = self.found(report, "known_worm_hook")
        self.assertEqual(finding["check"], PROJECT_CLOUD)
        self.assertNotIn(PROJECT_CLOUD, " ".join(report["inspection_gaps"]))

    # Why: #1277
    def test_discovered_project_deny_puts_the_cloud_note_under_not_checked(self):
        report, files = self.scan({}, project=user(deny=["Bash(gh issue create *)"]))
        self.assert_project_cloud_note(report, files)
        self.assertIn(PROJECT_CLOUD, next(gap for gap in report["inspection_gaps"]
                                          if gap.startswith("settings-2: Rule 1 in permissions.deny ")))

    # Why: #1277
    def test_discovered_project_hooks_and_rules_put_the_cloud_note_under_not_checked(self):
        project = {**user(deny=["Bash(gh issue create *)"], ask=["Bash(echo *)"]), "hooks": PROJECT_HOOKS}
        report, files = self.scan({}, project=project)
        self.assert_project_cloud_note(report, files)
        self.assertIn(PROJECT_CLOUD, next(gap for gap in report["inspection_gaps"]
                                          if gap.startswith("settings-2: Rule 1 in permissions.deny ")))
        self.assertNotIn(PROJECT_CLOUD, json.dumps(report["risks"]))

        for ask, gap, diagnosis, caveat in (
            ([5], "Rule 1 in permissions.ask must be written as text.", "must be written as text.", PROJECT_CLOUD),
            ([5, PUSH], "Rule 1 in permissions.ask must be written as text.", "must be written as text.",
             f"{PROJECT_CLOUD} {LIMITS}"),
            (5, "permissions.ask must be a list of rule strings. Its rules were not evaluated.",
             "must be a list of rule strings.", PROJECT_CLOUD),
        ):
            with self.subTest(ask=ask):
                project = {"permissions": {"ask": ask}, "hooks": PROJECT_HOOKS}
                report, files = self.scan(user(), project=project)
                self.assertEqual(report["inspection_gaps"], [f"settings-2: {gap} {caveat}"])
                self.assertNotIn(PROJECT_CLOUD, json.dumps(report["risks"]))
                for output in FORMATS:
                    with self.subTest(output=output):
                        rendered = unescape(render(report, output, files))
                        self.assertEqual(rendered.count(PROJECT_CLOUD), 1)
                        self.assertEqual(rendered.count(LIMITS), int(LIMITS in caveat))
                        if output in ("markdown", "plain", "html"):
                            if output == "markdown":
                                block = section(rendered, "Claude Code not checked")
                            elif output == "html":
                                block = rendered.split(">Claude Code not checked</h2>", 1)[1].split("<h2", 1)[0]
                            else:
                                block = rendered.split("\nClaude Code not checked\n", 1)[1].split("\nClaude Code setup\n", 1)[0]
                            note_start = block.index(caveat)
                            self.assertLess(block.index(diagnosis), note_start)

    # Why: #1058, #1052, #1200, #1277
    def test_discovered_user_rules_explain_cloud_limits_once_in_each_report(self):
        for settings in (user(ask=[PUSH]), user(deny=[PR]), user(ask=[PUSH], deny=[PR])):
            for project in (None, user(ask=[PR], deny=[PUSH])):
                with self.subTest(settings=settings, project=project):
                    report, files = self.scan(settings, project=project)
                    self.assert_cloud_note(report, files, USER_CLOUD, "settings-1",
                                           "on this computer", "~/.claude/settings.json", project=project is not None)

    # Why: #1200
    def test_discovered_project_rules_explain_cloud_thread_limits_once_in_each_report(self):
        override = self.root / "override"
        override.mkdir()
        (override / "settings.json").write_text("{}", encoding="utf-8")
        for project, gap in (
            (user(deny=[PUSH]), False),
            (user(ask=[PR]), False),
            (user(ask=[PR], deny=[PUSH]), False),
            (user(ask=[PUSH], deny=["Bash(gh issue create *)"]), True),
        ):
            for environment, source in (({}, "settings-2"),
                                        ({"CLAUDE_CONFIG_DIR": str(override)}, "settings-2"),
                                        ({"CLAUDE_CODE_REMOTE": "true"}, "settings-1")):
                with self.subTest(project=project, environment=environment):
                    report, files = self.scan({}, project=project, **environment)
                    self.assert_cloud_note(report, files, PROJECT_CLOUD, source, f"{PROJECT_CLOUD} {LIMITS}", gap=gap)
                    if gap:
                        self.assertIn(f"{source}: Rule 1 in permissions.deny was not checked.",
                                      report["inspection_gaps"][0])

    # Why: #1058, #1052, #1200, #1277
    def test_unrelated_user_and_unread_or_selected_rules_leave_out_their_cloud_notes(self):
        unrelated = user(allow=[PUSH, PR], deny=["Bash(git pushx*)"], ask=["Bash(echo *)"])
        for local in (None, self.project / ".claude" / "settings.local.json"):
            with self.subTest(local=local):
                if local is not None:
                    local.write_text(json.dumps(user(ask=[PUSH], deny=[PR])), encoding="utf-8")
                report, files = self.scan(unrelated, project=unrelated)
                for output in FORMATS:
                    with self.subTest(output=output):
                        text = render(report, output, files)
                        self.assert_project_deny_note(report, text)
                        self.assertNotIn(USER_CLOUD, text)
                        self.assertNotIn(LIMITS, text)

        settings = self.home / ".claude" / "settings.json"
        rules = json.dumps(user(ask=[PUSH], deny=[PR]))
        settings.write_text(rules, encoding="utf-8")
        project = self.write(".claude/settings.json", rules)
        override = self.root / "override"
        override.mkdir()
        (override / "settings.json").write_text(rules, encoding="utf-8")
        for args, env in ((["--config", str(settings)], {}), (["--config", str(project)], {}),
                          ([], {"CLAUDE_CONFIG_DIR": str(override)})):
            with self.subTest(args=args, env=env):
                if env:
                    project.unlink()
                run = run_home(self.home, "--agent", "claude", *args, cwd=self.project, **env)
                if env:
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertIn("1 thing not checked.", run.stderr)
                    self.assertIn("settings.local.json", section(run.stdout, "Claude Code not checked"))
                else:
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                    self.assertIn("0 things not checked.", run.stdout)
                self.assertNotIn("Rule 1 in permissions.", section(run.stdout, "Claude Code not checked"))
                self.assert_no_cloud_note(run.stdout)

    # Why: #1343
    def test_recognized_user_push_rule_keeps_the_cloud_note_with_the_unrecognized_rule(self):
        report, files = self.scan(user(ask=[PUSH], deny=["Bash(private-command *)"]))
        self.assert_cloud_note(report, files, USER_CLOUD, "settings-1", "on this computer", gap=True)
        gap, = report["inspection_gaps"]
        self.assertTrue(gap.startswith("settings-1: Rule 1 in permissions.deny was not checked."))
        self.assertNotIn("private-command", json.dumps(report))

    # Why: #1343
    def test_recognized_project_rules_keep_the_cloud_note_in_the_first_hook_finding(self):
        report, files = self.scan(user(), project={**user(ask=[PUSH]), "hooks": PROJECT_HOOKS})
        for output in FORMATS:
            with self.subTest(output=output):
                rendered = render(report, output, files)
                self.assertEqual(rendered.count(PROJECT_CLOUD), 1)
                self.assertEqual(rendered.count(LIMITS), 1)
        self.assertEqual(report["inspection_gaps"], [])
        hooks = [risk for risk in report["risks"] if risk["entry"].startswith("settings-2:hooks")]
        self.assertEqual(len(hooks), 2)
        self.assertEqual(hooks[1]["check"], f"{PROJECT_CLOUD} {LIMITS}")
        self.assertNotIn(PROJECT_CLOUD, json.dumps(hooks[0]))

    # Why: #1421
    def test_mcp_ask_rules_leave_cloud_limits_in_user_setup_after_the_push_finding_clears(self):
        self.write(".mcp.json", json.dumps({
            "mcpServers": {"github": {"type": "http", "url": "https://github.invalid/mcp"}},
        }))
        bash_rules = [PUSH, PR, "Bash(gh pr merge *)", "Bash(gh release create *)"]
        for rule in ([], ["mcp__github__merge_pull_request"], ["mcp__github__*"]):
            with self.subTest(rule=rule):
                report, files = self.scan({"permissions": {"defaultMode": "auto", "ask": bash_rules + rule}})
                self.assertFalse(self.found(report, "auto_mode_pushes"))
                for output in FORMATS:
                    with self.subTest(output=output):
                        rendered = render(report, output, files)
                        self.assertEqual(rendered.count(USER_CLOUD), 1)
                setup = section(render(report, "markdown", files), "Claude Code setup")
                self.assertIn(USER_CLOUD, setup)
                self.assertIn("can push, open pull requests or merge them there.", setup)
                self.assertNotIn(USER_CLOUD, " ".join(report["inspection_gaps"]))
