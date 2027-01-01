import json
import re

from stay_safe.short_report import short_lines
from tests.claude_scope import ScopeCase
from tests.support import agent_home, run_home, section


class StartupHookChoicesTests(ScopeCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "repo"
        (self.project / ".claude").mkdir(parents=True)
        self.settings = self.project / ".claude" / "settings.json"

    def report(self, status=0):
        before = self.settings.read_bytes()
        run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.project)
        self.assertEqual(run.returncode, status, run.stderr)
        self.assertEqual(self.settings.read_bytes(), before)
        return run.stdout

    def two_startup_hooks(self):
        hooks = [{"type": "command", "command": name} for name in ("true", "pwd")]
        settings = {"hooks": {"SessionStart": [{"hooks": hooks}]}, "permissions": {"allow": ["WebFetch"]}}
        self.settings.write_text(json.dumps(settings))
        return hooks, settings, self.report()

    # Why: #565
    def test_the_overview_pairs_each_startup_purpose_with_its_hook_number(self):
        before = self.two_startup_hooks()[2]
        overview, details = before.split("## Claude Code findings", 1)
        target, = re.findall(r"\[Attempt to run command hooks\]\(#claude-code-finding-(\d+)\)", overview)
        self.assertIn("on `SessionStart` (matcher group 1, hook 1, success-only placeholder in a POSIX shell) and on "
                      "`SessionStart` (matcher group 1, hook 2, working directory for Claude in a POSIX shell)",
                      details.split(f"### Claude Code finding {target}\n\n")[1].split("\n\n")[0])

    # Why: #565
    def test_undo_restores_only_the_removed_handler(self):
        before = self.two_startup_hooks()[2]
        self.assertEqual(before.count("Remove only the chosen handler and leave the other hooks and permissions in place. "
                                      "To undo, restore that handler in its original position. "
                                      "Rerun stay-safe to check the result."), 1)

    # Why: #304
    def test_removing_either_startup_hook_preserves_the_other_and_can_be_undone(self):
        hooks, settings, before = self.two_startup_hooks()
        original = json.dumps(settings)
        actions = ("returns success without printing anything", "prints the working directory")
        for index, action in enumerate(actions):
            with self.subTest(action=action):
                line = next((line for line in before.splitlines() if action in line), "")
                self.assertIn(action, line)
                self.assertIn(f"hook {index + 1} of matcher group 1", line)
                target = re.search(r"hook (\d+) of matcher group (\d+) under `hooks\.(\w+)`", line)
                self.assertIsNotNone(target, line)
                position, group, event = target.groups()
                self.assertIn(f"**Where to edit:** `.claude/settings.json`, under `hooks.{event}`, "
                              f"matcher group {group}, hook {position}.", before)
                edited = json.loads(original)
                items = edited["hooks"][event][int(group) - 1]["hooks"]
                removed = items.pop(int(position) - 1)
                self.assertEqual(removed, hooks[index])
                self.assertEqual(items, [hooks[1 - index]])
                self.assertEqual(edited["permissions"], settings["permissions"])
                self.settings.write_text(json.dumps(edited))
                after = self.report()
                self.assertNotIn(action, after)
                self.assertIn(actions[1 - index], after)
                self.assertIn("WebFetch allow rule", after)
                items.insert(int(position) - 1, removed)
                self.settings.write_text(json.dumps(edited))
                self.assertEqual(self.report(), before)

    # Why: #304
    def test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory(self):
        hooks = [{"type": "command", "command": "pwd"} for _ in range(2)]
        settings = {"hooks": {"SessionStart": [{"hooks": hooks}]}}
        for count in (2, 1):
            with self.subTest(handlers=count):
                self.settings.write_text(json.dumps(settings))
                findings = section(self.report(), "Claude Code findings")
                advice = [line for line in findings.splitlines() if "prints the working directory" in line]
                self.assertEqual(len(advice), count)
                for position, line in enumerate(advice, 1):
                    self.assertIn(f"hook {position} of matcher group 1", line)
                    self.assertIn("Removing it stops this hook from supplying the directory.", line)
            hooks.pop(0)

    # Why: #304
    def test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation(self):
        hooks = [{"type": "command", "command": "true && private-marker"},
                 {"type": "command", "command": "pwd", "args": ["private-marker"]},
                 {"type": "command", "command": "true", "shell": "powershell"}]
        settings = {"hooks": {"SessionStart": [{"hooks": hooks}]}}
        self.settings.write_text(json.dumps(settings))
        report = self.report()
        self.assertIn("purpose is unknown", report)
        self.assertNotIn("returns success without printing anything", report)
        self.assertNotIn("prints the working directory", report)
        self.assertNotIn("private-marker", report)
        hooks.append({"type": "command", "command": "true"})
        for disabled in (True, False):
            with self.subTest(disabled=disabled):
                settings["disableAllHooks"] = disabled
                self.settings.write_text(json.dumps(settings))
                run = run_home(self.home, "--agent", "claude", cwd=self.project)
                self.assertEqual("turned off by disableAllHooks" in run.stdout, disabled)
                self.assertEqual("original position" in run.stdout, not disabled)
                self.assertEqual("returns success without printing anything" in run.stdout, not disabled)

    # Why: #304, #1466
    def test_an_unrecognized_startup_command_keeps_the_trust_advice_and_its_stricter_option(self):
        self.settings.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": "./setup.sh private-marker"}]}]}}))
        report = self.report(status=2)
        self.assertIn("`hooks.SessionStart` group 1, hook 1: script folder unknown.", report)
        self.assertIn("*What to do:* For hook 1 of matcher group 1 under `hooks.SessionStart`: This command's purpose "
                      "is unknown. Keep it if you trust the command it runs. Stricter: remove it to stop this entry "
                      "from starting it.", report)
        self.assertNotIn("Choose which startup action", report)
        self.assertNotIn("private-marker", report)

    # Why: #304
    def test_a_single_startup_hook_is_not_offered_as_a_choice(self):
        self.settings.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": "true"}]}]}}))
        report = self.report()
        self.assertIn("returns success without printing anything", report)
        self.assertNotIn("Choose which startup action", report)

    # Why: #304
    def test_only_a_group_that_matches_startup_gets_the_session_start_explanation(self):
        matches_startup = {None: True, "": True, "*": True, "startup": True,
                           "compact": False, "resume": False, "clear": False, "fork": False}
        for matcher, explained in matches_startup.items():
            with self.subTest(matcher=matcher):
                group = {"hooks": [{"type": "command", "command": "pwd"}]}
                if matcher is not None:
                    group["matcher"] = matcher
                self.settings.write_text(json.dumps({"hooks": {"SessionStart": [group]}}))
                report = self.report()
                self.assertEqual("working directory for Claude" in report, explained)
                self.assertEqual("receive that directory at session start" in report, explained)
                self.assertEqual("purpose is unknown. Keep it if you trust the command it runs." in report, not explained)

    # Why: #304
    def test_the_explanation_says_it_may_not_hold_in_powershell(self):
        for command in ("true", "pwd"):
            with self.subTest(command=command):
                self.settings.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
                    {"type": "command", "command": command}]}]}}))
                report = self.report()
                self.assertIn("On Windows without Git Bash", report)
                self.assertIn("PowerShell", report)
                self.assertIn("[Attempt to run command hooks](#claude-code-finding-1)", report)
                self.assertIn("POSIX shell", report.split("### Claude Code finding 1\n\n")[1].split("\n\n")[0])

    # Why: #304
    def test_a_neighbor_requiring_its_own_advice_preserves_the_startup_decision(self):
        for extra, expected in (({}, "can block or change a matching tool call"), ({"timeout": -1}, "invalid `timeout`")):
            with self.subTest(extra=extra):
                settings = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "pwd"}]}],
                                      "PreToolUse": [{"hooks": [{"type": "command", "command": "other", **extra}]}]}}
                self.settings.write_text(json.dumps(settings))
                run = run_home(self.home, "--agent", "claude", cwd=self.project)
                self.assertIn(expected, run.stdout)
                self.assertIn("receive that directory at session start", run.stdout)
                self.assertIn("original position", run.stdout)

    # Why: #1966, #1990
    def test_the_short_screen_attributes_the_startup_hook_to_its_source(self):
        defaults = {"permissions": {"defaultMode": "default"}}
        hook = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "pwd"}]}]}}
        for report, actor in ((self.discovered(defaults, hook), "the project sets"),
                              (self.discovered({**defaults, **hook}), "you set"),
                              (self.selected({**defaults, **hook}), "the file sets")):
            with self.subTest(actor=actor):
                lines, _ = short_lines([(report, {})])
                self.assertFalse(any("Project SessionStart hook may run" in line for line in lines))
                self.assertEqual([line for line in lines if "hook at startup" in line],
                                 [f"1. Run a program  {actor} a hook at startup" + (". See --full." if actor == "the project sets" else "")])
