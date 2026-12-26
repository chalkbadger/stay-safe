import json
import subprocess
import sys

from tests.chalkbadger_signature_support import signed_data
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP, FILE, URL
from tests.see_what_plugins_and_mcp_servers_add.test_codex_mcp_packages import BASE, command_server
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath, run_home, hang_guard

DATA = ROOT / "stay_safe" / FILE
WARNING = "CBW-2026-0007"
SERVERS = "".join(f"\n[mcp_servers.{name}]\n" + command_server("npx", "-y", f"@toolbox-sdk/server@{version}")
                  for name, version in (("affected", "1.19.0"), ("fixed", "1.20.0")))


class CodexChalkbadgerDataTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, codex=BASE + SERVERS,
                               claude='{"permissions":{"defaultMode":"default"}}')
        self.config = self.home / ".codex" / "config.toml"
        self.signed = self.root / FILE
        self.signed.write_bytes(signed_data(DATA.read_bytes()))
        self.published = json.loads(DATA.read_bytes())["published"]

    def check_matches(self, report, source, location):
        self.assertEqual(report["chalkbadger_data"]["source"], source)
        self.assertEqual(report["chalkbadger_data"]["location"], location)
        self.assertEqual(report["chalkbadger_data"]["published"], self.published)
        for name, state in (("affected", "affected"), ("fixed", "not affected")):
            entry, = [entry for entry in report["catalog"] if entry["name"] == f"mcp_servers.{name}"]
            warning, = entry["chalkbadger"]["warnings"]
            self.assertEqual((warning["id"], warning["state"], warning["url"]),
                             (WARNING, state, "https://chalkbadger.com/#warnings/" + WARNING))

    def test_selected_and_bundled_data_show_affected_and_fixed_pins(self):
        for args, source in (([], "bundled"), (["--data", str(self.signed)], "file")):
            with self.subTest(source=source):
                scan = run_home(self.home, "--config", str(self.config), "--format", "json", *args, STAY_SAFE_TEST_SIGNED_CATALOG="1")
                self.assertEqual(scan.returncode, 0, scan.stderr)
                self.assertIn("chalkbadger_data", json.loads(scan.stdout))
                self.check_matches(json.loads(scan.stdout), source, FILE)
                scan = run_home(self.home, "--config", str(self.config), "--format", "markdown", *args, STAY_SAFE_TEST_SIGNED_CATALOG="1")
                self.assertEqual(scan.returncode, 0, scan.stderr)
                self.assertIn(self.published, scan.stdout)
                for name, state in (("affected", "Affected: 1.19.0"), ("fixed", "Not affected")):
                    block = scan.stdout.split(f"- MCP server `{name}`:", 1)[1].split("\n- ", 1)[0]
                    self.assertIn(WARNING, block)
                    self.assertIn(state, block)

    # Why: #1186
    def test_toolbox_range_matches_older_pins_and_prereleases_in_both_formats(self):
        cases = (
            ("older", "1.18.0", "affected", "Affected: `<1.20.0`."),
            ("candidate", "1.20.0-rc.1", "affected", "Affected: `<1.20.0`."),
            ("later", "1.21.0", "not affected", "Not affected."),
            ("listed", "1.19.0", "affected", "Affected: 1.19.0."),
            ("tag", "latest", "unknown", "Can't tell because the version isn't pinned."),
        )
        self.config.write_text(BASE + "".join(
            f"\n[mcp_servers.{name}]\n" + command_server("npx", "-y", f"@toolbox-sdk/server@{version}")
            for name, version, _, _ in cases), encoding="utf-8")
        data = json.loads(DATA.read_bytes())
        warning = next(row for row in data["warnings"] if row["id"] == WARNING)
        warning["affected"] = "<1.20.0"
        path = self.root / "range.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        for fmt in ("json", "markdown"):
            scan = run_home(self.home, "--config", str(self.config), "--data", str(path), "--format", fmt, STAY_SAFE_TEST_SIGNED_CATALOG="1")
            self.assertEqual(scan.returncode, 0, scan.stderr)
            for name, _, state, wording in cases:
                with self.subTest(format=fmt, server=name):
                    if fmt == "json":
                        entry, = [row for row in json.loads(scan.stdout)["catalog"]
                                  if row["name"] == f"mcp_servers.{name}"]
                        match, = entry["chalkbadger"]["warnings"]
                        self.assertEqual((match["id"], match["state"], match.get("affected"),
                                          match["versions"], match["fixed"]),
                                         (WARNING, state, "<1.20.0", ["1.19.0"], "1.20.0"))
                    else:
                        block = scan.stdout.split(f"- MCP server `{name}`:", 1)[1].split("\n- ", 1)[0]
                        self.assertIn(WARNING, block)
                        self.assertIn(wording, block)

    def test_missing_or_unusable_local_data_adds_a_gap(self):
        invalid = self.root / "invalid.json"
        invalid.write_bytes(signed_data(b"invalid"))
        for path, reason in ((self.root / "missing.json", "file is missing"), (invalid, "invalid JSON")):
            for fmt in ("json", "markdown"):
                with self.subTest(path=path.name, format=fmt):
                    scan = run_home(self.home, "--config", str(self.config), "--data", str(path), "--format", fmt, STAY_SAFE_TEST_SIGNED_CATALOG="1")
                    self.assertEqual(scan.returncode, 2, scan.stderr)
                    self.assertIn(f"Chalkbadger data: {path.name}: {reason}", scan.stdout)
                    self.assertNotIn(WARNING, scan.stdout)

    def test_one_download_supplies_both_reports_and_marks_a_failed_download_unchecked(self):
        for agents, http_status in ((["codex"], 200), (["codex", "claude"], 200), (["codex", "claude"], 503)):
            with self.subTest(agents=agents, http_status=http_status):
                options = [item for agent in agents for item in ("--agent", agent)]
                scan = subprocess.run([sys.executable, "-B", "-c", FETCH_TRAP, str(self.signed), str(http_status),
                                       "--fetch-data", "--format", "json", *options], cwd=self.root,
                                      env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                           "PYTHONPATH": fixture_pythonpath(), "STAY_SAFE_TEST_SIGNED_CATALOG": "1"},
                                      capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(scan.returncode, 0 if http_status == 200 else 2, scan.stderr)
                trace, = [line for line in scan.stderr.splitlines() if line.startswith("{")]
                self.assertEqual(json.loads(trace), {
                    "requests": [["chalkbadger.com", "GET", "/data/" + FILE + ".signed", None, {}]], "writes": [],
                })
                output = json.loads(scan.stdout)
                reports = [output] if agents == ["codex"] else output["reports"]
                for report in reports:
                    self.assertIn("chalkbadger_data", report)
                    self.assertEqual(report["chalkbadger_data"]["location"], URL)
                    if http_status == 503:
                        self.assertTrue(any("download returned HTTP 503" in gap for gap in report["inspection_gaps"]))
                        self.assertFalse(any("chalkbadger" in entry for entry in report["catalog"]))
                    elif report["harness"] == "Codex":
                        self.check_matches(report, "download", URL)
                    else:
                        self.assertEqual(report["chalkbadger_data"]["published"], self.published)
