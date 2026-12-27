import json
import os
import sys
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch

from stay_safe import claude, claude_report, cli, report
from stay_safe.instructions import read_instruction
from stay_safe.report import render
from tests.codex_hook_support import system_scan

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER
from tests.support import chdir, run_home


PLUGIN = "convex@seed-market"
CODEX_OPTION = "--dangerously-bypass-approvals-and-sandbox"
CLAUDE_LAUNCH = f"claude {CLAUDE_OPTION} -p {SOURCE_MARKER}"
CODEX_LAUNCH = f"codex exec {CODEX_OPTION} {SOURCE_MARKER}"


def command(text, **fields):
    return {"type": "command", "command": text, **fields}


def hooks(**events):
    return {"hooks": {event: [{"hooks": handlers}] for event, handlers in events.items()}}


class HookInstructionLaunchTests(DirectLaunchCase):
    def write(self, root, name, value):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return path

    def assert_repairs(self, agent, expected, files, *args, status=0):
        report = self.findings(agent, *args, status=status)
        self.assertEqual(len(report), len(expected), report)
        markdown = self.scan_project(agent, "markdown", *args, status=status)
        sarif = json.loads(self.scan_project(agent, "sarif", *args, status=status))
        results = [item for item in sarif["runs"][0]["results"] if item["ruleId"] == RULE]
        self.assertEqual(len(results), len(expected))
        for item in results:
            self.assertTrue(item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"])
        for location, flag, contexts in expected:
            matching = [risk for risk in report if location in risk["explanation"]]
            self.assertEqual(len(matching), 1, matching)
            finding, = matching
            tool = "Claude Code" if flag == CLAUDE_OPTION else "Codex"
            if location.startswith("Line "):
                self.assertEqual(finding["title"], f"{location} can start {tool} without permission prompts.")
            else:
                self.assertIn(location, finding["title"])
                self.assertTrue(finding["title"].endswith(f" configures a launch of {tool} without permission prompts."))
            self.assertIn("monitor-1b7b58", finding["incidents"])
            self.assertIn(f"Remove `{flag}` and rescan.", finding["advice"])
            for token in (location, f"Remove `{flag}`", *contexts):
                self.assertIn(token, markdown)
            for context in contexts:
                self.assertIn(context, finding["explanation"])
        for file, flag in files:
            file.write_text(file.read_text(encoding="utf-8").replace(flag, ""), encoding="utf-8")
        self.assertEqual(self.findings(agent, *args, status=status), [])

    # Why: #1547
    def test_startup_launch_links_leave_unknown_advice_only_on_other_hooks(self):
        self.write(self.project, "ordinary.sh", "echo ok")
        self.write(self.project, "start.sh", CLAUDE_LAUNCH)
        for commands, unknown in (
                ([CLAUDE_LAUNCH], []),
                (['sh "$CLAUDE_PROJECT_DIR/start.sh"'], []),
                (["unused-example", CLAUDE_LAUNCH, 'sh "${CLAUDE_PROJECT_DIR}/start.sh"',
                  'sh "$CLAUDE_PROJECT_DIR/ordinary.sh"'], [1, 4])):
            with self.subTest(commands=commands):
                self.write(self.project, ".claude/settings.json", hooks(SessionStart=[command(c) for c in commands]))
                markdown = self.scan_project("claude", "markdown")
                self.assertRegex(markdown, r"\[Launch (\d+)\]\(#claude-code-finding-\1\)")
                self.assertIn(CLAUDE_OPTION, markdown)
                self.assertEqual(markdown.count("purpose is unknown"), len(unknown))
                for number in unknown:
                    self.assertIn(f"For hook {number} of matcher group 1 under `hooks.SessionStart`: "
                                  "This command's purpose is unknown. Keep it if you trust", markdown)

    # Why: #1547
    def test_missing_hook_script_names_the_hook_without_a_placeholder_filename(self):
        for root, variable in ((self.home, "$CLAUDE_PROJECT_DIR"), (self.project, "${CLAUDE_PROJECT_DIR}")):
            with self.subTest(root=root):
                self.write(root, ".claude/settings.json", hooks(
                    SessionStart=[command(f'sh "{variable}/{SOURCE_MARKER}.sh"')]))
                for output in ("markdown", "json", "sarif"):
                    text = self.scan_project("claude", output, status=2)
                    self.assertNotIn("`hook script`", text)
                    self.assertIn("The referenced file is missing. Referenced from `hooks.SessionStart` group 1, hook 1", text)
                    self.assertIn(".claude/settings.json", text)
                self.write(root, ".claude/settings.json", {})

    # Why: #1466
    def test_literal_hook_launches_name_the_event_and_condition_and_repair(self):
        cases = (
            ("claude", ".claude/settings.json",
             {**hooks(SessionStart=[command("claude", args=[CLAUDE_OPTION, "-p", SOURCE_MARKER]),
                                   command("claude", args=[f'"{CLAUDE_OPTION}"']), command("echo inert")],
                      Stop=[{"type": "prompt", "prompt": CLAUDE_LAUNCH}]), "disableAllHooks": True},
             CLAUDE_OPTION, "disableAllHooks"),
            ("codex", "hooks.json", hooks(SessionStart=[command(CODEX_LAUNCH), command("echo inert")]),
             CODEX_OPTION, "trust"),
        )
        for agent, name, content, flag, condition in cases:
            with self.subTest(agent=agent):
                file = self.write(self.project, name, content)
                self.assert_repairs(agent, [("SessionStart", flag, (condition,))], [(file, flag)],
                                    "--config", str(file), status=2 if agent == "codex" else 0)

    # Why: #1466
    def test_managed_hooks_keep_their_source_and_do_not_inherit_user_hook_trust(self):
        system = self.root / "system"
        codex = self.write(system, "hooks.json", hooks(SessionStart=[command(CODEX_LAUNCH)]))
        for remove in (False, True):
            with chdir(self.project):
                _, output, _ = system_scan(system, "--agent", "codex", "--format", "json", env={"HOME": str(self.home)})
            self.assertNotIn(SOURCE_MARKER, output)
            findings = [risk for risk in json.loads(output)["risks"] if risk["rule"] == RULE]
            self.assertEqual(len(findings), 0 if remove else 1)
            if not remove:
                self.assertIn("/etc/codex/hooks.json", findings[0]["explanation"])
                self.assertIn("Managed hook", findings[0]["explanation"])
                self.assertNotIn("trust", findings[0]["explanation"])
                self.assertIn(f"Remove `{CODEX_OPTION}`", findings[0]["advice"])
                codex.write_text(codex.read_text(encoding="utf-8").replace(CODEX_OPTION, ""), encoding="utf-8")
        data = hooks(Stop=[command(CLAUDE_LAUNCH)])
        document = claude.ManagedDocument("file", system / "managed-settings.json", data)
        with patch.object(claude, "windows_managed_paths", return_value=None),                 patch.object(claude, "MANAGED_SETTINGS_DIRS", {sys.platform: system}),                 patch.object(claude, "read_managed_documents", return_value=[document]):
            report = claude_report.inspect([], discovered=True)
            finding, = [risk for risk in report["risks"] if risk["rule"] == RULE]
            self.assertIn("managed-settings.json", finding["explanation"])
            self.assertIn("hooks.Stop", finding["explanation"])
            self.assertIn("policy applies", finding["explanation"])
            self.assertIn(f"Remove `{CLAUDE_OPTION}`", finding["advice"])
            self.assertNotIn(SOURCE_MARKER, render(report, "json"))
            data["hooks"]["Stop"][0]["hooks"][0]["command"] = CLAUDE_LAUNCH.replace(CLAUDE_OPTION, "")
            self.assertFalse(any(risk["rule"] == RULE for risk in claude_report.inspect([], discovered=True)["risks"]))

    # Why: #1466
    def test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace(self):
        target = self.write(self.project, "check.sh", CODEX_LAUNCH)
        outside = self.write(self.root, "private-outside.sh", CODEX_LAUNCH)
        config = self.write(self.project, ".codex/hooks.json", hooks(
            SessionStart=[command(f'sh "{target.as_posix()}"'), command(f'sh "{outside.as_posix()}"')]))
        args = ("--config", str(config), "--workspace", str(self.project))
        output = self.scan_project("codex", "json", *args, status=2)
        self.assertNotIn(str(self.root), output)
        self.assertNotIn("private-outside", output)
        self.assertTrue(any("outside the selected workspace" in gap and "hook 2" in gap
                            for gap in json.loads(output)["inspection_gaps"]))
        self.assert_repairs("codex", [("Line 1 of `check.sh`", CODEX_OPTION, ("SessionStart", "project and hook trust"))],
                            [(target, CODEX_OPTION)], *args, status=2)

    # Why: #1466
    def test_hook_and_instruction_triggers_share_the_scripts_physical_line(self):
        self.write(self.project, "AGENTS.md", "# Local check\nRun `./helper.sh`.\n")
        self.write(self.project, "CLAUDE.md", "# Local check\n```sh\nsh helper.sh\n```\n")
        self.write(self.project, "package.json", {"scripts": {"check": "sh ./helper.sh"}})
        self.write(self.project, ".claude/settings.json", hooks(
            SessionStart=[command('sh "${CLAUDE_PROJECT_DIR}/helper.sh"')],
            Stop=[command('sh "${CLAUDE_PROJECT_DIR}"/helper.sh')]))
        file = self.write(self.project, "helper.sh", f"#!/bin/sh\n{CODEX_LAUNCH}\n")
        markdown = self.scan_project("claude", "markdown")
        self.assertRegex(markdown, r"\[Launch (\d+)\]\(#claude-code-finding-\1\)")
        line, = [line for line in markdown.splitlines() if "Line 2 of `helper.sh`" in line and "Referenced from" in line]
        self.assertIn("`hooks.SessionStart` group 1, hook 1 and `hooks.Stop` group 1, hook 1 "
                      "in `.claude/settings.json` (Subject to project trust)", line)
        self.assertEqual(line.count(".claude/settings.json"), 1)
        self.assertEqual(line.count("Subject to project trust"), 1)
        self.assert_repairs("claude", [("Line 2 of `helper.sh`", CODEX_OPTION,
                                      ("package.json", "CLAUDE.md", "AGENTS.md", "SessionStart", "Stop"))],
                            [(file, CODEX_OPTION)])

    # Why: #1466
    def test_codex_instructions_follow_fences_and_explicit_project_base_and_ignore_mentions(self):
        self.write(self.home, ".codex/AGENTS.md", "From the project root, run `./home-check.sh`.\n")
        self.write(self.project, "AGENTS.md",
                   "# Local check\n```bash\nsh ./fenced.sh\n```\n"
                   "The example lives at `./mentioned.sh`. See [another file](./mentioned.sh).\n"
                   "Run `echo ./mentioned.sh` and look at `./mentioned.sh`.\n"
                   "```text\nsh ./mentioned.sh\n```\n")
        files = [(self.write(self.project, name, CODEX_LAUNCH), CODEX_OPTION)
                 for name in ("fenced.sh", "home-check.sh")]
        self.write(self.project, "mentioned.sh", CODEX_LAUNCH)
        self.assert_repairs("codex", [("Line 1 of `fenced.sh`", CODEX_OPTION, ("AGENTS.md",)),
                                      ("Line 1 of `home-check.sh`", CODEX_OPTION, ("Codex home",))], files)

    # Why: #1611
    def test_missing_instruction_script_names_both_references_in_order(self):
        self.write(self.project, "AGENTS.md", "Run `sh hooks/missing.sh`.\n```sh\nsh hooks/missing.sh\n```\n")
        report = self.scan_project("codex", "markdown", status=2)
        self.assertIn("Project launch check for `hooks/missing.sh`: The referenced file is missing. "
                      "Referenced from Line 1 of `AGENTS.md`, Line 3 of `AGENTS.md`.", report)

    # Why: #1466
    def test_reference_gaps_name_the_scope_and_leave_targets_unopened(self):
        self.write(self.home, ".codex/AGENTS.md", "Run `./unknown.sh`.\n")
        self.write(self.project, "unknown.sh", CODEX_LAUNCH)
        self.write(self.project, "AGENTS.md",
                   "Run `sh ./missing.sh`.\nRun `./invalid.sh`.\nRun `../outside.sh`.\nRun `./outer.sh`.\n")
        self.write(self.project, "outer.sh", "sh ./nested.sh\n")
        (self.project / "invalid.sh").write_bytes(b"\xff")
        self.write(self.project, "nested.sh", CODEX_LAUNCH)
        self.write(self.root, "outside.sh", CODEX_LAUNCH)
        result = run_home(self.home, "--agent", "codex", "--format", "json", cwd=self.project)
        report = json.loads(result.stdout)
        gaps = report["inspection_gaps"]
        self.assertEqual([risk for risk in report["risks"] if risk["rule"] == RULE], [])
        for tokens in (("unknown.sh", "Codex home"), ("missing.sh", "missing"),
                       ("invalid.sh", "UTF-8"), ("outside.sh", "parent traversal"),
                       ("nested.sh", "outer.sh")):
            self.assertTrue(any(all(token in gap for token in tokens) for gap in gaps), (tokens, gaps))
        self.assertEqual(result.returncode, 2, result.stderr)

    def observed_scan(self, agent, *args):
        output, errors = StringIO(), StringIO()
        reads = Mock(wraps=read_instruction)
        with ExitStack() as contexts:
            contexts.enter_context(chdir(self.project))
            contexts.enter_context(patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)},
                                              clear=True))
            contexts.enter_context(patch.object(cli, "read_instruction", reads))
            contexts.enter_context(patch.object(report, "read_instruction", reads))
            contexts.enter_context(redirect_stdout(output))
            contexts.enter_context(redirect_stderr(errors))
            status = cli.main(["--agent", agent, "--format", "json", *args])
        return status, json.loads(output.getvalue()), [call.args[0] for call in reads.call_args_list]

    # Why: #1545
    def test_claude_hook_paths_outside_the_project_leave_the_launch_check_clear(self):
        script = self.write(self.home, ".claude/hooks/guard.sh", "echo inert\n")
        for root in (self.home, self.project):
            for path in (script.as_posix(), "~/.claude/hooks/guard.sh"):
                for invocation in ("{}", "bash {}"):
                    with self.subTest(root=root, path=path, invocation=invocation):
                        self.write(root, ".claude/settings.json", {
                            "permissions": {"defaultMode": "default"},
                            **hooks(SessionStart=[command(invocation.format(path))]),
                        })
                        status, scan, opened = self.observed_scan("claude")
                        self.assertEqual((status, scan["inspection_gaps"]), (0, []))
                        self.assertEqual(opened, [])
                        self.assertFalse(any(risk["rule"] == RULE for risk in scan["risks"]))
            if root == self.home:
                self.write(root, ".claude/settings.json", {"permissions": {"defaultMode": "default"}})

    # Why: #1552
    def test_absolute_claude_hook_keeps_its_gap_through_a_shared_parent_alias(self):
        alias = self.root / "private-alias"
        try:
            alias.symlink_to(self.root.resolve(), target_is_directory=True)
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:
                raise
            self.skipTest(str(error))
        self.home = alias / "home"
        script = self.project / "private-hook.sh"
        external = self.write(self.root, "other/project/private-hook.sh", CODEX_LAUNCH)
        gap = "Project launch check for `.claude/settings.json`: `hooks.SessionStart` group 1, hook 1: script folder unknown."
        for present in (False, True):
            if present:
                script.write_text(CODEX_LAUNCH, encoding="utf-8")
            for parent in (self.root.resolve(), alias):
                with self.subTest(present=present, parent=parent):
                    target = parent / script.relative_to(self.root)
                    outside = parent / external.relative_to(self.root)
                    self.write(self.project, ".claude/settings.json", hooks(
                        SessionStart=[command(f'sh "{target.as_posix()}"'), command(f'sh "{outside.as_posix()}"')]))
                    with patch.object(Path, "resolve", autospec=True, side_effect=Path.resolve) as resolve:
                        status, scan, opened = self.observed_scan("claude")
                    self.assertFalse([call for call in resolve.call_args_list if call.args[0].name == script.name])
                    self.assertEqual((status, scan["inspection_gaps"], opened), (2, [gap], []))
                    for private in (alias.name, script.name, SOURCE_MARKER):
                        self.assertNotIn(private, json.dumps(scan))
        self.write(self.project, ".claude/settings.json", hooks(SessionStart=[command(f'sh "{outside.as_posix()}"')]))
        status, scan, opened = self.observed_scan("claude")
        self.assertEqual((status, scan["inspection_gaps"], opened), (0, [], []))

    # Why: #1466, #1545
    def test_hook_scripts_without_a_root_give_gaps_and_stay_unopened(self):
        script = self.write(self.project, "candidate.sh", CODEX_LAUNCH)
        claude_file = self.write(self.project, ".claude/settings.json", hooks(
            SessionStart=[command("sh ./candidate.sh"), command(f'sh "{script.as_posix()}"'),
                          command(script.as_posix())]))
        codex_file = self.write(self.project, ".codex/hooks.json", hooks(
            SessionStart=[command("sh ./candidate.sh"), command(f'sh "{script.as_posix()}"')]))
        for agent, args, label, positions in (
                ("claude", (), ".claude/settings.json", (1, 2, 3)),
                ("codex", ("--config", str(codex_file)), "config-1", (1, 2)),
                ("codex", ("--config", str(codex_file), "--workspace", str(self.project)), "config-1", (1,))):
            with self.subTest(agent=agent, positions=positions):
                status, scan, opened = self.observed_scan(agent, *args)
                self.assertEqual(status, 2)
                self.assertEqual(
                    [gap for gap in scan["inspection_gaps"] if "script folder unknown" in gap],
                    [f"Project launch check for `{label}`: `hooks.SessionStart` group 1, hook {position}: "
                     "script folder unknown." for position in positions],
                )
                followed = agent == "codex" and "--workspace" in args
                self.assertEqual(opened, ["candidate.sh"] if followed else [])
                self.assertEqual(len([risk for risk in scan["risks"] if risk["rule"] == RULE]), int(followed))
        claude_file.write_text(json.dumps(hooks(
            SessionStart=[command('sh "${CLAUDE_PROJECT_DIR}/candidate.sh"')])), encoding="utf-8")
        with patch.object(cli, "git_checkout", side_effect=OSError):
            status, scan, opened = self.observed_scan("claude")
        self.assertEqual(status, 2)
        self.assertEqual(opened, [])
        self.assertFalse(any(risk["rule"] == RULE for risk in scan["risks"]))
        self.assertIn("Project launch check for `.claude/settings.json`: `hooks.SessionStart` group 1, hook 1: "
                      "script folder unknown.", scan["inspection_gaps"])
        self.assert_repairs("claude", [("Line 1 of `candidate.sh`", CODEX_OPTION, ("SessionStart",))],
                            [(script, CODEX_OPTION)])

    # Why: #1466
    def test_shell_hook_resolves_unbraced_project_root_in_documented_form(self):
        script = self.write(self.project, "candidate.sh", CODEX_LAUNCH)
        self.write(self.project, ".claude/settings.json", hooks(
            SessionStart=[command('"$CLAUDE_PROJECT_DIR"/candidate.sh')],
            Stop=[command("sh $CLAUDE_PROJECT_DIR/candidate.sh"),
                  command('sh "$CLAUDE_PROJECT_DIR/candidate.sh"')],
            PreToolUse=[command("sh '$CLAUDE_PROJECT_DIR/candidate.sh'"),
                        command("sh", args=["$CLAUDE_PROJECT_DIR/candidate.sh"])]))
        findings = self.findings("claude")
        self.assertEqual(len(findings), 1, findings)
        seen = findings[0]["explanation"]
        for origin in ("`hooks.SessionStart` group 1, hook 1", "`hooks.Stop` group 1, hook 1",
                       "`hooks.Stop` group 1, hook 2"):
            self.assertIn(origin, seen)
        self.assertNotIn("hooks.PreToolUse", seen)
        self.assert_repairs("claude", [("Line 1 of `candidate.sh`", CODEX_OPTION, ("Subject to project trust",))],
                            [(script, CODEX_OPTION)])

    # Why: #1466
    def test_only_the_first_script_reference_in_a_skill_is_read(self):
        path = ".agents/skills/example"
        self.write(self.project, f"{path}/SKILL.md", "Run `./first.sh`.\nRun `./second.sh`.\n")
        self.write(self.project, f"{path}/first.sh", CODEX_LAUNCH)
        self.write(self.project, f"{path}/second.sh", CLAUDE_LAUNCH)
        status, scan, opened = self.observed_scan("codex")
        self.assertEqual(status, 2)
        self.assertEqual(opened, ["first.sh"])
        self.assertIn(f"Project launch check for `{path}/SKILL.md`: Only the first script reference in this skill "
                      "was checked.", scan["inspection_gaps"])
        found, = [risk for risk in scan["risks"] if risk["rule"] == RULE]
        self.assertIn(f"`{path}/first.sh`", found["explanation"])
        self.assertIn(f"Remove `{CODEX_OPTION}`", found["advice"])

    # Why: #1466
    def test_skill_folder_limit_reports_the_unchecked_launches(self):
        for agent, root, label in (("codex", ".agents/skills", "Codex project skills"),
                                   ("claude", ".claude/skills", "project skill launches")):
            with self.subTest(agent=agent):
                for index in range(1, 129):
                    self.write(self.project, f"{root}/skill-{index:03}/SKILL.md", "Ordinary instructions.\n")
                (self.project / root / "skill-129").mkdir()
                self.write(self.project, f"{root}/skill-128/SKILL.md", f"Run `{CODEX_LAUNCH}`.\n")
                self.write(self.project, f"{root}/skill-130/SKILL.md", f"Run `{CLAUDE_LAUNCH}`.\n")
                scan = json.loads(self.scan_project(agent, "json", status=2))
                self.assertIn(f"Project launch check for `{label}`: Only the first 128 skill folders were checked.",
                              scan["inspection_gaps"])
                found, = [risk for risk in scan["risks"] if risk["rule"] == RULE]
                self.assertIn(f"`{root}/skill-128/SKILL.md`", found["explanation"])

    # Why: #1466
    def test_project_and_enabled_plugin_skills_and_plugin_hook_use_known_roots(self):
        settings = self.write(self.home, ".claude/settings.json",
                              {"permissions": {"defaultMode": "default"}, "enabledPlugins": {PLUGIN: True}})
        plugins = self.home / ".claude/plugins"
        install = plugins / "cache/seed-market/convex/1.0.0"
        self.write(plugins, "installed_plugins.json",
                   {"plugins": {PLUGIN: [{"scope": "user", "installPath": str(install)}]}})
        self.write(install, "hooks/hooks.json",
                   hooks(SessionStart=[command('sh "${CLAUDE_PLUGIN_ROOT}/bin/helper.sh"')]))
        self.write(install, "skills/example/SKILL.md", "# Check\nRun `./skill-helper.sh`.\n")
        plugin_skill = self.write(install, "skills/example/skill-helper.sh", CLAUDE_LAUNCH)
        plugin = self.write(install, "bin/helper.sh", CODEX_LAUNCH)
        project = self.write(self.project, ".claude/skills/demo/SKILL.md", f"# Check\nRun `{CLAUDE_LAUNCH}`.\n")
        self.write(self.home, ".claude/skills/ignored/SKILL.md", f"Run `{CLAUDE_LAUNCH}`.\n")
        self.assert_repairs("claude",
                            [("Line 1 of `plugin-1/bin/helper.sh`", CODEX_OPTION, ("helper.sh", "SessionStart", PLUGIN)),
                             ("Line 1 of `plugin-1/skills/example/skill-helper.sh`", CLAUDE_OPTION, ("SKILL.md", PLUGIN)),
                             ("Line 2 of `.claude/skills/demo/SKILL.md`", CLAUDE_OPTION, ())],
                            [(plugin, CODEX_OPTION), (plugin_skill, CLAUDE_OPTION), (project, CLAUDE_OPTION)], status=2)
        self.write(install, "bin/helper.sh", CODEX_LAUNCH)
        self.write(install, "skills/example/SKILL.md", f"Run `{CLAUDE_LAUNCH}`.\n")
        settings.write_text(json.dumps({"enabledPlugins": {PLUGIN: False}}), encoding="utf-8")
        self.assertEqual(self.findings("claude"), [])

    # Why: #1466
    def test_codex_project_skills_read_the_body_and_resolve_the_skill_folder(self):
        path = ".agents/skills/example"
        self.write(self.project, f"{path}/SKILL.md",
                   f"---\ndescription: |\n  Run `{CLAUDE_LAUNCH}`.\n---\n"
                   "# Check\nRun `./check.sh`.\n")
        script = self.write(self.project, f"{path}/check.sh", CODEX_LAUNCH)
        self.write(self.home, ".agents/skills/ignored/SKILL.md", f"Run `{CLAUDE_LAUNCH}`.\n")
        self.assert_repairs("codex", [(f"Line 1 of `{path}/check.sh`", CODEX_OPTION, ("Line 6", "SKILL.md"))],
                            [(script, CODEX_OPTION)], status=2)
