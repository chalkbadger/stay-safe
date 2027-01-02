from collections.abc import Mapping
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import re
import subprocess
import sys
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.claims.secrets import CREDENTIAL_SERVICES
from tests.support import ConfigCase, REPORT, ROOT, full_scope, hang_guard


SCOPE = "We checked this command’s environment for variable names commonly used to store API keys and tokens."
NOTICE = "These names will be visible to Codex in this conversation."
REVEAL = "Show matching names"


class Terminal(io.StringIO):
    def isatty(self):
        return True


class NamesOnly(Mapping):
    def __init__(self, names):
        self.names = names

    def __iter__(self):
        return iter(self.names)

    def __len__(self):
        return len(self.names)

    def __getitem__(self, name):
        if name in self.names:
            raise AssertionError("read a variable value")
        raise KeyError(name)


class EnvironmentCheckTests(ConfigCase):
    # Why: #1213
    def test_usage_guide_lists_the_known_names_and_their_services(self):
        guide = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
        _, table = guide.split("| Service | Known names |\n| --- | --- |\n")
        service_labels = {"GitHub CLI": "GitHub", "OpenAI API": "OpenAI", "Anthropic API": "Anthropic"}
        documented = []
        for row in table.split("\n\n", 1)[0].splitlines():
            _, label, names, _ = row.split("|")
            label = re.sub(r"^\[([^\]]+)\]\([^)]+\)$", r"\1", label.strip())
            service = service_labels.get(label, label)
            documented.extend((name.strip().strip("`"), service) for name in names.split(","))
        self.assertCountEqual(documented, CREDENTIAL_SERVICES.items())

    def check(self, env, answer, args=("--check-env",), terminal_input=True, terminal_output=True):
        stdin = (Terminal if terminal_input else io.StringIO)(answer)
        stdout = Terminal() if terminal_output else io.StringIO()
        errors = io.StringIO()
        with patch.object(os, "environ", env), patch.object(sys, "stdin", stdin), \
                redirect_stdout(stdout), redirect_stderr(errors):
            try:
                status = main(list(args))
            except SystemExit as error:
                status = error.code
        return status, stdout.getvalue(), errors.getvalue()

    # Why: #998
    def test_check_env_lists_anthropic_auth_token_without_reading_its_value(self):
        status, out, err = self.check(NamesOnly(["ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL"]), REVEAL + "\n")
        self.assertEqual((status, err), (0, ""))
        self.assertIn("This command received ANTHROPIC_AUTH_TOKEN.", out)
        self.assertIn("don’t need Anthropic access", out)
        self.assertNotIn("ANTHROPIC_BASE_URL", out)

    # Why: #58
    def test_only_names_are_compared_and_each_match_names_the_service(self):
        services = {"GH_TOKEN": "GitHub", "GITHUB_TOKEN": "GitHub",
                    "OPENAI_API_KEY": "OpenAI", "ANTHROPIC_API_KEY": "Anthropic"}
        for name, service in services.items():
            with self.subTest(name=name):
                status, out, err = self.check(NamesOnly([name]), REVEAL + "\n")
                self.assertEqual((status, err), (0, ""))
                self.assertIn(f"This command received {name}.", out)
                self.assertIn(f"don’t need {service} access", out)

        env = NamesOnly([*services, "PRIVATE_PROJECT_TOKEN", "OPENAI_API_KEY_EXTRA"])
        status, out, err = self.check(env, REVEAL + "\n")
        self.assertEqual((status, err), (0, ""))
        self.assertIn(SCOPE, out)
        self.assertIn(NOTICE, out)
        for name, service in services.items():
            self.assertEqual(out.count(name), 1)
            self.assertIn(f"{name} — {service}", out)
        for private in ("PRIVATE_PROJECT", "OPENAI_API_KEY_EXTRA"):
            self.assertNotIn(private, out)
        for text in ("only the names", "start your session without", "run the check again"):
            self.assertIn(text, out)

    def test_gemini_and_aws_key_names_are_listed_with_the_service_their_docs_name(self):
        services = {"GEMINI_API_KEY": "Gemini API", "GOOGLE_API_KEY": "Gemini API",
                    "AWS_SECRET_ACCESS_KEY": "AWS"}
        for name, service in services.items():
            with self.subTest(name=name):
                status, out, err = self.check(NamesOnly([name]), REVEAL + "\n")
                self.assertEqual((status, err), (0, ""))
                self.assertIn(f"This command received {name}.", out)
                self.assertIn(f"don’t need {service} access", out)

        status, out, err = self.check(NamesOnly([*services, "GEMINI_PROJECT", "AWS_ACCESS_KEY_ID"]), REVEAL + "\n")
        self.assertEqual((status, err), (0, ""))
        for name, service in services.items():
            self.assertEqual(out.count(name), 1)
            self.assertIn(f"  {name} — {service}\n", out)
        for unlisted in ("GEMINI_PROJECT", "AWS_ACCESS_KEY_ID"):
            self.assertNotIn(unlisted, out)

    # Why: #1109, #1690
    def test_check_env_reveals_only_safe_prefixed_credential_names_after_consent(self):
        services = {"PAID_GEMINI_API_KEY": "Gemini API", "team_2_OPENAI_API_KEY": "OpenAI"}
        hidden = ("GEMINI_API_KEY_BACKUP", "PAIDGEMINI_API_KEY", "PAID-GEMINI_API_KEY",
                  "PAID\n_GEMINI_API_KEY", "2PAID_GEMINI_API_KEY", "ΠAID_GEMINI_API_KEY")
        value = "fixture-value\nsecond line"
        names = (*services, *hidden)
        env = dict.fromkeys(names, value)

        for input_env in (env, NamesOnly(names)):
            with self.subTest(environment=type(input_env).__name__):
                status, out, err = self.check(input_env, "\n")
                self.assertEqual((status, err), (0, ""))
                self.assertNotIn(value, out)
                for name in names:
                    self.assertNotIn(name, out)
                self.assertIn("Names withheld.", out)

                status, out, err = self.check(input_env, REVEAL + "\n")
                self.assertEqual((status, err), (0, ""))
                notice = out.index("Anyone who can read this terminal can see the names you reveal.")
                choice = out.index(REVEAL)
                self.assertLess(notice, choice)
                for name, service in services.items():
                    self.assertEqual(out.count(name), 1)
                    self.assertGreater(out.index(f"  {name} — {service}\n"), choice)
                for private in (*hidden, "fixture-value", "second line"):
                    self.assertNotIn(private, out)

    # Why: #1109, #1344
    def test_claude_report_points_to_private_check_without_inspecting_credential_names(self):
        name, value = "PAID_GEMINI_API_KEY", "gemini-fixture-value"
        config = self.config('{"permissions": {"defaultMode": "default"}}', "settings.json")

        class ReportEnvironment(NamesOnly):
            def __iter__(self):
                raise AssertionError("ordinary report inventoried its environment")

        args = ("--agent", "claude", "--config", str(config), "--format", "markdown")
        plain = self.check({}, "", args)
        for env in ({name: value}, ReportEnvironment([name])):
            with self.subTest(environment=type(env).__name__):
                status, out, err = self.check(env, "", args)
                self.assertEqual((status, out, err), plain)
                self.assertEqual((status, err), (0, ""))
                self.assertIn("# Claude Code configuration diagnostic", out)
                self.assertIn("docs/report.md#full-scope)", out)
                self.assertNotIn("`--check-env`", out)
                json_status, encoded, json_err = self.check(env, "", (*args[:-1], "json"))
                self.assertEqual((json_status, json_err), (0, ""))
                scope = " ".join(json.loads(encoded)["scope"])
                guide = " ".join(full_scope().split())
                for text in (scope, guide):
                    self.assertEqual(text.count("`--check-env`"), 1)
                    self.assertRegex(text, r"API keys.*Claude Code starts with can reach its commands\.")
                    self.assertRegex(text, r"`--check-env`.*Claude Code session you want to check")
                self.assertRegex(scope, r"\[I36\]\(https://github.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/"
                                       r"incidents\.md#i36-paid-api-key-in-the-environment-used-without-asking\)")
                self.assertIn("[I36](../incidents.md#i36-paid-api-key-in-the-environment-used-without-asking)", guide)
                for private in (name, value, REVEAL):
                    self.assertNotIn(private, out + encoded)

    # Why: #58
    def test_names_are_withheld_until_the_recipient_notice_and_exact_choice(self):
        for answer in ("", "\n", "no\n", "yes\n"):
            with self.subTest(answer=answer):
                status, out, err = self.check({"GITHUB_TOKEN": "fixture-value"}, answer)
                self.assertEqual((status, err), (0, ""))
                self.assertIn("terminal", out)
                self.assertLess(out.index(NOTICE), out.index(REVEAL))
                self.assertLess(out.index("These names will be visible to Claude Code in this conversation."),
                                out.index(REVEAL))
                self.assertNotIn("GITHUB_TOKEN", out)
                self.assertNotIn("fixture-value", out)

    # Why: #58
    def test_two_processes_report_only_the_names_each_received(self):
        script = ("import io, os, sys\nfrom stay_safe.cli import main\n"
                  "def forbid_writes(event, args):\n"
                  "    if event == 'open' and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):\n"
                  "        raise AssertionError('private check attempted a file write')\n"
                  "sys.addaudithook(forbid_writes)\n"
                  "sys.stdin = io.StringIO('Show matching names\\n')\n"
                  "sys.stdin.isatty = sys.stdout.isatty = lambda: True\n"
                  "sys.exit(main(['--check-env']))")
        for name, other in (("GH_TOKEN", "OPENAI_API_KEY"), ("OPENAI_API_KEY", "GH_TOKEN")):
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                        env={name: ""}, text=True, capture_output=True, timeout=hang_guard())
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertIn(name, result.stdout)
                self.assertNotIn(other, result.stdout)

    # Why: #58
    def test_unlisted_names_give_the_limit_of_a_zero_match(self):
        status, out, err = self.check(NamesOnly(["OTHER_API_KEY", "github_token", "GITHUB_TOKEN_EXTRA"]), "")
        self.assertEqual((status, err), (0, ""))
        self.assertIn(SCOPE, out)
        self.assertIn("No matching names found. Credentials stored under other names would go undetected.", out)
        self.assertNotIn("OTHER_API_KEY", out)
        self.assertNotIn(REVEAL, out)

    # Why: #58
    def test_redirected_streams_and_report_options_cannot_reveal_names(self):
        options = [
            ("--save",), ("--format", "json"), ("--format", "markdown"), ("--format", "sarif"),
            ("--agent", "codex"), ("--rules", "sample"), ("--config", "sample"),
            ("--workspace", "."), ("--check-header-credentials",),
        ]
        cases = [(("--check-env", *option), True, True) for option in options]
        cases.extend([(("--check-env",), False, True), (("--check-env",), True, False)])
        for args, stdin, stdout in cases:
            with self.subTest(args=args, stdin=stdin, stdout=stdout):
                status, out, err = self.check({"GH_TOKEN": "fixture-value"}, REVEAL + "\n", args, stdin, stdout)
                self.assertEqual((status, out), (1, ""))
                self.assertIn("--check-env", err)
                self.assertNotIn("GH_TOKEN", err)
                self.assertNotIn("fixture-value", err)

    # Why: #58, #1345
    def test_revealing_then_saving_and_exporting_keeps_the_inventory_private(self):
        env = {"GITHUB_TOKEN": "multiline\nfixture-value", "GH_TOKEN": "other-fixture-value",
               "UNLISTED_FIXTURE_TOKEN": "unlisted-value"}
        cfg = self.config('[shell_environment_policy]\ninherit="all"\n')
        with patch("stay_safe.save.ROOT", self.root):
            self.assertIn("GITHUB_TOKEN", self.check(env, REVEAL + "\n")[1])
        self.assertEqual(set(os.listdir(self.root)), {cfg.name})

        class ReportEnvironment(Mapping):
            def __iter__(self):
                raise AssertionError("ordinary report inventoried its environment")

            def __len__(self):
                return len(env)

            def __getitem__(self, name):
                if name in env:
                    raise AssertionError("ordinary report checked a private variable")
                raise KeyError(name)

        with patch.object(os, "environ", ReportEnvironment()), patch("stay_safe.save.ROOT", self.root):
            for flags in (("--full",), ("--save",), ("--format", "json"), ("--format", "sarif")):
                out, err = io.StringIO(), io.StringIO()
                with self.subTest(flags=flags), redirect_stdout(out), redirect_stderr(err):
                    self.assertIn(main(["--config", str(cfg), *flags]), (0, 2))
                    output = out.getvalue() + err.getvalue()
                    if flags == ("--save",):
                        output += (self.root / REPORT).read_text(encoding="utf-8")
                    self.assertIn("environment_inheritance", output)
                    example = ("For example, a command that receives {} can read code from private repositories "
                               "the token has permission to read.")
                    output = output.replace(example.format("`GITHUB_TOKEN`"), "", 1)
                    if flags == ("--save",):
                        output = output.replace(example.format("<code>GITHUB_TOKEN</code>"), "", 1)
                    for private in (*env, "multiline", "fixture-value", "other-fixture-value", "unlisted-value", REVEAL, NOTICE):
                        self.assertNotIn(private, output)
        self.assertEqual(set(os.listdir(self.root)), {cfg.name, REPORT})
