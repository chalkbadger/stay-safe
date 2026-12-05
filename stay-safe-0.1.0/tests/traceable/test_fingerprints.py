import json

from tests.traceable.git_support import GitCase

INCIDENT_GAP = "Committed incident citations are incomplete; source links are unavailable."


class FingerprintTests(GitCase):
    def test_missing_fingerprinted_file_is_a_named_gap_and_findings_remain(self):
        """Each fingerprinted file the diagnostic can run without gives a gap naming its path when missing."""
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"')
        for path, other_gaps in (("harnesses/codex.md", []), ("incidents.md", [INCIDENT_GAP]),
                                 ("stay_safe/__init__.py", [])):
            with self.subTest(path):
                checkout = self.checkout(path.replace("/", "-"))
                (checkout / path).unlink()
                gap = f"Incomplete fingerprint: {path} could not be read."
                run = self.run_cli(checkout, config)
                self.assertEqual((run.returncode, run.stderr), (2, ""))
                report = json.loads(run.stdout)
                self.assertCountEqual(report["inspection_gaps"], [gap, *other_gaps])
                self.assertEqual(report["file_inspection"], "incomplete")
                self.assertIn("commands_without_prompts", [risk["rule"] for risk in report["risks"]])
                self.assertRegex(report["provenance"]["source_revision"], r"^[0-9a-f]{40}$")
                run = self.run_cli(checkout, config, "markdown")
                self.assertEqual((run.returncode, run.stderr), (2, ""))
                self.assertIn("- " + gap + "\n", run.stdout)
                self.assertIn("**commands_without_prompts**", run.stdout)
