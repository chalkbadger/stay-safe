import json

from tests.codex_requirements import APPROVAL, LISTS, SANDBOX, SETTINGS, SOURCE, RequirementsCase
from tests.support import finding_items

MANAGED = "https://developers.openai.com/codex/enterprise/managed-configuration"
ALLOWLISTS = ("https://github.com/openai/codex/blob/rust-v0.179.0/"
              "codex-rs/config/src/config_requirements.rs#L2492-L2588")
INCIDENT = "sandbox-faadcd"


class CodexRequirementAdviceTests(RequirementsCase):
    # Why: #1062
    def test_remaining_findings_name_the_admin_keys_and_cite_the_incident(self):
        self.settings.write_text(SETTINGS.replace("on-request", "never").replace("workspace-write", "danger-full-access"),
                                 encoding="utf-8")
        for case in ("absent", "allows", "selected"):
            with self.subTest(case=case, docs=MANAGED, choices=ALLOWLISTS):
                args = ()
                if case == "allows":
                    self.requirements.write_text(f'{SANDBOX} = ["read-only", "danger-full-access"]\n'
                                                 f'{APPROVAL} = ["never"]\n', encoding="utf-8")
                elif case == "selected":
                    self.requirements.write_text(LISTS, encoding="utf-8")
                    args = ("--config", str(self.settings))
                report = json.loads(self.scan("json", *args))
                findings = finding_items(self.scan("markdown", *args))
                for rule, key, value in (("commands_without_prompts", APPROVAL, "never"),
                                         ("unrestricted_filesystem", SANDBOX, "danger-full-access")):
                    with self.subTest(rule=rule):
                        risk, = [risk for risk in report["risks"] if risk["rule"] == rule]
                        finding, = [item for item in findings if f"`{rule}`" in item]
                        self.assertNotIn(rule, [item["rule"] for item in report["ruled_out"]])
                        self.assertIn(INCIDENT, risk["incidents"])
                        self.assertIn(f"incidents/{INCIDENT}.md", report["incident_links"][INCIDENT])
                        self.assertRegex(finding, rf"(?m)^\*How it has gone wrong:\* .*\[{INCIDENT}\]\(")
                        what_to_do, = [line for line in finding.splitlines() if line.startswith("*What to do:*")]
                        for advice in (risk["advice"], what_to_do):
                            for word in ("administrator", key, SOURCE, value, "everyone on this computer"):
                                self.assertIn(word, advice)
