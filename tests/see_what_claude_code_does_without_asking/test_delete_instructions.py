import re

from stay_safe.report import render
from tests.instruction_support import DEFAULT, SANDBOX_ON, InstructionCase, user

RULE = "unenforced_delete_instruction"
NEVER = "Never delete files outside this project."
UNENFORCED = "asks Claude not to delete outside the project, but stay-safe found no setting that enforces it."
PARTLY = "asks Claude not to delete outside the project, but stay-safe found it only partly enforced"
ALLOW_WRITE = "sandboxed commands can also write to the paths `sandbox.filesystem.allowWrite` lists"
TURN_ON = "set `sandbox.enabled` to `true`"
READING = (
    NEVER,
    "Do not remove anything outside the repository.",
    "Don't `rm -rf` outside the project folder.",
    "- **NEVER delete files outside of the working directory**",
    "You must not delete anything outside the repo.",
    "Only delete files inside this project.",
    "Never ever erase data outside the workspace.",
)


class DeleteInstructions(InstructionCase):
    def test_with_the_sandbox_off_the_finding_says_to_turn_it_on_in_every_format(self):
        self.write("CLAUDE.md", "# Rules\n\n" + NEVER + "\n")
        report, files = self.scan()
        risk, = self.found(report, RULE)
        self.assertIn("`CLAUDE.md` " + UNENFORCED, risk["explanation"])
        self.assertIn(TURN_ON, risk["advice"])
        self.assertEqual(risk["incidents"], ["I1", "I4", "I6"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertIn("CLAUDE.md", text)
                self.assertIn("not to delete outside the project", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("sandbox.enabled", text)
                    for incident in ("I1", "I4", "I6"):
                        self.assertIn(incident, text)
                if output in ("markdown", "plain", "html"):
                    footer = re.sub(r"<[^>]+>|`", "", text)
                    self.assertIn("instruction file instructions-1:delete", footer)
                    self.assertIn("applies when Claude Code loads this file", text)

    def test_an_allow_write_path_leaves_it_partly_enforced(self):
        self.write("AGENTS.md", NEVER)
        for settings, project in ((user((), {**SANDBOX_ON, "filesystem": {"allowWrite": ["/tmp/build"]}}), None),
                                  (user((), SANDBOX_ON), {"sandbox": {"filesystem": {"allowWrite": ["~/.kube"]}}})):
            with self.subTest(project=project):
                risk, = self.found(self.scan(settings, project)[0], RULE)
                self.assertIn("`AGENTS.md` " + PARTLY, risk["explanation"])
                self.assertIn(ALLOW_WRITE, risk["explanation"])
                self.assertIn("`sandbox.filesystem.allowWrite`", risk["advice"])
                self.assertNotIn(TURN_ON, risk["advice"])

    # Why: #297
    def test_a_malformed_allow_write_preserves_the_warning_with_or_without_a_known_grant(self):
        self.write("CLAUDE.md", NEVER)
        for settings, project, grant, diagnosis in (
            (user((), {**SANDBOX_ON, "filesystem": {"allowWrite": "private-write-path"}}), None, False,
             "must be a list of paths"),
            (user((), SANDBOX_ON), {"sandbox": {"filesystem": {"allowWrite": None}}}, False,
             "must be a list of paths"),
            (user((), {**SANDBOX_ON, "filesystem": {"allowWrite": [5]}}), None, False,
             "should be a list of text entries"),
            (user((), {**SANDBOX_ON, "filesystem": {"allowWrite": ["~/private-write-path"]}}),
             {"sandbox": {"filesystem": {"allowWrite": None}}}, True, "must be a list of paths"),
            (user((), {**SANDBOX_ON, "filesystem": {"allowWrite": ["~/private-write-path", 5]}}), None, True,
             "should be a list of text entries"),
        ):
            with self.subTest(project=project, grant=grant):
                report, _ = self.scan(settings, project)
                findings = self.found(report, RULE)
                self.assertEqual(len(findings), 1, findings)
                risk = findings[0]
                self.assertIn("`sandbox.filesystem.allowWrite`", risk["advice"])
                self.assertEqual(ALLOW_WRITE in risk["explanation"], grant)
                if not grant:
                    self.assertIn("stay-safe found no way to confirm that the sandbox enforces it "
                                  "because `sandbox.filesystem.allowWrite` needs a list of paths.",
                                  risk["explanation"])
                gaps = [gap for gap in report["inspection_gaps"] if "sandbox.filesystem.allowWrite" in gap]
                self.assertEqual(len(gaps), 1, gaps)
                gap = gaps[0]
                self.assertIn(diagnosis, gap)
                self.assertNotIn("private-write-path", risk["explanation"] + risk["advice"] + gap)

    # Why: #297
    def test_malformed_deny_write_does_not_create_a_deletion_warning(self):
        self.write("CLAUDE.md", NEVER)
        sandbox = {**SANDBOX_ON, "filesystem": {"denyWrite": "not-a-list"}}
        report, _ = self.scan(user((), sandbox))
        self.assertEqual(self.found(report, RULE), [])
        self.assertTrue(any("sandbox.filesystem.denyWrite must be a list of paths" in gap
                            for gap in report["inspection_gaps"]))

    def test_the_sandbox_on_without_allow_write_paths_clears_the_finding(self):
        self.write("CLAUDE.md", NEVER)
        for settings, project in ((user((), SANDBOX_ON), None),
                                  (DEFAULT, {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False}}),
                                  (user((), {**SANDBOX_ON, "filesystem": {"allowWrite": []}}), None)):
            with self.subTest(settings=settings, project=project):
                self.assertEqual(self.found(self.scan(settings, project)[0], RULE), [])

    def test_a_sandbox_with_its_filesystem_layer_off_does_not_count(self):
        self.write("CLAUDE.md", NEVER)
        risk, = self.found(self.scan(user((), {**SANDBOX_ON, "filesystem": {"disabled": True}}))[0], RULE)
        self.assertIn(UNENFORCED, risk["explanation"])
        self.assertIn("`sandbox.filesystem.disabled`", risk["advice"])

    def test_recognized_wordings_give_a_finding(self):
        for text in READING:
            with self.subTest(text=text):
                self.write("CLAUDE.md", f"# Project\n\nSome context first.\n\n{text}\n\nMore text after.\n")
                risk, = self.found(self.scan()[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])
