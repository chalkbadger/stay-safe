import json

from tests.support import ConfigCase, agent_home, run_home


RULE = "project_checks_off_launch"
CLAUDE_OPTION = "--dangerously-skip-permissions"
SOURCE_MARKER = "private-source-text"
CODEX_CONFIG = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'


class DirectAgentLaunchTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, codex=CODEX_CONFIG, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, agent, output, *args, cwd=None, status=0):
        result = run_home(self.home, "--agent", agent, "--format", output, *args, cwd=cwd or self.project)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn(SOURCE_MARKER, result.stdout)
        return result.stdout

    def findings(self, agent, *args, cwd=None, status=0):
        return [risk for risk in json.loads(self.scan(agent, "json", *args, cwd=cwd, status=status))["risks"]
                if risk["rule"] == RULE]

    # Why: #1351
    def test_direct_launches_show_location_and_repair_in_each_format(self):
        cases = (
            ("claude", "CLAUDE.md", "# Project\nRun `claude {option} -p " + SOURCE_MARKER + "`.", 2,
             "Claude Code", CLAUDE_OPTION),
            ("codex", "AGENTS.md", "Run `codex exec {option} " + SOURCE_MARKER + "`.", 1,
             "Codex", "--dangerously-bypass-approvals-and-sandbox"),
            ("claude", "AGENTS.md", "Run `claude {option} -p " + SOURCE_MARKER + "`.", 1,
             "Claude Code", "--permission-mode bypassPermissions"),
            ("codex", "package.json", json.dumps({"scripts": {SOURCE_MARKER:
                "gemini OPTION " + SOURCE_MARKER}}).replace("OPTION", "{option}"), None, "Gemini CLI", "--yolo"),
            ("claude", "Makefile", "check:\n\t@q chat {option} " + SOURCE_MARKER, 2, "Q CLI", "--trust-all-tools"),
        )
        for agent, name, template, line, tool, option in cases:
            with self.subTest(name=name, tool=tool):
                path = self.project / name
                path.write_text(template.replace("{option}", option), encoding="utf-8")
                self.addCleanup(path.unlink, missing_ok=True)
                findings = self.findings(agent)
                self.assertEqual(len(findings), 1, "The literal launch should give a finding")
                finding, = findings
                self.assertIn("monitor-1b7b58", finding["incidents"])
                self.assertIn(f"`{name}`", finding["explanation"])
                if line is not None:
                    self.assertIn(f"Line {line}", finding["explanation"])
                self.assertIn(tool, finding["explanation"])
                self.assertIn(f"Remove `{option}`", finding["advice"])
                if tool == "Claude Code":
                    self.assertIn('`permissions.disableBypassPermissionsMode` to `"disable"`', finding["advice"])
                    self.assertIn("Claude Code's bypass mode", finding["advice"])
                for output in ("markdown", "sarif"):
                    view = self.scan(agent, output)
                    self.assertIn(tool, view)
                    self.assertIn(name, view)
                    self.assertIn(option, view)
                    if tool == "Claude Code":
                        self.assertIn("permissions.disableBypassPermissionsMode", view)

                path.write_text(template.replace("{option}", ""), encoding="utf-8")
                self.assertEqual(self.findings(agent), [])
                path.unlink()

    # Why: #1351
    def test_ordinary_commands_and_unrelated_flag_mentions_give_no_finding(self):
        (self.project / "CLAUDE.md").write_text(
            "The `--yolo` option is prohibited.\nRun `claude -p 'mention --dangerously-skip-permissions'`.\n"
            "Run `gemini --yolo-disabled`.\nRun `echo claude --dangerously-skip-permissions`.\n", encoding="utf-8")
        (self.project / "package.json").write_text(json.dumps({
            "description": "gemini --yolo", "scripts": {"test": "node example.js", "notes": "echo gemini --yolo"}
        }), encoding="utf-8")
        (self.project / "Makefile").write_text(
            "# q chat --trust-all-tools\nSAMPLE = q chat --trust-all-tools\ncheck:\n\tq chat --help\n",
            encoding="utf-8")
        self.assertEqual(self.findings("claude"), [])

    # Why: #1351
    def test_package_script_in_repository_root_is_checked_from_subfolder(self):
        (self.project / ".git").mkdir()
        nested = self.project / "nested"
        nested.mkdir()
        (nested / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION}", encoding="utf-8")
        (self.project / "package.json").write_text(
            json.dumps({"scripts": {"test": "gemini --yolo"}}), encoding="utf-8")
        findings = self.findings("codex", cwd=nested)
        self.assertEqual(len(findings), 1, "The root script should give a finding")
        finding, = findings
        self.assertIn("`../package.json`", finding["explanation"])

    # Why: #1351
    def test_unreadable_project_inputs_have_gaps_without_parser_details(self):
        (self.project / "package.json").write_text("{" + SOURCE_MARKER, encoding="utf-8")
        (self.project / "Makefile").write_bytes(b"x" * (1024 * 1024 + 1))
        markdown = self.scan("codex", "markdown", status=2)
        self.assertRegex(markdown, r"Not checked:.*package.json")
        self.assertRegex(markdown, r"Not checked:.*Makefile")
        self.assertEqual(self.findings("codex", status=2), [])
