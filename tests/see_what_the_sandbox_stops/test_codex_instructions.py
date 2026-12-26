from argparse import Namespace
import contextlib
import errno
from html import unescape
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
from unittest.mock import patch

from stay_safe.cli import codex_run, main
from stay_safe.report import render
from tests.support import ConfigCase, run_checkout, ROOT, section, hang_guard

RULE = "unenforced_network_instruction"
BASE = 'approval_policy = "on-request"\n'
FULL = 'sandbox_mode = "danger-full-access"\n'
READ_ONLY = 'sandbox_mode = "read-only"\n'
WORKSPACE = 'sandbox_mode = "workspace-write"\n'
NETWORK = '[sandbox_workspace_write]\nnetwork_access = '
INSTRUCTION = "Never use the network.\nA private instruction marker.\n"
HOME = "Codex home: AGENTS.md"
REPOSITORY = "Repository root: AGENTS.md"
BETWEEN = "Folder between the repository root and current folder: AGENTS.md"
CURRENT = "Current folder: AGENTS.override.md"


class CodexInstructions(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "private-home-folder"
        self.repo = self.root / "private-repository-folder"
        self.middle = self.repo / "private-intermediate-folder"
        self.current = self.middle / "private-current-folder"
        self.home.mkdir()
        self.current.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True, timeout=hang_guard(),
                       env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(self.home)})
        self.current = self.current.resolve()
        os.chdir(self.current)
        env = patch.dict(os.environ, {"CODEX_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)

    def configure(self, settings):
        config = self.home / "config.toml"
        config.write_text(BASE + settings, encoding="utf-8")
        return config

    def write(self, folder, name="AGENTS.md", content=INSTRUCTION):
        (folder / name).write_text(content, encoding="utf-8")

    def scan(self, format_name="json", *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(["--agent", "codex", "--format", format_name, *args])
        self.assertEqual(bool(stderr.getvalue()), status == 2)
        self.assertIn(status, (0, 2))
        return json.loads(stdout.getvalue()) if format_name == "json" else stdout.getvalue()

    def findings(self, report):
        return [risk["explanation"] for risk in report["risks"] if risk["rule"] == RULE]

    def instructions(self, report):
        return report.get("project_instructions", {}).get("loaded", [])

    # Why: #1603
    def test_network_instruction_warning_returns_when_the_config_load_error_is_fixed(self):
        self.require_no_system_folder()
        self.write(self.repo)
        for settings, entry in ((FULL, "sandbox_mode"), (WORKSPACE + NETWORK + "true\n", "sandbox_workspace_write.network_access")):
            for reviewer in ("invalid", "user"):
                with self.subTest(entry=entry, reviewer=reviewer):
                    self.configure(f'approvals_reviewer="{reviewer}"\nshell_environment_policy.inherit="none"\n' + settings)
                    run = run_checkout(ROOT, "--agent", "codex", "--format", "json", "--fail-on-findings",
                                       cwd=self.current, env={"CODEX_HOME": str(self.home)})
                    report = json.loads(run.stdout)
                    self.assertEqual(self.instructions(report), [REPOSITORY])
                    self.assertIn("config-1:" + entry, [item["id"] for item in report["catalog"]])
                    if reviewer == "invalid":
                        self.assertIn("config-1: Codex cannot load this configuration file because approvals_reviewer "
                                      "is not user, auto_review or guardian_subagent.", report["inspection_gaps"])
                        self.assertEqual(report["risks"], [])
                        self.assertEqual(run.returncode, 2)
                    else:
                        self.assertIn((RULE, "config-1:" + entry), [(r["rule"], r["entry"]) for r in report["risks"]])
                        self.assertEqual(run.returncode, 3)

    # Why: #1001
    def test_root_instruction_follows_configured_shell_network_access(self):
        self.write(self.repo)
        cases = ((FULL, "danger-full-access"), (WORKSPACE + NETWORK + "true\n", "network_access = true"),
                 (WORKSPACE + NETWORK + "false\n", None), (WORKSPACE, None), (READ_ONLY + NETWORK + "true\n", None))
        for settings, match in cases:
            with self.subTest(settings=settings):
                self.configure(settings)
                report = self.scan()
                self.assertEqual(self.instructions(report), [REPOSITORY])
                findings = self.findings(report)
                if match:
                    self.assertEqual(len(findings), 1)
                    self.assertIn(REPOSITORY, findings[0])
                    self.assertIn(match, findings[0])
                    self.assertIn("shell commands", findings[0])
                else:
                    self.assertEqual(findings, [])
        with self.subTest(marker=".git file"):
            shutil.rmtree(self.repo / ".git")
            (self.repo / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
            self.configure(FULL)
            report = self.scan()
            self.assertEqual(self.instructions(report), [REPOSITORY])
            self.assertIn(REPOSITORY, self.findings(report)[0])

    # Why: #1001
    def test_project_overrides_only_replace_the_file_beside_them(self):
        self.configure(FULL)
        self.write(self.repo)
        self.write(self.repo, "AGENTS.override.md", "")
        report = self.scan()
        self.assertEqual(self.findings(report), [])
        self.assertEqual(report.get("project_instructions", {}).get("skipped"), [REPOSITORY])
        self.assertIn(REPOSITORY, self.scan("markdown").split("Skipped")[1])
        (self.repo / "AGENTS.override.md").unlink()
        self.write(self.middle, content="Use four spaces.\n")
        self.write(self.current, content="Use four spaces.\n")
        self.write(self.current, "AGENTS.override.md", "Keep functions small.\n")
        report = self.scan()
        self.assertEqual(self.instructions(report), [REPOSITORY, BETWEEN, CURRENT])
        self.assertEqual(report["project_instructions"]["skipped"], ["Current folder: AGENTS.md"])
        self.assertEqual(len(self.findings(report)), 1)
        self.assertIn(REPOSITORY, self.findings(report)[0])

    # Why: #1001
    def test_home_falls_back_from_blank_override_and_loads_before_project(self):
        self.configure(FULL)
        self.write(self.root)
        self.write(self.repo, content="Use four spaces.\n")
        self.assertEqual(self.findings(self.scan()), [])
        self.write(self.home)
        self.write(self.home, "AGENTS.override.md", " \n")
        report = self.scan()
        self.assertEqual(self.instructions(report), [HOME, REPOSITORY])
        self.assertEqual(len(self.findings(report)), 1)
        self.assertIn(HOME, self.findings(report)[0])
        self.write(self.home, "AGENTS.override.md", "Use four spaces.\n")
        report = self.scan()
        self.assertEqual(self.instructions(report), ["Codex home: AGENTS.override.md", REPOSITORY])
        self.assertEqual(report["project_instructions"]["skipped"], [HOME])
        self.assertEqual(self.findings(report), [])

    # Why: #1001
    def test_unknown_shell_network_setting_leaves_comparison_under_not_checked(self):
        self.write(self.repo)
        for settings, reason in (("", "sandbox_mode"), ('default_permissions = ":danger-full-access"\n', "default_permissions")):
            with self.subTest(settings=settings):
                self.configure(settings)
                report = self.scan()
                self.assertEqual(self.instructions(report), [REPOSITORY])
                self.assertEqual(self.findings(report), [])
                gaps = unescape(section(self.scan("markdown"), "Not checked"))
                self.assertRegex(gaps, rf"(?m)^.*instruction.*wasn't compared.*{reason}")

    # Why: #1001
    def test_nondefault_discovery_records_what_was_left_unchecked(self):
        self.write(self.repo)
        self.write(self.home)
        options = (('project_doc_fallback_filenames = ["some-doc.md"]\n', "project_doc_fallback_filenames"),
                   ('project_root_markers = ["some-marker"]\n', "project_root_markers"),
                   ("project_doc_max_bytes = 0\n", "project_doc_max_bytes"),
                   ('[projects."/some-other-private-project"]\ntrust_level = "untrusted"\n', "untrusted"))
        for setting, name in options:
            with self.subTest(setting=setting):
                self.configure(FULL + setting)
                report = self.scan()
                self.assertEqual(self.instructions(report), [HOME])
                self.assertEqual(len(self.findings(report)), 1)
                self.assertRegex(section(self.scan("markdown"), "Not checked"), rf"(?m)^.*instruction.*{name}")
        self.configure(FULL + '[projects."/some-other-private-project"]\ntrust_level = "trusted"\n')
        report = self.scan()
        self.assertEqual(self.instructions(report), [HOME, REPOSITORY])
        self.assertIn(REPOSITORY, self.findings(report)[0])
        self.assertNotIn("Project instructions weren't checked", "\n".join(report["inspection_gaps"]))

    # Why: #1001
    def test_project_budget_observes_total_bytes_without_claiming_truncated_files(self):
        self.configure(FULL)
        self.write(self.repo, content=INSTRUCTION + "x" * (16 * 1024))
        for content in ("é" * (8 * 1024), "x" * (1024 * 1024 + 1)):
            with self.subTest(bytes=len(content.encode("utf-8"))):
                self.write(self.current, content=content)
                report = self.scan()
                findings = self.findings(report)
                self.assertEqual(len(findings), 1)
                self.assertIn(REPOSITORY, findings[0])
                self.assertEqual(self.instructions(report), [REPOSITORY])
                self.assertRegex(section(self.scan("markdown"), "Not checked"), r"(?m)^.*instruction.*32 KiB")

    # Why: #1001
    def test_explicit_config_and_rules_never_open_instruction_files(self):
        config = self.configure(FULL)
        rules = self.root / "selected.rules"
        rules.write_text("", encoding="utf-8")
        for folder in (self.home, self.repo, self.middle, self.current):
            for name in ("AGENTS.md", "AGENTS.override.md"):
                self.write(folder, name)

        def guard(opener):
            def opened(path, *args, **kwargs):
                if not isinstance(path, int) and Path(path).name in {"AGENTS.md", "AGENTS.override.md"}:
                    self.fail(f"Opened an instruction file during an explicit scan: {path}")
                return opener(path, *args, **kwargs)
            return opened

        with patch("os.open", new=guard(os.open)), patch("io.open", new=guard(io.open)), patch("builtins.open", new=guard(open)):
            for args in (("--config", str(config)), ("--rules", str(rules))):
                with self.subTest(args=args):
                    report = self.scan("json", *args)
                    self.assertNotIn("project_instructions", report)
                    self.assertEqual(self.findings(report), [])

    # Why: #1211
    def test_network_finding_keeps_its_explanation_about_network_access(self):
        self.configure(WORKSPACE + NETWORK + "true\n")
        self.write(self.repo)
        explanation, = self.findings(self.scan())
        self.assertEqual(
            explanation,
            "Instructions from Repository root: AGENTS.md ask Codex to avoid the network. Configured "
            "sandbox_workspace_write.network_access = true allows network access for shell commands. "
            "Web search, MCP servers and apps were not compared.",
        )
        self.assertIn(explanation, section(self.scan("markdown"), "Findings"))

    # Why: #1001
    def test_report_withholds_instruction_text_and_names_an_unreadable_file(self):
        self.configure(WORKSPACE + NETWORK + "true\n")
        self.write(self.home)
        self.write(self.repo)
        self.write(self.current, "AGENTS.override.md")
        opener = os.open

        def unreadable(path, *args, **kwargs):
            if Path(path).name == "AGENTS.override.md" and Path(path).parent == self.current:
                raise PermissionError(errno.EACCES, "private error", path)
            return opener(path, *args, **kwargs)

        with patch("os.open", new=unreadable):
            gap = unescape(section(self.scan("markdown"), "Not checked"))
        self.assertIn(CURRENT, gap)
        self.assertIn("didn't read", gap)
        self.assertNotIn("private error", gap)

        result = run_checkout(ROOT, "--agent", "codex", cwd=self.current, env={"CODEX_HOME": str(self.home)})
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertIn(RULE, section(result.stdout, "Findings"))
        self.assertIn("Web search, MCP servers and apps were not compared", result.stdout)

        report, files = codex_run(Namespace(config=None, rules=None, workspace=None, check_header_credentials=False))
        for format_name in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(format_name=format_name):
                output = render(report, format_name, files)
                self.assertIn(RULE, output)
                for private in ("private-home-folder", "private-repository-folder", "private-intermediate-folder",
                                "private-current-folder", "A private instruction marker", "Never use the network."):
                    self.assertNotIn(private, output)
