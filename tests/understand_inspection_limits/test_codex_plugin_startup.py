from datetime import date, timedelta
import json

from tests.chalkbadger_signature_support import signed_data
from tests.codex_plugin_startup_support import CodexStartupCase


class CodexPluginStartupTests(CodexStartupCase):
    def test_startup_summarizes_the_same_first_finding_as_the_cli(self):
        message = self.startup(200)
        scan = self.cli()
        self.assertEqual(scan.returncode, 0, scan.stderr)
        self.assertEqual(json.loads(scan.stdout)["risks"][0]["rule"], "legacy_sandbox_credential_reads")
        self.assertIn("Legacy sandbox credential reads finding in Codex settings.", message)

    # Why: #1164
    def test_startup_keeps_the_first_finding_when_the_local_scan_is_incomplete(self):
        (self.home / ".codex" / "hooks.json").write_text("{", encoding="utf-8")
        self.assertIn("Legacy sandbox credential reads finding in Codex settings. Local scan incomplete.",
                      self.startup(200))

    def test_startup_puts_the_affected_warning_before_ordinary_findings_and_shows_the_data_date(self):
        self.pin("1.19.0")
        message = self.startup(200)
        report = json.loads(self.cli().stdout)
        entry, = [entry for entry in report["catalog"] if entry["name"] == "mcp_servers.fixture-server-name"]
        self.assertEqual(entry["chalkbadger"]["warnings"][0]["id"], "CBW-2026-0007")
        published = json.loads(self.fixture_payload)["published"]
        self.assertIn("Stay Safe. A configured MCP pin matches public warning CBW-2026-0007.", message)
        self.assertIn("before v1.20.0. Local scan incomplete. Public data published " + published, message)

    def test_startup_keeps_local_and_public_gaps_visible_and_omits_rejected_warnings(self):
        self.pin("1.19.0")
        self.assertIn("Public data check incomplete", self.startup(503))
        data = json.loads(self.fixture_payload)
        data["published"] = (date.fromisoformat(data["published"]) - timedelta(days=1)).isoformat()
        self.fixture = self.root / "older.signed"
        self.fixture.write_bytes(signed_data(json.dumps(data).encode()))
        message = self.startup(200)
        self.assertIn("Public data check incomplete", message)
        self.assertNotIn("Public data published", message)
        self.assertNotIn("CBW-2026-0007", message)
        self.config.write_text("[invalid fixture-secret", encoding="utf-8")
        self.fixture.write_bytes(signed_data(b"fixture-secret"))
        message = self.startup(200)
        self.assertIn("Local scan incomplete", message)
        self.assertIn("Public data check incomplete", message)

    def test_startup_does_not_alert_for_a_fixed_or_unpinned_server(self):
        settings = self.config.read_text(encoding="utf-8")
        for version in ("1.20.0", None):
            with self.subTest(version=version):
                self.config.write_text(settings, encoding="utf-8")
                self.pin(version)
                message = self.startup(200)
                self.assertNotIn("matches public warning", message)
                self.assertIn("Public data published", message)

    def test_startup_continues_when_the_scanner_is_missing_times_out_or_fails(self):
        for response, expected in (("missing", "install"), ("timeout", "timed out"), ("failed", "Could not run")):
            with self.subTest(response=response):
                self.assertIn(expected, self.startup(response))

    # Why: #1164
    def test_startup_shows_recovery_when_scanner_output_is_unusable(self):
        self.assertIn("Could not read the scanner report", self.startup("unusable"))

    # Why: #1164
    def test_startup_shows_the_update_command_when_the_scanner_rejects_the_option(self):
        self.assertIn("pipx install --force stay-safe", self.startup("unsupported"))

    # Why: #1507
    def test_startup_shows_the_short_screen_and_routes_edits_to_the_terminal(self):
        self.config.write_text('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
                               '[sandbox_workspace_write]\nnetwork_access = true\nwritable_roots = ["/tmp/shared"]\n')
        message = self.startup(200)
        self.assertIn("\nYour agent can do ", message)
        self.assertRegex(message, r"Reach the network +you enabled it for workspace writes")
        self.assertNotIn("Change project files", message)
        self.assertIn("workspace_write_without_prompts", {r["rule"] for r in json.loads(self.cli().stdout)["risks"]})
        self.assertIn("Not checked:", message)
        self.assertIn("Also found:", message)
        self.assertIn("--full", message)
        self.assertIn("terminal", message)
        self.assertLessEqual(len(message), 1200)
        self.assertNotIn("```", message)
        self.assertNotIn("Undo:", message)
        self.assertIn("Stay Safe. Local scan incomplete.", self.startup("older"))
        self.assertIn("Could not read the scanner report", self.startup("oversize"))

    # Why: #1865
    def test_startup_keeps_gateway_warning_with_actions(self):
        self.config.write_text('approval_policy="never"\nsandbox_mode="danger-full-access"\nopenai_base_url="private-url"')
        message = self.startup(200)
        self.assertEqual(message.count("Someone else could control what your agent does."), 1, message)
        self.assertIn("openai_base_url", message)
        self.assertIn("Remove them before you start Codex.", message)
        self.assertIn("Your agent can do", message)
        self.assertNotIn("private-url", message)
