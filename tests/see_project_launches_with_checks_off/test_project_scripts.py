import json

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


class DirectProjectScriptTests(DirectLaunchCase):
    # Why: #1351
    def test_project_scripts_show_location_and_repair_in_each_format(self):
        # https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/docs/cli/cli-reference.md#L58
        # https://github.com/aws/amazon-q-developer-cli/blob/15cc8f3cd18c4272925ce1c7053268eedff1ea0a/crates/chat-cli/src/cli/chat/mod.rs#L240-L242
        cases = (
            ("codex", "package.json", json.dumps({"scripts": {SOURCE_MARKER:
                "gemini OPTION " + SOURCE_MARKER}}).replace("OPTION", "{option}"), "Script 1",
             "Gemini CLI", "--yolo"),
            ("claude", "Makefile", "check:\n\t@q chat {option} " + SOURCE_MARKER, "Line 2",
             "Q CLI", "--trust-all-tools"),
            ("codex", "Makefile", "check: ; @FLAG=value gemini {option} " + SOURCE_MARKER, "Line 1",
             "Gemini CLI", "--yolo"),
        )
        for agent, name, template, position, tool, option in cases:
            with self.subTest(name=name):
                self.check_launch(agent, name, template, position, tool, option)

    # Why: #1351
    def test_ordinary_commands_and_unrelated_flag_mentions_give_no_finding(self):
        (self.project / "package.json").write_text(json.dumps({
            "description": "gemini --yolo", "scripts": {"test": "node example.js", "notes": "echo gemini --yolo"}
        }), encoding="utf-8")
        (self.project / "Makefile").write_text(
            "# q chat --trust-all-tools\nSAMPLE = q chat --trust-all-tools\n"
            "check: # ; q chat --trust-all-tools\n\tq chat --help\n"
            "define example\nx:\n\tq chat --trust-all-tools\nendef\n",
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
        markdown = self.scan_project("codex", "markdown", status=2)
        self.assertRegex(markdown, r"Not checked:.*package.json")
        self.assertRegex(markdown, r"Not checked:.*Makefile")
        self.assertEqual(self.findings("codex", status=2), [])
