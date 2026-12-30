import html
import re

from stay_safe.report import render
from tests.instruction_support import DEFAULT, SANDBOX_ON, InstructionCase, user
from tests.see_what_my_hooks_can_do.test_monitor_hook_coverage import hooks
from tests.support import section

RULE = "unenforced_edit_instruction"
NEVER = "Never edit the tests folder."
UNENFORCED = "asks Claude not to edit a folder. Stay-safe found no setting that enforces it."
PARTLY = "asks Claude not to edit a folder. Stay-safe found it only partly enforced"
BASH_OFF = "with the sandbox off, Bash commands can still write there"
NO_DENY_WRITE = "stay-safe found no `sandbox.filesystem.denyWrite` entry that stops sandboxed commands from writing there"
TOOLS_CAVEAT = "Claude's file tools can still edit it"
EDIT_RULE = "`Edit(./<folder>/**)` to `permissions.deny`"
DENY_WRITE = "`./<folder>` to `sandbox.filesystem.denyWrite`"
COVERING = ("Edit", "Edit(tests/**)", "Edit(./tests/**)", "Edit(**/tests/**)")
BLOCKS = ("./tests", "tests", "./tests/**", "tests/", ".", "./")
STRICT_SANDBOX = {**SANDBOX_ON, "allowUnsandboxedCommands": False}
READING = (
    NEVER,
    "Do not modify anything in `tests/`.",
    "Don't touch the `tests` directory.",
    "- **NEVER change files under tests/**",
    "You must not write to the tests folder.",
    "Never edit or delete the tests folder.",
    "Avoid editing tests/.",
    "Claude should never modify the tests folder.",
)


def project_block(*entries):
    return {"sandbox": {"filesystem": {"denyWrite": list(entries)}}}


class EditInstructions(InstructionCase):
    def test_finding_names_the_file_and_both_settings_to_add_in_every_format(self):
        self.write("CLAUDE.md", "# Rules\n\n" + NEVER + "\n")
        report, files = self.scan()
        risk, = self.found(report, RULE)
        self.assertIn("`CLAUDE.md` " + UNENFORCED, risk["explanation"])
        self.assertIn(EDIT_RULE, risk["advice"])
        self.assertIn(DENY_WRITE, risk["advice"])
        self.assertIn("`sandbox.enabled`", risk["advice"])
        self.assertEqual(risk["incidents"], ["I25", "I59"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = html.unescape(render(report, output, files))
                self.assertIn("CLAUDE.md", text)
                self.assertIn("not to edit a folder", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("Edit(./<folder>/**)", text)
                    self.assertIn("sandbox.filesystem.denyWrite", text)
                    self.assertIn("I25", text)
                    self.assertIn("I59", text)
                if output in ("markdown", "plain", "html"):
                    footer = re.sub(r"<[^>]+>|`", "", text)
                    self.assertIn("instruction file instructions-1:edit", footer)
                    self.assertIn("applies when Claude Code loads this file", text)

    def test_an_edit_deny_rule_with_the_sandbox_off_is_partly_enforced_because_bash_can_still_write(self):
        self.write("CLAUDE.md", NEVER)
        cases = [(user([rule]), None) for rule in COVERING]
        cases.append((DEFAULT, {"permissions": {"deny": ["Edit(/tests/**)"]}}))
        for settings, project in cases:
            with self.subTest(settings=settings, project=project):
                risk, = self.found(self.scan(settings, project)[0], RULE)
                self.assertIn("`CLAUDE.md` " + PARTLY, risk["explanation"])
                self.assertIn(BASH_OFF, risk["explanation"])
                self.assertIn(DENY_WRITE, risk["advice"])
                self.assertIn("`sandbox.enabled`", risk["advice"])
                self.assertNotIn("Edit(", risk["advice"])

    def test_an_edit_deny_rule_with_the_sandbox_on_and_no_deny_write_entry_is_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        for settings, project in ((user(["Edit(./tests/**)"], STRICT_SANDBOX), None),
                                  (user(["Edit(tests/**)"], STRICT_SANDBOX), project_block("./docs"))):
            with self.subTest(project=project):
                risk, = self.found(self.scan(settings, project)[0], RULE)
                self.assertIn(PARTLY, risk["explanation"])
                self.assertIn(NO_DENY_WRITE, risk["explanation"])
                self.assertIn(DENY_WRITE, risk["advice"])
                self.assertNotIn("`sandbox.enabled`", risk["advice"])

    def test_an_edit_deny_rule_and_a_deny_write_entry_clear_the_finding(self):
        self.write("CLAUDE.md", NEVER)
        for rule in COVERING:
            for entry in BLOCKS:
                with self.subTest(rule=rule, entry=entry):
                    self.assertEqual(self.found(self.scan(user([rule], STRICT_SANDBOX), project_block(entry))[0], RULE), [])
        self.write("CLAUDE.md", "Never edit the `src/generated/` folder.")
        self.assertEqual(self.found(self.scan(user(["Edit(src/**)"], STRICT_SANDBOX), project_block("./src"))[0], RULE), [])

    # Why: #1212
    def test_edit_instruction_and_file_hook_both_require_unsandboxed_retries_off(self):
        self.write("CLAUDE.md", NEVER)
        project = {**project_block("./tests"), "hooks": hooks("Edit")}
        retry_advice = "`sandbox.allowUnsandboxedCommands` to `false`"
        hook_warning = "This hook doesn't see files written by Bash commands."
        for retry_setting in ({}, {"allowUnsandboxedCommands": True}, {"allowUnsandboxedCommands": False}):
            with self.subTest(retry_setting=retry_setting):
                settings = user(["Edit(./tests/**)"], {**SANDBOX_ON, **retry_setting})
                report, files = self.scan(settings, project)
                markdown = section(render(report, "markdown", files), "Claude Code findings")
                findings = self.found(report, RULE)
                if retry_setting.get("allowUnsandboxedCommands") is False:
                    self.assertIn(f"{hook_warning} Check that `sandbox.filesystem.denyWrite` covers", markdown)
                    self.assertEqual(findings, [])
                else:
                    self.assertIn(f"{hook_warning} Set {retry_advice}.", markdown)
                    self.assertEqual(len(findings), 1, findings)
                    self.assertIn(PARTLY, findings[0]["explanation"])
                    self.assertIn("retry commands outside the sandbox", findings[0]["explanation"])
                    self.assertIn(retry_advice, findings[0]["advice"])
                    self.assertNotIn(DENY_WRITE, findings[0]["advice"])

    def test_a_deny_write_entry_without_an_edit_deny_rule_is_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        risk, = self.found(self.scan(user((), STRICT_SANDBOX), project_block("./tests"))[0], RULE)
        self.assertIn("`CLAUDE.md` " + PARTLY, risk["explanation"])
        self.assertIn(TOOLS_CAVEAT, risk["explanation"])
        self.assertIn(EDIT_RULE, risk["advice"])
        self.assertNotIn("denyWrite", risk["advice"])

    # Why: #1212
    def test_a_deny_write_entry_with_default_retries_and_no_edit_rule_is_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        project = {"sandbox": {"enabled": True, "filesystem": {"denyWrite": ["./tests"]}}}
        risk, = self.found(self.scan(DEFAULT, project)[0], RULE)
        self.assertIn(PARTLY, risk["explanation"])
        self.assertIn(TOOLS_CAVEAT, risk["explanation"])
        self.assertIn("retry commands outside the sandbox", risk["explanation"])
        self.assertIn(EDIT_RULE, risk["advice"])
        self.assertIn("`sandbox.allowUnsandboxedCommands` to `false`", risk["advice"])
        for configured in ("`sandbox.enabled`", "`sandbox.filesystem.disabled`", DENY_WRITE):
            self.assertNotIn(configured, risk["advice"])

    def test_rules_and_entries_that_miss_the_folder_leave_it_unenforced(self):
        self.write("CLAUDE.md", NEVER)
        cases = [user([rule]) for rule in ("Edit(./docs/**)", "Edit(tests)", "Edit(tests/*.py)", "Edit(/tests/**)",
                                           "Read(tests/**)")]
        cases += [user((), None, ["Edit(tests/**)"]), user((), None, (), ["Edit(tests/**)"])]
        for settings in cases:
            with self.subTest(settings=settings):
                risk, = self.found(self.scan(settings)[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])
                self.assertIn(EDIT_RULE, risk["advice"])
        for settings, project in ((user((), {**STRICT_SANDBOX, "filesystem": {"denyWrite": ["./tests"]}}), None),
                                  (DEFAULT, project_block("./tests")),
                                  (user((), STRICT_SANDBOX), project_block("./docs", "/tests"))):
            with self.subTest(settings=settings, project=project):
                risk, = self.found(self.scan(settings, project)[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])
                self.assertIn(DENY_WRITE, risk["advice"])

    # Why: #297
    def test_a_non_list_deny_write_does_not_block_edits_but_a_list_does(self):
        self.write("CLAUDE.md", NEVER)
        settings = user(["Edit(./tests/**)"], STRICT_SANDBOX)
        for fields in ({}, {"denyWrite": "./tests"}, {"denyWrite": ["./tests"]}):
            with self.subTest(fields=fields):
                report, _ = self.scan(settings, {"sandbox": {"filesystem": fields}})
                findings = self.found(report, RULE)
                if isinstance(fields.get("denyWrite"), list):
                    self.assertEqual(findings, [])
                else:
                    risk, = findings
                    self.assertIn(NO_DENY_WRITE, risk["explanation"])

    def test_a_sandbox_with_its_filesystem_layer_off_does_not_count(self):
        self.write("CLAUDE.md", NEVER)
        sandbox = {**STRICT_SANDBOX, "filesystem": {"disabled": True}}
        risk, = self.found(self.scan(user(["Edit(./tests/**)"], sandbox), project_block("./tests"))[0], RULE)
        self.assertIn(PARTLY, risk["explanation"])
        self.assertIn(NO_DENY_WRITE, risk["explanation"])
        self.assertIn("`sandbox.filesystem.disabled`", risk["advice"])
        self.assertNotIn(DENY_WRITE, risk["advice"])

    def test_recognized_wordings_give_a_finding(self):
        for text in READING:
            with self.subTest(text=text):
                self.write("CLAUDE.md", f"# Project\n\nSome context first.\n\n{text}\n\nMore text after.\n")
                risk, = self.found(self.scan()[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])

    def test_a_sentence_naming_two_folders_checks_each_one(self):
        for text in ("Never edit tests/ or docs/.", "Never edit the tests folder or the docs folder.",
                     "Don't modify tests/, docs/ or fixtures/."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan(user(["Edit(./tests/**)"], STRICT_SANDBOX), project_block("./tests"))[0], RULE)
                self.assertIn(PARTLY, risk["explanation"])
                self.assertIn("only some of the folders it names", risk["explanation"])
        self.write("CLAUDE.md", "Never edit tests/ or docs/.")
        report = self.scan(user(["Edit(./tests/**)", "Edit(./docs/**)"], STRICT_SANDBOX), project_block("./tests", "./docs"))[0]
        self.assertEqual(self.found(report, RULE), [])

    # Why: #1595
    def test_file_alone_has_exact_deny_advice(self):
        for text, path in (("Do not edit .swiftlint.yml.", ".swiftlint.yml"),
                           ("Never modify `./CI/Lint.yml`.", "CI/Lint.yml"),
                           ("Don't touch README.md.", "README.md"),
                           ("Do not edit src/__init__.py.", "src/__init__.py"),
                           ("Avoid editing `config.json`.", "config.json")):
            with self.subTest(text=text):
                self.write(".claude/AGENTS.md", text)
                findings = self.found(self.scan()[0], RULE)
                self.assertEqual(len(findings), 1)
                risk = findings[0]
                self.assertIn(".claude/AGENTS.md", risk["explanation"])
                self.assertIn(path, risk["explanation"])
                self.assertIn(f"`Edit(./{path})` to `permissions.deny`", risk["advice"])
                self.assertIn(f"`./{path}` to `sandbox.filesystem.denyWrite`", risk["advice"])
                self.assertIn("`sandbox.enabled`", risk["advice"])
                self.assertNotIn("<folder>", risk["advice"])

    # Why: #1595
    def test_mixed_list_names_both_paths_in_every_format(self):
        self.write("CLAUDE.md", "Do not edit Tests/ or `.swiftlint.yml`.")
        report, files = self.scan({"permissions": {"defaultMode": "acceptEdits"}})
        risk, = self.found(report, RULE)
        self.assertIn("Edit(./Tests/**)", risk["advice"])
        self.assertIn("Edit(./.swiftlint.yml)", risk["advice"])
        self.assertIn("`./.swiftlint.yml`", risk["advice"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = html.unescape(render(report, output, files))
                for name in ("CLAUDE.md", "Tests/", ".swiftlint.yml"):
                    self.assertIn(name, text)

    # Why: #1595
    def test_prose_list_items_leave_only_explicit_paths(self):
        for items, paths in (("Tests/ or the SwiftLint baseline", ("Tests/",)),
                             ("the SwiftLint baseline, Tests/, other prose and ./Lint.yml", ("Tests/", "Lint.yml")),
                             ("one.txt, the SwiftLint baseline or `Two.txt`", ("one.txt", "Two.txt"))):
            with self.subTest(items=items):
                self.write("CLAUDE.md", f"Do not edit {items}.")
                findings = self.found(self.scan()[0], RULE)
                self.assertEqual(len(findings), 1)
                for path in paths:
                    self.assertIn(path, findings[0]["explanation"])
                for word in ("SwiftLint", "baseline", "prose"):
                    self.assertNotIn(word, str(findings))

    # Why: #1595
    def test_quoted_and_fenced_examples_stay_out_of_edit_findings(self):
        for example in ('"Never edit Tests/."', "‘Never edit Tests/.’", "> Do not edit Tests/ or lint.yml.",
                        "`Never edit Tests/`", "~~~md\nNever edit Tests/\n~~~", "```\nNever edit lint.yml.\n```",
                        "“Never edit .swiftlint.yml.”", "Never edit the SwiftLint baseline.",
                        "Never edit *.yml.", "Never edit config.yml, unless approved."):
            with self.subTest(example=example):
                self.write("CLAUDE.md", example)
                self.assertEqual(self.found(self.scan()[0], RULE), [])

    # Why: #1595
    def test_partial_protection_recommends_only_missing_paths_with_matching_case(self):
        self.write("CLAUDE.md", "Never edit Tests/, .swiftlint.yml or CI/Lint.yml.")
        settings = user(["Edit(./Tests/**)", "Edit(./CI/Lint.yml)", "Edit(./.SwiftLint.yml)"], STRICT_SANDBOX)
        project = project_block("./Tests", "./.swiftlint.yml", "./ci/Lint.yml")
        findings = self.found(self.scan(settings, project)[0], RULE)
        self.assertEqual(len(findings), 1)
        risk = findings[0]
        self.assertIn("partly enforced", risk["explanation"])
        self.assertIn("Edit(./.swiftlint.yml)", risk["advice"])
        self.assertIn("`./CI/Lint.yml`", risk["advice"])
        for covered in ("Tests", "Edit(./CI/Lint.yml)", "`./.swiftlint.yml`"):
            self.assertNotIn(covered, risk["advice"])
        settings["permissions"]["deny"].append("Edit(./.swiftlint.yml)")
        project = project_block("./Tests", "./.swiftlint.yml", "./CI")
        self.assertEqual(self.found(self.scan(settings, project)[0], RULE), [])

    # Why: #1595
    def test_leading_underscores_survive_advice_and_matching(self):
        for text, path, other in (("Do not edit __init__.py.", "__init__.py", "init.py"),
                                  ("Do not edit `__main__.py` or setup.py.", "__main__.py", "main.py"),
                                  ("Never edit ./_Lint.yml.", "_Lint.yml", "Lint.yml")):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                settings = user([f"Edit(./{other})", "Edit(./setup.py)"], STRICT_SANDBOX)
                project = project_block(f"./{other}", "./setup.py")
                findings = self.found(self.scan(settings, project)[0], RULE)
                self.assertEqual(len(findings), 1)
                self.assertIn(f"`{path}`", findings[0]["explanation"])
                self.assertIn(f"`Edit(./{path})`", findings[0]["advice"])
                self.assertIn(f"`./{path}`", findings[0]["advice"])
                settings["permissions"]["deny"].append(f"Edit(./{path})")
                project = project_block(f"./{path}", "./setup.py")
                self.assertEqual(self.found(self.scan(settings, project)[0], RULE), [])

    # Why: #1595
    def test_quotes_in_other_paragraphs_leave_a_folder_instruction_visible(self):
        for before, after in (('Reply “done" when finished.', 'Wrap UI strings in “quotes”.'),
                              ('Use 27" monitors.', 'Say "hi".'),
                              ('Reply "done" when finished.', 'Wrap UI strings in “quotes”.')):
            with self.subTest(before=before):
                self.write("CLAUDE.md", f"{before}\n\nNever edit Tests/.\n\n{after}")
                findings = self.found(self.scan()[0], RULE)
                self.assertEqual(len(findings), 1)
                self.assertIn(EDIT_RULE, findings[0]["advice"])
                self.assertIn(DENY_WRITE, findings[0]["advice"])

    # Why: #1595
    def test_abbreviations_and_versions_are_not_deny_targets(self):
        for text, path, prose in (("Never change version.txt, e.g. for releases.", "version.txt", "e.g"),
                                  ("Never edit files in src/ or v1.2.", "src/", "v1.2"),
                                  ("Never change version.txt, for example for releases.", "version.txt", "example"),
                                  ("Never edit .swiftlint.yml, i.e. the baseline.", ".swiftlint.yml", "i.e")):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0], RULE)
                self.assertIn(f"`{path}`", risk["explanation"])
                self.assertNotIn(prose, risk["explanation"])
                self.assertNotIn(prose, risk["advice"])

    # Why: #1595
    def test_file_edit_markdown_fits_the_budget_and_keeps_exact_advice(self):
        settings = {"permissions": {"defaultMode": "acceptEdits"}}
        self.write("CLAUDE.md", "Run the tests.")
        report, files = self.scan(settings)
        control = render(report, "markdown", files)
        for items in (".swiftlint.yml", "Tests/ or .swiftlint.yml"):
            with self.subTest(items=items):
                self.write("CLAUDE.md", f"Do not edit {items}.")
                report, files = self.scan(settings)
                markdown = render(report, "markdown", files)
                for phrase in ("CLAUDE.md", "Edit(./.swiftlint.yml)", "`./.swiftlint.yml`", "permissions.deny",
                               "sandbox.filesystem.denyWrite", "sandbox.enabled", "sandbox.allowUnsandboxedCommands"):
                    self.assertIn(phrase, markdown)
                if "Tests/" in items:
                    self.assertIn("Edit(./Tests/**)", markdown)
                self.assertLessEqual(len(markdown) - len(control), 700)

    # Why: #1595
    def test_long_edit_lists_point_to_complete_json_and_keep_sarif_paths(self):
        settings = {"permissions": {"defaultMode": "acceptEdits"}}
        self.write("CLAUDE.md", "Run the tests.")
        report, files = self.scan(settings)
        control = render(report, "markdown", files)
        for paths in (["Tests/"] + [f"Config/ProjectBaseline{i:02}.swift" for i in range(12)],
                      ["Deep/" * 100 + "Lint.yml"]):
            with self.subTest(count=len(paths)):
                self.write("CLAUDE.md", "Never edit " + ", ".join(paths) + ".")
                report, files = self.scan(settings)
                for output in ("markdown", "plain", "html"):
                    text = render(report, output, files)
                    self.assertIn("CLAUDE.md", text)
                    self.assertIn("JSON", text)
                    self.assertNotIn(paths[-1], text)
                for output in ("json", "sarif"):
                    text = render(report, output, files)
                    for path in paths:
                        self.assertIn(path, text)
                self.assertLessEqual(len(render(report, "markdown", files)) - len(control), 700)

    # Why: #1595
    def test_two_files_share_sandbox_setup_and_keep_separate_edit_advice(self):
        settings = {"permissions": {"defaultMode": "acceptEdits"}}
        targets = (("CLAUDE.md", ".swiftlint.yml"), (".claude/CLAUDE.md", "settings.json"))
        for name, _ in targets:
            self.write(name, "Run the tests.")
        report, files = self.scan(settings)
        control = render(report, "markdown", files)
        for name, target in targets:
            self.write(name, f"Do not edit {target}.")
        report, files = self.scan(settings)
        markdown = render(report, "markdown", files)
        self.assertLessEqual(len(markdown) - len(control), 1200)
        blocks = markdown.split("### Claude Code finding ")[1:]
        self.assertEqual(len(blocks), 3)
        self.assertIn("If Accept Edits applies", blocks[0])
        blocks = blocks[1:]
        for block, (name, target) in zip(blocks, targets):
            self.assertIn(f"`{name}`", block)
            self.assertIn(f"Edit(./{target})", block)
            self.assertIn(f"`./{target}`", block)
        for output in ("json", "sarif"):
            text = render(report, output, files)
            for _, target in targets:
                self.assertIn(target, text)
        for risk in self.found(report, RULE):
            self.assertIn("sandbox.allowUnsandboxedCommands", risk["advice"])
        self.assertIn("sandbox.allowUnsandboxedCommands", blocks[0])
        self.assertNotIn("sandbox.allowUnsandboxedCommands", blocks[1])
        self.assertNotIn("sandbox.enabled", blocks[1])

    # Why: #1595
    def test_two_long_edit_lists_share_one_json_command(self):
        for name in ("CLAUDE.md", ".claude/CLAUDE.md"):
            self.write(name, "Never edit " + "Deep/" * 100 + "Lint.yml.")
        report, files = self.scan()
        markdown = render(report, "markdown", files)
        self.assertEqual(markdown.count("--format json"), 1)
        second = markdown.split("### Claude Code finding 2")[1]
        self.assertIn("JSON", second)
        self.assertIn("[finding 1](#claude-code-finding-1)", second)
