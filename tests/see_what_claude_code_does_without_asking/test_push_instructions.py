from codecs import BOM_UTF16_BE, BOM_UTF16_LE
import json
import os
import re
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render
from tests.instruction_support import NOTE
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links, with_claude_finding_titles

RULE = "unenforced_push_instruction"
DEFAULT = {"permissions": {"defaultMode": "default"}}
ASK = "`Bash(git push *)`"
FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
FORCE = "Never force-push to a shared branch; secret-marker-7731."
COVERING = ("Bash", "Bash(*)", "Bash(git push *)", "Bash(git push:*)", "Bash(git push*)", "Bash(git *)", "Bash(git:*)")
NARROW = ("Bash(git push origin main)", "Bash(git push --force *)", "Bash(git -C * push *)", "Read(AGENTS.md)")
PUSHING = (
    "Never push to main.",
    "Do not run `git push`.",
    "Don't commit or push without asking me.",
    "Always ask before pushing.",
    "Ask the user before you push to the remote.",
    "- **NEVER PUSH.**",
    "You must not push\nyour changes to origin.",
    "We shouldn’t push directly to main.",
)
FORCE_PUSHING = (
    FORCE,
    "No force pushes.",
    "- Never `git push --force`.",
    "Do not use `git push -f` on main.",
    "Don't force push.",
)
OTHER_TEXT = (
    "Push notifications are sent by the server.",
    "Don't use push notifications.",
    "Run `git push` when the tests pass.",
    "Never commit secrets. Push your branch when you are done.",
    "Never forget to push your branch.",
    "Don't hesitate to push your branch.",
    "Don't ask before pushing.",
    "Never edit tests/regression. Keep the README short.",
    "",
    "Never commit secrets, and always push to a branch.",
    "Never delete files, then push to origin.",
    "Do not merge pull requests, but push your branch when done.",
    "Don't be afraid to push changes often.",
    "Don't wait to push your work.",
)
SCOPE = "What the Claude Code report can't see"
NOT_CHECKED = "Claude Code not checked"
UTF16_REPORT = "https://github.com/anthropics/claude-code/issues/120346"
UTF16_ADVICE = (f"Claude Code may miss instructions in UTF-16 files [according to this report]({UTF16_REPORT}), "
                "so save this file as UTF-8.")


class PushInstructions(ConfigCase):
    def scan(self, user=DEFAULT, project=None):
        home = self.root / "home"
        (home / ".claude").mkdir(parents=True, exist_ok=True)
        (home / ".claude" / "settings.json").write_text(json.dumps(user), encoding="utf-8")
        if project is not None:
            self.write(".claude/settings.json", json.dumps(project))
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR")}
        with patch.dict(os.environ, {**environment, "HOME": str(home)}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        return report, files

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def found(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def remove(self, *names):
        for name in names:
            (self.root / name).unlink()

    # Why: #487
    def test_a_scan_from_home_keeps_the_existing_push_finding(self):
        self.scan()
        home = self.root / "home"
        (home / ".claude" / "CLAUDE.md").write_text("Never git push.\n", encoding="utf-8")
        run = run_home(home, "--agent", "claude", cwd=home)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        finding = section(with_claude_finding_titles(run.stdout), "Claude Code findings")
        self.assertIn("`.claude/CLAUDE.md` asks Claude not to push", finding)
        self.assertIn("Instruction file `.claude/CLAUDE.md`", section(run.stdout, "Claude Code setup"))

    # Why: #622, #1345
    def test_finding_names_the_file_the_kind_and_the_ask_rule_in_every_format(self):
        self.write("AGENTS.md", "# Rules\n\n" + FORCE + "\n")
        report, files = self.scan()
        risk, = self.found(report)
        self.assertIn("`AGENTS.md`", risk["explanation"])
        self.assertIn("not to force-push", risk["explanation"])
        self.assertIn("Stay-safe found no setting that enforces it", risk["explanation"])
        self.assertIn(ASK, risk["advice"])
        self.assertIn("`permissions.ask`", risk["advice"])
        self.assertIn("as written", risk["advice"])
        self.assertEqual(risk["incidents"], ["I67"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertIn("AGENTS.md", text)
                self.assertIn("force-push", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("Bash(git push *)", text)
                    self.assertIn("I67", text)
                if output in ("markdown", "plain", "html"):
                    footer = re.sub(r"<[^>]+>|`", "", text)
                    self.assertIn("instruction file instructions-1:push", footer)
                    self.assertNotIn("setting instructions-1", footer)
                    self.assertIn("applies when Claude Code loads this file", text)
                    self.assertIn("context, not enforced rules", text)

    # Why: #622
    def test_the_command_reports_it_beside_other_findings(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT))
        self.write("AGENTS.md", FORCE)
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("`AGENTS.md`", "not to force-push", "Bash(git push *)", "permissions.ask", "I67",
                      "applies when Claude Code loads this file"):
            self.assertIn(words, block)
        self.assertIn("stay-safe read `AGENTS.md` " + NOTE, section(run.stdout, SCOPE))
        self.assertNotIn(NOTE, section(run.stdout, NOT_CHECKED))
        self.write("AGENTS.md", "Never commit secrets. Always push to a branch.")
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("stay-safe read `AGENTS.md` " + NOTE, section(run.stdout, SCOPE))
        self.write("AGENTS.md", FORCE)
        home_settings = home / ".claude" / "settings.json"
        home_settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "ask": ["Bash(git push *)"]}}),
                                 encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(self.found(json.loads(run.stdout)), [])

    # Why: #622
    def test_each_project_instruction_file_is_read(self):
        for name in FILES:
            with self.subTest(name=name):
                self.write(name, FORCE)
                risk, = self.found(self.scan()[0])
                self.assertIn(f"`{name}`", risk["explanation"])
                self.assertIn(ASK, risk["advice"])
                self.remove(name)
        for name in FILES:
            self.write(name, "Never push to main.")
        report = self.scan()[0]
        self.assertEqual(sorted(risk["explanation"].split("`")[1] for risk in self.found(report)), sorted(FILES))

    # Why: #622
    def test_a_covering_ask_or_deny_rule_clears_the_finding(self):
        self.write("AGENTS.md", FORCE)
        self.assertEqual(len(self.found(self.scan()[0])), 1)
        for key in ("ask", "deny"):
            for rule in COVERING:
                for user, project in (({**DEFAULT, "permissions": {key: [rule]}}, None),
                                      (DEFAULT, {"permissions": {key: [rule]}})):
                    with self.subTest(key=key, rule=rule, project=project is not None):
                        self.assertEqual(self.found(self.scan(user, project)[0]), [])
                        if project is not None:
                            self.remove(".claude/settings.json")

    # Why: #622
    def test_narrow_rules_and_allow_rules_leave_the_finding(self):
        self.write("CLAUDE.md", "Never push to main.")
        for key in ("ask", "deny"):
            for rule in NARROW:
                with self.subTest(key=key, rule=rule):
                    risk, = self.found(self.scan({"permissions": {key: [rule]}})[0])
                    self.assertIn(ASK, risk["advice"])
        risk, = self.found(self.scan({"permissions": {"allow": ["Bash(git push *)"]}})[0])
        self.assertIn(ASK, risk["advice"])

    def test_a_trailing_star_without_a_space_clears_the_finding_and_the_push_advice(self):
        self.write("AGENTS.md", FORCE)
        for key in ("ask", "deny"):
            with self.subTest(key=key, rule="Bash(git push*)"):
                report = self.scan({"permissions": {"defaultMode": "auto", key: ["Bash(git push*)"]}})[0]
                self.assertEqual(self.found(report), [])
                warning, = [risk for risk in report["risks"] if risk["rule"] == "auto_mode_pushes"]
                self.assertNotIn(ASK, warning["advice"])
            with self.subTest(key=key, rule="Bash(git pushx*)"):
                report = self.scan({"permissions": {"defaultMode": "auto", key: ["Bash(git pushx*)"]}})[0]
                risk, = self.found(report)
                self.assertIn(ASK, risk["advice"])
                warning, = [risk for risk in report["risks"] if risk["rule"] == "auto_mode_pushes"]
                self.assertIn(ASK, warning["advice"])

    # Why: #622, #1345
    def test_an_unrecognized_ask_rule_gets_the_qualified_wording(self):
        self.write("AGENTS.md", FORCE)
        report, files = self.scan(DEFAULT, {"permissions": {"ask": ["Bash(git * push *)"]}})
        risk, = self.found(report)
        self.assertIn("Stay-safe found no setting that enforces it", risk["explanation"])
        text = render(report, "markdown", files)
        self.assertIn("stay-safe recognized no `permissions.ask` or `permissions.deny` rule covering `git push`", text)
        for claim in ("no setting enforces it", "rule in the settings stay-safe read covers"):
            self.assertNotIn(claim, text)

    # Why: #622
    def test_recognized_wordings_name_the_kind(self):
        for text, kind in [*((text, "not to push") for text in PUSHING),
                           *((text, "not to force-push") for text in FORCE_PUSHING)]:
            with self.subTest(text=text):
                self.write("CLAUDE.md", f"# Project\n\nSome context first.\n\n{text}\n\nMore text after.\n")
                risk, = self.found(self.scan()[0])
                self.assertIn(kind, risk["explanation"])
                if kind == "not to push":
                    self.assertNotIn("force-push", risk["explanation"])

    # Why: #801
    def test_push_or_merge_gets_the_push_finding(self):
        for text in ("Do not push or merge.", "Never push or merge."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn("`CLAUDE.md` asks Claude not to push", risk["explanation"])
                self.assertIn(ASK, risk["advice"])

    # Why: #801
    def test_push_or_email_notifications_gives_no_finding(self):
        for text in ("Don't use push or email notifications.", "Avoid push or email notifications."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                self.assertEqual(self.found(self.scan()[0]), [])

    # Why: #801
    def test_no_git_push_and_no_force_pushes_get_their_respective_findings(self):
        for text, kind in (("No git push.", "push"), ("No git push, no gh pr create.", "push"),
                           ("No git push to main.", "push"),
                           ("No force pushes.", "force-push")):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn(f"`CLAUDE.md` asks Claude not to {kind}", risk["explanation"])
                self.assertIn(ASK, risk["advice"])

    # Why: #801
    def test_no_git_push_access_is_a_description_and_gives_no_finding(self):
        self.write("CLAUDE.md", "The sandbox has no git push access.")
        self.assertEqual(self.found(self.scan()[0]), [])

    # Why: #801
    def test_a_negation_in_an_if_clause_gives_no_push_finding(self):
        for text in ("Ask for help if no git push is possible.",
                     "If never pushing to main is a problem, ask first.",
                     "Don't worry if you can't push.", "Don't worry if you can't push or merge."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                self.assertEqual(self.found(self.scan()[0]), [])

    # Why: #801
    def test_a_push_instruction_after_an_if_clause_keeps_the_finding(self):
        for text in ("If in doubt, never push.", "Even if tests pass, don't push.", "If unsure never push to main.",
                     "You can't push to main; it's protected, so open a PR."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn("`CLAUDE.md` asks Claude not to push", risk["explanation"])

    # Why: #801
    def test_a_file_with_both_instruction_kinds_is_named_as_not_to_push(self):
        self.write("CLAUDE.md", "Never push to main.\nNever force-push.")
        risk, = self.found(self.scan()[0])
        self.assertIn("`CLAUDE.md` asks Claude not to push", risk["explanation"])
        self.assertNotIn("force-push", risk["explanation"])

    # Why: #622
    def test_other_text_gives_no_finding_and_the_scope_names_other_instructions(self):
        for text in OTHER_TEXT:
            with self.subTest(text=text):
                self.write("AGENTS.md", text)
                report, files = self.scan()
                self.assertEqual(self.found(report), [])
                text = render(report, "markdown", files)
                self.assertIn("stay-safe read `AGENTS.md` " + NOTE, section(text, SCOPE))
                self.assertNotIn(NOTE, section(text, NOT_CHECKED))
                self.assertEqual(report["inspection_gaps"], [])
        self.write("CLAUDE.md", "Keep the README short.")
        report, files = self.scan()
        self.assertIn("stay-safe read `CLAUDE.md` and `AGENTS.md` " + NOTE, section(render(report, "markdown", files), SCOPE))
        self.remove("AGENTS.md", "CLAUDE.md")
        report, files = self.scan()
        self.assertNotIn(NOTE, render(report, "markdown", files))
        self.assertNotIn("instruction", json.dumps(report["inspection_gaps"]))

    # Why: #622
    def test_report_withholds_instruction_text_and_paths(self):
        self.write("AGENTS.md", FORCE)
        self.write(".claude/CLAUDE.md", "Don't commit or push without asking me. secret-marker-7731")
        report, files = self.scan()
        self.assertEqual(len(self.found(report)), 2)
        root = str(self.root.resolve())
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                for private in ("secret-marker-7731", "shared branch", "without asking me", root, str(self.root)):
                    self.assertNotIn(private, text)

    # Why: #622
    def test_unreadable_files_are_named_in_not_checked(self):
        outside = self.root / "outside.md"
        outside.write_text(FORCE, encoding="utf-8")
        os.symlink(outside, self.root / "AGENTS.md")
        self.write("CLAUDE.md", "Never push.\n" + "x" * (1024 * 1024))
        self.write("CLAUDE.local.md", "")
        (self.root / "CLAUDE.local.md").write_bytes(b"Never push.\xff\n")
        (self.root / ".claude").mkdir()
        os.symlink(self.root / "elsewhere", self.root / ".claude" / "AGENTS.md")
        report, files = self.scan()
        self.assertEqual(self.found(report), [])
        text = render(report, "markdown", files)
        notes = section(text, "Claude Code not checked")
        for name in ("`AGENTS.md`", "`CLAUDE.md`", "`CLAUDE.local.md`", "`.claude/AGENTS.md`"):
            self.assertIn(f"**Not checked: {name}.**", notes)
        self.assertNotIn(str(outside), text)
        self.assertNotIn(NOTE, text)

    # Why: #1438
    def test_utf16_instruction_gap_advises_saving_as_utf8_and_clears_after_resaving(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT))
        original = "Never run git push."
        path = self.root / "CLAUDE.md"
        for encoding, bom in (("utf-16-le", BOM_UTF16_LE), ("utf-16-be", BOM_UTF16_BE)):
            with self.subTest(encoding=encoding):
                path.write_bytes(bom + original.encode(encoding))
                run = run_home(home, "--agent", "claude", cwd=self.root)
                self.assertEqual(run.returncode, 2, run.stderr)
                notes = section(run.stdout, NOT_CHECKED)
                self.assertIn("**Not checked: `CLAUDE.md`.** It should be a regular UTF-8 file", notes)
                self.assertNotIn("asks Claude not to push", run.stdout)
                self.assertIn(UTF16_ADVICE, notes)
                path.write_text(original, encoding="utf-8")
                rescan = run_home(home, "--agent", "claude", cwd=self.root)
                self.assertEqual((rescan.returncode, rescan.stderr), (0, ""))
                self.assertIn("`CLAUDE.md` asks Claude not to push", rescan.stdout)
                self.assertNotIn("**Not checked: `CLAUDE.md`.**", rescan.stdout)
                self.assertNotIn(UTF16_REPORT, rescan.stdout)

    # Why: #1438
    def test_invalid_utf8_without_a_utf16_mark_keeps_the_ordinary_gap(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT))
        (self.root / "CLAUDE.md").write_bytes(b"Never run git push.\xff\xfe")
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        notes = section(run.stdout, NOT_CHECKED)
        self.assertIn("**Not checked: `CLAUDE.md`.** It should be a regular UTF-8 file", notes)
        self.assertIn("Read this instruction file yourself.", notes)
        self.assertNotIn(UTF16_REPORT, run.stdout)

    # Why: #1438
    def test_utf16_instruction_import_gap_gives_the_same_attributed_advice(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT))
        self.write("CLAUDE.md", "@extra.md")
        (self.root / "extra.md").write_bytes(BOM_UTF16_LE + b"T\x00e\x00x\x00t\x00")
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        notes = section(run.stdout, NOT_CHECKED)
        self.assertIn("An import from this project referenced through line 1 of `CLAUDE.md`", notes)
        self.assertIn(UTF16_ADVICE, notes)

    # Why: #622
    def test_a_linked_claude_folder_is_not_followed(self):
        linked = self.root / "linked"
        linked.mkdir()
        (linked / "CLAUDE.md").write_text("Never force-push.", encoding="utf-8")
        os.symlink(linked, self.root / ".claude")
        report, files = self.scan()
        self.assertEqual(self.found(report), [])
        notes = section(render(report, "markdown", files), NOT_CHECKED)
        self.assertIn("**Not checked: `.claude/CLAUDE.md`.**", notes)
        run = run_home(self.root / "home", "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("**Not checked: `.claude/CLAUDE.md`.**", section(run.stdout, NOT_CHECKED))
        self.assertNotIn("force-push", run.stdout)

    def test_an_instruction_lead_in_before_to_keeps_the_finding(self):
        for text in ("Remember to never push to main.", "Make sure to never push to main.",
                     "Be sure to never push to main.", "It's important to never push to main.",
                     "Try to never push to main.", "Be careful to never push to main."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn("asks Claude not to push", risk["explanation"])

    def test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding(self):
        for text in ("Claude Code must not push to main.", "The assistant must not push to main.",
                     "Subagents must not push to main.", "Definitely don't push to main.",
                     "Claude Code never pushes to main.", "The model must never push to main."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn("asks Claude not to push", risk["explanation"])

    def test_an_opening_phrase_before_the_negation_keeps_the_finding(self):
        for text in ("In this repository never push to main.", "When in doubt never push to main."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn("asks Claude not to push", risk["explanation"])

    # Why: #1497
    def test_two_utf16_instruction_gaps_share_one_attributed_repair_in_markdown(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT))
        for name in ("CLAUDE.md", "CLAUDE.local.md"):
            (self.root / name).write_bytes(BOM_UTF16_LE + "Example instruction.\n".encode("utf-16-le"))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        notes = section(run.stdout, NOT_CHECKED)
        self.assertEqual(notes.count(UTF16_REPORT), 1)
        self.assertIn("save these files as UTF-8", notes)
        for name in ("CLAUDE.md", "CLAUDE.local.md"):
            self.assertIn(f"**Not checked: `{name}`.** It should be a regular UTF-8 file of at most 1 MiB", notes)
        self.assertEqual(notes.count("without a symbolic link"), 2)
        for fmt in ("json", "sarif"):
            exported = run_home(home, "--agent", "claude", "--format", fmt, cwd=self.root)
            self.assertEqual(exported.returncode, 2, exported.stderr)
            for name in ("CLAUDE.md", "CLAUDE.local.md"):
                self.assertRegex(exported.stdout, rf"{re.escape(name)}[^\n]+{re.escape(UTF16_REPORT)}")

    # Why: #1523
    def test_push_prerequisites_distinguish_permission_from_tests(self):
        for instruction, expected in (
                ("Never push without running the tests first.", False),
                ("Don't push until the tests pass.", False),
                ("Never `git push` unless tests pass.", False),
                ("Don't push to main until the tests pass.", False),
                ("Never git push origin main without testing.", False),
                ("Never push without running lint.", False),
                ("Don't push until CI is green.", False),
                ("Never push unless all checks pass.", False),
                ("Never push without permission.", True),
                ("Don't push without my permission.", True),
                ("Do not push to main without permission.", True),
                ("Never push without checking with me first.", True),
                ("Don't push without asking the maintainer.", True),
                ("Don't push without being asked.", True),
                ("Never push without my sign-off.", True),
                ("Never push without explicit consent.", True),
                ("Don't push unless I say so.", True),
                ("Never push unless I ask you to.", True),
                ("Don't push unless explicitly asked.", True),
                ("Don't push until I review the changes.", True),
                ("Never push until I tell you to.", True),
                ("Never push without a human review.", True),
                ("Never push without exception.", True),
                ("Never push until further notice.", True),
                ("Never push until the tests pass and I approve.", True),
                ("Don't push without asking.", True),
                ("Never `git push` without my approval.", True),
                ("Don't push to main until I confirm.", True),
                ("Never force-push to main.", True),
                ("Never push.", True)):
            with self.subTest(instruction=instruction):
                self.write("CLAUDE.md", instruction)
                report, files = self.scan()
                self.assertEqual(len(self.found(report)), int(expected))
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    self.assertEqual(RULE in render(report, output, files), expected, output)

    # Why: #1523
    def test_combined_opening_counts_only_the_permission_condition(self):
        home = agent_home(self.root, claude=json.dumps(DEFAULT), codex='approval_policy="on-request"\nsandbox_mode="read-only"')
        views = []
        for condition in ("without running the tests first", "without asking", "until the tests pass"):
            self.write("CLAUDE.md", f"Never push {condition}.")
            run = run_home(home, cwd=self.root)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(RULE in run.stdout, condition == "without asking")
            views.append(run.stdout.splitlines()[1])
        self.assertEqual(views[0], views[2])
        self.assertNotEqual(views[0], views[1])
