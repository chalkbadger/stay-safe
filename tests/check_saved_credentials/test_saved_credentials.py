import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.report import inspect
from tests.support import ConfigCase, REPORT


WARNING = "This saved approval may contain a credential."


def record(words):
    return f'prefix_rule(pattern={json.dumps(words)}, decision="allow")\n'


class SavedCredentialTests(ConfigCase):
    def test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines(self):
        for words, slot in ((["db", "--password", "{}"], 2), (["db", "--password={}"], 1),
                            (["curl", "-H", "Authorization: Bearer {}"], 2),
                            (["env", "APP_TOKEN={}"], 1), (["env", "SERVICE_SECRET={}"], 1),
                            (["TOKEN={}", "task"], 0), (["env", "_TOKEN={}"], 1)):
            with self.subTest(words=words):
                rows = []
                for value in ("apricot", "$CREDENTIAL", "${CREDENTIAL}", "%CREDENTIAL%", ""):
                    args = words.copy()
                    args[slot] = words[slot].format(value)
                    rows.append(record(args))
                path = self.config("# approvals\n" + "".join(rows) + "unchecked-rule\n", "local.rules")
                report = inspect([], rules_path=path)
                self.assertEqual([r["entry"] for r in report["risks"] if WARNING in r["explanation"]],
                                 ["rules-1:prefix_rule.2"])
                self.assertEqual([e["id"] for e in report["catalog"]],
                                 [f"rules-1:prefix_rule.{line}" for line in range(2, 7)])
                self.assertIn("rules-1: Rules contain lines that are not inspected.", report["inspection_gaps"])

    def test_nearby_words_are_not_treated_as_literal_credentials(self):
        cases = [["db", "--password"], ["db", "--password-file=path"], ["git", "-p"],
                 ["env", "TOKENIZER=apricot"], ["curl", "-H", "X-Authorization: Bearer apricot"],
                 ["curl", "-H", "Authorization: Basic apricot"], ["curl", "sk-standalone"],
                 ["env", "SECRET="], ["db", "--password", "--help"]]
        report = inspect([], rules_path=self.config("".join(map(record, cases)), "local.rules"))
        self.assertEqual([r["entry"] for r in report["risks"] if WARNING in r["explanation"]], [])
        self.assertEqual(len(report["catalog"]), len(cases))

    def run_cli(self, args, terminal=False):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(out, "isatty", return_value=terminal), redirect_stdout(out), redirect_stderr(err):
            status = main(args)
        return status, out.getvalue(), err.getvalue()

    def test_reports_identify_the_matching_line_without_disclosing_its_command_or_value(self):
        secret, program = "orchard-private-79", "private-client-79"
        (self.root / "rules").mkdir()
        self.config('approval_policy="on-request"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}\n')
        path = self.config("\n" + record([program, "--password", "$EXAMPLE"]) + record([program, "--password", secret]),
                           "rules/default.rules")
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root)}), patch("stay_safe.save.ROOT", self.root):
            for fmt, flags in (("terminal", []), ("markdown", ["--format", "markdown"]),
                               ("json", ["--format", "json"]), ("sarif", ["--format", "sarif"]), ("saved", ["--save"])):
                for selected in (True, False):
                    with self.subTest(fmt=fmt, selected=selected):
                        args = ["--rules", str(path)] if selected else ["--agent", "codex"]
                        status, output, err = self.run_cli(args + flags, fmt == "terminal")
                        if fmt == "saved":
                            output = (self.root / REPORT).read_text(encoding="utf-8")
                        self.assertEqual(status, 0, err)
                        if fmt == "json":
                            warned = [r["entry"] for r in json.loads(output)["risks"] if WARNING in r["explanation"]]
                            self.assertEqual(warned, ["rules-1:prefix_rule.3"])
                        elif fmt == "sarif":
                            run, = json.loads(output)["runs"]
                            warned = [r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                                      for r in run["results"] if WARNING in r["message"]["text"]]
                            self.assertEqual(warned, ["rules-1:prefix_rule.3"])
                        else:
                            self.assertIn(WARNING, output)
                            self.assertIn("Review line 3 locally", output)
                            self.assertNotIn("Review line 2 locally", output)
                        self.assertIn("rules-1:prefix_rule.3", output)
                        self.assertNotIn(program, output + err)
                        self.assertNotIn(secret, output + err)

    def test_unrecognized_values_leave_the_ordinary_saved_approval_visible(self):
        path = self.config(record(["db", "--password", "$DB_PASSWORD"]), "local.rules")
        status, output, err = self.run_cli(["--rules", str(path), "--format", "markdown"])
        self.assertEqual(status, 0, err)
        self.assertIn("rules-1:prefix_rule.1", output)
        self.assertNotIn(WARNING, output)
        self.assertNotIn("secret-free", output.lower())
