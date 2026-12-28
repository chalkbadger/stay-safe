import base64
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from stay_safe import chalkbadger_data

from tests.chalkbadger_signature_support import signed_data
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP, FILE
from tests.support import REPORT_BUNDLE, ROOT, ConfigCase, agent_home, fixture_pythonpath, hang_guard

DATE = "2099-01-01"
REVISION = "sha256:" + "b" * 64
WARNING = "CBW-2099-0001"
INCIDENT = "https://chalkbadger.com/#questions/signed-fixture"
BADGE = "ASSAY-2099-0001"
PAYLOAD = json.dumps({
    "format_version": 1, "published": DATE, "revision": REVISION,
    "tools": {"fixture": {"packages": ["npm:fixture-server"]}},
    "warnings": [{
        "package": "npm:fixture-server", "id": WARNING, "title": "Fixture warning",
        "scope": "Local", "status": "Open", "action": "Check the package",
        "url": "https://chalkbadger.com/#warnings/" + WARNING, "versions": ["1.2.3"],
        "fixed": None, "complete": True, "incidents": ["fixture"],
    }],
    "assays": [{
        "tool": "fixture", "id": BADGE, "tested": "1.2.3", "kind": "pattern", "message": "Fixture badge",
        "status": "Current", "url": f"https://assay.chalkbadger.com/assays/{BADGE}/",
    }],
    "incidents": {"fixture": {"title": "Fixture incident", "url": INCIDENT}},
}, indent=2).encode() + b"\n"

TEST_KEY_TRAP = """
from tests.chalkbadger_signature_support import use_fixture_public_key
use_fixture_public_key()
""" + FETCH_TRAP


def envelope(value):
    return b"stay-safe-rsa-v1 " + base64.b64encode(value.to_bytes(384, "big")) + b"\nabc"


class SignatureConformanceTests(unittest.TestCase):
    # Why: #1187
    def test_requires_the_complete_sha256_encoded_block(self):
        block = bytes.fromhex(
            "0001" + "ff" * 330 + "00" + "3031300d060960864801650304020105000420"
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        )
        with patch.object(chalkbadger_data, "pow", create=True) as operation:
            operation.return_value = int.from_bytes(block, "big")
            self.assertEqual(chalkbadger_data.verified_payload(envelope(1)), b"abc")
            for index in range(len(block)):
                with self.subTest(index=index):
                    changed = bytearray(block)
                    changed[index] ^= 1
                    operation.return_value = int.from_bytes(changed, "big")
                    with self.assertRaisesRegex(chalkbadger_data.DataError, "signature verification failed"):
                        chalkbadger_data.verified_payload(envelope(1))

    # Why: #1187
    def test_rejects_representatives_at_or_above_the_modulus_before_the_public_operation(self):
        modulus = chalkbadger_data.RSA_MODULUS
        with patch.object(chalkbadger_data, "pow", create=True, return_value=0) as operation:
            for value in (modulus, modulus + 1):
                with self.assertRaisesRegex(chalkbadger_data.DataError, "signature verification failed"):
                    chalkbadger_data.verified_payload(envelope(value))
            operation.assert_not_called()
            with self.assertRaisesRegex(chalkbadger_data.DataError, "signature verification failed"):
                chalkbadger_data.verified_payload(envelope(modulus - 1))
            operation.assert_called_once_with(modulus - 1, 65537, modulus)


class SignedChalkbadgerDataTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, codex='''
approval_policy = "never"
sandbox_mode = "danger-full-access"

[mcp_servers.signed_fixture]
command = "npx"
args = ["-y", "fixture-server@1.2.3"]
''', claude='{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"fixture-hook"}]}]}}')
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {
            "signed_fixture": {"command": "npx", "args": ["-y", "fixture-server@1.2.3"]},
        }}), encoding="utf-8")
        self.file = self.root / f"{FILE}.signed"

    def scan(self, agent, fmt, source, *, fixture_key=True):
        options = {"file": ["--data", str(self.file)], "download": ["--fetch-data"], "bundled": []}[source]
        if agent == "codex":
            options += ["--config", str(self.home / ".codex" / "config.toml")]
        return subprocess.run(
            [sys.executable, "-B", "-c", TEST_KEY_TRAP if fixture_key else FETCH_TRAP,
             str(self.file), "200", "--agent", agent, "--format", fmt, *options],
            cwd=self.root, env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                "PYTHONPATH": fixture_pythonpath(), "STAY_SAFE_TEST_BUNDLE": REPORT_BUNDLE},
            capture_output=True, text=True, timeout=hang_guard(),
        )

    # Why: #1187
    def test_verified_local_and_downloaded_data_supply_matches_for_both_agents(self):
        self.file.write_bytes(signed_data(PAYLOAD))
        for agent in ("codex", "claude"):
            for source in ("file", "download"):
                for fmt in ("markdown", "json"):
                    with self.subTest(agent=agent, source=source, format=fmt):
                        run = self.scan(agent, fmt, source)
                        self.assertEqual(run.returncode, 0, run.stderr)
                        for item in (WARNING, INCIDENT, BADGE, DATE):
                            self.assertIn(item, run.stdout)
                        if fmt == "json":
                            report = json.loads(run.stdout)
                            provenance = report["chalkbadger_data"]
                            self.assertEqual((provenance["source"], provenance["published"], provenance["revision"]),
                                             (source, DATE, REVISION))
                            matches, = [entry["chalkbadger"] for entry in report["catalog"] if "chalkbadger" in entry]
                            self.assertEqual(matches["warnings"][0]["state"], "affected")
                            self.assertEqual(matches["warnings"][0]["incidents"][0]["url"], INCIDENT)
                            self.assertEqual(matches["assays"][0]["id"], BADGE)

    # Why: #1187
    def test_bad_signatures_preserve_local_findings_and_exclude_matches_and_provenance(self):
        signed = signed_data(PAYLOAD)
        header, _, _ = signed.partition(b"\n")
        for agent in ("codex", "claude"):
            for fmt in ("markdown", "json"):
                baseline = self.scan(agent, fmt, "bundled")
                self.assertEqual(baseline.returncode, 0, baseline.stderr)
                for label, raw, reason, fixture_key in (
                    ("unsigned", PAYLOAD, "missing signature", True),
                    ("malformed", header[:-1] + b"!\n" + PAYLOAD, "invalid signature header", True),
                    ("truncated", header[:-4] + b"\n" + PAYLOAD, "invalid signature header", True),
                    ("wrong line ending", header + b"\r\n" + PAYLOAD, "invalid signature header", True),
                    ("wrong key", signed, "signature verification failed", False),
                    ("changed bytes", signed + b" ", "signature verification failed", True),
                ):
                    self.file.write_bytes(raw)
                    for source in ("file", "download"):
                        with self.subTest(agent=agent, format=fmt, case=label, source=source):
                            run = self.scan(agent, fmt, source, fixture_key=fixture_key)
                            self.assertEqual(run.returncode, 2, run.stderr)
                            self.assertIn(reason, run.stdout)
                            for item in (WARNING, INCIDENT, BADGE, DATE, REVISION):
                                self.assertNotIn(item, run.stdout)
                            if fmt == "json":
                                report = json.loads(run.stdout)
                                self.assertEqual(report["risks"], json.loads(baseline.stdout)["risks"])
                                self.assertTrue(report["risks"])
                                gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("Chalkbadger data:")]
                                self.assertEqual(len(gaps), 1)
                                self.assertIn(reason, gaps[0])
                                self.assertNotIn("published", report["chalkbadger_data"])
                                self.assertNotIn("revision", report["chalkbadger_data"])
                            else:
                                self.assertIn("Not checked", run.stdout)
                                self.assertIn("Package matches were not checked", run.stdout)
                                finding = "finding-1" if agent == "codex" else "claude-code-finding-1"
                                self.assertIn(f"](#{finding})", baseline.stdout)
                                self.assertIn(f"](#{finding})", run.stdout)

    # Why: #1187
    def test_signed_oversized_payload_is_rejected(self):
        self.file.write_bytes(signed_data(b" " * (1_000_001 - len(PAYLOAD)) + PAYLOAD))
        for source in ("file", "download"):
            with self.subTest(source=source):
                run = self.scan("claude", "json", source)
                self.assertEqual(run.returncode, 2, run.stderr)
                report = json.loads(run.stdout)
                self.assertTrue(any("file exceeds 1 MB" in gap for gap in report["inspection_gaps"]))
                self.assertNotIn("published", report["chalkbadger_data"])

    # Why: #1187
    def test_signed_payload_limit_excludes_the_signature_header(self):
        self.file.write_bytes(signed_data(b" " * (1_000_000 - len(PAYLOAD)) + PAYLOAD))
        for source in ("file", "download"):
            with self.subTest(source=source):
                run = self.scan("claude", "json", source)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(WARNING, run.stdout)
