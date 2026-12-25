import json

from tests.support import ConfigCase, closing_line, ROOT, run_checkout, section


BASE = ('approval_policy="on-request"\napprovals_reviewer="user"\nsandbox_mode="read-only"\nshell_environment_policy.inherit="none"\n'
        'features.apps=false\n[mcp_servers.example]\nurl="https://example.invalid"\ndefault_tools_approval_mode="prompt"\n')
TOKEN = 'Authorization="Bearer synthetic._~+/-9=="'
JSON_REQUEST = 'Accept="application/json"'
OTHER = 'X-Private="synthetic-other"'
CHECK = "--check-header-credentials"


class HeaderCredentialTests(ConfigCase):
    def scan(self, fields, *args, format_name="markdown"):
        return run_checkout(ROOT, "--config", str(self.config(BASE + fields)), *args,
                            "--format", format_name, cwd=self.root)

    # Why: #358
    def test_default_warning_offers_the_local_check(self):
        for entry in (TOKEN, JSON_REQUEST):
            with self.subTest(entry=entry):
                run = self.scan("http_headers={" + entry + "}")
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertIn("mcp_servers.example.http_headers", section(run.stdout, "Not checked"))
                self.assertIn("Run the same command with `--check-header-credentials`", section(run.stdout, "Not checked"))
                self.assertNotIn("Sharing this file would also share", run.stdout)

    # Why: #358
    def test_bearer_finding_explains_moving_and_replacing_the_token(self):
        run = self.scan("http_headers={" + TOKEN + "}", CHECK)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        finding = section(run.stdout, "Findings")
        for wording in ("Sharing this file would also share the bearer token configured for `example`.",
                        "Anyone who gets a working token", "after `Bearer `", "Remove the `Authorization` entry",
                        'bearer_token_env_var = "EXAMPLE_TOKEN"', "[mcp_servers.example]", "only the variable name",
                        "Already shared it?", "Revoke the old token", "earlier copies"):
            self.assertIn(wording, finding)
        fixed = self.scan('bearer_token_env_var="EXAMPLE_TOKEN"', CHECK, format_name="json")
        self.assertEqual((fixed.returncode, fixed.stderr), (0, ""))
        self.assertEqual([r["rule"] for r in json.loads(fixed.stdout)["risks"]], ["legacy_sandbox_credential_reads"])

    # Why: #358
    def test_only_the_known_accept_value_clears_review(self):
        for entry, status in ((JSON_REQUEST, 0), ('Accept="custom-format"', 2), ('Other="application/json"', 2)):
            with self.subTest(entry=entry):
                run = self.scan("http_headers={" + entry + "}", CHECK)
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                if status:
                    gap = section(run.stdout, "Not checked")
                    for wording in ("check entry 1 under `mcp_servers.example.http_headers`", "password or API key",
                                    "someone with the file could use it", "environment variable", "env_http_headers",
                                    "preference", "leave it as it is"):
                        self.assertIn(wording, gap)
                else:
                    self.assertIn("1 finding, 0 things not checked.", run.stdout)

    # Why: #358
    def test_only_authorization_with_a_complete_bearer_value_is_a_finding(self):
        for entry, recognized in (('aUtHoRiZaTiOn="bEaReR  abc=="', True), ('X-Other="Bearer abc"', False),
                                  ('Authorization="Basic abc"', False), ('Authorization="Bearer "', False),
                                  ('Authorization="Bearer a=b"', False), ('Authorization="Bearer a b"', False),
                                  ('Authorization="Bearer K"', False)):
            with self.subTest(entry=entry):
                run = self.scan("http_headers={" + entry + "}", CHECK, format_name="json")
                self.assertEqual(run.stderr, "" if recognized else closing_line(run.stdout))
                report = json.loads(run.stdout)
                self.assertEqual([r["rule"] for r in report["risks"]], (["inline_bearer_token"] if recognized else []) + ["legacy_sandbox_credential_reads"])
                self.assertEqual(len(report["inspection_gaps"]), 0 if recognized else 1)

    # Why: #358
    def test_mixed_tables_keep_positions_snapshots_and_other_results(self):
        first = self.config(BASE + f"http_headers={{{TOKEN},{OTHER}}}\n", "first.toml")
        second = self.config(BASE.replace("example]", '"team.api"]').replace('"prompt"', '"approve"')
                             + f"http_headers={{{OTHER},{TOKEN}}}\n[mcp_servers.broken]\ncommand=7", "second.toml")
        run = run_checkout(ROOT, "--config", str(first), "--config", str(second), CHECK,
                           "--format", "json", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        report = json.loads(run.stdout)
        self.assertCountEqual([(r["rule"], r["entry"]) for r in report["risks"]], [
            ("inline_bearer_token", "config-1:mcp_servers.example.http_headers"),
            ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
            ("legacy_sandbox_credential_reads", "config-2:sandbox_mode"),
            ("inline_bearer_token", 'config-2:mcp_servers."team.api".http_headers'),
            ("automatic_tools", 'config-2:mcp_servers."team.api"')])
        gaps = report["inspection_gaps"]
        self.assertEqual(len(gaps), 3)
        for prefix in ("config-1: Before sharing this file, check entry 2 under mcp_servers.example.http_headers.",
                       'config-2: Before sharing this file, check entry 1 under mcp_servers."team.api".http_headers.',
                       "config-2: An MCP transport is missing"):
            self.assertTrue(any(g.startswith(prefix) for g in gaps), gaps)

    # Why: #358
    def test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check(self):
        run = self.scan('enabled=false\nhttp_headers={' + TOKEN + '}\n[mcp_servers.local]\ncommand="synthetic"\n'
                        'env={Authorization="Bearer synthetic"}', CHECK, format_name="json")
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        report = json.loads(run.stdout)
        self.assertEqual(report["inspection_gaps"], [
            "config-1: mcp_servers.local.env contains inline values. Check the entries for credentials."])
        self.assertNotIn("inline_bearer_token", [r["rule"] for r in report["risks"]])

    # Why: #358
    def test_case_variant_bearers_identify_every_entry_to_remove(self):
        other_bearer = 'authorization="Bearer secondSynthetic"'
        for first, expected in ((TOKEN, "Remove all the listed bearer entries (entry 1, entry 3)"),
                                ('Authorization="Basic opaque"', "Remove the `Authorization` entry (entry 3)")):
            with self.subTest(first=first):
                run = self.scan(f"http_headers={{{first},{OTHER},{other_bearer}}}", CHECK)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                finding = section(run.stdout, "Findings")
                self.assertIn(expected, finding)
                if first == TOKEN:
                    self.assertIn("Revoke each exposed token", finding)
                    self.assertIn("the token you intend to use", finding)
                self.assertIn("check entry 2", section(run.stdout, "Not checked"))
