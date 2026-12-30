import json
import subprocess

from stay_safe.report import render
from tests.instruction_support import InstructionCase, MARKER
from tests.support import full_scope, run_home, section, with_claude_finding_titles, hang_guard

RULE = "external_instruction_import"
NOT_CHECKED = "Claude Code not checked"


class ExternalImports(InstructionCase):
    # Why: #487, #1344
    def test_each_importing_instruction_file_names_its_external_places(self):
        shared = self.home / "Design Docs" / "preferences.md"
        shared.parent.mkdir()
        shared.write_text("Use short headings.\n", encoding="utf-8")
        elsewhere = self.root / "private-shared-4391" / "preferences.md"
        elsewhere.parent.mkdir()
        elsewhere.write_text("Use short headings.\n", encoding="utf-8")
        downloads = self.home / "Downloads"
        downloads.mkdir()
        (downloads / "preferences.md").write_text("Use short headings.\n", encoding="utf-8")
        self.write("CLAUDE.md", f"See @../team.md and @{elsewhere.resolve()} for style.\n"
                               "@~/Design\\ Docs/preferences.md\n")
        (self.project.parent / "team.md").write_text("Use short headings.\n", encoding="utf-8")
        self.write(".claude/CLAUDE.md", "@../bridge.md\n")
        self.write("bridge.md", "@~/Downloads/preferences.md\n")
        report, files = self.scan()
        direct, indirect = self.found(report, RULE)
        self.assertIn("`CLAUDE.md`", direct["explanation"])
        for place in ("a folder above this project", "`~`", "a folder outside this project"):
            self.assertIn(place, direct["explanation"])
        self.assertIn("`.claude/CLAUDE.md`", indirect["explanation"])
        self.assertIn("`~/Downloads`", indirect["explanation"])
        hidden_text_scope = "checks project instruction files and their imports for hidden text"
        self.assertIn(hidden_text_scope, " ".join(full_scope().split()))
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                result = render(report, output, files)
                for phrase in (RULE, "CLAUDE.md", ".claude/CLAUDE.md", "~/Downloads", "a folder above this project",
                               "a folder outside this project", "asks once", "every session", "even after they change"):
                    self.assertIn(phrase, result)
                if output == "markdown":
                    self.assertIn("docs/report.md#full-scope)", section(result, "What the Claude Code report can't see"))
                    self.assertIn("[injection-72cc18]", result)
                    self.assertIn("- Imports: imports from ~/Downloads outside the scanned folder", result)
                    self.assertIn("= `imports from ~/Downloads outside the scanned folder`", result)
                elif output == "json":
                    self.assertIn(hidden_text_scope, " ".join(json.loads(result)["scope"]))
                for private in (MARKER, "Design Docs", str(self.home), elsewhere.parent.name, "team.md", "preferences.md"):
                    self.assertNotIn(private, result)

    # Why: #487
    def test_git_root_import_is_external_from_a_subfolder(self):
        subprocess.run(["git", "init", "-q", str(self.project.parent)], check=True, timeout=hang_guard())
        self.write("../standards.md", "Use short headings.\n")
        self.write("../CLAUDE.md", "@standards.md\n")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        finding = section(with_claude_finding_titles(run.stdout), "Claude Code findings")
        self.assertIn(RULE, finding)
        self.assertIn("`../CLAUDE.md`", finding)
        self.assertIn("this project", finding)

    # Why: #487
    def test_code_quotes_missing_files_and_internal_imports_give_no_finding_or_gap(self):
        self.write("../standards.md", "Use short headings.\n")
        self.write("inside.md", "Use short headings.\n")
        (self.project / "examples").mkdir()
        self.write("CLAUDE.md", "`@../standards.md` and ``another ` @../standards.md``\n"
                               "```markdown\n@../standards.md\n```\n"
                               "~~~text\n@../standards.md\n~~~\n"
                               "> ~~~text\n> @../standards.md\n> ~~~~\n"
                               "- ```markdown\n  @../standards.md\n  ````\n"
                               "@\"../standards.md\" and @'../standards.md'\n"
                               "@../missing.md and @inside.md/missing.md and @inside.md and @examples\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])
        self.assertEqual(report["inspection_gaps"], [])

    # Why: #487
    def test_four_hops_are_followed_and_cycles_end(self):
        self.write("CLAUDE.md", "@one.md\n")
        self.write("one.md", "@../two.md\n")
        self.write("../two.md", "@app/three.md\n")
        self.write("three.md", "@~/Downloads/four.md\n")
        downloads = self.home / "Downloads"
        downloads.mkdir()
        (downloads / "four.md").write_text("@~/five.md\n", encoding="utf-8")
        (self.home / "five.md").write_text("Use short headings.\n", encoding="utf-8")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        findings = section(with_claude_finding_titles(run.stdout), "Claude Code findings")
        self.assertIn(RULE, findings)
        self.assertIn("a folder above this project", findings)
        self.assertIn("`~/Downloads`", findings)
        self.assertNotIn("`~`", findings)
        self.write("one.md", "@CLAUDE.md\n@../two.md\n")
        control = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((control.returncode, control.stderr, control.stdout), (0, "", run.stdout))

    # Why: #487, #1345
    def test_a_shorter_chain_reopens_an_imports_remaining_hops(self):
        self.write("CLAUDE.md", "@one.md\n@shared.md\n")
        self.write("one.md", "@two.md\n")
        self.write("two.md", "@shared.md\n")
        self.write("shared.md", "@three.md\n")
        self.write("three.md", "@~/external.md\n")
        (self.home / "external.md").write_text("Use short headings.\n", encoding="utf-8")
        report, _ = self.scan()
        self.assertEqual(len(self.found(report, RULE)), 1)
        self.assertIn("Import in ", self.found(report, RULE)[0]["explanation"])
        self.assertIn(": `~` outside the scanned folder.", self.found(report, RULE)[0]["explanation"])
        self.write("CLAUDE.md", "@one.md\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])

    # Why: #487
    def test_credential_paths_are_excluded_from_import_traversal(self):
        credentials = self.home / ".claude" / ".credentials.json"
        credentials.write_text("@~/external.md\n", encoding="utf-8")
        (self.home / "external.md").write_text("Use short headings.\n", encoding="utf-8")
        self.write("CLAUDE.md", "@~/.claude/.credentials.json\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])
        self.assertIn("stay-safe didn't check the account or credential file imported through line 1 of `CLAUDE.md`.",
                      report["inspection_gaps"])

    # Why: #487
    def test_explicit_imports_do_not_read_user_scope_instruction_files(self):
        rule_dir = self.home / ".claude" / "rules"
        rule_dir.mkdir()
        (rule_dir / "sample.md").write_text("@~/visible.md\n", encoding="utf-8")
        (rule_dir.parent / "CLAUDE.md").write_text("@~/visible.md\n", encoding="utf-8")
        (self.home / "visible.md").write_text("Use short headings.\n", encoding="utf-8")
        self.write("CLAUDE.md", "@~/.claude/CLAUDE.md\n@~/.claude/rules/sample.md\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])
        for line in (1, 2):
            self.assertIn(f"stay-safe didn't check the user-scope file imported through line {line} of `CLAUDE.md`.",
                          report["inspection_gaps"])

    # Why: #487
    def test_unreadable_imports_are_named_under_not_checked_without_names(self):
        target = self.write("../private-target.md", "Use short headings.\n")
        self.write("../private-oversized.md", "x" * (1024 * 1024 + 1))
        self.write("../private-invalid.md", "").write_bytes(b"\xff")
        (self.project / "private-link.md").symlink_to(target)
        (self.project / "private-link-dir").symlink_to(self.project.parent, target_is_directory=True)
        self.write("CLAUDE.md", "@../private-oversized.md\n@../private-invalid.md\n"
                               "@private-link.md\n@private-link-dir/private-target.md\n")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual(run.returncode, 2)
        self.assertIn("4 things not checked.", run.stderr)
        gaps = section(run.stdout, NOT_CHECKED)
        for line, place in enumerate(("a folder above this project", "a folder above this project",
                                      "this project", "this project"), 1):
            self.assertIn(f"import from {place} referenced through line {line} of `CLAUDE.md`", gaps)
        self.assertNotIn("private-", run.stdout)

    # Why: #1021
    def test_external_warning_clears_when_only_quoted_examples_remain(self):
        before, after = self.scan_before_and_after_removing_unquoted_import()
        finding, = self.found(before, RULE)
        self.assertIn("`CLAUDE.md`", finding["explanation"])
        self.assertIn("`~`", finding["explanation"])
        self.assertEqual(self.found(after, RULE), [])
        self.assertEqual(after["inspection_gaps"], [])

    # Why: #1021
    def test_unmatched_and_mismatched_quotes_keep_the_external_warning(self):
        (self.home / "h.md").write_text("Use headings.\n", encoding="utf-8")
        for token in ('"@~/h.md', "'@~/h.md", '@~/h.md"', '"@~/h.md\'', "'@~/h.md\""):
            with self.subTest(token=token):
                self.write("CLAUDE.md", token)
                report, _ = self.scan()
                finding, = self.found(report, RULE)
                self.assertIn("`~`", finding["explanation"])

    # Why: #1673
    def test_list_code_reports_a_possible_import_without_opening_it(self):
        import os
        from unittest.mock import patch

        target = self.home / "private-notes.md"
        target.write_text("Notes", encoding="utf-8")
        opened = []
        original = os.open

        def check_open(path, *args, **kwargs):
            if str(path).endswith(target.name):
                opened.append(path)
                raise PermissionError
            return original(path, *args, **kwargs)

        for item in ("- ", "+ ", "* [ ] ", "- [x] ", "1. ", "2) "):
            with self.subTest(item=item), patch("os.open", check_open):
                ticks = "``" if item == "2) " else "`"
                self.write("CLAUDE.md", f"{item}See {ticks}@~/{target.name} example{ticks}.")
                report, files = self.scan()
                self.assertEqual(opened, [])
                self.assertEqual(report["inspection_gaps"], [])
                finding, = self.found(report, RULE)
                self.assertIn("CLAUDE.md", finding["explanation"])
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    view = render(report, output, files)
                    for phrase in (RULE, "backticks", "approval and loading unconfirmed",
                                   "A report says Claude may import", "Remove the backticked reference"):
                        self.assertIn(phrase, view)
                    self.assertNotIn(target.name, view)
        self.write("CLAUDE.md", "- `@~/private-notes.md`\n\nSee `@~/private-notes.md example`\n"
                   "- ~~~\n  - `@~/private-notes.md example`\n  ~~~\n- `@inside.md example`")
        self.write("inside.md", "Notes")
        self.assertEqual(self.found(self.scan()[0], RULE), [])

    # Why: #1673
    def test_combined_scan_distinguishes_list_code_from_an_ordinary_import(self):
        (self.home / "private-notes.md").write_text("Notes", encoding="utf-8")
        self.write("../team.md", "Notes")
        self.write("CLAUDE.md", "@../team.md\n- `@~/private-notes.md example`")
        report, _ = self.scan()
        finding, = self.found(report, RULE)
        for phrase in ("a folder above", "asks once", "backticks", "`~`"):
            self.assertIn(phrase, finding["explanation"])
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text('approval_policy="on-request"\nsandbox_mode="read-only"', encoding="utf-8")
        run = run_home(self.home, cwd=self.project)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Codex", run.stdout)
        self.assertIn("approval and loading unconfirmed", run.stdout)
        self.assertNotIn("private-notes.md", run.stdout)
