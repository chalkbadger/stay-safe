from contextlib import redirect_stdout
from io import StringIO
import json
import os
import re
from unittest.mock import patch

from stay_safe.cli import main

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER, formatted_scan
from tests.support import chdir, copy_checkout, fixture_pythonpath, run_home


CODEX_OPTION = "--dangerously-bypass-approvals-and-sandbox"
CONTEXT = "The launched agent’s own settings and account determine what it can reach."
INCIDENT = "monitor-1b7b58"
CREDENTIAL_RULES = ("environment_credentials", "environment_inheritance", "legacy_sandbox_credential_reads",
                    "profile_credential_reads")


class SharedLaunchReportTests(DirectLaunchCase):
    # Why: #1600
    def test_gemini_alias_keeps_the_assessment_and_first_launch_action(self):
        for prefix, option in (("", "-y"), (f"\tclaude {CLAUDE_OPTION}\n", CLAUDE_OPTION)):
            (self.project / "Makefile").write_text(f"check:\n{prefix}\tgemini -y\n", encoding="utf-8")
            for agent in ("claude", "codex"):
                with self.subTest(agent=agent, option=option):
                    text = self.scan_project(agent, "markdown")
                    detail, = [block for block in text.split("\n### ")[1:] if "Line 2 of `Makefile`" in block]
                    self.assertRegex(detail, r"The cited assessment describes agent loops whose commands ran outside "
                                     r"the checks of the parent agent\. \[monitor-1b7b58\]\(https://github\.com/"
                                     r"chalkbadger/stay-safe/blob/[0-9a-f]{40}/incidents/monitor-1b7b58\.md\) "
                                     r"\(reported, not verified\)\.")
                    self.assertIn(f"*What to do:* Remove `{option}` and rescan.", detail)
                    if not prefix:
                        self.assertIn(CONTEXT, text)

    # Why: #1600
    def test_gemini_yolo_spellings_and_mixed_repeats_share_one_admin_note(self):
        options = ("--yolo", "-y", "--approval-mode=yolo", "--approval-mode yolo")
        mixed = "codex --yolo\n\tgemini -y\n\tgemini --approval-mode yolo\n\tgemini -y"
        control = "codex --yolo\n\tgemini --approval-mode default"
        for commands in (*(f"gemini {option}" for option in options), mixed, control):
            (self.project / "Makefile").write_text(f"check:\n\t{commands}\n", encoding="utf-8")
            for agents in (("--agent", "codex"), ("--agent", "claude"), ()):
                with self.subTest(commands=commands, agents=agents):
                    result = run_home(self.home, *agents, "--format", "markdown", cwd=self.project)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.count("security.disableYoloMode"), int(commands != control))
                    if commands != control:
                        self.assertRegex(result.stdout, r"\[Gemini CLI admins\]\(https://github\.com/chalkbadger/"
                                         r"stay-safe/blob/[0-9a-f]{40}/docs/rules\.md#gemini-yolo\) can set "
                                         r"`security.disableYoloMode` to `true` in system settings\.")

    # Why: #1525
    def test_unknown_revision_keeps_the_gemini_admin_note_plain(self):
        checkout = copy_checkout(self.root / "scanner")
        (checkout / ".git").rename(checkout / "metadata")
        (self.project / "package.json").write_text('{"scripts":{"check":"gemini --yolo"}}', encoding="utf-8")
        result = run_home(self.home, "--agent", "codex", "--format", "markdown", cwd=self.project,
                          PYTHONPATH=fixture_pythonpath(checkout))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("- Gemini CLI admins can set `security.disableYoloMode` to `true` in system settings.",
                      result.stdout.splitlines())
        self.assertNotIn("](None)", result.stdout)
        self.assertNotIn("/blob/", result.stdout)

    # Why: #1525
    def test_gemini_admin_note_appears_once_until_the_last_yolo_option_is_removed(self):
        package = self.project / "package.json"
        makefile = self.project / "Makefile"
        for script, recipe in ((True, True), (False, True), (False, False)):
            package.write_text(json.dumps({"scripts": {
                "check": "gemini --yolo" if script else "gemini",
                "other": "q chat --trust-all-tools",
            }}), encoding="utf-8")
            command = "gemini --yolo" if recipe else "gemini"
            makefile.write_text(f"check:\n\t{command}\n\tcodex exec {CODEX_OPTION}\n", encoding="utf-8")
            combined = run_home(self.home, "--format", "markdown", cwd=self.project)
            self.assertEqual(combined.returncode, 0, combined.stderr)
            self.assertIn("## Your setup", combined.stdout)
            self.assertIn("## Claude Code setup", combined.stdout)
            for agent in ("codex", "claude", "both"):
                with self.subTest(script=script, recipe=recipe, agent=agent):
                    text = combined.stdout if agent == "both" else self.scan_project(agent, "markdown")
                    self.assertIn(f"Remove `{CODEX_OPTION}`", text)
                    self.assertIn("Remove `--trust-all-tools`", text)
                    copies = 2 if agent == "both" else 1
                    for location, present in (("Script 1 in `package.json`", script), ("Line 2 of `Makefile`", recipe)):
                        self.assertEqual(text.count(f"**{location} can start Gemini CLI without permission prompts.**"), copies * present)
                        self.assertNotIn(f"{location} requests a Gemini CLI launch", text)
                    self.assertEqual(text.count("Remove `--yolo` and rescan."), copies * (script + recipe))
                    self.assertEqual(text.count("security.disableYoloMode"), int(script or recipe))
                    if script or recipe:
                        self.assertRegex(text, r"\[Gemini CLI admins\]\(https://github\.com/chalkbadger/stay-safe/"
                                         r"blob/[0-9a-f]{40}/docs/rules\.md#gemini-yolo\) can set "
                                         r"`security.disableYoloMode` to `true` in system settings\.")
                    else:
                        self.assertNotIn("--yolo", text)
                        self.assertNotIn("Gemini CLI admins", text)

    # Why: #1525
    def test_gemini_instruction_for_another_agent_gives_no_gemini_admin_note(self):
        (self.project / "GEMINI.md").write_text("Run `q chat --trust-all-tools`.\n", encoding="utf-8")
        for agent in ("codex", "claude"):
            text = self.scan_project(agent, "markdown")
            self.assertIn("Q CLI (`--trust-all-tools`)", text)
            self.assertNotIn("security.disableYoloMode", text)

    # Why: #1463
    def test_shared_launch_context_and_each_location_clear_as_options_are_removed(self):
        inputs = {
            "package.json": json.dumps({"scripts": {
                "check": f"codex exec {CODEX_OPTION} {SOURCE_MARKER}",
                "helper": "sh ./helper.sh",
            }}),
            "Makefile": f"check:\n\tclaude {CLAUDE_OPTION} -p {SOURCE_MARKER}\n\tsh helper.sh\n",
            "helper.sh": f"#!/bin/sh\ncodex exec {CODEX_OPTION} {SOURCE_MARKER}\n",
            "AGENTS.md": f"# Checks\nRun `claude {CLAUDE_OPTION} -p {SOURCE_MARKER}`.\n",
        }
        locations = {
            "package.json": ("project-package.json:launch-1", "Script 1 in", "Codex", CODEX_OPTION),
            "Makefile": ("project-Makefile:launch-1", "Line 2 of", "Claude Code", CLAUDE_OPTION),
            "helper.sh": ("project-helper.sh:launch-1", "Line 2 of", "Codex", CODEX_OPTION),
            "AGENTS.md": ("instructions-1:launch-1", "Line 2 of", "Claude Code", CLAUDE_OPTION),
        }
        (self.project / ".mcp.json").write_text(
            json.dumps({"mcpServers": {"inert": {"command": "unused-example"}}}), encoding="utf-8")
        for name, content in inputs.items():
            (self.project / name).write_text(content, encoding="utf-8")
        for removed in (None, "Makefile", "AGENTS.md", "package.json", "helper.sh"):
            if removed is not None:
                _, _, _, flag = locations.pop(removed)
                (self.project / removed).write_text(inputs[removed].replace(flag, ""), encoding="utf-8")
            with self.subTest(removed=removed):
                for agent in ("codex", "claude"):
                    report = json.loads(self.scan_project(agent, "json"))
                    risks = [risk for risk in report["risks"] if risk["rule"] == RULE]
                    self.assertCountEqual([risk["entry"] for risk in risks], [row[0] for row in locations.values()])
                    self.assertEqual(report["scope"].count(CONTEXT), bool(locations))
                    sarif = json.loads(self.scan_project(agent, "sarif"))["runs"][0]
                    results = [result for result in sarif["results"] if result["ruleId"] == RULE]
                    self.assertCountEqual(
                        [result["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] for result in results],
                        [row[0] for row in locations.values()],
                    )
                    properties = sarif.get("properties", {})
                    if locations:
                        self.assertEqual(properties.get("projectLaunchScope"), CONTEXT)
                    else:
                        self.assertNotIn("projectLaunchScope", properties)
                    markdown = self.scan_project(agent, "markdown")
                    by_id = {risk["entry"]: risk for risk in risks}
                    for name, (identifier, position, tool, flag) in locations.items():
                        risk = by_id[identifier]
                        self.assertEqual(risk["title"], f"{position} `{name}` can start {tool} without permission prompts.")
                        self.assertIn(INCIDENT, risk["incidents"])
                        self.assertIn(f"{position} `{name}`", risk["explanation"])
                        self.assertIn(f"{tool} launch", risk["explanation"])
                        self.assertIn(f"Remove `{flag}` and rescan.", risk["advice"])
                        self.assertIn(f"{position} `{name}`", markdown)
                        self.assertIn(f"Remove `{flag}`", markdown)
                    if "helper.sh" in locations:
                        self.assertIn("Referenced from Script 2 in `package.json`, Line 3 of `Makefile`.", markdown)
                    self.assertEqual(markdown.count(CONTEXT), bool(locations))
                    self.assertEqual(markdown.count(f"[{INCIDENT}]("), bool(locations))
                    self.assertEqual(markdown.count("permissions.disableBypassPermissionsMode"),
                                     any(row[2] == "Claude Code" for row in locations.values()))
                    if removed is None:
                        self.check_launch_headlines(agent, markdown, locations)
                    if locations:
                        if agent == "codex":
                            self.check_credentials_link(markdown)
                        else:
                            self.assertFalse(any(risk["rule"] in CREDENTIAL_RULES for risk in report["risks"]))
                            self.assertNotIn("[credentials](", markdown)
                combined = run_home(self.home, "--format", "markdown", cwd=self.project)
                self.assertEqual(combined.returncode, 0, combined.stderr)
                self.assertEqual(combined.stdout.count(CONTEXT), bool(locations))
                self.assertNotIn(SOURCE_MARKER, combined.stdout)
                if locations:
                    access_line, = [line for line in combined.stdout.splitlines() if CONTEXT in line]
                    self.check_credentials_link(combined.stdout)
                    self.assertIn("[MCP servers](#claude-code-setup)", access_line)

    def check_launch_headlines(self, agent, markdown, locations):
        plain = next(formatted_scan(self.home, agent, self.project))
        anchor = "finding" if agent == "codex" else "claude-code-finding"
        label = "Finding" if agent == "codex" else "Claude Code finding"
        for name, (_, position, tool, _) in locations.items():
            title = f"{position} `{name}` can start {tool} without permission prompts."
            location = f"{position} `{name}`"
            link = re.search(rf"(?m)^(\d+)\. \[{re.escape(location)}\]\(#{anchor}-\1\)", markdown)
            self.assertIsNotNone(link, title)
            number = link[1]
            self.assertIn(f"### {label} {number}\n\n**{title}**", markdown)
            self.assertEqual(markdown.count(title), 1)
            plain_title = title.replace("`", "")
            self.assertIn(f"{number}. {position} {name}\n", plain)
            self.assertIn(f"{label} {number}\n\n{plain_title}", plain)
            self.assertEqual(plain.count(plain_title), 1)

    # Why: #1704
    def test_launch_credentials_link_reaches_the_finding_after_grouped_bash_approvals(self):
        settings = {"permissions": {"defaultMode": "default",
                                    "allow": ["Bash(git status)", "Bash(curl:*)", "Bash(make lint)"]},
                    "env": {"GH_TOKEN": "fixture-synthetic-value"}}
        (self.home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        (self.project / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION} -p hello\n", encoding="utf-8")
        markdown = self.scan_project("claude", "markdown")
        self.assertEqual(markdown.count("### Claude Code finding "), 4)
        self.assertIn("2 saved approvals.", markdown)
        self.check_credentials_link(markdown, claude=True)

    # Why: #1713
    def test_launch_credentials_link_skips_separate_startup_flags_in_markdown_and_saved_html(self):
        settings = {"permissions": {"defaultMode": "default",
                                    "allow": ["Bash(git status)", "Bash(curl:*)", "Bash(make lint)"]},
                    "env": {"GH_TOKEN": "fixture-synthetic-value"}}
        (self.home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        codex = 'approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n'
        (self.home / ".codex/config.toml").write_text(codex + '[shell_environment_policy]\ninherit = "none"\n', encoding="utf-8")
        (self.project / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION} -p hello\n", encoding="utf-8")
        flags = [CLAUDE_OPTION.encode(), b"--allow-dangerously-skip-permissions"]
        for count, live in ((0, None), (1, None), (2, None), (2, "bypassPermissions")):
            for agents in (["--agent", "claude"], []):
                with self.subTest(count=count, live=live, agents=agents), chdir(self.project), \
                        patch.dict(os.environ, {"HOME": str(self.home), "CLAUDECODE": "1"}, clear=True), \
                        patch("stay_safe.claude_startup.running_options", return_value=flags[:count]), \
                        patch("stay_safe.claude_startup.live_mode", return_value=live), \
                        patch("stay_safe.save.ROOT", self.root), redirect_stdout(StringIO()) as output:
                    self.assertEqual(main([*agents, "--format", "markdown", "--save"]), 0)
                    markdown = output.getvalue()
                    page = (self.root / "stay-safe-report.html").read_text(encoding="utf-8")
                    self.assertEqual("## Your setup" in markdown, not agents)
                    self.assertIn("2 saved approvals.", markdown)
                    self.assertEqual(markdown.count("## This session's start-up flags"), int(bool(count)))
                    if count:
                        self.assertIn(f"## This session's start-up flags ({count})", markdown)
                    number = 5 if live else 4
                    anchor = f"claude-code-finding-{number}"
                    with self.subTest(format="markdown"):
                        line, = [line for line in markdown.splitlines() if CONTEXT in line]
                        self.assertIn(f"[credentials](#{anchor})", line)
                        block = markdown.split(f"### Claude Code finding {number}\n")[1].split("\n##", 1)[0]
                        self.assertIn("`environment_credentials`", block)
                    with self.subTest(format="html"):
                        line, = [line for line in page.splitlines() if CONTEXT in line]
                        self.assertIn(f'<a href="#{anchor}">credentials</a>', line)
                        block = page.split(f'<h3 id="{anchor}">')[1].split("<h", 1)[0]
                        self.assertIn("<code>environment_credentials</code>", block)

    def check_credentials_link(self, markdown, *, claude=False):
        access_line, = [line for line in markdown.splitlines() if CONTEXT in line]
        anchor = "claude-code-finding" if claude else "finding"
        target = re.search(rf"\[credentials\]\(#{anchor}-(\d+)\)", access_line)
        self.assertIsNotNone(target, access_line)
        label = "Claude Code finding" if claude else "Finding"
        _, heading, body = markdown.partition(f"\n### {label} {target[1]}\n")
        self.assertTrue(heading, access_line)
        block = body.split("\n### ", 1)[0].split("\n## ", 1)[0]
        if claude:
            self.assertEqual(target[1], "4")
            self.assertIn("`environment_credentials`", block)
        self.assertRegex(block, r"\*Rule (?:\[)?`(?:" + "|".join(CREDENTIAL_RULES) + r")`")

    # Why: #1463
    def test_two_options_on_one_line_share_a_location_with_both_repairs(self):
        path = self.project / "Makefile"
        other = "--permission-mode=bypassPermissions"
        command = f"check:\n\tclaude {CLAUDE_OPTION} {other} -p {SOURCE_MARKER}\n"
        path.write_text(command, encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                findings = self.findings(agent)
                self.assertEqual(len(findings), 1)
                risk, = findings
                self.assertEqual(risk["entry"], "project-Makefile:launch-1")
                self.assertEqual(risk["related_entries"], ["project-Makefile:launch-2"])
                self.assertIn(f"Remove `{CLAUDE_OPTION}` and `{other}` and rescan.", risk["advice"])
                report = json.loads(self.scan_project(agent, "sarif"))["runs"][0]
                result, = [item for item in report["results"] if item["ruleId"] == RULE]
                self.assertEqual([location["fullyQualifiedName"]
                                  for location in result["locations"][0]["logicalLocations"]],
                                 [risk["entry"], *risk["related_entries"]])
                path.write_text(command.replace(CLAUDE_OPTION, ""), encoding="utf-8")
                remaining, = self.findings(agent)
                self.assertNotIn(CLAUDE_OPTION, remaining["advice"])
                self.assertIn(f"Remove `{other}`", remaining["advice"])
                path.write_text(command.replace(CLAUDE_OPTION, "").replace(other, ""), encoding="utf-8")
                self.assertEqual(self.findings(agent), [])
                path.write_text(command, encoding="utf-8")

    # Why: #1497
    def test_markdown_lists_each_launch_heading_once_and_groups_repairs(self):
        other = "--permission-mode=bypassPermissions"
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "first": f"claude {CLAUDE_OPTION} {other} -p example",
            "second": f"claude {CLAUDE_OPTION} -p example",
        }}), encoding="utf-8")
        markdown = self.scan_project("claude", "markdown")
        for position in (1, 2):
            self.assertEqual(markdown.count(f"Script {position} in `package.json` can start Claude Code without permission prompts."), 1)
        repair = f"Remove `{CLAUDE_OPTION}` and `{other}` and rescan."
        self.assertIn(repair, markdown)
        self.assertEqual(markdown.count("managed settings to turn off Claude Code's bypass mode."), 1)
        for output in ("json", "sarif"):
            self.assertIn(repair, self.scan_project("claude", output))

        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": {
            "defaultMode": "default", "disableBypassPermissionsMode": "disable",
        }}), encoding="utf-8")
        markdown = self.scan_project("claude", "markdown")
        for position in (1, 2):
            self.assertEqual(markdown.count(f"Script {position} in `package.json` requests Claude Code bypass mode."), 1)
        note = "Your user settings disable Claude Code bypass mode through"
        self.assertEqual(markdown.count(note), 1)
        self.assertRegex(markdown, r"See \[launch guidance\]\(#claude-code-finding-\d+\)")
        self.assertNotIn("managed settings to turn off Claude Code's bypass mode.", markdown)
        self.assertIn(repair, markdown)
        self.assertEqual(self.scan_project("claude", "json").count(note), 2)

    # Why: #1497
    def test_a_claude_launch_after_codex_links_to_the_launch_incident(self):
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "first": f"codex {CODEX_OPTION} exec example",
            "second": f"claude {CLAUDE_OPTION} -p example",
        }}), encoding="utf-8")
        for restricted in (False, True):
            with self.subTest(user_restriction=restricted):
                permissions = {"defaultMode": "default"}
                if restricted:
                    permissions["disableBypassPermissionsMode"] = "disable"
                (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}),
                                                                 encoding="utf-8")
                markdown = self.scan_project("claude", "markdown")
                incident_block, = [block for block in markdown.split("\n\n---\n\n")
                                   if f"[{INCIDENT}](" in block]
                first = re.search(r"### Claude Code finding (\d+)", incident_block)
                self.assertIsNotNone(first)
                self.assertIn(f"Remove `{CODEX_OPTION}`", incident_block)
                claude_block, = [block for block in markdown.split("\n\n---\n\n")
                                 if f"Remove `{CLAUDE_OPTION}`" in block]
                self.assertIn(f"[Shared incident](#claude-code-finding-{first[1]})", claude_block)
                self.assertEqual("managed settings to turn off Claude Code's bypass mode." in claude_block,
                                 not restricted)
                self.assertEqual("Your user settings disable Claude Code bypass mode" in claude_block, restricted)
