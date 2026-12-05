import hashlib
import json
import shutil
from unittest.mock import patch

from stay_safe.provenance import identify
from stay_safe.report import inspect, render
from tests.traceable.git_support import GitCase

LINK_SCOPE = ("Source links point to the reported commit; whether that commit exists in the published "
              "GitHub repository is not checked.")


class RevisionTests(GitCase):
    def test_reports_show_expected_commit_hashes_and_evidence_in_both_formats(self):
        """Both report formats identify the code and link to its commit, never main."""
        checkout = self.checkout()
        revision = self.git(checkout, "rev-parse", "HEAD")
        config = self.config('approval_policy="on-request"\nsandbox_mode="read-only"\n[mcp_servers.docs]\nurl="https://example.invalid/mcp"')
        with patch("stay_safe.report.identify", return_value=identify(checkout)):
            report = inspect([config])
        paths = ("stay_safe/__init__.py", "stay_safe/__main__.py", "stay_safe/codex.py", "stay_safe/codex_rules.py",
                 "stay_safe/provenance.py", "stay_safe/report.py", "stay_safe/rules.py",
                 "harnesses/codex.md", "incidents.md")
        hashes = {p: hashlib.sha256((checkout / p).read_bytes()).hexdigest() for p in paths}
        expected_tool = "sha256:" + hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        expected_rules = "sha256:" + hashes["stay_safe/rules.py"]
        encoded = json.loads(render(report, "json"))
        self.assertEqual(encoded["provenance"], {
            "tool_revision": expected_tool, "rules_revision": expected_rules,
            "source_revision": revision, "source_status": "checkout commit", "local_modifications": "not checked"})
        risk, = [r for r in encoded["risks"] if r["rule"] == "self_described_tools"]
        self.assertEqual((risk["rule"], risk["entry"], risk["configured_evidence"]),
                         ("self_described_tools", "config-1:mcp_servers.docs",
                          ["configured enabled", "HTTP; endpoint withheld", "tool approval: auto (default)"]))
        prefix = "https://github.com/chalkbadger/stay-safe/blob/" + revision + "/"
        self.assertEqual(risk["rule_source"], prefix + "stay_safe/rules.py")
        self.assertEqual(risk["interpretation_source"], prefix + "harnesses/codex.md")
        self.assertEqual(encoded["incident_links"]["I15"].split("#")[0], prefix + "incidents.md")
        markdown = render(report)
        for value in (f"Tool revision: `{expected_tool}`", f"Rules revision: `{expected_rules}`",
                      f"Source revision: `{revision}` (checkout commit).", "Local modifications are not checked.",
                      risk["rule_source"], risk["interpretation_source"],
                      "Configured evidence: configured enabled; HTTP; endpoint withheld; tool approval: auto (default)"):
            self.assertIn(value, markdown)
        self.assertIn(LINK_SCOPE, encoded["scope"])
        self.assertIn("- " + LINK_SCOPE, markdown)
        self.assertNotIn("/blob/main/", markdown, "Markdown evidence links must stay at the report's commit, never moving main.")
        self.assertNotIn("/blob/main/", render(report, "json"), "JSON evidence links must stay at the report's commit, never moving main.")

    def test_local_edits_change_hashes_but_never_claim_a_clean_checkout(self):
        """Editing local files changes their fingerprints; the report does not certify an unmodified checkout."""
        checkout = self.checkout()
        original = identify(checkout)
        self.assertEqual(self.git(checkout, "status", "--porcelain"), "")
        for name in ("stay_safe/rules.py", "stay_safe/codex.py", "stay_safe/codex_rules.py", "incidents.md"):
            path = checkout / name
            before = path.read_bytes()
            path.write_bytes(before + b"\n# local edit\n")
            self.assertNotEqual(self.git(checkout, "status", "--porcelain"), "")
            changed = identify(checkout)
            self.assertEqual(changed["source_revision"], original["source_revision"])
            self.assertEqual(changed["local_modifications"], "not checked")
            self.assertEqual(changed["source_status"], "checkout commit")
            self.assertNotEqual(changed["tool_revision"], original["tool_revision"])
            if name == "stay_safe/rules.py":
                self.assertNotEqual(changed["rules_revision"], original["rules_revision"])
            path.write_bytes(before)
        self.assertEqual(identify(checkout), original)

    def test_clean_crlf_clone_retains_revision_and_cli_links(self):
        """A clone using Windows line endings reports its commit and source links, with its own fingerprints."""
        checkout = self.checkout()
        clone = self.root / "crlf"
        self.git(self.root, "clone", "--no-local", "--config", "core.autocrlf=true", str(checkout), str(clone))
        self.assertIn(b"\r\n", (clone / "stay_safe/rules.py").read_bytes())
        self.assertEqual(self.git(clone, "status", "--porcelain"), "")
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"')
        run = self.run_cli(clone, config)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(run.stdout)
        expected = self.git(checkout, "rev-parse", "HEAD")
        self.assertEqual(report["provenance"]["source_revision"], expected)
        self.assertEqual(report["inspection_gaps"], [])
        self.assertIn("/blob/" + expected + "/", report["risks"][0]["rule_source"])
        self.assertNotEqual(report["provenance"]["tool_revision"], identify(checkout)["tool_revision"],
                            "Fingerprints hash working-tree bytes, so CRLF and LF checkouts of one commit differ.")

    def test_unknown_revision_cli_withholds_links_and_preserves_findings(self):
        """Without Git metadata, keep findings and fingerprints, report the gap, and omit source links."""
        checkout = self.checkout()
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"')
        shutil.rmtree(checkout / ".git")
        for format_name in ("markdown", "json"):
            run = self.run_cli(checkout, config, format_name)
            self.assertEqual((run.returncode, run.stderr), (2, ""))
            self.assertIn("commands_without_prompts", run.stdout)
            self.assertNotIn("/blob/", run.stdout)
            self.assertIn("Revision unknown; checkout source links are withheld.", run.stdout)
            if format_name == "json":
                report = json.loads(run.stdout)
                self.assertIsNone(report["provenance"]["source_revision"])
                self.assertIsNone(report["risks"][0]["rule_source"])
                self.assertIsNone(report["risks"][0]["interpretation_source"])
                self.assertEqual(report["incident_links"], {})
                self.assertRegex(report["provenance"]["tool_revision"], r"^sha256:[0-9a-f]{64}$")
            else:
                self.assertIn("Source revision: `unknown` (revision unknown).", run.stdout)
                self.assertIn("Local modifications are not checked.", run.stdout)
