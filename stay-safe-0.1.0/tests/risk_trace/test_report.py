import json
import re
import shutil
import subprocess
import sys

from tests.catalog.test_config import FIXTURE
from tests.support import ConfigCase, ROOT
from stay_safe.provenance import identify


CITATION_GAP = "Committed incident citations are incomplete; source links are unavailable."
RISK = ("- **commands_without_prompts** — config-1:approval_policy: Permitted commands run without asking; "
        "injected or mistaken instructions could execute code. The configured sandbox still applies. ")
REVISION = "a" * 40
SOURCE = "https://github.com/chalkbadger/stay-safe/blob/" + REVISION + "/"


class RiskOutputTests(ConfigCase):
    def checkout(self):
        """A disposable copy of the package whose incidents.md each test may break."""
        checkout = self.root / "checkout"
        shutil.copytree(ROOT / "stay_safe", checkout / "stay_safe",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copytree(ROOT / "harnesses", checkout / "harnesses")
        (checkout / ".git").mkdir()
        (checkout / ".git/HEAD").write_text(REVISION, encoding="utf-8")
        return checkout

    def test_cli_reports_missing_incident_citation_and_preserves_safe_data(self):
        checkout = self.checkout()
        revision = REVISION
        source = SOURCE
        # Only this disposable copy has an intentionally incomplete incident catalog.
        (checkout / "incidents.md").write_text(
            "# Reported incidents\n\nEach entry is reported, not verified.\n\n## I2. Synthetic retained incident\n",
            encoding="utf-8")
        path = self.config('approval_policy="never"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}')
        before = path.read_bytes()
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(path)],
                             cwd=checkout, text=True, capture_output=True, timeout=10)
        self.assertEqual((run.returncode, run.stderr), (2, ""))
        self.assertIn("File inspection: incomplete.\n", run.stdout)
        catalog = run.stdout.split("## Catalog\n\n", 1)[1].split("\n## Risks", 1)[0]
        self.assertEqual(catalog.strip().splitlines(), [
            "| Entry | Kind | Configured observation |",
            "| --- | --- | --- |",
            "| config-1:approval_policy | permission | never |",
            "| config-1:sandbox_mode | permission | read-only |",
            "| config-1:shell_environment_policy | permission | inherit: none (explicit); ignore_default_excludes: true (default) |",
        ])
        risk = run.stdout.split("## Risks\n\n", 1)[1].split("\n## Inspection gaps", 1)[0]
        self.assertEqual(risk.strip(),
                         "- **commands_without_prompts** — config-1:approval_policy: Permitted commands run without asking; "
                         "injected or mistaken instructions could execute code. The configured sandbox still applies. "
                         f"Incidents: [I2]({source}incidents.md#i2-synthetic-retained-incident), I3, I24 (reported, not verified).\n"
                         "  Configured evidence: never.\n"
                         f"  [Rule source at checkout commit]({source}stay_safe/rules.py) · "
                         f"[Interpretation and official evidence at checkout commit]({source}harnesses/codex.md).")
        self.assertEqual(run.stdout.split("## Inspection gaps\n\n", 1)[1],
                         "- Committed incident citations are incomplete; source links are unavailable.\n")
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn(str(path), run.stdout)

    def test_unreadable_or_invalid_utf8_incidents_keep_findings_and_add_the_citation_gap(self):
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}')
        catalog = [("config-1:approval_policy", ["never"]), ("config-1:sandbox_mode", ["read-only"]),
                   ("config-1:shell_environment_policy", ["inherit: none (explicit)", "ignore_default_excludes: true (default)"])]
        for name, gaps in [("unreadable", [CITATION_GAP, "Incomplete fingerprint: incidents.md could not be read."]),
                           ("invalid-utf8", [CITATION_GAP])]:
            checkout = self.checkout()
            if name == "unreadable":
                (checkout / "incidents.md").mkdir()  # reading a directory raises OSError on every platform
            else:
                (checkout / "incidents.md").write_bytes(b"# Reported incidents\n\n## I2. \xff\n")
            for format_name in ("markdown", "json"):
                with self.subTest(incidents=name, format=format_name):
                    run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(config),
                                          "--format", format_name], cwd=checkout, text=True,
                                         capture_output=True, timeout=10)
                    self.assertEqual((run.returncode, run.stderr), (2, ""))
                    if format_name == "json":
                        report = json.loads(run.stdout)
                        self.assertEqual([(e["id"], e["observations"]) for e in report["catalog"]], catalog)
                        self.assertEqual([(r["rule"], r["entry"], r["incidents"], r["rule_source"]) for r in report["risks"]], [
                            ("commands_without_prompts", "config-1:approval_policy", ["I2", "I3", "I24"], SOURCE + "stay_safe/rules.py")])
                        self.assertEqual((report["incident_links"], report["inspection_gaps"]), ({}, gaps))
                    else:
                        self.assertEqual(run.stdout.split("## Catalog\n\n", 1)[1].split("\n## Risks", 1)[0].strip().splitlines()[2:],
                                         [f"| {entry} | permission | {'; '.join(observations)} |" for entry, observations in catalog])
                        self.assertEqual(run.stdout.split("## Risks\n\n", 1)[1].split("\n## Inspection gaps", 1)[0].strip(),
                                         RISK + "Incidents: I2, I3, I24 (reported, not verified).\n"
                                         "  Configured evidence: never.\n"
                                         f"  [Rule source at checkout commit]({SOURCE}stay_safe/rules.py) · "
                                         f"[Interpretation and official evidence at checkout commit]({SOURCE}harnesses/codex.md).")
                        self.assertEqual(run.stdout.split("## Inspection gaps\n\n", 1)[1], "".join(f"- {gap}\n" for gap in gaps))
            shutil.rmtree(checkout)

    def test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats(self):
        expected = [
            ("commands_without_prompts", "config-1:approval_policy", ["I2", "I3", "I24"]),
            ("self_described_tools", "config-1:apps.calendar", ["I15", "I21"]),
            ("configured_program", "config-1:mcp_servers.git", ["I13", "I14", "I19"]),
            ("configured_program", "config-1:notify", ["I13", "I14", "I19"]),
            ("environment_inheritance", "config-1:shell_environment_policy", ["I23"]),
        ]
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                run = subprocess.run([sys.executable, "-m", "stay_safe", "--config", str(FIXTURE),
                                      "--format", format_name], cwd=ROOT, text=True,
                                     capture_output=True, timeout=10)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                if format_name == "json":
                    report = json.loads(run.stdout)
                    actual = [(r["rule"], r["entry"], r["incidents"]) for r in report["risks"]]
                    self.assertEqual(report["incident_status"], "reported, not verified")
                    self.assertEqual(set(report["incident_links"]), {"I2", "I3", "I13", "I14", "I15", "I19", "I21", "I23", "I24"})
                    explanation = next(r["explanation"] for r in report["risks"] if r["rule"] == "self_described_tools")
                    self.assertIn("Documented in source, not yet observed", explanation)
                    self.assertIn("server-declared hints", explanation)
                    self.assertIn("labeled read-only can run without asking", explanation)
                    for identifier, url in report["incident_links"].items():
                        self.assertTrue(url.startswith("https://github.com/chalkbadger/stay-safe/blob/" + identify()["source_revision"] + "/incidents.md#" + identifier.lower() + "-"))
                else:
                    section = run.stdout.split("## Risks\n\n", 1)[1].split("\n## Inspection gaps", 1)[0]
                    actual = []
                    for line in section.splitlines():
                        if not line.startswith("- "):
                            continue
                        match = re.fullmatch(r"- \*\*(\w+)\*\* — (.+?): .+ Incidents: (.+) \(reported, not verified\)\.", line)
                        self.assertIsNotNone(match, line)
                        rule, entry, citations = match.groups()
                        if rule == "self_described_tools":
                            self.assertIn("Documented in source, not yet observed", line)
                            self.assertIn("server-declared hints", line)
                            self.assertIn("labeled read-only can run without asking", line)
                        actual.append((rule, entry, re.findall(r"\[(I\d+)\]\(https://github.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/incidents.md#[^)]+\)", citations)))
                self.assertEqual(actual, expected)
