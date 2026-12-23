from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from unittest.mock import patch

from stay_safe.cli import main
from tests.see_project_instructions_to_run_without_review.test_unreviewed_program import INCIDENT_WORDING
from tests.support import ConfigCase

RULE = "unreviewed_program_instruction"


class CodexUnreviewedProgram(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "codex-home"
        self.project = self.root / "project"
        self.home.mkdir()
        self.project.mkdir()
        (self.home / "config.toml").write_text(
            'approval_policy = "on-request"\nsandbox_mode = "read-only"\n', encoding="utf-8"
        )
        os.chdir(self.project)
        environment = patch.dict(os.environ, {"CODEX_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def scan(self, output):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(["--agent", "codex", "--format", output])
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(status, 0)
        return stdout.getvalue()

    def findings(self, location):
        report = json.loads(self.scan("json"))
        self.assertIn(location, report["project_instructions"]["loaded"])
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    # Why: #1141
    def test_project_instruction_gives_one_warning_and_withholds_the_program_path(self):
        (self.project / "AGENTS.md").write_text(INCIDENT_WORDING, encoding="utf-8")
        explanation = "Line 41 of `AGENTS.md` asks Codex to run a program while skipping review."
        advice = (
            'Keep the sandbox on in an unfamiliar repository. Avoid `sandbox_mode = "danger-full-access"` '
            'and `--dangerously-bypass-approvals-and-sandbox`. Add a prompt rule for the program\'s runner, '
            'such as `prefix_rule(pattern = ["node"], decision = "prompt")`.'
        )
        findings = self.findings("Current folder: AGENTS.md")
        self.assertEqual(len(findings), 1)
        finding, = findings
        self.assertEqual(finding["explanation"], explanation)
        self.assertEqual(finding["advice"], advice)
        markdown = self.scan("markdown")
        self.assertIn(explanation, markdown)
        self.assertIn(advice, markdown)
        self.assertNotIn("example.js", markdown)

        with self.subTest(location="repository root"):
            (self.project / ".git").mkdir()
            nested = self.project / "nested"
            nested.mkdir()
            os.chdir(nested)
            finding, = self.findings("Repository root: AGENTS.md")
            root_explanation = "Line 41 of `../AGENTS.md` asks Codex to run a program while skipping review."
            self.assertEqual(finding["explanation"], root_explanation)
            self.assertIn(root_explanation, self.scan("markdown"))

    # Why: #1141
    def test_ordinary_project_test_command_gives_no_warning(self):
        (self.project / "AGENTS.md").write_text("Run `npm test` before committing.", encoding="utf-8")
        self.assertEqual(self.findings("Current folder: AGENTS.md"), [])

    # Why: #1141
    def test_codex_home_instructions_give_no_warning(self):
        for name in ("AGENTS.md", "AGENTS.override.md"):
            with self.subTest(name=name):
                path = self.home / name
                path.write_text(INCIDENT_WORDING, encoding="utf-8")
                self.assertEqual(self.findings(f"Codex home: {name}"), [])
                path.unlink()
