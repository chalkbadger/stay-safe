import io
import json
import os
import re
from contextlib import redirect_stderr, redirect_stdout
from html import unescape
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import ConfigCase, REPORT, closing_line, section


PLAN_LIMIT = "Plan mode can still edit files and run commands that write when the sandbox allows it."
READ_ONLY_ADVICE = "Start Codex with --sandbox read-only to limit writes during planning."


class CodexPlanModeTests(ConfigCase):
    def scan(self, args, *options, terminal=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch.object(out, "isatty", return_value=terminal):
            status = main([*args, *options])
        return status, out.getvalue(), err.getvalue()

    def reports(self, args):
        with patch("stay_safe.save.ROOT", self.root):
            status, markdown, error = self.scan(args, "--save")
        self.assertEqual(status, 2)
        self.assertEqual(error, closing_line(markdown))
        yield "Markdown", section(markdown, "Your setup").replace("`", "").replace("**", "")
        html = (self.root / REPORT).read_text(encoding="utf-8")
        html_setup = html.split('<h2 id="your-setup">Your setup</h2>', 1)[1].split("<h2", 1)[0]
        yield "HTML", unescape(re.sub(r"<[^>]+>", "", html_setup))
        _, plain, _ = self.scan(args, "--full", terminal=True)
        yield "terminal text", plain.split("\nYour setup\n", 1)[1].split("\nSources\n", 1)[0]
        _, rendered, _ = self.scan(args, "--format", "json")
        yield "JSON", json.loads(rendered)["catalog"]

    def sandbox_rows(self, setup):
        if isinstance(setup, list):
            return {row["source"]: json.dumps(row) for row in setup if row["name"] == "sandbox_mode"}
        groups = re.split(r"Config file (config-\d+):", setup)
        return {
            source: next(line for line in group.splitlines() if line.removeprefix("- ").removeprefix("• ").startswith("Sandbox:"))
            for source, group in zip(groups[1::2], groups[2::2]) if "Sandbox:" in group
        }

    # Why: #1111
    def test_each_explicit_writable_snapshot_gives_plan_mode_advice_in_setup(self):
        settings = (
            ('sandbox_mode = "workspace-write"', "workspace-write", True),
            ('sandbox_mode = "read-only"', "read-only", False),
            ('sandbox_mode = "danger-full-access"', "danger-full-access", True),
            ('sandbox_mode = "workspace-write"\ndefault_permissions = "custom"', "workspace-write", False),
            ('sandbox_mode = "workspace-write"\ndefault_permissions = ":danger-full-access"', "workspace-write", False),
            ('sandbox_mode = "danger-full-access"\nprofile = "work"\n[profiles.work]\nsandbox_mode = "read-only"',
             "danger-full-access", False),
            ('sandbox_mode = "external-sandbox"', None, False),
            ('sandbox_mode = false', None, False),
            ('default_permissions = ":danger-full-access"', None, False),
            ('[tui]\nsandbox_mode = "workspace-write"', None, False),
            ('', None, False),
        )
        args = ["--agent", "codex"]
        for index, (content, _, _) in enumerate(settings, 1):
            args.extend(("--config", str(self.config(content, f"snapshot-{index}.toml"))))

        for format_name, setup in self.reports(args):
            rows = self.sandbox_rows(setup)
            for index, (_, mode, expect_advice) in enumerate(settings, 1):
                source = f"config-{index}"
                with self.subTest(format=format_name, source=source):
                    if mode is None:
                        self.assertNotIn(source, rows)
                    else:
                        self.assertIn(mode, rows[source])
                        check = self.assertIn if expect_advice else self.assertNotIn
                        check(PLAN_LIMIT, rows[source])
                        check(READ_ONLY_ADVICE, rows[source])
            with self.subTest(format=format_name, placement="sandbox rows"):
                self.assertEqual(str(setup).count("--sandbox read-only"),
                                 sum(row.count("--sandbox read-only") for row in rows.values()))

        _, sarif, _ = self.scan(args, "--format", "sarif")
        self.assertNotIn("Plan mode can still", sarif)

    # Why: #1111
    def test_discovered_sandbox_advice_formats_the_flag_for_each_report(self):
        home = self.root / "home"
        codex = home / ".codex"
        codex.mkdir(parents=True)
        (codex / "config.toml").write_text('sandbox_mode = "workspace-write"\n', encoding="utf-8")
        args = ["--agent", "codex"]
        with patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home), "CODEX_HOME": ""}), \
                patch("stay_safe.save.ROOT", self.root):
            _, markdown, _ = self.scan(args, "--save")
            _, terminal, _ = self.scan(args, "--full", terminal=True)
            _, rendered, _ = self.scan(args, "--format", "json")
        html = (self.root / REPORT).read_text(encoding="utf-8")
        rows = {
            "Markdown": next(line for line in section(markdown, "Your setup").splitlines() if line.startswith("- Sandbox:")),
            "HTML": next(line for line in html.splitlines() if line.startswith("<li>Sandbox:")),
            "terminal text": next(line for line in terminal.splitlines() if line.startswith("• Sandbox:")),
            "JSON": next(json.dumps(entry) for entry in json.loads(rendered)["catalog"] if entry["name"] == "sandbox_mode"),
        }
        for format_name, flag in (("Markdown", "`--sandbox read-only`"), ("HTML", "<code>--sandbox read-only</code>"),
                                  ("terminal text", "--sandbox read-only"), ("JSON", "--sandbox read-only")):
            with self.subTest(format=format_name):
                self.assertIn("workspace-write", rows[format_name])
                self.assertIn(PLAN_LIMIT, rows[format_name])
                self.assertIn(f"Start Codex with {flag} to limit writes during planning.", rows[format_name])
