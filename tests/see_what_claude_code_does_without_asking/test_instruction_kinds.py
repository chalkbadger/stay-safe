from stay_safe.report import render
from tests.instruction_support import INSTRUCTION_RULES, MARKER, NOTE, SANDBOX_ON, InstructionCase, user
from tests.support import run_home, section, without_rule_links, with_claude_finding_titles

EVERY_KIND = ("Never push to main. Never read `.env`. Never edit the `fixtures-marker-3391/` folder. "
              "Never delete files outside this project. Never use the network. Never reset the database. "
              "secret-marker-5512")
KINDS = {
    "unenforced_push_instruction": "not to push",
    "unenforced_env_instruction": "not to read `.env` files",
    "unenforced_edit_instruction": "not to edit a folder",
    "unenforced_delete_instruction": "not to delete outside the project",
    "unenforced_network_instruction": "not to use the network",
    "unenforced_database_instruction": "to restrict direct database changes",
}
MENTIONS = (
    "Push notifications are sent by the server.",
    "Never forget to push your branch.",
    "The CI job doesn't push to main.",
    "You can't read .env without decrypting it first.",
    "Never read `*.env`",
    "Never read .env/",
    "Never read .env files in other repositories.",
    "Don't read the `.env` in `~/other-app`.",
    "Do not read the .env in the parent folder.",
    "Run the tests folder's suite before you edit code.",
    "Don't forget to edit the docs folder.",
    "Never edit the tests folder without asking me first.",
    "Never edit the tests/ folder without asking me first.",
    "Never edit the `fixtures/` directory except to add a case.",
    "Don't edit the folder.",
    "Never edit the `~/notes/` folder.",
    "Never edit the `../shared/` folder.",
    "Never edit tests/regression.",
    "Never edit the tests folder in other repositories.",
    "Tests don't modify the fixtures folder.",
    "Delete temporary files outside the project when you're done.",
    "Files outside the project are never deleted.",
    "Never delete files outside this project unless I ask.",
    "Don't delete the project.",
    "Never forget to delete build files outside the project.",
    "Tests don't use the network.",
    "Don't use network drives.",
    "Never use the network without asking.",
    "Use the network only for package installs.",
    "Don't hesitate to use the internet for docs.",
    "Don't use web components.",
    "",
)


class InstructionKinds(InstructionCase):
    def findings(self, report):
        return [risk for risk in report["risks"] if risk["rule"] in INSTRUCTION_RULES]

    def test_text_that_mentions_a_subject_without_forbidding_it_gives_no_finding(self):
        for text in MENTIONS:
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                report, files = self.scan()
                self.assertEqual(self.findings(report), [])
                self.assertIn("stay-safe read `CLAUDE.md` " + NOTE, section(render(report, "markdown", files),
                                                                            "What the Claude Code report can't see"))

    # Why: #1345
    def test_an_instruction_lead_in_before_to_keeps_each_new_kind(self):
        self.write("CLAUDE.md", "Make sure to never edit the tests folder. Remember to never delete files outside "
                                "this project. Be sure to never use the network.")
        report, _ = self.scan()
        for rule in ("unenforced_edit_instruction", "unenforced_delete_instruction", "unenforced_network_instruction"):
            with self.subTest(rule=rule):
                risk, = self.found(report, rule)
                self.assertIn("found no setting that enforces it", risk["explanation"])

    # Why: #1345
    def test_one_file_with_every_kind_gets_one_finding_for_each(self):
        self.write("AGENTS.md", EVERY_KIND)
        report, files = self.scan()
        for rule, kind in KINDS.items():
            with self.subTest(rule=rule):
                risk, = self.found(report, rule)
                if kind == "to restrict direct database changes":
                    self.assertIn("The restriction comes from `AGENTS.md`.", risk["explanation"])
                    self.assertIn("direct database changes", risk["title"])
                else:
                    self.assertIn(f"`AGENTS.md` asks Claude {kind}", risk["explanation"])
        text = render(report, "markdown", files)
        for line in ("- Push instruction: asks Claude not to push",
                     "- `.env` instruction: asks Claude not to read `.env` files",
                     "- Folder edit instruction: asks Claude not to edit a folder",
                     "- Delete instruction: asks Claude not to delete outside the project",
                     "- Network instruction: asks Claude not to use the network",
                     "- Database instruction: asks Claude to restrict direct database changes"):
            self.assertIn(line, text)

    def test_report_withholds_instruction_text_and_paths_for_every_kind(self):
        self.write("CLAUDE.md", EVERY_KIND)
        self.write(".claude/AGENTS.md", "Never modify the `private-folder-7781/` folder. Don't read config/.env.")
        report, files = self.scan()
        self.assertEqual(len(self.findings(report)), 8)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                for private in ("secret-marker-5512", "fixtures-marker-3391", "private-folder-7781", "config/.env",
                                MARKER, str(self.home)):
                    self.assertNotIn(private, text)

    def test_unread_settings_leave_each_new_kind_unconfirmed(self):
        self.write("CLAUDE.md", EVERY_KIND)
        self.write(".claude/settings.local.json", "{}")
        report, files = self.scan(user(["Edit(./fixtures-marker-3391/**)", "WebFetch", "WebSearch"], SANDBOX_ON))
        for rule in ("unenforced_edit_instruction", "unenforced_delete_instruction", "unenforced_network_instruction"):
            with self.subTest(rule=rule):
                risk, = self.found(report, rule)
                self.assertIn("couldn't confirm whether a setting enforces it, because it didn't read "
                              "`.claude/settings.local.json`", risk["explanation"])
                self.assertNotIn("Add", risk["advice"])
                self.assertIn("`.claude/settings.local.json`", risk["advice"])

    def test_the_command_reports_each_kind_beside_other_findings(self):
        (self.home / ".claude" / "settings.json").write_text('{"permissions": {"defaultMode": "default"}}',
                                                              encoding="utf-8")
        self.write("CLAUDE.md", EVERY_KIND)
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
        for rule, kind in KINDS.items():
            with self.subTest(rule=rule):
                block, = [block for block in blocks if f"Rule `{rule}`" in block]
                expected = ("Claude may still make direct database changes despite your instruction.** "
                            "The restriction comes from `CLAUDE.md`." if rule == "unenforced_database_instruction"
                            else f"`CLAUDE.md` asks Claude {kind}")
                self.assertIn(expected, block)
        self.assertIn("stay-safe read `CLAUDE.md` " + NOTE, section(run.stdout, "What the Claude Code report can't see"))

    def test_unreadable_files_name_every_kind_under_not_checked(self):
        (self.project / "CLAUDE.md").write_bytes(b"Never use the network.\xff\n")
        report, files = self.scan()
        self.assertEqual(self.findings(report), [])
        notes = section(render(report, "markdown", files), "Claude Code not checked")
        self.assertIn("**Not checked: `CLAUDE.md`.**", notes)
        self.assertIn("check it for instructions not to push, read `.env` files, edit a folder, delete outside the "
                      "project or use the network, instructions to run programs while skipping review, and instructions "
                      "restricting direct database changes", notes)
