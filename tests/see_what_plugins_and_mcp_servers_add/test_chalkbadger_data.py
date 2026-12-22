from datetime import date, timedelta
import json

from tests.support import ROOT, ConfigCase, agent_home, run_home

WARNING = "CBW-2026-0003"
BADGE = "ASSAY-2026-0012"
INCIDENT = "https://chalkbadger.com/#questions/i72"
WARNING_URL = "https://chalkbadger.com/#warnings/" + WARNING
BADGE_URL = "https://assay.chalkbadger.com/assays/" + BADGE + "/"


class ChalkbadgerDataTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude="{}")
        packages = {
            "affected": "zotero-mcp-server==0.18.1",
            "outside": "zotero-mcp-server==0.17.0",
            "unpinned": "zotero-mcp-server",
            "badged": "awslabs.mysql-mcp-server==1.1.8",
            "older_mysql": "awslabs.mysql-mcp-server==1.1.6",
            "other": "example-server",
        }
        self.config = self.root / ".mcp.json"
        self.config.write_text(json.dumps({"mcpServers": {
            key: {"command": "uvx", "args": [package]} for key, package in packages.items()
        }}), encoding="utf-8")

    def scan(self, fmt, *options):
        return run_home(self.home, "--agent", "claude", "--format", fmt, *options, cwd=self.root)

    # Why: #1104
    def test_matches_are_listed_beside_the_configured_server_in_both_formats(self):
        result = self.scan("json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        servers = {entry["name"].split(".", 1)[1]: entry for entry in report["catalog"]
                   if entry["kind"] == "MCP server"}
        self.assertIn("chalkbadger", servers["affected"])
        for server, state in (("affected", "affected"), ("outside", "not affected"), ("unpinned", "unknown")):
            warning, = servers[server]["chalkbadger"]["warnings"]
            self.assertEqual((warning["id"], warning["state"], warning["url"]), (WARNING, state, WARNING_URL))
            self.assertIn("Stop the server", warning["action"])
            self.assertEqual(warning["incidents"][0]["url"], INCIDENT)
        badge, = servers["badged"]["chalkbadger"]["assays"]
        self.assertEqual((badge["id"], badge["tested"], badge["kind"], badge["url"]),
                         (BADGE, "1.1.8", "Guarded", BADGE_URL))
        self.assertTrue(badge["message"])
        self.assertNotIn("chalkbadger", servers["other"])
        self.assertEqual(report["chalkbadger_data"]["source"], "bundled")
        self.assertRegex(report["chalkbadger_data"]["published"], r"^\d{4}-\d{2}-\d{2}$")

        result = self.scan("markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        for server, state in (("affected", "Affected: 0.18.1"), ("outside", "Not affected"),
                              ("unpinned", "Can't tell because the version isn't pinned")):
            block = result.stdout.split(f"- MCP server `{server}`:", 1)[1].split("\n- ", 1)[0]
            for expected in (WARNING_URL, state, "Stop the server", INCIDENT):
                self.assertIn(expected, block)
        block = result.stdout.split("- MCP server `badged`:", 1)[1].split("\n- ", 1)[0]
        for expected in (BADGE_URL, "Guarded", "tested on 1.1.8"):
            self.assertIn(expected, block)
        self.assertIn("bundled with this release", result.stdout)

    # Why: #1104
    def test_pin_outside_partial_list_stays_unknown_in_both_formats(self):
        result = self.scan("json")
        self.assertEqual(result.returncode, 0, result.stderr)
        entries = {entry["name"]: entry for entry in json.loads(result.stdout)["catalog"]}
        for server, state in (("older_mysql", "unknown"), ("badged", "not affected")):
            warning, = entries[f"mcpServers.{server}"]["chalkbadger"]["warnings"]
            self.assertEqual((warning["id"], warning["state"], warning["fixed"]), ("CBW-2026-0009", state, "1.1.8"))
        result = self.scan("markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        block = result.stdout.split("- MCP server `older_mysql`:", 1)[1].split("\n- ", 1)[0]
        self.assertIn("CBW-2026-0009", block)
        self.assertIn("Can't tell from the listed releases", block)

    # Why: #1104
    def test_boundary_badge_is_enforced_in_both_formats(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_text(encoding="utf-8"))
        pattern = next(assay for assay in data["assays"] if assay["id"] == BADGE)
        pattern["kind"] = "boundary"
        path = self.root / "boundary.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        markdown = self.scan("markdown", "--data", str(path))
        self.assertEqual(markdown.returncode, 0, markdown.stderr)
        self.assertIn("Enforced", markdown.stdout)
        report = json.loads(self.scan("json", "--data", str(path)).stdout)
        server, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.badged"]
        self.assertEqual(server["chalkbadger"]["assays"][0]["kind"], "Enforced")

    # Why: #1104
    def test_unusable_data_is_an_inspection_gap_in_both_formats(self):
        cases = (
            (None, "file is missing"),
            ("<directory>", "could not read"),
            ("bad JSON", "invalid JSON"),
            ('{"format_version":2}', "unsupported format version"),
            ('{"format_version":1}', "invalid structure"),
        )
        for number, (contents, fragment) in enumerate(cases):
            path = self.root / f"data-{number}.json"
            if contents == "<directory>":
                path.mkdir()
            elif contents is not None:
                path.write_text(contents, encoding="utf-8")
            with self.subTest(reason=fragment):
                for fmt in ("json", "markdown"):
                    result = self.scan(fmt, "--data", str(path))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    if fmt == "json":
                        report = json.loads(result.stdout)
                        gap, = [gap for gap in report["inspection_gaps"] if gap.startswith("Chalkbadger data:")]
                        self.assertIn(fragment, gap)
                        self.assertFalse(any("chalkbadger" in entry for entry in report["catalog"]))
                    self.assertIn("matches were not checked", result.stdout)
                    self.assertIn(path.name, result.stdout)
                    self.assertIn(fragment, result.stdout)

    # Why: #1104
    def test_selected_copy_published_before_the_bundle_names_both_dates(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_text(encoding="utf-8"))
        bundled = date.fromisoformat(data["published"])
        path = self.root / "selected.json"
        for offset, status in ((-1, 2), (0, 0), (1, 0)):
            selected = (bundled + timedelta(days=offset)).isoformat()
            data["published"] = selected
            path.write_text(json.dumps(data), encoding="utf-8")
            for fmt in ("markdown", "json"):
                with self.subTest(offset=offset, format=fmt):
                    result = self.scan(fmt, "--data", str(path))
                    self.assertEqual(result.returncode, status, result.stderr)
                    self.assertIn(selected, result.stdout)
                    if status == 2:
                        self.assertIn(bundled.isoformat(), result.stdout)
                        self.assertIn("matches were not checked", result.stdout)
                        self.assertNotIn(WARNING, result.stdout)
                    else:
                        self.assertIn(WARNING, result.stdout)
