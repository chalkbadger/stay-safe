import hashlib
import json
import subprocess
from pathlib import Path

import fastjsonschema
from fastjsonschema.draft06 import CodeGeneratorDraft06

from scripts.report_data import report_bundle
from tests.support import (COPY_REVISION, closing_line, SEEDED, SEEDS, ConfigCase, copy_checkout,
                           run_checkout, hang_guard)


def prompt_hook(command):
    return {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": command}]}]}}


SCHEMA = Path(__file__).with_name("sarif-schema-2.1.0.json")
QUIET = """approval_policy = "on-request"
sandbox_mode = "read-only"
shell_environment_policy = { inherit = "none" }
[features]
apps = false
"""


class SarifTests(ConfigCase):
    @classmethod
    def setUpClass(cls):
        if hashlib.sha256(SCHEMA.read_bytes()).hexdigest() != "c3b4bb2d6093897483348925aaa73af03b3e3f4bd4ca38cef26dcb4212a2682e":
            raise AssertionError("The test schema differs from the pinned OASIS SARIF 2.1.0 schema.")
        formats = {"uri-reference": CodeGeneratorDraft06.FORMAT_REGEXS["uri-reference"]}
        cls.validate = staticmethod(fastjsonschema.compile(json.loads(SCHEMA.read_text()), formats=formats, use_default=False))

    def setUp(self):
        super().setUp()
        self.checkout = copy_checkout(self.root / "checkout")
        report_bundle(self.checkout / "stay_safe")

    def export(self, *args, status, env=None, cwd=None):
        result = run_checkout(self.checkout, "--format", "sarif", *args, cwd=cwd or self.root, env=env)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(result.stderr, closing_line(result.stdout) if status else "")
        document = json.loads(result.stdout)
        self.validate(document)
        self.assertEqual(document["version"], "2.1.0")
        return document

    def test_complete_and_gaps_only_reports_distinguish_an_empty_result_from_incomplete_inspection(self):
        path = self.config("{}", "hooks.json")
        complete, = self.export("--config", str(path), status=0)["runs"]
        self.assertEqual(complete["results"], [])
        self.assertTrue(complete["invocations"][0]["executionSuccessful"])
        self.assertEqual(complete["invocations"][0].get("toolExecutionNotifications", []), [])

        missing, = self.export("--rules", str(self.root / "missing.rules"), status=2)["runs"]
        self.assertEqual(missing["results"], [])
        invocation, = missing["invocations"]
        self.assertFalse(invocation["executionSuccessful"])
        self.assertEqual([(n["level"], n["message"]["text"]) for n in invocation["toolExecutionNotifications"]],
                         [("warning", "rules-1: Selected rules input is missing; its path was withheld.")])

    # Why: #1345
    def test_each_risk_keeps_its_rule_explanation_and_logical_entry_and_each_gap_is_a_warning(self):
        rules = self.config('\nprefix_rule(pattern=["seed-private"], decision="allow")\n'
                            'prefix_rule(pattern=["second-private"], decision="allow")\n', "personal.rules")
        run, = self.export("--rules", str(rules), status=0)["runs"]
        self.assertEqual(run["tool"]["driver"]["name"], "stay-safe")
        results = run["results"]
        self.assertEqual([(r["ruleId"], r["level"], r["message"]["text"]) for r in results], [
            ("saved_approval", "warning",
             f"A saved approval on line {line} of your rules file says matching commands may run outside the "
             "sandbox without asking you. It covers every command that starts with its saved words. A rule that "
             "asks first or forbids the command can override it, and stay-safe doesn't check whether one does.")
            for line in (2, 3)
        ])
        self.assertEqual([r["locations"] for r in results],
                         [[{"logicalLocations": [{"fullyQualifiedName": f"rules-1:prefix_rule.{line}"}]}] for line in (2, 3)])
        rule, = run["tool"]["driver"]["rules"]
        self.assertEqual(rule["id"], "saved_approval")
        self.assertEqual(rule["helpUri"], f"https://github.com/chalkbadger/stay-safe/blob/{COPY_REVISION}/docs/rules.md#saved_approval")

        (self.checkout / ".git" / "HEAD").unlink()
        run, = self.export("--rules", str(rules), status=2)["runs"]
        self.assertEqual(run["results"], results)
        self.assertNotIn("helpUri", run["tool"]["driver"]["rules"][0])
        notes = run["invocations"][0]["toolExecutionNotifications"]
        self.assertEqual([(n["level"], n["message"]["text"]) for n in notes],
                         [("warning", "Revision unknown; checkout source links are withheld.")])

    def two_agent_homes(self):
        self.require_no_system_folder()
        codex = self.root / "codex"
        (codex / "rules").mkdir(parents=True)
        (codex / "config.toml").write_text(QUIET)
        (codex / "rules" / "default.rules").write_text('prefix_rule(pattern=["private"], decision="allow")\nunknown\n')
        claude = self.root / "claude"
        claude.mkdir()
        (claude / "settings.json").write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        return {"CODEX_HOME": str(codex), "CLAUDE_CONFIG_DIR": str(claude)}

    def test_two_agents_keep_their_own_results_and_notifications(self):
        runs = self.export("--agent", "codex", "--agent", "claude", status=2, env=self.two_agent_homes())["runs"]
        self.assertEqual([r["automationDetails"]["id"] for r in runs], ["Codex", "Claude Code"])
        self.assertEqual([[r["ruleId"] for r in run["results"]] for run in runs],
                         [["legacy_sandbox_credential_reads", "saved_approval"],
                          ["commands_without_prompts", "unsandboxed_reads", "global_instructions_writable"]])
        self.assertEqual([[n["message"]["text"] for n in run["invocations"][0].get("toolExecutionNotifications", [])]
                          for run in runs], [["rules-1: Rules contain lines that are not inspected."], []])

    def test_each_result_lists_the_incident_ids_its_json_finding_cites(self):
        env = self.two_agent_homes()
        runs = self.export("--agent", "codex", "--agent", "claude", status=2, env=env)["runs"]
        result = run_checkout(self.checkout, "--agent", "codex", "--agent", "claude", "--format", "json",
                              cwd=self.root, env=env)
        self.assertEqual(result.returncode, 2, result.stderr)
        reports = json.loads(result.stdout)["reports"]
        expected = [[(risk["rule"], risk["incidents"]) for risk in report["risks"]] for report in reports]
        self.assertEqual([[rule for rule, _ in run] for run in expected],
                         [["legacy_sandbox_credential_reads", "saved_approval"],
                          ["commands_without_prompts", "unsandboxed_reads", "global_instructions_writable"]])
        self.assertTrue(all(incidents for run in expected for _, incidents in run))
        self.assertEqual([[(r["ruleId"], r.get("properties", {}).get("incidents")) for r in run["results"]]
                          for run in runs], expected)
        self.assertEqual(expected[1][1], ("unsandboxed_reads", ["I34", "I35", "I55", "I57", "I59", "deletion-bbde1a"]))
        self.assertEqual(expected[1][2], ("global_instructions_writable", ["instructions-d00cc6"]))

        claude = self.root / "hooks-home"
        claude.mkdir()
        (claude / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                                          **prompt_hook("python3 ~/user-hook.py")}))
        project = self.root / "hooks-project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(json.dumps(prompt_hook("python3 .claude/project-hook.py")))
        subprocess.run(["git", "init", "-q"], cwd=project, check=True)
        env = {"CLAUDE_CONFIG_DIR": str(claude)}
        run, = self.export("--agent", "claude", status=0, env=env, cwd=project)["runs"]
        result = run_checkout(self.checkout, "--agent", "claude", "--format", "json", cwd=project, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        findings = [(risk["rule"], risk["entry"], risk["incidents"]) for risk in json.loads(result.stdout)["risks"]]
        hooks = [(entry, incidents) for rule, entry, incidents in findings if rule == "configured_program"]
        self.assertEqual([entry for entry, _ in hooks], ["settings-1:hooks", "settings-2:hooks"])
        self.assertNotEqual(hooks[0][1], hooks[1][1])
        self.assertIn("I69", hooks[1][1])
        self.assertEqual([(r["ruleId"], r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"],
                           r["properties"]["incidents"]) for r in run["results"]], findings)

    def test_private_inputs_stay_withheld_throughout_the_document(self):
        path = self.config(SEEDED, "private-settings-path.toml")
        run = run_checkout(self.checkout, "--config", str(path), "--format", "sarif", cwd=self.root)
        self.assertIn(run.returncode, (0, 2))
        document = json.loads(run.stdout)
        self.validate(document)
        entries = [location["fullyQualifiedName"] for result in document["runs"][0]["results"]
                   for item in result["locations"] for location in item["logicalLocations"]]
        self.assertIn("config-1:mcp_servers.local", entries)
        encoded = json.dumps(document, ensure_ascii=False) + run.stderr
        for private in [*SEEDS.values(), str(self.root), path.name]:
            with self.subTest(private=private):
                self.assertNotIn(private, encoded)
        self.assertNotIn("physicalLocation", encoded)

    # Why: #619
    def test_committed_config_keeps_logical_locations_and_pinned_rule_links(self):
        project = self.root.resolve() / "tracked"
        project.mkdir()
        path = project / "sample.toml"
        path.write_text(QUIET.replace("on-request", "never"))
        for args in (("init", "-q"), ("add", "--", path.name),
                     ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Fixture")):
            subprocess.run(["git", *args], cwd=project, check=True, timeout=hang_guard())
        document = self.export("--config", path.name, status=0, cwd=project)
        run, = document["runs"]
        expected = [("commands_without_prompts", "approval_policy"),
                    ("legacy_sandbox_credential_reads", "sandbox_mode")]
        self.assertEqual([(finding["ruleId"], finding["locations"]) for finding in run["results"]],
                         [(rule, [{"logicalLocations": [{"fullyQualifiedName": f"config-1:{setting}"}]}])
                          for rule, setting in expected])
        self.assertEqual([rule["helpUri"] for rule in run["tool"]["driver"]["rules"]],
                         [f"https://github.com/chalkbadger/stay-safe/blob/{COPY_REVISION}/docs/rules.md#{rule}"
                          for rule, _ in expected])
        invocation, = run["invocations"]
        self.assertEqual(invocation.get("toolExecutionNotifications", []), [])
        encoded = json.dumps(document)
        for private in (str(project), path.name):
            self.assertNotIn(private, encoded)

    # Why: #350
    def test_save_rejects_sarif_before_writing_any_report(self):
        result = run_checkout(self.checkout, "--save", "--format", "sarif", cwd=self.root)
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("--save can't be combined with --format sarif.", result.stderr)
        self.assertFalse((self.checkout / "stay-safe-report.html").exists())
        self.assertFalse((self.root / "stay-safe-report.html").exists())
