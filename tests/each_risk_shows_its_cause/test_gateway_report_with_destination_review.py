import json

from tests.destination_support import GATEWAY, DestinationCase
from tests.support import REPORT, copy_checkout

RUNS = (("--agent", "claude"), (), ("--agent", "claude", "--full"), ("--agent", "claude", "--format", "json"),
        ("--agent", "claude", "--format", "sarif"), ("--agent", "claude", "--save"))


class GatewayReportWithReviewTests(DestinationCase):
    def setUp(self):
        super().setUp()
        self.checkout = copy_checkout(self.root / "stay-safe")
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "config.toml").write_text('approval_policy = "on-request"\n', encoding="utf-8")

    def reports(self):
        outputs = []
        for args in RUNS:
            (self.checkout / REPORT).unlink(missing_ok=True)
            result = self.scan(*args, checkout=self.checkout)
            page = (self.checkout / REPORT).read_bytes() if "--save" in args else None
            outputs.append((args, result.returncode, result.stdout, result.stderr, page))
        return outputs

    def assert_gateway_warning(self, outputs):
        for args, status, stdout, stderr, page in outputs:
            with self.subTest(args=args):
                self.assertIn(status, (2, 3), stderr)
                if args in ((), ("--agent", "claude")):
                    lines = stdout.splitlines()
                    self.assertEqual(lines[:len(GATEWAY)], GATEWAY)
                else:
                    self.assertIn("ANTHROPIC_BASE_URL", stdout)
                self.assertNotIn("gw-one", stdout + stderr)
                self.assertNotIn("gw-two", stdout + stderr)
                if page is not None:
                    self.assertIn(b"ANTHROPIC_BASE_URL", page)
                if "json" in args:
                    self.assertIn("model_gateway", [risk["rule"] for risk in json.loads(stdout)["risks"]])

    # Why: #1911
    def test_ordinary_reports_are_identical_with_and_without_a_saved_destination_review(self):
        self.settings("https://gw-one.example.test")
        without = self.reports()
        self.assert_gateway_warning(without)
        self.save()
        self.assertEqual(self.reports(), without)
        self.settings("https://gw-two.example.test/v2")
        changed = self.reports()
        self.assert_gateway_warning(changed)
        result = self.destination("delete")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.reports(), changed)
