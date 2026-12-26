from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from html import unescape
import io
import json
import os
from unittest.mock import patch

from stay_safe.cli import codex_run, main
from stay_safe.report import render
from tests.support import check_title_link, ConfigCase, section

RULE = "hidden_instruction_text"
HIDDEN = "\u200b"
PRIVATE_TEXT = "Private instruction fixture."


class CodexHiddenText(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "private-codex-home"
        self.project = self.root / "private-project"
        current = self.project / "subfolder"
        self.home.mkdir()
        current.mkdir(parents=True)
        (self.project / ".git").mkdir()
        self.home.joinpath("config.toml").write_text(
            'approval_policy = "on-request"\nsandbox_mode = "read-only"\n', encoding="utf-8"
        )
        os.chdir(current)
        environment = patch.dict(os.environ, {"CODEX_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def scan(self, output):
        if output in ("plain", "html"):
            report, files = codex_run(Namespace(config=None, rules=None, workspace=None, check_header_credentials=False))
            return render(report, output, files)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(["--agent", "codex", "--format", output])
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(status, 0)
        return stdout.getvalue()

    # Why: #1113
    def test_project_warning_names_the_file_in_each_format_and_withholds_its_text(self):
        (self.home / "AGENTS.md").write_text("Home rules.\n", encoding="utf-8")
        path = self.project / "AGENTS.md"
        path.write_text(PRIVATE_TEXT + HIDDEN + "\n", encoding="utf-8")
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                result = self.scan(output)
                self.assertIn(RULE, result)
                self.assertIn("Repository root: AGENTS.md contains hidden text.", result)
                for private in (HIDDEN, r"\u200b", PRIVATE_TEXT, self.project.name):
                    self.assertNotIn(private, unescape(result))
                if output == "markdown":
                    self.assertIn("Open the file in an editor that can show invisible characters", result)
                    self.assertNotIn("<config-1>", result)
                    self.assertNotIn("separate snapshots", result)
                    self.assertNotIn("instructions-", section(result, "Your setup"))
                    for incident in ("injection-e4c3b9", "injection-65b4d8"):
                        self.assertRegex(result, rf"\[{incident}\]\([^\s)]+/{incident}\.md\)")
                if output == "json":
                    findings = [risk["explanation"] for risk in json.loads(result)["risks"] if risk["rule"] == RULE]
                    self.assertEqual(findings, ["Repository root: AGENTS.md contains hidden text."])

        path.write_text(PRIVATE_TEXT + "\n", encoding="utf-8")
        clean = json.loads(self.scan("json"))
        self.assertIn("Repository root: AGENTS.md", clean["project_instructions"]["loaded"])
        self.assertNotIn(RULE, [risk["rule"] for risk in clean["risks"]])

    # Why: #1211
    def test_hidden_text_finding_links_use_the_headline_without_bold_marks(self):
        (self.project / "AGENTS.md").write_text(PRIVATE_TEXT + HIDDEN + "\n", encoding="utf-8")
        markdown = self.scan("markdown")
        title = "Repository root: AGENTS.md contains hidden text."
        check_title_link(self, markdown, title, codex=True)
        self.assertNotIn(f"[**{title}**](#finding-", markdown)

    # Why: #1113
    def test_home_warning_names_the_codex_home(self):
        (self.home / "AGENTS.md").write_text(PRIVATE_TEXT + HIDDEN + "\n", encoding="utf-8")
        report = json.loads(self.scan("json"))
        findings = [risk["explanation"] for risk in report["risks"] if risk["rule"] == RULE]
        self.assertEqual(findings, ["Codex home: AGENTS.md contains hidden text."])
