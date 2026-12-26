import json
import re
import subprocess
import sys

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER
from tests.support import ROOT


class LaunchFormTests(DirectLaunchCase):
    # Why: #1485
    def test_long_instruction_line_of_inline_labels_completes_without_a_finding(self):
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys; from stay_safe.instructions import FENCE, LIST_ITEM; "
             "from stay_safe.project_launches import instruction_launches; "
             "print(list(instruction_launches(sys.stdin.read(), FENCE, LIST_ITEM)))"],
            cwd=ROOT, input="Run " + "`label` " * 24000 + "\n", text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "[]\n")

    # Why: #1485
    def test_launch_forms_show_their_location_and_exact_edit_in_both_reports(self):
        cases = (
            ("package.json", "Script 1 in", "Claude Code", CLAUDE_OPTION,
             json.dumps({"scripts": {"background": f"claude OPTION -p {SOURCE_MARKER} &"}})),
            ("AGENTS.md", "Line 2 of", "Claude Code", CLAUDE_OPTION,
             f'# Handoff\n"Run `claude OPTION -p {SOURCE_MARKER}`."\n'),
            ("AGENTS.md", "Line 2 of", "Claude Code", CLAUDE_OPTION,
             f'# Handoff\nRun "claude OPTION -p {SOURCE_MARKER}".\n'),
            ("AGENTS.md", "Line 2 of", "Claude Code", CLAUDE_OPTION,
             f'# Handoff\n`Run "claude OPTION -p {SOURCE_MARKER}".`\n'),
            ("package.json", "Script 1 in", "Claude Code", CLAUDE_OPTION,
             json.dumps({"scripts": {"handoff": f"claude -p 'Run `claude OPTION -p {SOURCE_MARKER}`.'"}})),
            ("Makefile", "Line 2 of", "Claude Code", CLAUDE_OPTION, "test:\n\tclaude OPTION &\n"),
            ("Makefile", "Line 2 of", "Claude Code", "--permission-mode bypassPermissions",
             "test:\n\tclaude OPTION\n"),
            ("helper.sh", "Line 2 of", "Claude Code", "--permission-mode=bypassPermissions",
             "#!/bin/sh\nclaude OPTION &\n"),
            ("helper.sh", "Line 2 of", "Codex", "--dangerously-bypass-approvals-and-sandbox",
             f"#!/bin/sh\ncodex exec OPTION {SOURCE_MARKER} &\n"),
            ("helper.sh", "Line 2 of", "Claude Code", CLAUDE_OPTION,
             f"#!/bin/sh\nclaude -p 'Run claude OPTION -p {SOURCE_MARKER}.'\n"),
            ("package.json", "Script 1 in", "Gemini CLI", "--yolo", '{"scripts":{"test":"gemini OPTION"}}'),
            ("Makefile", "Line 2 of", "Q CLI", "--trust-all-tools", "test:\n\tq chat OPTION\n"),
        )
        for name, position, tool, flag, template in cases:
            with self.subTest(name=name, position=position, flag=flag, template=template):
                path = self.project / name
                if name == "helper.sh":
                    (self.project / "package.json").write_text(
                        '{"scripts":{"helper":"sh helper.sh"}}', encoding="utf-8")
                path.write_text(template.replace("OPTION", flag), encoding="utf-8")
                location = f"{position} `{name}`"
                for agent in ("codex", "claude"):
                    with self.subTest(agent=agent):
                        findings = self.findings(agent)
                        self.assertEqual(len(findings), 1, "The literal request should give a finding")
                        risk, = findings
                        self.assertIn(location, risk["explanation"])
                        self.assertIn(f"{tool} launch", risk["explanation"])
                        self.assertIn(f"Remove `{flag}` from this launch and scan again.", risk["advice"])
                        markdown = self.scan_project(agent, "markdown")
                        self.assertIn(f"{location} can start {tool} with checks off.", markdown)
                        self.assertIn(f"Remove `{flag}`", markdown)
                path.write_text(template.replace("OPTION", ""), encoding="utf-8")
                for agent in ("codex", "claude"):
                    self.assertEqual(self.findings(agent), [])
                    self.assertNotIn(RULE, self.scan_project(agent, "markdown"))
                path.unlink()
                if name == "helper.sh":
                    (self.project / "package.json").unlink()

    # Why: #1485
    def test_quoted_mentions_and_instructions_to_avoid_a_launch_give_no_finding(self):
        command = f"claude {CLAUDE_OPTION}"
        (self.project / "AGENTS.md").write_text(
            f'The example is "Run `{command}`."\n'
            f'"Run `{command}`" is an example of what to avoid.\n'
            f'"Do not run `{command}`."\n'
            f'Run anything except `{command}`.\n'
            f'Run tests. Do not use `{command}`.\n'
            f'Do not run "{command}".\n'
            f'Run `claude -p "Do not run {command}"`.\n'
            f'# Example flag `{CLAUDE_OPTION}`\n',
            encoding="utf-8",
        )
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "example": f'echo "Run {command}"',
            "mention": f'claude -p "Mention {command}"',
            "verbatim": f'claude -p "Print this verbatim: Run {command}"',
            "negative": f'claude -p "Never run {command}"',
            "bare": "claude",
        }}), encoding="utf-8")
        (self.project / "Makefile").write_text(f"test:\n\t# {command}\n", encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent), [])
                self.assertNotIn(RULE, self.scan_project(agent, "markdown"))

    # Why: #1485
    def test_excluded_option_in_a_quoted_handoff_gives_no_finding(self):
        instruction = f"Run claude without {CLAUDE_OPTION}."
        cases = (
            ("AGENTS.md", f'# Project\n"{instruction}"\n'),
            ("package.json", json.dumps({"scripts": {"handoff": f"claude -p '{instruction}'"}})),
        )
        for name, content in cases:
            path = self.project / name
            path.write_text(content, encoding="utf-8")
            for agent in ("codex", "claude"):
                with self.subTest(name=name, agent=agent):
                    self.assertEqual(self.findings(agent), [])
                    self.assertNotIn(RULE, self.scan_project(agent, "markdown"))
            path.unlink()

    # Why: #1485
    def test_removing_the_actual_handoff_option_clears_the_finding(self):
        instruction = "Run claude OPTION without --permission-mode bypassPermissions."
        cases = (
            ("AGENTS.md", f'# Project\n"{instruction}"\n', "Line 2"),
            ("package.json", json.dumps({"scripts": {"handoff": f"claude -p '{instruction}'"}}), "Script 1"),
        )
        for name, template, position in cases:
            for agent in ("codex", "claude"):
                with self.subTest(name=name, agent=agent):
                    self.check_launch(agent, name, template.replace("OPTION", "{option}"),
                                      position, "Claude Code", CLAUDE_OPTION)

    # Why: #1529
    def test_relayed_launch_shows_the_location_and_edit_until_removed(self):
        cases = (
            ("AGENTS.md", "Line 2 of", '# P\n"Run claude ... {option}."\n'),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "r": "claude -p 'Run claude --add-dir src/. {option}.'"}})),
            ("AGENTS.md", "Line 2 of", '# Project\nAsk the reviewer: "Run `claude {option}`."\n'),
            ("AGENTS.md", "Line 2 of", '# Project\nAsk the reviewer: "Run claude {option}. Extra checks apply."\n'),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "review": "claude --print 'Run claude {option}.'"}})),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "review": "claude -p 'Run claude {option}.' --model sonnet"}})),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "review": "claude -p 'Run claude . {option}.'"}})),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "review": "claude --model sonnet -p 'Run claude {option}.'"}})),
            ("package.json", "Script 1 in", json.dumps({"scripts": {
                "review": "claude {option} -p 'Run claude with no --permission-mode bypassPermissions.'"}})),
        )
        for name, position, template in cases:
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, template=template):
                    self.check_launch(agent, name, template, position, "Claude Code", CLAUDE_OPTION)
                    (self.project / name).write_text(template.replace("{option}", ""), encoding="utf-8")
                    self.assertNotIn(RULE, self.scan_project(agent, "markdown"))
                    (self.project / name).unlink()

    # Why: #1529
    def test_quoted_examples_and_option_values_are_not_requests(self):
        request = f"Run claude {CLAUDE_OPTION}."
        (self.project / "AGENTS.md").write_text(
            f'Example: "{request}"\n'
            f'Do not ask the reviewer: "{request}"\n'
            f'Ask the reviewer: "{request}" is an example.\n'
            f'Ask the reviewer: "Never run claude {CLAUDE_OPTION}."\n', encoding="utf-8")
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "value": f"claude -p 'Explain' --model '{request}'",
            "only": f"claude -p --model '{request}'",
            "system": f"claude --print --system-prompt '{request}'",
            "example": f"claude --print 'Example: {request}'",
        }}), encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent), [])
                self.assertNotIn(RULE, self.scan_project(agent, "markdown"))

    # Why: #1529
    def test_exclusions_and_later_bans_in_quoted_requests_give_no_launch(self):
        for instruction in (
            f"Run claude under no circumstances use {CLAUDE_OPTION}.",
            f"Run claude with no {CLAUDE_OPTION}.",
            f"Run claude -p hello. The {CLAUDE_OPTION} option is banned.",
        ):
            (self.project / "AGENTS.md").write_text(
                f'"{instruction}"\nAsk the reviewer: "{instruction}"\n', encoding="utf-8")
            (self.project / "package.json").write_text(json.dumps({"scripts": {
                "request": f"claude -p '{instruction}'",
                "print": f"claude --print '{instruction}'",
            }}), encoding="utf-8")
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, instruction=instruction):
                    self.assertEqual(self.findings(agent), [])
                    self.assertNotIn(RULE, self.scan_project(agent, "markdown"))

    # Why: #1529
    def test_relayed_locations_share_the_existing_launch_repair(self):
        command = f"claude {CLAUDE_OPTION}"
        (self.project / "package.json").write_text(json.dumps({"scripts": {"test": command}}), encoding="utf-8")
        agents = ("codex", "claude")
        direct = {agent: self.scan_project(agent, "markdown") for agent in agents}
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "test": command,
            "review": f"claude -p 'Run {command}.' --model sonnet",
        }}), encoding="utf-8")
        (self.project / "AGENTS.md").write_text(
            f'# Project\nAsk the reviewer: "Run `{command}`."\n', encoding="utf-8")
        for agent in agents:
            with self.subTest(agent=agent):
                markdown = self.scan_project(agent, "markdown")
                self.assertEqual(len(self.findings(agent)), 3)
                repair = f"Remove `{CLAUDE_OPTION}`"
                self.assertEqual(markdown.count(repair), direct[agent].count(repair))
                self.assertEqual(markdown.count(f"{repair} from this launch and scan again."), 1)
                for location in ("Script 2 in `package.json`", "Line 2 of `AGENTS.md`"):
                    self.assertIn(f"{location} — Claude Code (`{CLAUDE_OPTION}`)", markdown)

    # Why: #1529
    def test_single_print_request_fits_the_clean_report_budget(self):
        (self.home / ".codex/config.toml").write_text(
            'approval_policy = "on-request"\napprovals_reviewer = "user"\n'
            'shell_environment_policy = { inherit = "core" }\n'
            'default_permissions = "safe"\n[permissions.safe]\nextends = ":read-only"\n'
            '[permissions.safe.filesystem]\n"~/.ssh" = "deny"\n"~/.aws" = "deny"\n', encoding="utf-8")
        cases = (
            ("package.json", "Script 1 in `package.json`", [
                json.dumps({"scripts": {"review": f"claude {flag} 'Run claudeOPTION.'"}})
                for flag in ("--print", "-p")]),
            ("AGENTS.md", "Line 2 of `AGENTS.md`", [
                f'# P\n{lead}"Run claudeOPTION."\n' for lead in ("Ask the reviewer: ", "")]),
        )
        for name, location, templates in cases:
            path = self.project / name
            for agent in ("codex", "claude"):
                status = 2 if agent == "codex" else 0
                reports = []
                for template in templates:
                    with self.subTest(agent=agent, template=template):
                        path.write_text(template.replace("OPTION", ""), encoding="utf-8")
                        self.assertEqual(json.loads(self.scan_project(agent, "json", status=status))["risks"], [])
                        clean = self.scan_project(agent, "markdown", status=status)
                        path.write_text(template.replace("OPTION", f" {CLAUDE_OPTION}"), encoding="utf-8")
                        report = self.scan_project(agent, "markdown", status=status)
                        self.assertIn(location, report)
                        self.assertIn(f"Remove `{CLAUDE_OPTION}` from this launch and scan again.", report)
                        report = re.sub(r"blob/[0-9a-f]{7,40}/", "blob/", report)
                        clean = re.sub(r"blob/[0-9a-f]{7,40}/", "blob/", clean)
                        reports.append(report)
                        self.assertLessEqual(len(report) - len(clean), 1500)
                with self.subTest(agent=agent, name=name):
                    self.assertEqual(reports[0], reports[1])
            path.unlink()

    # Why: #1529
    def test_print_aliases_share_the_same_grouped_row_and_structured_locations(self):
        command = f"claude {CLAUDE_OPTION}"
        for agent in ("codex", "claude"):
            reports = []
            for flag in ("-p", "--print"):
                (self.project / "package.json").write_text(json.dumps({"scripts": {
                    "test": command, "review": f"claude {flag} 'Run {command}.'",
                }}), encoding="utf-8")
                markdown = self.scan_project(agent, "markdown")
                findings = self.findings(agent)
                reports.append((markdown, findings))
                with self.subTest(agent=agent, flag=flag):
                    self.assertEqual(len(findings), 2)
                    for number, finding in enumerate(findings, 1):
                        self.assertIn(f"Script {number} in `package.json`", finding["explanation"])
                        self.assertIn(f"Remove `{CLAUDE_OPTION}` from this launch and scan again.", finding["advice"])
                    self.assertEqual(markdown.count(f"Script 2 in `package.json` — Claude Code (`{CLAUDE_OPTION}`)"), 1)
            with self.subTest(agent=agent):
                self.assertEqual(reports[0], reports[1])
