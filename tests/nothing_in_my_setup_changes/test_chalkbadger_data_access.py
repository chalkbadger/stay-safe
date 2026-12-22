import json
import subprocess
import sys

from tests.nothing_in_my_setup_changes.process_support import trapped_run
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath

FILE = "stay-safe-v1.json"
URL = "https://chalkbadger.com/data/" + FILE
FETCH_TRAP = """
import http.client
import io
import json
import sys

requests = []
writes = []

def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
    if event == "open" and args[2] & 3:
        writes.append(str(args[0]))
        raise AssertionError("Unexpected write")

class Response(io.BytesIO):
    status = int(sys.argv[2])

class Connection:
    def __init__(self, host, **kwargs):
        self.host = host

    def request(self, method, path, body=None, headers=None):
        requests.append([self.host, method, path, body, headers or {}])

    def getresponse(self):
        return Response(open(sys.argv[1], "rb").read())

    def close(self):
        pass

http.client.HTTPSConnection = Connection
sys.addaudithook(audit)
from stay_safe.cli import main
try:
    status = main(["--agent", "claude", "--fetch-data", "--format", "json"])
    print(json.dumps({"requests": requests, "writes": writes}), file=sys.stderr)
except SystemExit as exc:
    status = exc.code
sys.exit(status)
"""


class ChalkbadgerDataAccessTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude="{}")
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {
            "private-fixture": {"command": "uvx", "args": ["zotero-mcp-server==0.18.1"],
                                "env": {"PRIVATE_FIXTURE": "fixture-secret"}}
        }}), encoding="utf-8")

    # Why: #1104
    def test_bundled_and_selected_data_produce_the_same_matches_without_network(self):
        reports = []
        for number, options in enumerate(((), ("--data", str(ROOT / "stay_safe" / FILE)))):
            run, record = trapped_run(ROOT, self.home, self.root, self.root / f"record-{number}.json",
                                      "--agent", "claude", "--format", "json", *options, forbid_network=True)
            self.assertEqual(record, {"started": [], "status": 0}, run.stderr)
            reports.append(json.loads(run.stdout))
        for report, source in zip(reports, ("bundled", "file")):
            self.assertEqual(report["chalkbadger_data"]["source"], source)
        self.assertEqual(reports[0]["chalkbadger_data"]["published"], reports[1]["chalkbadger_data"]["published"])
        for report in reports:
            entry, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.private-fixture"]
            self.assertEqual(entry["chalkbadger"]["warnings"][0]["id"], "CBW-2026-0003")
        self.assertEqual(reports[0]["catalog"], reports[1]["catalog"])

    # Why: #1104
    def test_opt_in_makes_one_fixed_get_without_setup_data_or_writes(self):
        for code in (200, 302, 503):
            with self.subTest(status=code):
                run = subprocess.run(
                    [sys.executable, "-B", "-c", FETCH_TRAP, str(ROOT / "stay_safe" / FILE), str(code)],
                    cwd=self.root, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(run.returncode, 0 if code == 200 else 2, run.stderr)
                self.assertEqual(json.loads(run.stderr.splitlines()[-1]), {
                    "requests": [["chalkbadger.com", "GET", "/data/" + FILE, None, {}]], "writes": [],
                })
                report = json.loads(run.stdout)
                if code == 200:
                    self.assertEqual(report["chalkbadger_data"]["location"], URL)
                    entry, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.private-fixture"]
                    self.assertEqual(entry["chalkbadger"]["warnings"][0]["state"], "affected")
                else:
                    self.assertTrue(any(f"HTTP {code}" in gap for gap in report["inspection_gaps"]))
                    self.assertFalse(any("chalkbadger" in entry for entry in report["catalog"]))
