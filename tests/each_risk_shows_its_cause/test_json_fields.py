import json

from tests.support import ConfigCase, ROOT, run_checkout


NOTES = ("credential_warning", "whole_command_note", "scope_note")


def record(words):
    return f'prefix_rule(pattern={json.dumps(words)}, decision="allow")\n'


class JsonFieldTests(ConfigCase):
    # Why: #694, #1345
    def test_each_optional_codex_field_appears_in_json_on_the_finding_it_is_for(self):
        config = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                             '[shell_environment_policy]\ninherit = "all"\nexclude = ["AWS_*"]\n')
        rules = self.config(record(["db", "--password", "apricot"]) + record(["bash", "-c", "make"])
                            + record(["git", "status"]), "local.rules")
        run = run_checkout(ROOT, "--config", str(config), "--rules", str(rules), "--format", "json", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (2, "1 thing not checked. See inspection_gaps in the report.\n"))
        risks = {risk["entry"]: risk for risk in json.loads(run.stdout)["risks"]}
        expected = {"rules-1:prefix_rule.1": {"credential_warning"}, "rules-1:prefix_rule.2": {"whole_command_note"},
                    "rules-1:prefix_rule.3": set(), "config-1:shell_environment_policy": {"scope_note"}}
        for entry, fields in expected.items():
            with self.subTest(entry=entry):
                risk = risks[entry]
                self.assertEqual({name for name in NOTES if name in risk}, fields)
                for name in fields:
                    self.assertTrue(risk[name])
                    field = "title" if name == "credential_warning" else "explanation"
                    self.assertIn(risk[name], risk[field])
        self.assertIn("line 1", risks["rules-1:prefix_rule.1"]["credential_warning"])
        self.assertEqual(risks["config-1:shell_environment_policy"]["rule"], "environment_inheritance")
