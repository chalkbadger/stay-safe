import json
import re
import sys
from unittest.mock import patch

from stay_safe import claude, claude_report
from tests.managed_settings import ManagedSettingsCase
from tests.support import without_bold
from tests.support import ConfigCase, agent_home, items, run_home, section, with_claude_finding_titles

BYPASS = "commands_without_prompts"
BYPASS_CONDITION = " This file selects bypassPermissions."
BYPASS_WHY = (" When bypassPermissions applies, Bash commands that can run do so without asking you, "
              "so injected or mistaken instructions could make Claude Code run code you didn't want.")


class ClaudeAdviceTests(ConfigCase):
    # Why: #271, #1287, #1345
    def test_switching_mode_explains_the_sandbox_approval_left_in_each_file(self):
        home = agent_home(self.root)
        args = ["--agent", "claude"]
        paths = []
        for i, sandbox in enumerate(({"enabled": True, "autoAllowBashIfSandboxed": True},
                                     {"enabled": True, "autoAllowBashIfSandboxed": False},
                                     {"enabled": True}, {"enabled": False, "autoAllowBashIfSandboxed": True},
                                     {"enabled": True, "autoAllowBashIfSandboxed": "bad"})):
            permissions = {"defaultMode": "bypassPermissions", "ask": ["Edit"]}
            path = self.config(json.dumps({"permissions": permissions, "sandbox": sandbox}),
                               f"selected-{i}.json")
            args.extend(("--config", str(path)))
            paths.append(path)
        report = run_home(home, *args)
        self.assertEqual(report.returncode, 2)
        found = items(section(with_claude_finding_titles(report.stdout), "Claude Code findings").split("\n\n", 1)[1])
        findings = [item for item in found if f"`{BYPASS}`" in item]
        self.assertEqual(len(findings), 5)
        self.assertIn("autoAllowBashIfSandboxed", findings[0])
        self.assertIn("without a prompt", findings[0])
        self.assertNotIn("autoAllowBashIfSandboxed", findings[1])
        self.assertIn("v2.1.324", findings[2])
        self.assertNotIn("autoAllowBashIfSandboxed", findings[3])
        self.assertIn("autoAllowBashIfSandboxed", findings[4])
        self.assertIn("invalid", findings[4])
        self.assertNotIn("v2.1.324", findings[4])
        encoded = json.loads(run_home(home, *args, "--format", "json").stdout)
        risks = self.findings_for_rule(encoded, BYPASS)
        self.assertEqual(len(findings), len(risks))
        for i, finding in enumerate(findings):
            self.assertIn(f"<settings-{i + 1}>", finding)
            self.assertIn(f"`settings-{i + 1}` selects bypassPermissions,",
                          section(report.stdout, "What Claude can do without asking you"))
            risk = self.assert_finding(encoded, BYPASS, f"settings-{i + 1}:permissions.defaultMode")
            expected = ("Claude can skip permission prompts. "
                        + risk["explanation"].removesuffix(BYPASS_CONDITION))
            self.assertIn(expected, without_bold(finding))
        selected = json.loads(paths[0].read_text())
        selected["permissions"]["defaultMode"] = "default"
        paths[0].write_text(json.dumps(selected))
        after = json.loads(run_home(home, "--agent", "claude", "--config", str(paths[0]), "--format", "json").stdout)
        self.assert_no_finding(after, BYPASS)
        self.assertIn(("sandbox.autoAllowBashIfSandboxed", ["true"]),
                      [(e["name"], e["observations"]) for e in after["catalog"]])

    # Why: #271, #1287, #1345
    def test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit(self):
        mode = {"permissions": {"defaultMode": "bypassPermissions"}}
        sandbox = {"enabled": True, "autoAllowBashIfSandboxed": True}
        home = agent_home(self.root, claude=json.dumps(mode))
        user = home / ".claude/settings.json"
        project = self.root / "project"
        settings = project / ".claude/settings.json"
        settings.parent.mkdir(parents=True)

        def report(*extra):
            run = run_home(home, "--agent", "claude", "--format", "json", *extra, cwd=project)
            return json.loads(run.stdout), run

        settings.write_text(json.dumps({"sandbox": sandbox}))
        data, run = report()
        self.assertEqual((run.returncode, run.stderr, data["inspection_gaps"]), (0, "", []))
        risk = self.assert_finding(data, BYPASS, "settings-1:permissions.defaultMode")
        for phrase in ("sandbox.autoAllowBashIfSandboxed", "in .claude/settings.json", "without a prompt",
                       "regular permission checks"):
            self.assertIn(phrase, risk["explanation"])
        markdown = run_home(home, "--agent", "claude", cwd=project)
        self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
        self.assertIn("`~/.claude/settings.json` selects bypassPermissions,",
                      section(markdown.stdout, "What Claude can do without asking you"))
        expected = ("Claude can skip permission prompts. "
                    + risk["explanation"].removesuffix(BYPASS_CONDITION))
        self.assertIn(expected, without_bold(section(with_claude_finding_titles(markdown.stdout), "Claude Code findings")))

        selected, _ = report("--config", str(user), "--config", str(settings))
        self.assertNotIn("autoAllowBashIfSandboxed", selected["risks"][0]["explanation"])
        user.write_text(json.dumps({"permissions": {"defaultMode": "default"}}))
        for auto in (True, False):
            settings.write_text(json.dumps({"sandbox": {**sandbox, "autoAllowBashIfSandboxed": auto}}))
            edited, run = report()
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assert_no_finding(edited, BYPASS)
            observation = next(e["observations"] for e in edited["catalog"]
                               if e["id"] == "settings-2:sandbox.autoAllowBashIfSandboxed")
            self.assertEqual(observation, [str(auto).lower()])

        for lower, upper, origin in (({"enabled": True}, {"autoAllowBashIfSandboxed": True}, ".claude/settings.json"),
                                     ({"autoAllowBashIfSandboxed": True}, {"enabled": True}, "~/.claude/settings.json")):
            user.write_text(json.dumps({**mode, "sandbox": lower}))
            settings.write_text(json.dumps({"sandbox": upper}))
            data, run = report()
            self.assertEqual((run.returncode, data["inspection_gaps"]), (0, []))
            self.assertIn(f"in {origin}", data["risks"][0]["explanation"])

        user.write_text(json.dumps(mode))
        settings.write_text(json.dumps({"sandbox": {"enabled": True}}))
        data, run = report()
        self.assertEqual(run.returncode, 2)
        missing, = data["inspection_gaps"]
        for text in (missing, data["risks"][0]["explanation"]):
            self.assertIn("autoAllowBashIfSandboxed", text)
            self.assertIn("v2.1.324", text)
        self.assertIn("settings-2", missing)

        user.write_text(json.dumps({**mode, "sandbox": sandbox}))
        for override in ({"enabled": False}, {"autoAllowBashIfSandboxed": False}):
            settings.write_text(json.dumps({"sandbox": override}))
            data, _ = report()
            self.assertNotIn("without a prompt", data["risks"][0]["explanation"])

        for override, problem, unread in (({"enabled": "invalid"}, "sandbox.enabled", True),
                                          ({"autoAllowBashIfSandboxed": "invalid"},
                                           "sandbox.autoAllowBashIfSandboxed", False),
                                          ("invalid", "sandbox must be a table", True)):
            settings.write_text(json.dumps({"sandbox": override}))
            data, run = report()
            self.assertEqual(run.returncode, 2)
            self.assertTrue(any(problem in gap for gap in data["inspection_gaps"]))
            explanation = data["risks"][0]["explanation"]
            self.assertNotIn("can still run without a prompt", explanation)
            self.assertEqual("so it can't tell whether eligible sandboxed Bash commands" in explanation, unread)

    # Why: #555, #1287, #1345
    def test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open(self):
        mode = {"permissions": {"defaultMode": "bypassPermissions"}}
        home = agent_home(self.root, claude=json.dumps({**mode, "sandbox": {"enabled": True}}))
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)

        def unread(field, place):
            return (f" stay-safe can't read {field} in {place}, so it can't tell whether eligible sandboxed Bash "
                    "commands could still run without a prompt after you switch to default. Correct "
                    f"{field} in {place} using a text editor and run stay-safe again.")

        overrides = " Check .claude/settings.local.json, --settings and managed settings for overrides."
        for content, gap, advice in (
            ({"sandbox": "wrong"}, "settings-2: sandbox must be a table.",
             unread("sandbox", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": "wrong", "autoAllowBashIfSandboxed": True}},
             "settings-2: sandbox.enabled has an invalid boolean; its behavior is unknown.",
             unread("sandbox.enabled", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": None}},
             "settings-2: sandbox.enabled has an invalid boolean; its behavior is unknown.",
             unread("sandbox.enabled", ".claude/settings.json") + overrides),
            ({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}, None,
             " If the settings checked apply, changing only the permission mode leaves "
             "sandbox.autoAllowBashIfSandboxed set to true, so eligible sandboxed Bash commands can still run without "
             "a prompt. To request regular permission checks, set that sandbox option in .claude/settings.json to "
             "false." + overrides),
            (None, "settings-1: sandbox.autoAllowBashIfSandboxed is unset. Its default changed from true to false "
                   "in v2.1.324. Check your Claude Code version to determine how sandboxed Bash approvals work.",
             " This file omits sandbox.autoAllowBashIfSandboxed. If the settings checked apply, switching "
             "to default can still leave eligible sandboxed Bash commands running without a prompt before v2.1.324. "
             "From v2.1.324, the default uses regular permission checks." + overrides),
        ):
            with self.subTest(project=content):
                if content is None:
                    shared.unlink()
                else:
                    shared.write_text(json.dumps(content))
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
                data = json.loads(run.stdout)
                self.assertEqual(data["inspection_gaps"], [gap] if gap else [])
                self.assertEqual(run.returncode, 2 if gap else 0, run.stderr)
                risk = self.assert_finding(data, BYPASS, "settings-1:permissions.defaultMode")
                self.assertEqual(risk["explanation"],
                                 "From v2.1.257, project and project-local settings cannot enable bypassPermissions."
                                 + advice + BYPASS_WHY + BYPASS_CONDITION)
                markdown = run_home(home, "--agent", "claude", cwd=project)
                self.assertEqual(markdown.returncode, run.returncode, markdown.stderr)
                source = "`~/.claude/settings.json`" if content is not None else "This file"
                self.assertIn(f"{source} selects bypassPermissions,",
                              section(markdown.stdout, "What Claude can do without asking you"))
                expected = ("Claude can skip permission prompts. "
                            + risk["explanation"].removesuffix(BYPASS_CONDITION))
                findings = section(with_claude_finding_titles(markdown.stdout), "Claude Code findings")
                self.assertIn(expected, without_bold(findings))

        user.write_text(json.dumps({"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": True}}))
        shared.write_text(json.dumps({"sandbox": "wrong"}))
        auto = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        self.assertEqual(auto.returncode, 2, auto.stderr)
        note, = [g for g in json.loads(auto.stdout)["inspection_gaps"] if "permissions.defaultMode is auto" in g]
        self.assertTrue(note.endswith(unread("sandbox", ".claude/settings.json") + overrides), note)
        user.write_text(json.dumps({**mode, "sandbox": {"enabled": True}}))

        selected = run_home(home, "--agent", "claude", "--format", "json", "--config", str(user),
                            "--config", str(shared), cwd=project)
        data = json.loads(selected.stdout)
        self.assertEqual(selected.returncode, 2, selected.stderr)
        self.assertIn("settings-2: sandbox must be a table.", data["inspection_gaps"])
        risk = self.assert_finding(data, BYPASS, "settings-1:permissions.defaultMode")
        self.assertNotIn("can't read", risk["explanation"])
        self.assertIn("This file omits sandbox.autoAllowBashIfSandboxed.", risk["explanation"])

        user.write_text(json.dumps({**mode, "sandbox": {"enabled": "wrong"}}))
        alone = run_home(home, "--agent", "claude", "--format", "json", "--config", str(user), cwd=project)
        self.assertEqual(alone.returncode, 2, alone.stderr)
        risk = self.assert_finding(json.loads(alone.stdout), BYPASS, "settings-1:permissions.defaultMode")
        self.assertTrue(risk["explanation"].removesuffix(BYPASS_WHY + BYPASS_CONDITION).endswith(
            unread("sandbox.enabled", "this file") + " Check where this snapshot applies in settings precedence."))

    # Why: #271
    def test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit(self):
        home = agent_home(self.root)
        settings = {"permissions": {"defaultMode": "auto"},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        enabled = self.config(json.dumps(settings), "enabled.json")
        regular = {**settings, "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False}}
        disabled = self.config(json.dumps(regular), "disabled.json")
        args = ("--agent", "claude", "--config", str(enabled))
        before = run_home(home, *args, "--config", str(disabled))
        self.assertEqual(before.returncode, 2, before.stderr)
        warning, control = items(section(before.stdout, "Claude Code not checked").split("\n\n", 1)[1])
        self.assertIn("Not checked: auto mode", warning)
        self.assertIn("*File `settings-1`*", warning)
        self.assertIn("`permissions.defaultMode` to `default`", warning)
        self.assertIn("sandbox.autoAllowBashIfSandboxed", warning)
        self.assertIn("eligible sandboxed Bash commands can still run without a prompt", warning)
        self.assertIn("false", warning)
        self.assertIn("regular permission checks", warning)
        self.assertIn("Not checked: auto mode", control)
        self.assertIn("*File `settings-2`*", control)
        self.assertNotIn("without a prompt", control)

        settings["permissions"]["defaultMode"] = "default"
        enabled.write_text(json.dumps(settings))
        after = run_home(home, *args, "--format", "json")
        self.assertEqual(after.returncode, 0, after.stderr)
        report = json.loads(after.stdout)
        for rule in ("unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes",
                     "auto_mode_deletes", "global_instructions_writable", "auto_mode_sandbox_hosts"):
            self.assert_no_finding(report, rule)
        self.assertEqual(report["inspection_gaps"], [])
        self.assertIn(("sandbox.autoAllowBashIfSandboxed", ["true"]),
                      [(entry["name"], entry["observations"]) for entry in report["catalog"]])

    # Why: #271
    def test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        sandbox = {"enabled": True, "autoAllowBashIfSandboxed": True}
        local = shared.parent / "settings.local.json"
        local.write_text(json.dumps({"sandbox": {"autoAllowBashIfSandboxed": False}}))

        def advice(mode, *selected):
            args = ("--agent", "claude", *selected)
            data = json.loads(run_home(home, *args, "--format", "json", cwd=project).stdout)
            md = run_home(home, *args, "--format", "markdown", cwd=project).stdout
            if mode == "auto":
                note = next(g for g in data["inspection_gaps"] if "permissions.defaultMode is auto" in g)
                return note, section(md, "Claude Code not checked")
            return data["risks"][0]["explanation"], section(md, "Claude Code findings")

        for mode in ("auto", "bypassPermissions"):
            with self.subTest(mode=mode):
                user.write_text(json.dumps({"permissions": {"defaultMode": mode}}))
                shared.write_text(json.dumps({"sandbox": sandbox}))
                for output in advice(mode):
                    self.assertIn("If the settings checked apply", output)
                    self.assertIn("eligible sandboxed Bash commands can still run without a prompt", output)
                    self.assertIn("in .claude/settings.json", output)
                    self.assertIn(".claude/settings.local.json", output)
                    self.assertIn("--settings", output)
                    self.assertIn("managed settings", output)

                shared.write_text(json.dumps({"sandbox": {"enabled": True}}))
                for output in advice(mode):
                    self.assertIn("v2.1.324", output)
                    self.assertIn("If the settings checked apply", output)
                    self.assertIn(".claude/settings.local.json", output)

                user.write_text(json.dumps({"permissions": {"defaultMode": mode}, "sandbox": sandbox}))
                shared.write_text(json.dumps({"sandbox": {"autoAllowBashIfSandboxed": False}}))
                for output in advice(mode):
                    self.assertNotIn("without a prompt", output)
                for output in advice(mode, "--config", str(user), "--config", str(shared)):
                    self.assertIn("eligible sandboxed Bash commands can still run without a prompt", output)
                    self.assertNotIn("in .claude/settings.json", output)

    # Why: #271
    def test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        flag = "autoAllowBashIfSandboxed"

        def advice(mode, *selection):
            args = ("--agent", "claude", *selection)
            run = run_home(home, *args, "--format", "json", cwd=project)
            data = json.loads(run.stdout)
            if mode == "auto":
                note = next(gap for gap in data["inspection_gaps"] if "permissions.defaultMode is auto" in gap)
                heading = "Claude Code not checked"
            else:
                note = data["risks"][0]["explanation"]
                heading = "Claude Code findings"
            markdown = run_home(home, *args, cwd=project)
            self.assertEqual(markdown.returncode, run.returncode, markdown.stderr)
            return run.returncode, note, section(markdown.stdout, heading)

        for mode, extra, content in (("bypassPermissions", {flag: True}, "{"),
                                     ("auto", {flag: True}, "{"),
                                     ("bypassPermissions", {flag: False}, "{"),
                                     ("auto", None, "{"),
                                     ("auto", {}, "{}" + " " * (1024 * 1024)),
                                     ("bypassPermissions", {flag: "invalid"}, "{}" + " " * (1024 * 1024))):
            with self.subTest(mode=mode, extra=extra):
                config = {"permissions": {"defaultMode": mode}}
                if extra is not None:
                    config["sandbox"] = {"enabled": True, **extra}
                user.write_text(json.dumps(config))
                shared.write_text(content)
                status, note, markdown = advice(mode)
                self.assertEqual(status, 2)
                for output in (note, markdown):
                    self.assertIn("Check .claude/settings.json first", output)
                    self.assertIn("whether it overrides the user file", output)
                    self.assertIn("before deciding where to change sandbox.autoAllowBashIfSandboxed", output)
                    self.assertNotIn("set that sandbox option in ~/.claude/settings.json", output)

        user.write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                                    "sandbox": {"enabled": True, flag: True}}))
        status, note, markdown = advice("bypassPermissions", "--config", str(user), "--config", str(shared))
        self.assertEqual(status, 2)
        for output in (note, markdown):
            self.assertIn("set that sandbox option to false", output)
            self.assertNotIn("Check .claude/settings.json first", output)

        shared.unlink()
        status, note, markdown = advice("bypassPermissions")
        self.assertEqual(status, 0)
        for output in (note, markdown):
            self.assertIn("set that sandbox option in ~/.claude/settings.json to false", output)
        shared.parent.rmdir()
        shared.parent.symlink_to(".claude", target_is_directory=True)
        status, note, markdown = advice("bypassPermissions")
        self.assertEqual(status, 2)
        for output in (note, markdown):
            self.assertIn("Check .claude/settings.json first", output)
            self.assertNotIn("set that sandbox option in ~/.claude/settings.json", output)

    # Why: #271, #1345
    def test_project_bypass_advice_checks_the_version_and_applicable_mode_source(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        config = json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                             "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "failIfUnavailable": True}})
        shared.write_text(config)

        def reports(*selection):
            args = ("--agent", "claude", *selection)
            data = run_home(home, *args, "--format", "json", cwd=project)
            markdown = run_home(home, *args, cwd=project)
            self.assertEqual((data.returncode, markdown.returncode), (0, 0))
            return json.loads(data.stdout), markdown.stdout

        data, markdown = reports()
        risk = self.assert_finding(data, BYPASS, "settings-2:permissions.defaultMode",
                                   configured_evidence=["bypassPermissions"])
        catalog = {entry["id"]: entry["observations"] for entry in data["catalog"]}
        self.assertEqual(catalog["settings-2:permissions.defaultMode"], ["bypassPermissions"])
        self.assertEqual(catalog["settings-2:sandbox.autoAllowBashIfSandboxed"], ["true"])
        self.assertIn("Auto-allow sandboxed Bash commands: on", section(markdown, "Claude Code setup"))
        finding = section(markdown, "Claude Code findings")
        self.assertIn("project and project-local settings cannot enable bypassPermissions.", risk["explanation"])
        self.assertIn("project and project-local settings cannot enable bypassPermissions.", finding)
        for output in (risk["explanation"], finding):
            self.assertIn("Earlier versions could use this file to select bypass.", output)
            self.assertIn("user settings", output)
            for flag in ("--settings", "--permission-mode", "--dangerously-skip-permissions"):
                self.assertIn(flag, output)
            self.assertNotIn("changing only the permission mode", output)
            self.assertNotIn("set that sandbox option", output)
        self.assertNotIn("Set `permissions.defaultMode` to `default`", finding)
        self.assertNotIn("Edit `.claude/settings.json`", finding)

        user.write_text(config)
        data, markdown = reports()
        self.assertEqual(len(self.findings_for_rule(data, BYPASS)), 2)
        user_finding = self.assert_finding(data, BYPASS, "settings-1:permissions.defaultMode")
        project_finding = self.assert_finding(data, BYPASS, "settings-2:permissions.defaultMode")
        self.assertIn("eligible sandboxed Bash commands", user_finding["explanation"])
        self.assertNotIn("set that sandbox option", project_finding["explanation"])
        self.assertIn("Edit `~/.claude/settings.json`", markdown)
        self.assertNotIn("Edit `.claude/settings.json`", markdown)

        copy = self.config(config, "explicit-snapshot.json")
        for path in (shared, copy):
            selected, rendered = reports("--config", str(path))
            line = selected["risks"][0]["explanation"]
            self.assertIn("If the settings checked apply", line)
            self.assertIn("eligible sandboxed Bash commands", line)
            self.assertIn("If this file can select bypass mode", section(rendered, "Claude Code findings"))
            self.assertNotIn("explicit-snapshot.json", rendered)
            self.assertNotIn("Edit `.claude/settings.json`", rendered)

        user.parent.rename(home / "saved-user-settings")
        only = run_home(home, "--format", "json", cwd=project)
        self.assertEqual(only.returncode, 0, only.stderr)
        project_risk = self.assert_finding(json.loads(only.stdout), BYPASS, "settings-1:permissions.defaultMode")
        self.assertEqual(project_risk["explanation"], risk["explanation"])

    # Why: #259, #1345
    def test_project_bypass_advice_explains_manual_fallback_and_restoring_plan(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"plan"}}')
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        bypass = '{"permissions":{"defaultMode":"bypassPermissions"}}'
        shared.write_text(bypass)
        fallback = "a new terminal session starts in Manual mode"
        advice = (f"When Claude Code ignores this project request, {fallback}. "
                  "Remove `permissions.defaultMode` from `.claude/settings.json` to restore `plan` from your user settings.")

        def reports(status=0):
            args = ("--agent", "claude")
            encoded = run_home(home, *args, "--format", "json", cwd=project)
            markdown = run_home(home, *args, "--format", "markdown", cwd=project)
            self.assertEqual((encoded.returncode, markdown.returncode), (status, status))
            if status == 0:
                self.assertEqual((encoded.stderr, markdown.stderr), ("", ""))
            return json.loads(encoded.stdout), markdown.stdout

        data, markdown = reports()
        self.assertEqual(data["inspection_gaps"], [])
        risk, = [risk for risk in data["risks"] if risk["rule"] == "commands_without_prompts"]
        findings = section(markdown, "Claude Code findings")
        self.assertIn("project and project-local settings cannot enable bypassPermissions.", risk["explanation"])
        self.assertIn("project and project-local settings cannot enable bypassPermissions.", findings)
        for output in (risk["explanation"], findings):
            self.assertIn("Earlier versions could use this file to select bypass.", output)
        self.assertIn(advice, risk.get("advice", ""))
        self.assertIn(advice, section(markdown, "Claude Code findings"))
        for output in (json.dumps(data), markdown):
            self.assertEqual(output.count(fallback), 1)

        shared.write_text('{"permissions":{}}')
        data, markdown = reports()
        self.assertNotIn("commands_without_prompts", [risk["rule"] for risk in data["risks"]])
        self.assertNotIn("`commands_without_prompts`", markdown)
        modes = {entry["id"]: entry["observations"] for entry in data["catalog"]
                 if entry["name"] == "permissions.defaultMode"}
        self.assertEqual(modes, {"settings-1:permissions.defaultMode": ["plan"]})
        self.assertIn("`settings-1`)**\n- Permission mode: `plan`", section(markdown, "Claude Code setup"))

        shared.write_text(bypass)
        local = shared.with_name("settings.local.json")
        local.write_text('{"permissions":{"defaultMode":"acceptEdits"}}')
        data, markdown = reports(2)
        self.assertTrue(any(".claude/settings.local.json" in gap for gap in data["inspection_gaps"]))
        self.assertIn("commands_without_prompts", [risk["rule"] for risk in data["risks"]])
        for output in (json.dumps(data), markdown):
            self.assertNotIn(fallback, output)

        local.unlink()
        for user_settings in ('{"permissions":{"defaultMode":"default"}}', '{}'):
            user.write_text(user_settings)
            data, markdown = reports()
            self.assertIn("commands_without_prompts", [risk["rule"] for risk in data["risks"]])
            for output in (json.dumps(data), markdown):
                self.assertNotIn(fallback, output)

        user.write_text('{"permissions":{"defaultMode":"plan"}}')
        files = {"settings-1": "~/.claude/settings.json", "settings-2": ".claude/settings.json"}
        for permissions in ({"defaultMode": "acceptEdits"}, {"defaultMode": "bypassPermissions"}, {}):
            with self.subTest(managed_permissions=permissions):
                managed = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                                 {"permissions": permissions})
                with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                        claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                        claude, "read_managed_documents", return_value=[managed]):
                    data = claude_report.inspect([user, shared], discovered=True, scopes=["user", "project"],
                                                 discovered_files=files.copy())
                self.assertIn("managed-settings", data["sources_read"])
                risk, = [risk for risk in data["risks"] if risk["rule"] == "commands_without_prompts"]
                markdown = claude_report.markdown(data, files)
                for output in (risk.get("advice", ""), markdown):
                    self.assertEqual(output.count(fallback), int(not permissions))

    # Why: #163
    def test_auto_mode_edit_is_conditional_on_user_settings(self):
        settings = '{"permissions":{"defaultMode":"auto"}}'
        home = agent_home(self.root, claude=settings)
        project = self.root / "project" / ".claude"
        project.mkdir(parents=True)
        for name in ("settings.json", "settings.local.json"):
            (project / name).write_text(settings)
        for path in (home / ".claude/settings.json", project / "settings.json", project / "settings.local.json"):
            with self.subTest(path=path):
                run = run_home(home, "--agent", "claude", "--config", str(path))
                self.assertEqual(run.returncode, 2, run.stderr)
                gap = section(run.stdout, "Claude Code not checked")
                self.assertIn("ignores `auto` in project and project-local settings", gap)
                advice = gap.split("*What to do:* ", 1)[1]
                self.assertTrue(advice.startswith("If this is your user settings file, set `permissions.defaultMode` "
                                                  "to `default`"), advice)

    # Why: #1497
    def test_user_and_project_bypass_findings_share_the_version_boundary(self):
        bypass = '{"permissions":{"defaultMode":"bypassPermissions"}}'
        home = agent_home(self.root, claude=bypass)
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        shared.write_text(bypass, encoding="utf-8")
        version = "From v2.1.257, project and project-local settings cannot enable bypassPermissions."
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                run = run_home(home, "--agent", "claude", "--format", fmt, cwd=project)
                self.assertEqual(run.returncode, 0, run.stderr)
                if fmt == "markdown":
                    findings = section(run.stdout, "Claude Code findings")
                    self.assertEqual(findings.count(version), 1)
                    blocks = dict(re.findall(r"(?ms)^### Claude Code finding (\d+)\n(.*?)(?=^### |\Z)", findings))
                    boundary, = [number for number, block in blocks.items() if version in block]
                    self.assertIn("`settings-1:permissions.defaultMode`", blocks[boundary])
                    project_block, = [block for block in blocks.values()
                                      if "`settings-2:permissions.defaultMode`" in block]
                    self.assertIn(f"See [finding {boundary}](#claude-code-finding-{boundary}) for the version limit.",
                                  project_block)
                    self.assertIn("Earlier versions could use this file to select bypass.", project_block)
                else:
                    self.assertEqual(run.stdout.count(version), 2)

    # Why: #1487
    def test_project_bypass_with_a_user_lock_depends_on_loading_user_settings(self):
        home = agent_home(self.root, claude='{"permissions":{"disableBypassPermissionsMode":"disable"}}')
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        shared.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        note = "Your bypass lock applies only when Claude Code loads your user settings."
        for fmt in ("json", "markdown", "sarif"):
            run = run_home(home, "--agent", "claude", "--format", fmt, cwd=project)
            self.assertEqual(run.returncode, 0)
            text = run.stdout
            if fmt == "json":
                risk, = json.loads(text)["risks"]
                self.assertEqual(risk["rule"], BYPASS)
                text = risk["explanation"]
            self.assertEqual(text.count(note), 1)
            self.assertIn("v2.1.257", text)
            self.assertIn("lock and sandbox policy in managed settings", text)
        snapshots = run_home(home, "--agent", "claude", "--config", str(user), "--config", str(shared), cwd=project)
        self.assertNotIn(note, snapshots.stdout)
        user.write_text("{}")
        self.assertNotIn(note, run_home(home, "--agent", "claude", cwd=project).stdout)


class ManagedBypassAdviceTests(ManagedSettingsCase):
    # Why: #1487
    def test_a_managed_bypass_lock_keeps_the_user_only_note_out(self):
        lock = {"permissions": {"disableBypassPermissionsMode": "disable"}}
        self.write_settings(lock, "user")
        self.write_settings({"permissions": {"defaultMode": "bypassPermissions"}}, "project")
        self.write_managed(lock)
        data = json.loads(self.scan().stdout)
        self.assertTrue(self.findings_for_rule(data, "commands_without_prompts"))
        self.assertNotIn("only when Claude Code loads your user settings", json.dumps(data))
