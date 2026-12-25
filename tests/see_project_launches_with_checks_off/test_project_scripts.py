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
    def test_continued_recipe_preserves_its_starting_line_and_reports_an_incomplete_recipe(self):
        makefile = self.project / "Makefile"
        continued = "\\\n"
        makefile.write_text("check:\n\tclaude " + continued
                            + f"\t  {CLAUDE_OPTION} " + continued
                            + f"\t  -p {SOURCE_MARKER}\n", encoding="utf-8")
        findings = self.findings("claude")
        self.assertEqual(len(findings), 1)
        self.assertIn("Line 2 of `Makefile`", findings[0]["explanation"])
        self.assertIn(f"Remove `{CLAUDE_OPTION}`", findings[0]["advice"])

        makefile.write_text("check:\n\tclaude " + continued, encoding="utf-8")
        markdown = self.scan_project("claude", "markdown", status=2)
        self.assertRegex(markdown, r"Makefile.*[Rr]ecipe on line 2")

        makefile.write_text(f".RECIPEPREFIX = >\ncheck:\n>claude {CLAUDE_OPTION}\n", encoding="utf-8")
        markdown = self.scan_project("claude", "markdown", status=2)
        self.assertRegex(markdown, r"Makefile.*[Rr]ecipes from line 1")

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
        (self.project / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        nested = self.project / "nested"
        nested.mkdir()
        (nested / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION}", encoding="utf-8")
        (self.project / "package.json").write_text(
            json.dumps({"scripts": {"test": "gemini --yolo"}}), encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                findings = self.findings(agent, cwd=nested)
                self.assertEqual(len(findings), 1, "The root script should give a finding")
                finding, = findings
                self.assertIn("`../package.json`", finding["explanation"])
                if agent == "claude":
                    markdown = self.scan_project(agent, "markdown", cwd=nested)
                    self.assertRegex(markdown, r"· project file `project-package\.json:launch-1`")
                    self.assertNotIn("Settings file `project-package.json`", markdown)

    # Why: #1351
    def test_unreadable_project_inputs_have_gaps_without_parser_details(self):
        (self.project / "package.json").write_text("{" + SOURCE_MARKER, encoding="utf-8")
        (self.project / "Makefile").write_bytes(b"x" * (1024 * 1024 + 1))
        markdown = self.scan_project("codex", "markdown", status=2)
        self.assertRegex(markdown, r"Not checked:.*package.json")
        self.assertRegex(markdown, r"Not checked:.*Makefile")
        self.assertEqual(self.findings("codex", status=2), [])
