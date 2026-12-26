from datetime import date, timedelta
import json
import subprocess
import sys

from tests.chalkbadger_signature_support import signed_data
from tests.nothing_in_my_setup_changes.process_support import trapped_run
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath, hang_guard

FILE = "stay-safe-v1.json"
URL = "https://chalkbadger.com/data/" + FILE + ".signed"
FETCH_TRAP = """
import http.client
import io
import json
import os
import sys

requests = []
writes = []
reads = []
timeouts = []

def audit(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system", "os.exec", "os.spawn"):
        raise AssertionError(event)
    if event == "open" and args[2] & 3:
        writes.append(str(args[0]))
        raise AssertionError("Unexpected write")

class Response(io.BytesIO):
    status = int(sys.argv[2])

    def read(self, size=-1):
        reads.append(size)
        return super().read(size)

class Connection:
    def __init__(self, host, **kwargs):
        self.host = host
        timeouts.append(kwargs.get("timeout"))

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
    status = main(sys.argv[3:] or ["--agent", "claude", "--fetch-data", "--format", "json"])
    trace = {"requests": requests, "writes": writes}
    if os.environ.get("STAY_SAFE_TEST_TRACE_RESPONSE") == "1":
        trace.update(reads=reads, timeouts=timeouts)
    print(json.dumps(trace), file=sys.stderr)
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
        data = self.root / "catalog.signed"
        data.write_bytes(signed_data((ROOT / "stay_safe" / FILE).read_bytes()))
        for number, options in enumerate(((), ("--data", str(data)))):
            run, record = trapped_run(ROOT, self.home, self.root, self.root / f"record-{number}.json",
                                      "--agent", "claude", "--format", "json", *options, forbid_network=True,
                                      env={"STAY_SAFE_TEST_SIGNED_CATALOG": "1"})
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
        data = self.root / "catalog.signed"
        older = self.root / "older.json"
        contents = json.loads((ROOT / "stay_safe" / FILE).read_bytes())
        data.write_bytes(signed_data(json.dumps(contents).encode()))
        bundled = date.fromisoformat(contents["published"])
        contents["published"] = (bundled - timedelta(days=1)).isoformat()
        older.write_bytes(signed_data(json.dumps(contents).encode()))
        for code, path, status in ((200, data, 0), (302, data, 2), (503, data, 2), (200, older, 2)):
            with self.subTest(http_status=code, source=path.name):
                run = subprocess.run(
                    [sys.executable, "-B", "-c", FETCH_TRAP, str(path), str(code)],
                    cwd=self.root, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                        "STAY_SAFE_TEST_SIGNED_CATALOG": "1"},
                    capture_output=True, text=True, timeout=hang_guard(),
                )
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertEqual(json.loads(run.stderr.splitlines()[-1]), {
                    "requests": [["chalkbadger.com", "GET", "/data/" + FILE + ".signed", None, {}]], "writes": [],
                })
                report = json.loads(run.stdout)
                if status == 0:
                    self.assertEqual(report["chalkbadger_data"]["location"], URL)
                    entry, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.private-fixture"]
                    self.assertEqual(entry["chalkbadger"]["warnings"][0]["state"], "affected")
                else:
                    gap, = [gap for gap in report["inspection_gaps"] if gap.startswith("Chalkbadger data:")]
                    if code == 200:
                        self.assertIn(contents["published"], gap)
                        self.assertIn(bundled.isoformat(), gap)
                    else:
                        self.assertIn(f"HTTP {code}", gap)
                    self.assertFalse(any("chalkbadger" in entry for entry in report["catalog"]))

    # Why: #1187
    def test_signed_download_is_bounded_and_offline_modes_make_no_request_or_write(self):
        artifact = self.root / "catalog.signed"
        artifact.write_bytes(signed_data((ROOT / "stay_safe" / FILE).read_bytes()))
        for options in ((), ("--data", str(artifact)), ("--fetch-data",)):
            with self.subTest(options=options):
                trap = ("from tests.chalkbadger_signature_support import use_fixture_public_key\n"
                        "use_fixture_public_key()\n" + FETCH_TRAP)
                run = subprocess.run(
                    [sys.executable, "-B", "-c", trap, str(artifact), "200",
                     "--agent", "claude", "--format", "json", *options],
                    cwd=self.root, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                        "STAY_SAFE_TEST_TRACE_RESPONSE": "1"},
                    capture_output=True, text=True, timeout=hang_guard(),
                )
                trace = json.loads(run.stderr.splitlines()[-1])
                if options == ("--fetch-data",):
                    self.assertEqual(trace["requests"], [
                        ["chalkbadger.com", "GET", "/data/stay-safe-v1.json.signed", None, {}],
                    ])
                    self.assertEqual(trace["timeouts"], [5])
                    self.assertTrue(trace["reads"])
                    self.assertTrue(all(size > 0 for size in trace["reads"]))
                    self.assertLessEqual(sum(trace["reads"]), 1_000_531)
                else:
                    self.assertEqual(trace["requests"], [])
                    self.assertEqual(trace["reads"], [])
                self.assertEqual(trace["writes"], [])
                self.assertEqual(run.returncode, 0, run.stderr)
                entry, = [row for row in json.loads(run.stdout)["catalog"]
                          if row["name"] == "mcpServers.private-fixture"]
                self.assertEqual(entry["chalkbadger"]["warnings"][0]["id"], "CBW-2026-0003")
