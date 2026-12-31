import json
from plistlib import FMT_BINARY

from tests.managed_settings import KEY, ManagedSettingsCase


class ManagedPrivacyTests(ManagedSettingsCase):
    # Why: #489, #490
    def test_system_policy_values_stay_private_and_scan_leaves_the_file_and_cache_alone(self):
        self.write_managed({
            KEY: True,
            "policyHelper": "private-managed-command",
            "mcpServers": {"private-server-name": {"type": "http", "url": "https://private-managed-url.example"}},
            "sandbox": {"network": {"allowedDomains": ["private-managed-host.example"]}},
            "env": {"EXAMPLE": "private-managed-env"},
        })
        before = self.managed.read_bytes()
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertNotIn("private-", run.stdout + run.stderr)
                if fmt != "sarif":
                    self.assertIn(KEY, run.stdout)
        self.assertEqual(self.managed.read_bytes(), before)

    # Why: #961, #981
    def test_profile_and_drop_in_values_stay_private_in_all_reports(self):
        data = {
            KEY: True,
            "managedSourcesBehavior": "merge",
            "permissions": {
                "allow": ["Bash(echo private-managed-allow)"],
                "ask": ["Bash(echo private-managed-ask)"],
                "deny": ["WebFetch(domain:private-managed-deny.example)"],
            },
            "policyHelper": "private-managed-command",
            "mcpServers": {"private-server-name": {"type": "http", "url": "https://private-managed-url.example"}},
            "sandbox": {"network": {"allowedDomains": ["private-managed-host.example"]}},
            "env": {"EXAMPLE": "private-managed-env"},
        }
        self.write_profile(data, fmt=FMT_BINARY)
        self.write_drop_in("10-policy.json", data)
        self.write_drop_in("20-broken.json", {"sample": "private-parse-value"}).write_text(
            '{"sample": "private-parse-value"', encoding="utf-8")
        for fmt in ("markdown", "json", "plain", "html", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory")
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("20-broken.json", run.stdout)
                self.assertIn("Managed drop-in 2 (name withheld)", run.stdout)
                self.assertNotIn("private-", run.stdout + run.stderr)
                if fmt != "sarif":
                    self.assertIn(self.profile.name, run.stdout)
                    self.assertIn("10-policy.json", run.stdout)

    # Why: #1945
    def test_unreadable_drop_ins_use_numbered_labels_without_paths_in_all_reports(self):
        self.write_settings({"permissions": {"defaultMode": "default", "allow": ["Bash(npm test *)"]}}, "user")
        self.write_drop_in("10-fictional-denied.json", {})
        self.write_drop_in("20-fictional-invalid.json", {}).write_text("{", encoding="utf-8")
        labels = ["Managed drop-in 1 (name withheld)", "Managed drop-in 2 (name withheld)"]
        gaps = [f"{labels[0]}: The path could not be read.", f"{labels[1]}: The file must contain a valid JSON object."]
        for fmt in ("plain", "short", "markdown", "html", "json", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="deny:10-fictional-denied.json")
                self.assertEqual(run.returncode, 2, run.stderr)
                output = run.stdout + run.stderr
                self.assertFalse("fictional-" in output or "managed-settings.d/" in output,
                                 "Private drop-in name or location in report")
                if fmt == "short":
                    self.assertIn("Not checked: 2.", run.stdout)
                    self.assertEqual(run.stderr, "")
                    continue
                self.assertIn("2 things not checked", run.stderr)
                self.assertIn("We couldn't determine who decides.", run.stdout)
                self.assertIn(f"managed settings ({labels[0]}) (not read)", run.stdout)
                for gap in gaps:
                    self.assertIn(gap, run.stdout)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertEqual(report["inspection_gaps"], gaps)
                    self.assertEqual([row["source"] for row in report["sources"] if row["source"] in labels], labels)
                    self.assertEqual(report["managed_policy"]["documents"],
                                     [{"path": label, "source": "drop-ins", "status": "unreadable"} for label in labels])
