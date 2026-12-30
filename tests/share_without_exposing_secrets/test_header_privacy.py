import io
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import ConfigCase, closing_line, REPORT, copy_checkout, run_checkout


class HeaderPrivacyTests(ConfigCase):
    # Why: #358
    def test_checked_header_values_and_private_names_stay_out_of_every_cli_output(self):
        path = self.config('[mcp_servers.example]\nurl="https://example.invalid"\n'
                           'http_headers={Authorization="Bearer secretSeed.123", X-Seed-Name="secretSeedValue"}')
        args = ("--config", str(path), "--check-header-credentials")
        checkout = copy_checkout(self.root / "checkout")
        for flags in (("--format", "json"), ("--format", "sarif"), ("--save",)):
            with self.subTest(flags=flags):
                run = run_checkout(checkout, *args, *flags, cwd=checkout)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                outputs = [run.stdout]
                if flags == ("--save",):
                    outputs.append((checkout / REPORT).read_text(encoding="utf-8"))
                for output in outputs:
                    self.assertIn("inline_bearer_token", output)
                    self.assertIn("entry 2", output)
                    self.assertNotIn("seed", (output + run.stderr).lower())
        terminal, errors = io.StringIO(), io.StringIO()
        with patch.object(terminal, "isatty", return_value=True), redirect_stdout(terminal), redirect_stderr(errors):
            self.assertEqual(main(["--full", *args]), 2)
        self.assertIn("Sharing this file would also share", terminal.getvalue())
        self.assertIn("entry 2", terminal.getvalue())
        self.assertNotIn("seed", (terminal.getvalue() + errors.getvalue()).lower())
