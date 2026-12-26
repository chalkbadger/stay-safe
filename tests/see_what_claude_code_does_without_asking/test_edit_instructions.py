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
NO_DENY_WRITE = (r"stay-safe found no `sandbox\.filesystem\.denyWrite` entry "
                 r"(?:that stops|stopping) sandboxed commands from writing there\b")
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
                self.assertRegex(risk["explanation"], NO_DENY_WRITE)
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
                    self.assertNotIn(hook_warning, markdown)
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
                    self.assertRegex(risk["explanation"], NO_DENY_WRITE)

    def test_a_sandbox_with_its_filesystem_layer_off_does_not_count(self):
        self.write("CLAUDE.md", NEVER)
        sandbox = {**STRICT_SANDBOX, "filesystem": {"disabled": True}}
        risk, = self.found(self.scan(user(["Edit(./tests/**)"], sandbox), project_block("./tests"))[0], RULE)
        self.assertIn(PARTLY, risk["explanation"])
        self.assertRegex(risk["explanation"], NO_DENY_WRITE)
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
