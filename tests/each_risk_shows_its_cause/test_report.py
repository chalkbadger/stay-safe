import json
import re
import shutil
import subprocess
import sys

from tests.see_every_connection_and_setting.test_config import FIXTURE
from tests.split_parts_support import commands
from tests.support import closing_line, hang_guard
from tests.support import finding_items, CHATGPT_APPS, REVIEWER_UNSET_NEVER, ConfigCase, ROOT, items, section, gap_items
from tests.see_every_connection_and_setting.test_plain_gaps import gap_text
from stay_safe.provenance import identify


FILE_INCIDENTS = ("sandbox-faadcd", "credentials-bf682e", "deletion-d80592")
CITATION_GAP = "Committed incident citations are incomplete; source links are unavailable."
COMMAND_INCIDENTS = ["I2", "I3", "I24", "sandbox-faadcd"]
RISK = ("**With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to "
        "run, so injected or mistaken instructions could make it run code you didn't want.\n\n"
        "*How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home "
        "directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. {} (reported, not verified).\n\n"
        + commands("read-only").replace("{", "{{").replace("}", "}}") + "\n\n"
        "*Rule `commands_without_prompts` · setting `config-1:approval_policy` = `never`*")
SETUP = [
    "**Config file `config-1`**: the first file you passed with `--config`. Codex reads settings from config files "
    "like this.",
    "- Approval: `never` (doesn't ask before commands)",
    '- Approval reviewer: not set, with `approval_policy = "never"`, Codex sends no approval requests',
    "- ChatGPT Apps connection: an MCP connection to ChatGPT, only when Codex is signed in with ChatGPT (stay-safe "
    "doesn't check sign-in), `features.apps = false` turns it off, apps your file doesn't name have tools that "
    "change or delete data on (Codex default)",
    "- Sandbox: `read-only` (commands can't write files)",
    "- Environment for commands: none passed on (you set this), `ignore_default_excludes` true (default)",
]
REVISION = "a" * 40
SOURCE = "https://github.com/chalkbadger/stay-safe/blob/" + REVISION + "/"


class RiskOutputTests(ConfigCase):
    def checkout(self):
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
        (checkout / "incidents.md").write_text(
            "# Reported incidents\n\nEach entry is reported, not verified.\n\n## I2. Synthetic retained incident\n",
            encoding="utf-8")
        path = self.config('approval_policy="never"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}')
        before = path.read_bytes()
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--full", "--config", str(path)],
                             cwd=checkout, text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertEqual(run.stdout.splitlines()[2], "2 findings, 1 thing not checked.")
        self.assertEqual(section(run.stdout, "Your setup").splitlines(), SETUP)
        self.assertEqual([item for item in finding_items(run.stdout) if "Rule `commands_without_prompts`" in item], [
            RISK.format(f"[I2]({source}incidents.md#i2-synthetic-retained-incident), I3, I24, sandbox-faadcd")])
        self.assertIn(f"]({source}harnesses/codex.md)", section(run.stdout, "Sources"))
        self.assertEqual(gap_items(run.stdout), [gap_text(CITATION_GAP)])
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn(str(path), run.stdout)

    def test_unreadable_or_invalid_utf8_incidents_keep_findings_and_add_the_citation_gap(self):
        config = self.config('approval_policy="never"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}')
        catalog = [("config-1:approval_policy", "permission", ["never"]),
                   ("config-1:approvals_reviewer", "permission", REVIEWER_UNSET_NEVER), ("config-1:features.apps", "MCP server", CHATGPT_APPS),
                   ("config-1:sandbox_mode", "permission", ["read-only"]),
                   ("config-1:shell_environment_policy", "permission", ["inherit: none (explicit)", "ignore_default_excludes: true (default)"])]
        for name, gaps in [("unreadable", [CITATION_GAP, "Incomplete fingerprint: incidents.md could not be read."]),
                           ("invalid-utf8", [CITATION_GAP])]:
            checkout = self.checkout()
            if name == "unreadable":
                (checkout / "incidents.md").mkdir()
            else:
                (checkout / "incidents.md").write_bytes(b"# Reported incidents\n\n## I2. \xff\n")
            for format_name in ("markdown", "json"):
                with self.subTest(incidents=name, format=format_name):
                    run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(config),
                                          "--format", format_name], cwd=checkout, text=True,
                                         capture_output=True, timeout=hang_guard())
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    if format_name == "json":
                        report = json.loads(run.stdout)
                        self.assertEqual([(e["id"], e["kind"], e["observations"]) for e in report["catalog"]], catalog)
                        self.assertEqual([(r["rule"], r["entry"], r["incidents"], r["rule_source"]) for r in report["risks"]], [
                            ("commands_without_prompts", "config-1:approval_policy", COMMAND_INCIDENTS, SOURCE + "stay_safe/rules.py"),
                            ("legacy_sandbox_credential_reads", "config-1:sandbox_mode", ["credentials-bf682e"], SOURCE + "stay_safe/rules.py"),
                        ])
                        self.assertEqual((report["incident_links"], report["inspection_gaps"]), ({}, gaps))
                    else:
                        self.assertEqual(section(run.stdout, "Your setup").splitlines(), SETUP)
                        self.assertEqual([item for item in finding_items(run.stdout) if "Rule `commands_without_prompts`" in item], [
                            RISK.format(", ".join(COMMAND_INCIDENTS))])
                        self.assertEqual(gap_items(run.stdout), [gap_text(gap) for gap in gaps])
            shutil.rmtree(checkout)

    # Why: #1300, #1345
    def test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats(self):
        expected = [
            ("commands_without_prompts", "config-1:approval_policy", COMMAND_INCIDENTS),
            ("self_described_tools", "config-1:apps.calendar", ["I15", "I21"]),
            ("configured_program", "config-1:mcp_servers.git", ["I13", "I14", "I19", "I33"]),
            ("configured_program", "config-1:notify", ["I13", "I14", "I19", "I33"]),
            ("legacy_sandbox_credential_reads", "config-1:sandbox_mode", ["credentials-bf682e"]),
            ("workspace_write_without_prompts", "config-1:sandbox_mode", ["deletion-d80592"]),
            ("environment_inheritance", "config-1:shell_environment_policy", ["I23"]),
        ]
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                run = subprocess.run([sys.executable, "-m", "stay_safe", "--config", str(FIXTURE),
                                      "--format", format_name], cwd=ROOT, text=True,
                                     capture_output=True, timeout=hang_guard())
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                if format_name == "json":
                    report = json.loads(run.stdout)
                    actual = [(r["rule"], r["entry"], r["incidents"]) for r in report["risks"]]
                    self.assertEqual(report["incident_status"], "reported, not verified")
                    self.assertEqual(set(report["incident_links"]),
                                     {"I2", "I3", "I13", "I14", "I15", "I19", "I21", "I23", "I24", "I33", *FILE_INCIDENTS})
                    rule = next(r for r in report["risks"] if r["rule"] == "self_described_tools")
                    explanation = rule["explanation"]
                    self.assertIn("Based on Codex's source code, not yet seen in a live run.", explanation)
                    self.assertIn("server labels them read-only", rule["title"])
                    self.assertIn("read-only", rule["title"])
                    for identifier, url in report["incident_links"].items():
                        prefix = "https://github.com/chalkbadger/stay-safe/blob/" + identify()["source_revision"] + "/"
                        if identifier in FILE_INCIDENTS:
                            self.assertEqual(url, prefix + f"incidents/{identifier}.md")
                        else:
                            self.assertTrue(url.startswith(prefix + "incidents.md#" + identifier.lower() + "-"))
                else:
                    actual = []
                    for paragraph in finding_items(run.stdout):
                        lines = paragraph.split("\n\n")
                        trace = re.fullmatch(r"\*Rule `(\w+)` · setting `(.+?)` = .+\*", lines[-1])
                        incidents = re.fullmatch(r"\*How it has gone wrong:\* .+? (\[.+) \(reported, not verified\)\.", lines[1])
                        self.assertIsNotNone(trace, lines[-1])
                        self.assertIsNotNone(incidents, lines[1])
                        rule, entry = trace.groups()
                        citations = incidents[1]
                        self.assertEqual("Based on Codex's source code, not yet seen in a live run." in lines[0],
                                         rule == "self_described_tools")
                        targets = re.findall(r"\[([^\]]+)\]\(https://github.com/chalkbadger/stay-safe/blob/"
                                             rf"[0-9a-f]{{40}}/(incidents\.md#[^)]+|incidents/(?:{'|'.join(FILE_INCIDENTS)})\.md)\)",
                                             citations)
                        actual.append((rule, entry, [identifier for identifier, _ in targets]))
                self.assertEqual(actual, expected if format_name == "json" else [expected[i] for i in (4, 5, 0, 6, 2, 3, 1)])

    # Why: #1345
    def test_the_commands_without_prompts_explanation_makes_no_claim_about_the_sandbox(self):
        explanation = "It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want."
        for sandbox in ('sandbox_mode = "danger-full-access"\n', "", 'sandbox_mode = "read-only"\n'):
            with self.subTest(sandbox=sandbox):
                path = self.config('approval_policy = "never"\n' + sandbox)
                outputs = {}
                for format_name in ("json", "sarif"):
                    run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(path), "--format",
                                          format_name], cwd=ROOT, env={}, text=True, capture_output=True, timeout=hang_guard())
                    outputs[format_name] = json.loads(run.stdout)
                risk, = [risk for risk in outputs["json"]["risks"] if risk["rule"] == "commands_without_prompts"]
                self.assertEqual(risk["explanation"], explanation)
                texts = [result["message"]["text"] for result in outputs["sarif"]["runs"][0]["results"]
                         if result["ruleId"] == "commands_without_prompts"]
                self.assertEqual(risk["title"], "With these settings, Codex runs commands without asking you.")
                self.assertEqual(texts, [f"{risk['title']} {explanation}"])
                self.assertNotIn("still applies", json.dumps(outputs))
