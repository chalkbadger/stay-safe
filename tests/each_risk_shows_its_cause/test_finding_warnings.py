from html import unescape
import json

from scripts.report_size import findings
from tests.support import ROOT, ConfigCase, run_home

DATA = ROOT / "stay_safe" / "stay-safe-v1.json"
WARNING_URL = "https://chalkbadger.com/#warnings/"
INCIDENT_URL = "https://chalkbadger.com/#questions/"


class FindingWarningTests(ConfigCase):
    def scan(self, *args):
        return run_home(self.root, *args, STAY_SAFE_TEST_NO_NETWORK="1")

    def write_data(self, warning_id, rule, existing):
        data = json.loads(DATA.read_bytes())
        data["incidents"][existing] = {"title": "Already cited", "url": INCIDENT_URL + existing.lower()}
        data["finding_warnings"] = [
            {"id": warning_id, "rule_ids": [rule + "_extra", rule], "incidents": [existing, "I72", "I72"]},
            {"id": "CBW-2026-9999", "rule_ids": [rule + "_extra"], "incidents": ["I72"]},
        ]
        return self.config(json.dumps(data), "warnings.json")

    def assert_warning_beside_finding(self, args, rule, warning_id, existing):
        data = self.write_data(warning_id, rule, existing)
        expected = f"chalkbadger warning [{warning_id}]({WARNING_URL}{warning_id}). Incident [I72]({INCIDENT_URL}i72)."
        results = {}
        for fmt in ("markdown", "json", "sarif"):
            run = self.scan(*args, "--data", str(data), "--format", fmt)
            baseline = self.scan(*args, "--data", str(DATA), "--format", fmt)
            self.assertEqual((baseline.returncode, baseline.stderr), (0, ""))
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assertNotIn("CBW-2026-9999", run.stdout)
            results[fmt] = baseline.stdout, run.stdout

        before, after = results["markdown"]
        (key, blocks), = [(key, blocks) for key, blocks in findings(before).items() if key[0] == rule]
        (title, block), = blocks
        self.assertIn(existing, block)
        self.assertEqual(after.count(expected), 1)
        (new_title, new_block), = findings(after)[key]
        self.assertEqual(new_title, title)
        self.assertEqual(new_block.replace("\n\n" + expected, "", 1), block)
        self.assertEqual(after.replace("\n\n" + expected, "", 1).replace(data.name, DATA.name), before)

        before, after = map(json.loads, results["json"])
        finding = self.assert_finding(after, *key)
        self.assertEqual(finding["explanation"].split("\n\n")[-1], expected)
        finding["explanation"] = finding["explanation"].removesuffix("\n\n" + expected)
        after["chalkbadger_data"]["location"] = DATA.name
        self.assertEqual(after, before)

        before, after = map(json.loads, results["sarif"])
        result, = [item for item in after["runs"][0]["results"] if item["ruleId"] == rule]
        plain = f"chalkbadger warning {warning_id} ({WARNING_URL}{warning_id}). Incident I72 ({INCIDENT_URL}i72)."
        message = result["message"]
        self.assertTrue(message["text"].endswith("\n\n" + plain), message)
        original = message["text"].removesuffix("\n\n" + plain)
        markdown, separator, warning = message.pop("markdown").rpartition("\n\n")
        self.assertEqual((unescape(markdown), separator, warning), (original, "\n\n", expected))
        message["text"] = original
        self.assertEqual(after, before)

    # Why: #1185
    def test_claude_hook_keeps_its_existing_citations_and_links_the_matching_warning(self):
        config = self.config('{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"true"}]}]}}',
                             "settings.json")
        self.assert_warning_beside_finding(("--agent", "claude", "--config", str(config)),
                                          "configured_program", "CBW-2026-0002", "I19")

    # Why: #1185
    def test_codex_saved_approval_keeps_its_existing_citations_and_links_the_matching_warning(self):
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        self.assert_warning_beside_finding(("--agent", "codex", "--rules", str(rules)),
                                          "saved_approval", "CBW-2026-0006", "I26")

    # Why: #1185
    def test_unmatched_rule_leaves_reports_unchanged_from_version_one_without_the_field(self):
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        selected = self.write_data("CBW-2026-0002", "saved_approval_extra", "I26")
        data = json.loads(selected.read_bytes())
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                args = ("--agent", "codex", "--rules", str(rules), "--data", str(selected), "--format", fmt)
                selected.write_text(json.dumps(data), encoding="utf-8")
                with_warnings = self.scan(*args)
                selected.write_text(json.dumps({key: value for key, value in data.items() if key != "finding_warnings"}),
                                    encoding="utf-8")
                without_warnings = self.scan(*args)
                self.assertEqual((with_warnings.returncode, with_warnings.stderr), (0, ""))
                self.assertEqual((with_warnings.returncode, with_warnings.stdout, with_warnings.stderr),
                                 (without_warnings.returncode, without_warnings.stdout, without_warnings.stderr))

    # Why: #1185
    def test_selected_data_rejects_warning_links_outside_the_fixed_site(self):
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        path = self.write_data("CBW-2026-0006", "saved_approval", "I26")
        data = json.loads(path.read_bytes())
        data["finding_warnings"][0]["id"] = "CBW-2026-0006](https://example.invalid/)"
        path.write_text(json.dumps(data), encoding="utf-8")
        run = self.scan("--agent", "codex", "--rules", str(rules), "--data", str(path), "--format", "json")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("invalid structure", run.stdout)
        self.assertNotIn("example.invalid", run.stdout)
        finding, = self.findings_for_rule(json.loads(run.stdout), "saved_approval")
        self.assertEqual(finding["incidents"], ["I26", "I30"])
