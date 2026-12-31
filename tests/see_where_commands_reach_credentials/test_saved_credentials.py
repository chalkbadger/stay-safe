import io
import json
import os
import re
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.report import inspect
from tests.support import ConfigCase, REPORT


WARNING = "may contain a credential."


def record(words):
    return f'prefix_rule(pattern={json.dumps(words)}, decision="allow")\n'


class SavedCredentialTests(ConfigCase):
    # Why: #79, #1345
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
                self.assertEqual([r["entry"] for r in report["risks"] if WARNING in r.get("title", "")],
                                 ["rules-1:prefix_rule.2"])
                self.assertEqual([e["id"] for e in report["catalog"]],
                                 [f"rules-1:prefix_rule.{line}" for line in range(2, 7)])
                self.assertIn("rules-1: Rules contain lines that are not inspected.", report["inspection_gaps"])

    # Why: #79, #1345
    def test_mysql_and_curl_password_options_require_a_literal_in_the_right_command(self):
        for command in (["mysql", "-p{}"], ["curl", "-u", "reader:{}"], ["curl", "-u", ":{}"]):
            with self.subTest(command=command):
                lines = [record([word.format(value) for word in command])
                         for value in ("", "$DB_PASSWORD", "apricot", "${DB_PASSWORD}", "%DB_PASSWORD%")]
                result = inspect([], rules_path=self.config("".join(lines), "commands.rules"))
                self.assertEqual([r["entry"] for r in result["risks"] if WARNING in r.get("title", "")],
                                 ["rules-1:prefix_rule.3"])
                self.assertEqual(len(result["catalog"]), 5)

    # Why: #79, #1345
    def test_nearby_words_are_not_treated_as_literal_credentials(self):
        cases = [["db", "--password"], ["db", "--password-file=path"], ["git", "-p"],
                 ["env", "TOKENIZER=apricot"], ["curl", "-H", "X-Authorization: Bearer apricot"],
                 ["curl", "-H", "Authorization: Basic apricot"], ["curl", "sk-standalone"],
                 ["env", "SECRET="], ["db", "--password", "--help"], ["mysql", "-p", "database"],
                 ["mysql", "--password", "database"], ["mysql", "-P3306"], ["ssh", "-p22", "host"],
                 ["other", "-u", "reader:apricot"], ["curl", "-u", "reader"],
                 ["curl", "--url", "https://example.invalid/a:b"], ["curl", "-T", "/tmp/a:b"],
                 ["echo", "mysql", "-papricot"], ["git", "curl", "-u", "reader:apricot"],
                 ["mysql", "--", "-papricot"], ["curl", "--", "-u", "reader:apricot"]]
        report = inspect([], rules_path=self.config("".join(map(record, cases)), "local.rules"))
        self.assertEqual([r["entry"] for r in report["risks"] if WARNING in r.get("title", "")], [])
        self.assertEqual(len(report["catalog"]), len(cases))

    # Why: #79, #1345
    def test_an_option_name_given_as_another_options_value_is_not_a_password(self):
        cases = [["git", "grep", "-e", "--password", "README.md"], ["mysql", "-papricot"],
                 ["curl", "--user-agent", "-u", "https://example.invalid"],
                 ["curl", "-A", "-u", "https://example.invalid"], ["curl", "-u", "reader:apricot"],
                 ["grep", "-e", "--password", "README.md"], ["grep", "--regexp", "--password", "README.md"],
                 ["mysql", "-p$DB_PASSWORD"], ["git", "grep", "-e", "--password=apricot"],
                 ["git", "grep", "-e", "term", "--password", "apricot"], ["db", "-e", "--password", "apricot"],
                 ["curl", "-A", "Authorization: Bearer apricot"]]
        report = inspect([], rules_path=self.config("".join(map(record, cases)), "local.rules"))
        self.assertEqual([r["entry"] for r in report["risks"] if WARNING in r.get("title", "")],
                         [f"rules-1:prefix_rule.{line}" for line in (2, 5, 9, 10, 11, 12)])
        self.assertEqual(len(report["catalog"]), len(cases))

    def run_cli(self, args, terminal=False):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(out, "isatty", return_value=terminal), redirect_stdout(out), redirect_stderr(err):
            status = main(args)
        return status, out.getvalue(), err.getvalue()

    # Why: #79, #1345
    def test_reports_identify_the_matching_line_without_disclosing_its_command_or_value(self):
        secret, program = "orchard-private-79", "private-client-79"
        mysql_password, curl_password, user = "private-db-79", "private-web-79", "private-user-79"
        (self.root / "rules").mkdir()
        self.config('approval_policy="on-request"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}\n')
        approvals = [[program, "--password", "$EXAMPLE"], [program, "--password", secret],
                     ["mysql", "-p" + mysql_password], ["curl", "-u", user + ":" + curl_password],
                     ["git", "grep", "-e", "--password", "README.md"]]
        path = self.config("\n" + "".join(map(record, approvals)), "rules/default.rules")
        targets = [f"rules-1:prefix_rule.{n}" for n in (3, 4, 5)]
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root)}), patch("stay_safe.save.ROOT", self.root):
            for fmt, flags in (("terminal", ["--full"]), ("markdown", ["--format", "markdown"]),
                               ("json", ["--format", "json"]), ("sarif", ["--format", "sarif"]), ("saved", ["--save"])):
                for selected in (True, False):
                    with self.subTest(fmt=fmt, selected=selected):
                        args = ["--rules", str(path)] if selected else ["--agent", "codex"]
                        status, output, err = self.run_cli(args + flags, fmt == "terminal")
                        if fmt == "saved":
                            output = (self.root / REPORT).read_text(encoding="utf-8")
                        self.assertEqual(status, 0, err)
                        if fmt == "json":
                            warned = [r["entry"] for r in json.loads(output)["risks"] if WARNING in r.get("title", "")]
                            self.assertEqual(warned, targets)
                        elif fmt == "sarif":
                            run, = json.loads(output)["runs"]
                            warned = [r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                                      for r in run["results"] if WARNING in r["message"]["text"]]
                            self.assertEqual(warned, targets)
                        else:
                            visible = re.sub(r"<[^>]*>", "", output) if fmt == "saved" else output
                            blocks = re.split(r"(?m)^(?:### )?Finding \d+$", visible)[1:]
                            identified = []
                            for block in blocks:
                                entry = re.search(r"rules-1:prefix_rule\.\d+", block)
                                if entry:
                                    identified.append((entry.group(), WARNING in block))
                            self.assertCountEqual(identified, [("rules-1:prefix_rule.2", False),
                                                               ("rules-1:prefix_rule.6", False),
                                                               *((entry, True) for entry in targets)])
                            self.assertIn("Review line 3 locally", output)
                            self.assertNotIn("Review line 2 locally", output)
                        for private in (program, secret, mysql_password, curl_password, user):
                            self.assertNotIn(private, output + err)

    # Why: #79, #1345
    def test_credential_headline_comes_first_and_keeps_qualifications_in_each_report(self):
        prefix = "\n" + record(["db", "--password", "apricot"]) + record(["git", "status"])
        headline = "The saved approval on line 2 may contain a credential."
        for incomplete in (False, True):
            path = self.config(prefix + ("unknown record\n" if incomplete else ""), "local.rules")
            for fmt in ("terminal", "markdown", "saved", "json", "sarif"):
                with self.subTest(incomplete=incomplete, fmt=fmt), patch("stay_safe.save.ROOT", self.root):
                    flags = ["--full"] if fmt == "terminal" else ["--save"] if fmt == "saved" else ["--format", fmt]
                    status, output, _ = self.run_cli(["--rules", str(path), *flags], fmt == "terminal")
                    self.assertEqual(status, 2 if incomplete else 0)
                    if fmt == "json":
                        messages = [f"{risk['title']} {risk['explanation']}" for risk in json.loads(output)["risks"]]
                    elif fmt == "sarif":
                        messages = [r["message"]["text"] for r in json.loads(output)["runs"][0]["results"]]
                    else:
                        if fmt == "saved":
                            output = re.sub(r"<[^>]*>", "", (self.root / REPORT).read_text(encoding="utf-8"))
                        blocks = re.split(r"(?m)^(?:### )?Finding \d+\n+", output)[1:]
                        messages = [b.split("\n", 1)[0].replace("**", "") for b in blocks]
                    self.assertEqual(len(messages), 2)
                    flagged, ordinary = messages
                    self.assertTrue(flagged.startswith(headline + " "), flagged)
                    self.assertEqual(flagged.count(WARNING), 1)
                    self.assertIn("outside the sandbox without asking", flagged)
                    self.assertIn("override", flagged)
                    self.assertEqual("couldn't check every rule" in flagged, incomplete)
                    self.assertNotIn(WARNING, ordinary)

    # Why: #79
    def test_unrecognized_values_leave_the_ordinary_saved_approval_visible(self):
        path = self.config(record(["db", "--password", "$DB_PASSWORD"]), "local.rules")
        status, output, err = self.run_cli(["--rules", str(path), "--format", "markdown"])
        self.assertEqual(status, 0, err)
        self.assertIn("rules-1:prefix_rule.1", output)
        self.assertNotIn(WARNING, output)
        self.assertNotIn("secret-free", output.lower())

    # Why: #79
    def test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them(self):
        token = "FAKE_V02_TOKEN_BURGW0KWNZ0V"
        ky = ('prefix_rule(pattern=["/bin/bash", "-lc", "echo ' + token + ' > ~/outside/v02-cx.txt"], '
              'decision="allow")\n')
        sentence = ("This approval stores a whole shell command, so any token or password typed in it is in this "
                    "file in plain text.")
        step = "If line {} holds a token or password, delete the line and rotate that secret with its provider."
        for content, line, expected in ((ky, 1, True), (record(["git", "status"]), 1, False),
                                        ("\n" + record(["git", "status"]) + ky, 3, True),
                                        ("not a rule\n" + ky, 2, True)):
            path = self.config(content, "default.rules")
            for fmt in ("terminal", "markdown", "saved", "json", "sarif"):
                with self.subTest(line=line, fmt=fmt), patch("stay_safe.save.ROOT", self.root):
                    flags = ["--full"] if fmt == "terminal" else ["--save"] if fmt == "saved" else ["--format", fmt]
                    status, output, err = self.run_cli(["--rules", str(path), *flags], fmt == "terminal")
                    self.assertEqual(status, 2 if content.startswith("not a rule") else 0, err)
                    if fmt == "saved":
                        output = (self.root / REPORT).read_text(encoding="utf-8")
                    self.assertNotIn(token, output + err)
                    self.assertNotIn("FAKE_V02", output + err)
                    self.assertNotIn("outside/v02-cx", output + err)
                    if fmt in ("json", "sarif"):
                        data = json.loads(output)
                        messages = ([r["explanation"] for r in data["risks"]] if fmt == "json" else
                                    [r["message"]["text"] for r in data["runs"][0]["results"]])
                        self.assertEqual(sum(sentence in m for m in messages), 1 if expected else 0)
                        continue
                    visible = re.sub(r"<[^>]*>", "", output) if fmt == "saved" else output
                    blocks = re.split(r"(?m)^(?:### )?Finding \d+$", visible)[1:]
                    flagged = [re.search(r"rules-1:prefix_rule\.\d+", b).group() for b in blocks if sentence in b]
                    stepped = [re.search(r"rules-1:prefix_rule\.\d+", b).group() for b in blocks
                               if step.format(line) in b]
                    target = [f"rules-1:prefix_rule.{line}"] if expected else []
                    self.assertEqual(flagged, target)
                    self.assertEqual(stepped, target)
                    if content.startswith("not a rule"):
                        self.assertIn(f"The approval on line {line} may not apply.", visible)
                    self.assertNotIn("token or password", visible.replace(sentence, "").replace(step.format(line), ""))

    # Why: #79, #1345
    def test_only_a_shell_with_c_or_lc_and_one_command_string_counts_as_a_whole_shell_command(self):
        sentence = "This approval stores a whole shell command"
        whole = [["bash", "-c", "make"], ["sh", "-c", "make"], ["zsh", "-lc", "make"],
                 ["/usr/local/bin/zsh", "-c", "make"], ["/bin/sh", "-lc", "make"]]
        prefixes = [["bash", "-c"], ["bash", "-c", "make", "extra"], ["bash", "-l", "-c"], ["bash", "-ic", "make"],
                    ["bash", "-x", "make"], ["fish", "-c", "make"], ["/bin/bashful", "-c", "make"],
                    ["python3", "-c", "print()"], ["env", "bash", "-c"]]
        credential = [["bash", "-lc", "APP_TOKEN=apricot"]]
        path = self.config("".join(map(record, whole + prefixes + credential)), "local.rules")
        risks = inspect([], rules_path=path)["risks"]
        self.assertEqual([r["entry"] for r in risks if sentence in r["explanation"]],
                         [f"rules-1:prefix_rule.{line}" for line in range(1, 6)])
        self.assertEqual([r["entry"] for r in risks if WARNING in r.get("title", "")], ["rules-1:prefix_rule.15"])

    # Why: #79
    def test_an_empty_or_spaces_only_command_string_gets_no_whole_command_note(self):
        sentence = "This approval stores a whole shell command"
        path = self.config(record(["bash", "-c", ""]) + record(["sh", "-lc", "   "]), "local.rules")
        status, output, err = self.run_cli(["--rules", str(path), "--format", "markdown"])
        self.assertEqual(status, 0, err)
        blocks = re.split(r"(?m)^(?:### )?Finding \d+$", output)[1:]
        self.assertEqual(sorted(re.search(r"rules-1:prefix_rule\.\d+", b).group() for b in blocks),
                         ["rules-1:prefix_rule.1", "rules-1:prefix_rule.2"])
        self.assertNotIn(sentence, output)
        self.assertNotIn("rotate", output)
        self.assertNotIn("token or password", output)
        status, output, err = self.run_cli(["--rules", str(path), "--format", "json"])
        self.assertEqual(status, 0, err)
        risks = json.loads(output)["risks"]
        self.assertEqual([r["entry"] for r in risks], ["rules-1:prefix_rule.1", "rules-1:prefix_rule.2"])
        for risk in risks:
            self.assertNotIn("whole_command_note", risk)
            self.assertNotIn(sentence, risk["explanation"])
