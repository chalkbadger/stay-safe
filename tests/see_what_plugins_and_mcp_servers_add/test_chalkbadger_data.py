from datetime import date, timedelta
import json

from tests.chalkbadger_signature_support import signed_data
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
        return run_home(self.home, "--agent", "claude", "--format", fmt, *options, cwd=self.root,
                        STAY_SAFE_TEST_SIGNED_CATALOG="1")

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

    def partial_mysql_list(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        warning = next(row for row in data["warnings"] if row["id"] == "CBW-2026-0009")
        warning.pop("affected", None)
        path = self.root / "partial.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        return "--data", str(path)

    # Why: #1104
    def test_pin_outside_partial_list_stays_unknown_in_both_formats(self):
        options = self.partial_mysql_list()
        result = self.scan("json", *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        entries = {entry["name"]: entry for entry in json.loads(result.stdout)["catalog"]}
        for server, state in (("older_mysql", "unknown"), ("badged", "not affected")):
            warning, = entries[f"mcpServers.{server}"]["chalkbadger"]["warnings"]
            self.assertEqual((warning["id"], warning["state"], warning["fixed"]), ("CBW-2026-0009", state, "1.1.8"))
        result = self.scan("markdown", *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        block = result.stdout.split("- MCP server `older_mysql`:", 1)[1].split("\n- ", 1)[0]
        self.assertIn("CBW-2026-0009", block)
        self.assertIn("Can't tell from the listed releases", block)

    # Why: #1186
    def test_mysql_pins_at_or_after_the_fix_are_not_affected_in_both_formats(self):
        self.config.write_text(json.dumps({"mcpServers": {
            name: {"command": "uvx", "args": [f"awslabs.mysql-mcp-server=={version}"]}
            for name, version in (("fixed", "1.1.8"), ("later", "1.1.9"))
        }}), encoding="utf-8")
        options = self.partial_mysql_list()
        for fmt in ("json", "markdown"):
            result = self.scan(fmt, *options)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("fixed", "later"):
                with self.subTest(format=fmt, server=name):
                    if fmt == "json":
                        entry, = [row for row in json.loads(result.stdout)["catalog"]
                                  if row["name"] == f"mcpServers.{name}"]
                        warning, = entry["chalkbadger"]["warnings"]
                        self.assertEqual((warning["id"], warning["state"], warning["fixed"]),
                                         ("CBW-2026-0009", "not affected", "1.1.8"))
                        self.assertNotIn("affected", warning)
                    else:
                        block = result.stdout.split(f"- MCP server `{name}`:", 1)[1].split("\n- ", 1)[0]
                        self.assertIn("CBW-2026-0009", block)
                        self.assertIn("Not affected. First fixed release: 1.1.8.", block)

    # Why: #1186
    def test_mysql_pin_equal_to_a_post_release_fix_is_not_affected_in_both_formats(self):
        fixed = "1.1.8.post1"
        self.config.write_text(json.dumps({"mcpServers": {
            "mysql": {"command": "uvx", "args": [f"awslabs.mysql-mcp-server=={fixed}"]},
        }}), encoding="utf-8")
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        next(row for row in data["warnings"] if row["id"] == "CBW-2026-0009")["fixed"] = fixed
        path = self.root / "post-release.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        result = self.scan("json", "--data", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        entry, = [row for row in json.loads(result.stdout)["catalog"] if row["name"] == "mcpServers.mysql"]
        warning, = entry["chalkbadger"]["warnings"]
        self.assertEqual((warning["id"], warning["state"], warning["fixed"]), ("CBW-2026-0009", "not affected", fixed))
        result = self.scan("markdown", "--data", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("CBW-2026-0009", result.stdout)
        self.assertIn(f"Not affected. First fixed release: {fixed}.", result.stdout)

    # Why: #1186
    def test_listed_docker_digest_stays_affected_in_both_formats(self):
        digest = "sha256:" + "a" * 64
        self.config.write_text(json.dumps({"mcpServers": {
            "image": {"command": "docker", "args": ["run", "-i", "--rm", f"mcp/example@{digest}"]},
        }}), encoding="utf-8")
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        data["tools"]["example"] = {"packages": ["docker:mcp/example"]}
        warning_id = "CBW-2026-0999"
        data["warnings"].append({
            "id": warning_id, "package": "docker:mcp/example", "versions": [digest], "fixed": None,
            "title": "Test image warning", "scope": "Test image", "status": "Open", "action": "Review the image",
            "url": f"https://chalkbadger.com/#warnings/{warning_id}", "complete": False, "incidents": [],
        })
        path = self.root / "docker.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        result = self.scan("json", "--data", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        entry, = [row for row in json.loads(result.stdout)["catalog"] if row["name"] == "mcpServers.image"]
        warning, = entry["chalkbadger"]["warnings"]
        self.assertEqual((warning["id"], warning["state"], warning["versions"]), (warning_id, "affected", [digest]))
        result = self.scan("markdown", "--data", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(warning_id, result.stdout)
        self.assertIn(f"Affected: {digest}.", result.stdout)

    # Why: #1186
    def test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice(self):
        self.config.write_text(json.dumps({"mcpServers": {
            name: {"command": "uvx", "args": [f"awslabs.mysql-mcp-server{spec}"]}
            for name, spec in (("older", "==1.1.6"), ("later", "==1.1.9"), ("ranged", ">=1.1.6"))
        }}), encoding="utf-8")
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        next(row for row in data["warnings"] if row["id"] == "CBW-2026-0009")["affected"] = "<=1.1.7"
        path = self.root / "range.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        options = ("--data", str(path))
        for fmt in ("json", "markdown"):
            result = self.scan(fmt, *options)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name, state, wording in (("older", "affected", "Affected: `<=1.1.7`."),
                                         ("later", "not affected", "Not affected."),
                                         ("ranged", "unknown", "Can't tell because the version isn't pinned.")):
                with self.subTest(format=fmt, server=name):
                    if fmt == "json":
                        entry, = [row for row in json.loads(result.stdout)["catalog"]
                                  if row["name"] == f"mcpServers.{name}"]
                        warning, = entry["chalkbadger"]["warnings"]
                        self.assertEqual((warning["id"], warning["state"], warning.get("affected"),
                                          warning["versions"], warning["fixed"]),
                                         ("CBW-2026-0009", state, "<=1.1.7", ["1.1.7"], "1.1.8"))
                    else:
                        block = result.stdout.split(f"- MCP server `{name}`:", 1)[1].split("\n- ", 1)[0]
                        self.assertIn("CBW-2026-0009", block)
                        self.assertIn(wording, block)
        notice = run_home(self.home, "--agent", "claude", *options, "--startup-summary", cwd=self.root,
                          STAY_SAFE_TEST_SIGNED_CATALOG="1")
        self.assertEqual(notice.returncode, 0, notice.stderr)
        self.assertTrue(notice.stdout.startswith("Stay Safe. A configured MCP pin matches public warning CBW-2026-0009."),
                        notice.stdout)

    # Why: #1186
    def test_invalid_affected_range_rejects_the_selected_data_in_both_formats(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        warning = next(row for row in data["warnings"] if row["id"] == "CBW-2026-0009")
        path = self.root / "invalid-range.json"
        for value in (">=1.0", "<latest", None):
            warning["affected"] = value
            path.write_bytes(signed_data(json.dumps(data).encode()))
            for fmt in ("json", "markdown"):
                with self.subTest(format=fmt, affected=value):
                    result = self.scan(fmt, "--data", str(path))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("Chalkbadger data: invalid-range.json: invalid structure", result.stdout)
                    self.assertIn("Package matches were not checked", result.stdout)
                    self.assertNotIn("CBW-2026-0009", result.stdout)
                    if fmt == "json":
                        self.assertFalse(any("chalkbadger" in row for row in json.loads(result.stdout)["catalog"]))

    # Why: #1104
    def test_boundary_badge_is_enforced_in_both_formats(self):
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_text(encoding="utf-8"))
        pattern = next(assay for assay in data["assays"] if assay["id"] == BADGE)
        pattern["kind"] = "boundary"
        path = self.root / "boundary.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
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
                path.write_bytes(signed_data(contents.encode()))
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
            path.write_bytes(signed_data(json.dumps(data).encode()))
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
