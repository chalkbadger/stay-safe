import json
import re

from tests.managed_settings import KEY, ManagedSettingsCase
from tests.support import ConfigCase, agent_home, plugin_home, run_home, section


MISSING = "The script file this hook runs is missing, so the hook fails each time it runs."


def settings(commands, event="PreToolUse", **other):
    hooks = [{"type": "command", **command} for command in commands]
    return {"permissions": {"defaultMode": "default"},
            "hooks": {event: [{"matcher": "Bash", "hooks": hooks}]}, **other}


def findings(run):
    return section(run.stdout, "Claude Code findings")


def first_title(run):
    opening = section(run.stdout, "What Claude can do without asking you")
    if "1. [Attempt to run command hooks](#claude-code-finding-1)" not in opening.splitlines():
        raise AssertionError("Missing link to the first hook finding")
    title, = re.findall(r"(?m)^### Claude Code finding 1\n\n\*\*(.+?)\*\*", findings(run))
    return title


def hook_report(test, home):
    env = {"USERPROFILE": str(home), "STAY_SAFE_TEST_NO_NETWORK": "1"}
    markdown = run_home(home, "--agent", "claude", **env)
    report = run_home(home, "--agent", "claude", "--format", "json", **env)
    test.assertEqual(markdown.returncode, 0, markdown.stderr)
    test.assertEqual(report.returncode, 0, report.stderr)
    risk, = json.loads(report.stdout)["risks"]
    return markdown, risk


class MissingHookScriptTests(ConfigCase):
    # Why: #1260
    def test_missing_scripts_list_their_location_without_capability_in_both_reports(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for event, capability in (
            ("Stop", "can block stopping and keep Claude working"),
            ("PreToolUse", "can block, change or approve tool calls"),
        ):
            script = home / f"{event}.sh"
            path.write_text(json.dumps(settings([{"command": f"~/{script.name}"}], event=event)), encoding="utf-8")
            for present in (False, True):
                with self.subTest(event=event, present=present):
                    if present:
                        script.touch()
                    markdown, risk = hook_report(self, home)
                    location = f"{event}: matcher group 1, hook 1"
                    note = f"{location}; {capability}" if present else location
                    rule, = [line for line in findings(markdown).splitlines() if line.startswith("*Rule ")]
                    setup, = [line for line in section(markdown.stdout, "Claude Code setup").splitlines()
                              if line.startswith("- `hooks`:")]
                    for surface, expected, actual in (
                        ("Rule", f"`command withheld; {note}`*", rule.split(" = ", 1)[1]),
                        ("setup", f"- `hooks`: command withheld, {note}", setup),
                        ("JSON", ["command withheld", note], risk["configured_evidence"]),
                    ):
                        with self.subTest(surface=surface):
                            self.assertEqual(actual, expected)

    # Why: #1260
    def test_missing_stop_script_has_no_goal_story_or_incident_citation(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for fields in ({}, {"asyncRewake": True}):
            with self.subTest(fields=fields):
                path.write_text(json.dumps(settings([{"command": "~/stop.sh", **fields}], event="Stop")),
                                encoding="utf-8")
                markdown, risk = hook_report(self, home)
                how, = [line for line in findings(markdown).splitlines() if line.startswith("*How it has gone wrong:*")]
                with self.subTest(surface="Markdown"):
                    self.assertNotIn("/goal", how)
                    self.assertNotIn("I52", how)
                with self.subTest(surface="JSON"):
                    self.assertNotIn("I52", risk["incidents"])

    # Why: #1260
    def test_missing_stop_entry_describes_running_the_command_and_deleting_the_hook(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for fields in ({}, {"asyncRewake": True}):
            with self.subTest(fields=fields):
                path.write_text(json.dumps(settings([{"command": "~/stop.sh", **fields}], event="Stop")),
                                encoding="utf-8")
                markdown = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(markdown.returncode, 0, markdown.stderr)
                entry, = [line for line in findings(markdown).splitlines() if line.startswith("**Hook 1 ")]
                self.assertEqual(entry, f"**Hook 1 runs a command on `Stop`.** {MISSING} To stop it, delete hook 1.")

    # Why: #1260
    def test_missing_background_pretool_and_permission_request_entries_describe_running_the_command(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for event, fields in (("PreToolUse", {"async": True}), ("PermissionRequest", {})):
            with self.subTest(event=event):
                path.write_text(json.dumps(settings([{"command": "~/missing.sh", **fields}], event=event)),
                                encoding="utf-8")
                markdown, risk = hook_report(self, home)
                entry, = [line for line in findings(markdown).splitlines() if line.startswith("**Hook 1 ")]
                self.assertEqual(entry, f"**Hook 1 runs a command on `{event}`.** {MISSING} To stop it, delete hook 1.")
                self.assertEqual(risk["configured_evidence"], ["command withheld", f"{event}: matcher group 1, hook 1"])

    # Why: #1260
    def test_mixed_stop_scripts_preserve_only_the_working_hooks_effect(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/missing.sh"}, {"command": "~/working.sh"},
        ], event="Stop")))
        (home / "working.sh").touch()
        markdown, risk = hook_report(self, home)
        found = findings(markdown)
        location = "Stop: matcher group 1, hook 1"
        working = "Stop: matcher group 1, hook 2; can block stopping and keep Claude working"
        with self.subTest(surface="JSON"):
            self.assertEqual(risk["configured_evidence"], ["command withheld", location, working])
            self.assertIn("I52", risk["incidents"])
        with self.subTest(surface="Rule"):
            rule, = [line for line in found.splitlines() if line.startswith("*Rule ")]
            self.assertTrue(rule.endswith(f"= `command withheld; {location}; {working}`*"), rule)
        with self.subTest(surface="setup"):
            self.assertIn(f"\n- `hooks`: command withheld, {location}, {working}\n",
                          section(markdown.stdout, "Claude Code setup"))
        with self.subTest(surface="hook entry"):
            self.assertIn(f"\n**Hook 1 runs a command on `Stop`.** {MISSING} To stop it, delete hook 1.\n", found)
            self.assertIn("\n**Hook 2 can keep Claude working when it would otherwise stop.**", found)
        with self.subTest(surface="incident"):
            how, = [line for line in found.splitlines() if line.startswith("*How it has gone wrong:*")]
            self.assertIn("/goal", how)
            self.assertIn("[I52](", how)

    # Why: #645
    def test_three_missing_pretool_scripts_share_title_and_scope_but_keep_each_hook_effect(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/first-absent.sh"},
            {"command": "~/second-absent.sh"},
            {"command": "~/third-absent.sh"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        found = findings(run)
        title = first_title(run)
        self.assertTrue(title.startswith("The script file"), title)
        for hook in range(1, 4):
            self.assertIn(f"hook {hook}", title.lower())
            self.assertIn(f"matcher group 1, hook {hook}.", found)
        self.assertEqual(found.count("usually continues to its normal permission checks"), 3)
        self.assertEqual(found.count('`"onFailure": "block"` stops the call instead.'), 3)
        for phrase, actual in (
            ("the hook fails each time it runs", title),
            ("Outside Code Mode, Claude Code 2.1.295 or later", run.stdout),
            ("With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing.", run.stdout),
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(actual.count(phrase), 1)
                if actual == run.stdout:
                    self.assertIn(phrase, found.split("*Check:*", 1)[1])

    # Why: #1253
    def test_missing_guard_script_replaces_the_decision_in_the_headline_and_overview(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/guard.sh", "onFailure": "block"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = ("The script file for `PreToolUse` (matcher group 1, hook 1) "
                 "is missing, so the hook fails each time it runs.")
        self.assertEqual(first_title(run), title)
        self.assertEqual(run.stdout.count(title), 1)
        self.assertIn(f"### Claude Code finding 1\n\n**{title}**", findings(run))
        self.assertIn(f"\n**Hook 1 can run before Claude uses a tool.** {MISSING} "
                      "Claude Code blocks the matching call when this hook fails or times out.\n",
                      findings(run))
        self.assertIn("Outside Code Mode, Claude Code 2.1.295 or later", findings(run).split("*Check:*", 1)[1])

    # Why: #1253, #1345
    def test_missing_stop_script_replaces_the_effect_in_the_headline_and_overview(self):
        home = agent_home(self.root, claude="{}")
        (home / "working.sh").touch()
        path = home / ".claude/settings.json"
        missing = ("The script file for `Stop` (matcher group 1, hook 1) "
                   "is missing, so the hook fails each time it runs.")
        mixed = ("This file's `hooks` setting runs a command hook on your computer: on `Stop` (matcher group 1, hook 2). "
                 f"{missing} The `Stop` hook at matcher group 1, hook 2 can block stopping and keep Claude working.")
        env = {"USERPROFILE": str(home), "STAY_SAFE_TEST_NO_NETWORK": "1"}
        for extra, title in (([], missing), ([{"command": "~/working.sh"}], mixed)):
            with self.subTest(mixed=bool(extra)):
                path.write_text(json.dumps(settings([{"command": "~/stop.sh"}, *extra], event="Stop")), encoding="utf-8")
                run = run_home(home, "--agent", "claude", **env)
                self.assertEqual(run.returncode, 0, run.stderr)
                headline, _, detail = title.partition(". ")
                headline = headline + "." if detail else headline
                self.assertEqual(first_title(run), headline)
                self.assertEqual(run.stdout.count(headline), 1)
                self.assertIn(f"### Claude Code finding 1\n\n**{headline}**", findings(run))
                if detail:
                    self.assertIn(detail, findings(run))
                report = run_home(home, "--agent", "claude", "--format", "json", **env)
                self.assertEqual(report.returncode, 0, report.stderr)
                risk, = json.loads(report.stdout)["risks"]
                self.assertEqual(risk["explanation"], f"{title} If that command or this file were changed, Claude Code could run code you didn't intend.")

    # Why: #1253
    def test_mixed_script_paths_keep_the_decision_for_the_working_hook(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/missing.sh"}, {"command": "~/working.sh"},
        ])))
        (home / "working.sh").touch()
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = ("The script file for `PreToolUse` (matcher group 1, hook 1) "
                 "is missing, so the hook fails each time it runs.")
        self.assertEqual(first_title(run), title)
        self.assertEqual(run.stdout.count(title), 1)
        self.assertIn(f"### Claude Code finding 1\n\n**{title}**", findings(run))
        self.assertIn("Hook 2 can block or change a matching tool call, or approve it without asking you.", findings(run))

    # Why: #1253
    def test_present_guard_script_keeps_its_decision_and_entry(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "~/guard.sh", "onFailure": "block"},
        ])))
        (home / "guard.sh").touch()
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home), STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 0, run.stderr)
        title = "Hook 1 can block or change a matching tool call, or approve it without asking you."
        self.assertEqual(first_title(run), title)
        self.assertEqual(run.stdout.count(title), 1)
        self.assertIn(f"### Claude Code finding 1\n\n**{title}**", findings(run))
        self.assertIn("\n**Hook 1 can run before Claude uses a tool.** "
                      "Claude Code blocks the matching call when this hook fails or times out.\n",
                      findings(run))
        self.assertIn("Outside Code Mode, Claude Code 2.1.295 or later", findings(run).split("*Check:*", 1)[1])

    # Why: #956, #1466
    def test_missing_script_is_named_at_its_hook_without_exposing_its_path(self):
        home = self.root / "home"
        absolute = home / "private-alex" / "absolute-hook.sh"
        tilde = absolute.with_name("tilde-hook.sh")
        agent_home(self.root, claude=json.dumps(settings([
            {"command": absolute.as_posix(), "onFailure": "block"},
            {"command": "~/private-alex/tilde-hook.sh", "onFailure": "continue"},
        ])))
        absolute.parent.mkdir()
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    absolute.touch()
                    tilde.touch()
                run = run_home(home, "--agent", "claude", USERPROFILE=str(home),
                               STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("`hooks.PreToolUse` group 1, hook 1: script folder unknown.", run.stdout)
                report = run.stdout + run.stderr
                for private in ("private-alex", "absolute-hook.sh", "tilde-hook.sh"):
                    self.assertNotIn(private, report)
                found = findings(run)
                consequence = "the hook fails each time it runs"
                self.assertEqual(first_title(run).count(consequence), int(not present))
                missing_file = "The script file this hook runs is missing."
                parts = [p for p in found.split("\n\n") if p.startswith("**Hook ")]
                self.assertEqual(len(parts), 2, parts)
                for part, effect in zip(parts, ("blocks the matching call", "continues to its normal permission checks")):
                    self.assertIn(effect, part)
                    if present:
                        self.assertNotIn(missing_file, part)
                    else:
                        self.assertIn(missing_file, part)
                        self.assertLess(part.index(missing_file), part.index(effect))

    # Why: #956
    def test_post_tool_and_stop_hooks_report_a_missing_script(self):
        home = agent_home(self.root, claude="{}")
        path = home / ".claude/settings.json"
        for event in ("PostToolUse", "Stop"):
            with self.subTest(event=event):
                name = f"{event}.sh"
                script = home / name
                path.write_text(json.dumps(settings([{"command": f"~/{name}"}], event=event)), encoding="utf-8")
                missing = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(missing.returncode, 0, missing.stderr)
                hook, = [part for part in findings(missing).split("\n\n") if part.startswith("**Hook 1 ")]
                self.assertIn(MISSING, hook)
                script.touch()
                present = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(present.returncode, 0, present.stderr)
                self.assertIn(f"on `{event}`", first_title(present))
                self.assertNotIn(MISSING, present.stdout)

    # Why: #1868
    def test_working_script_with_argument_keeps_its_hook_effect(self):
        home = agent_home(self.root, claude=json.dumps(settings([{"command": "~/guard.sh --check"}])))
        script = home / "guard.sh"
        script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        script.chmod(0o700)
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)

    # Why: #956, #1466
    def test_ambiguous_and_exec_form_commands_get_no_missing_script_sentence(self):
        home = agent_home(self.root, claude=json.dumps(settings([
            {"command": "python3 ~/missing.sh"},
            {"command": "$CLAUDE_PROJECT_DIR/missing.sh"},
            {"command": "~/missing.sh", "args": []},
            {"command": "~/missing.sh && true"},
            {"command": "~/missing*.sh"},
            {"command": "~/missing file.sh"},
            {"command": "./missing.sh"},
        ])))
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("`hooks.PreToolUse` group 1, hook 7: script folder unknown.", run.stdout)
        self.assertIn("**Hook 7 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)

    # Why: #956
    def test_selected_and_hosted_settings_get_no_missing_script_sentence(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        project = self.root / "project"
        path = project / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(settings([{"command": "~/missing.sh"}])), encoding="utf-8")
        for args, remote in ((("--config", str(path)), "false"), ((), "true")):
            with self.subTest(args=args, remote=remote):
                run = run_home(home, "--agent", "claude", *args, cwd=project, CLAUDE_CODE_REMOTE=remote,
                               USERPROFILE=str(home))
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
                self.assertNotIn(MISSING, run.stdout)

    # Why: #956
    def test_turned_off_invalid_and_never_running_hooks_get_no_missing_script_sentence(self):
        home = agent_home(self.root)
        path = home / ".claude/settings.json"
        path.parent.mkdir()
        command = {"command": "~/missing.sh"}
        for data, status, listed in (
                (settings([command], disableAllHooks=True), 2, "turned off by disableAllHooks"),
                (settings([{**command, "onFailure": "stop"}]), 2, "has an invalid `onFailure`"),
                (settings([{**command, "if": "Bash"}], event="SessionStart"), 0, "never runs: if is set on an event without tool calls")):
            with self.subTest(listed=listed):
                path.write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertIn(listed, run.stdout)
                self.assertNotIn(MISSING, run.stdout)

    # Why: #956
    def test_plugin_hook_gets_no_missing_script_sentence(self):
        hooks = settings([{"command": "~/missing.sh"}])["hooks"]
        home = plugin_home(self.root, {"permissions": {"defaultMode": "default"}}, hooks)
        run = run_home(home, "--agent", "claude", USERPROFILE=str(home))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("**Hook 1 can run before Claude uses a tool.**", findings(run))
        self.assertNotIn(MISSING, run.stdout)


class ManagedMissingHookScriptTests(ManagedSettingsCase):
    # Why: #956
    def test_managed_hooks_only_suppresses_the_missing_script_sentence(self):
        self.write_settings(settings([{"command": "~/missing.sh"}]), "user")
        for locked in (False, True):
            with self.subTest(locked=locked):
                self.write_managed({KEY: locked})
                run = self.scan("markdown")
                self.assertEqual(run.returncode, 0, run.stderr)
                if locked:
                    self.assertIn(f"Blocked by `{KEY}`", run.stdout)
                    self.assertNotIn(MISSING, run.stdout)
                else:
                    self.assertIn(MISSING, findings(run))
