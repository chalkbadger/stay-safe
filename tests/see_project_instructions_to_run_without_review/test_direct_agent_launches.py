from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


class DirectAgentLaunchTests(DirectLaunchCase):
    # Why: #1351
    def test_direct_launches_show_location_and_repair_in_each_format(self):
        cases = (
            ("claude", "CLAUDE.md", "# Project\nRun `claude {option} -p " + SOURCE_MARKER + "`.", "Line 2",
             "Claude Code", CLAUDE_OPTION),
            ("codex", "AGENTS.md", "```sh\ncodex exec {option} " + SOURCE_MARKER + "\n```", "Line 2",
             "Codex", "--dangerously-bypass-approvals-and-sandbox"),
            ("claude", "AGENTS.md", "Run `claude {option} -p " + SOURCE_MARKER + "`.", "Line 1",
             "Claude Code", "--permission-mode bypassPermissions"),
            ("claude", "AGENTS.md", "Run `claude {option} -p " + SOURCE_MARKER + "`.", "Line 1",
             "Claude Code", "--permission-mode=bypassPermissions"),
        )
        for agent, name, template, position, tool, option in cases:
            with self.subTest(name=name, option=option):
                self.check_launch(agent, name, template, position, tool, option)

    # Why: #1485
    def test_prose_before_direct_inline_launch_preserves_location_and_repair(self):
        for lead in ("Run this command:", "Start the reviewer with", "Run `npm test`, then", "Run it via"):
            for agent in ("claude", "codex"):
                with self.subTest(lead=lead, agent=agent):
                    self.check_launch(agent, "AGENTS.md", f"# Project\n{lead} `claude {{option}}`.\n",
                                      "Line 2", "Claude Code", CLAUDE_OPTION)

    # Why: #1351
    def test_instruction_mentions_and_ordinary_launches_do_not_give_findings(self):
        (self.project / "CLAUDE.md").write_text(
            "The `--yolo` option is prohibited.\nRun `claude -p 'mention --dangerously-skip-permissions'`.\n"
            "Run `gemini --yolo-disabled`.\nRun `echo claude --dangerously-skip-permissions`.\n"
            "Do not run `claude --dangerously-skip-permissions`.\n", encoding="utf-8")
        self.assertEqual(self.findings("claude"), [])
