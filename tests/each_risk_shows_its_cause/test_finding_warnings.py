from html import unescape
import json

from scripts.report_size import findings
from tests.chalkbadger_signature_support import signed_data
from scripts.report_data import without_finding_warnings
from tests.support import ROOT, ConfigCase, copy_checkout, run_checkout, run_home

DATA = ROOT / "stay_safe" / "stay-safe-v1.json"
WARNING_URL = "https://chalkbadger.com/#warnings/"
INCIDENT_URL = "https://chalkbadger.com/#questions/"


class FindingWarningTests(ConfigCase):
    def scan(self, *args):
        return run_home(self.root, *args, STAY_SAFE_TEST_NO_NETWORK="1", STAY_SAFE_TEST_SIGNED_CATALOG="1")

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
        data.write_bytes(signed_data(data.read_bytes()))
        baseline_data = self.root / DATA.name
        baseline_data.write_bytes(signed_data(without_finding_warnings()))
        expected = f"chalkbadger warning [{warning_id}]({WARNING_URL}{warning_id}). Incident [I72]({INCIDENT_URL}i72)."
        results = {}
        for fmt in ("markdown", "json", "sarif"):
            run = self.scan(*args, "--data", str(data), "--format", fmt)
            baseline = self.scan(*args, "--data", str(baseline_data), "--format", fmt)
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
        return markdown

    # Why: #1185
    def test_claude_hook_keeps_its_existing_citations_and_links_the_matching_warning(self):
        config = self.config('{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"true"}]}]}}',
                             "settings.json")
        self.assert_warning_beside_finding(("--agent", "claude", "--config", str(config)),
                                          "configured_program", "CBW-2026-0002", "I19")

    # Why: #1185
    def test_codex_saved_approval_keeps_its_existing_citations_and_links_the_matching_warning(self):
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        markdown = self.assert_warning_beside_finding(("--agent", "codex", "--rules", str(rules)),
                                                     "saved_approval", "CBW-2026-0006", "I26")
        self.assertEqual(markdown,
                         "A saved approval on line 1 of your rules file says matching commands may run outside "
                         "the sandbox without asking you&#46; It covers every command that starts with its saved "
                         "words&#46; A rule that asks first or forbids the command can override it&#44; and "
                         "stay&#45;safe doesn&#39;t check whether one does&#46;")

    # Why: #1185
    def test_bundled_data_links_the_warning_in_a_settings_only_scan(self):
        checkout = copy_checkout(self.root / "checkout")
        bundle = checkout / "stay_safe" / DATA.name
        bundle.write_bytes(self.write_data("CBW-2026-0006", "saved_approval", "I26").read_bytes())
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        run = run_checkout(checkout, "--agent", "codex", "--rules", str(rules), "--format", "markdown",
                           cwd=self.root, env={"STAY_SAFE_TEST_NO_NETWORK": "1"})
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        blocks, = [blocks for (rule, _), blocks in findings(run.stdout).items() if rule == "saved_approval"]
        (_, block), = blocks
        self.assertIn(f"chalkbadger warning [CBW-2026-0006]({WARNING_URL}CBW-2026-0006).", block)
        self.assertIn("bundled with this release.", run.stdout)

    # Why: #1729
    def test_settings_only_scan_links_the_saved_approval_warnings_in_the_shipped_file(self):
        data = json.loads(DATA.read_bytes())
        warnings = [item["id"] for item in data.get("finding_warnings", [])
                    if "saved_approval" in item["rule_ids"]]
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        run = run_checkout(copy_checkout(self.root / "shipped"), "--agent", "codex", "--rules", str(rules),
                           "--format", "markdown", cwd=self.root, env={"STAY_SAFE_TEST_NO_NETWORK": "1"})
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        blocks, = [blocks for (rule, _), blocks in findings(run.stdout).items() if rule == "saved_approval"]
        (_, block), = blocks
        self.assertEqual(block.count("chalkbadger warning "), len(warnings))
        for identifier in warnings:
            self.assertIn(f"chalkbadger warning [{identifier}]({WARNING_URL}{identifier}).", block)
        if warnings:
            self.assertIn("bundled with this release.", run.stdout)

    # Why: #1185
    def test_unmatched_rule_leaves_reports_unchanged_from_version_one_without_the_field(self):
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', "selected.rules")
        selected = self.write_data("CBW-2026-0002", "saved_approval_extra", "I26")
        data = json.loads(selected.read_bytes())
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                args = ("--agent", "codex", "--rules", str(rules), "--data", str(selected), "--format", fmt)
                selected.write_bytes(signed_data(json.dumps(data).encode()))
                with_warnings = self.scan(*args)
                without_field = {key: value for key, value in data.items() if key != "finding_warnings"}
                selected.write_bytes(signed_data(json.dumps(without_field).encode()))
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
        path.write_bytes(signed_data(json.dumps(data).encode()))
        run = self.scan("--agent", "codex", "--rules", str(rules), "--data", str(path), "--format", "json")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("invalid structure", run.stdout)
        self.assertNotIn("example.invalid", run.stdout)
        finding, = self.findings_for_rule(json.loads(run.stdout), "saved_approval")
        self.assertEqual(finding["incidents"], ["I26", "I30"])
