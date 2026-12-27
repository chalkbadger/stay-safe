import json
import re

from stay_safe.claude_report import inspect
from stay_safe import report as codex
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, with_claude_finding_titles

RULE = "environment_credentials"
QUIET = {"permissions": {"defaultMode": "default"}}
SECRETS = {"ANTHROPIC_API_KEY": "sk-ant-api03-value-that-must-stay-private",
           "DATABASE_URL": "postgres://admin:hunter2@prod.example.com/main"}
ENV_GAP = "Settings outside reader coverage were not evaluated: env."
ENV_ITEM = "**Not checked: other names in `env`.** stay-safe checked `env` only for credential names it recognizes."
ENV_STEP = "Review the other names in `env` yourself."
GENERIC = "doesn't yet read these settings"
ENV_CHECKED = {"markdown": "stay-safe checked `env` only for credential names it recognizes.",
               "plain": "stay-safe checked env only for credential names it recognizes.",
               "html": "stay-safe checked <code>env</code> only for credential names it recognizes.",
               "json": "env was checked only for credential names stay-safe recognizes",
               "sarif": "env was checked only for credential names stay-safe recognizes"}
I23 = ("A user reported that an agent that could read a production database URL dropped all 22 production tables "
       "with a migration command.")
FORMATS = ("markdown", "plain", "html", "json", "sarif")


class EnvCredentials(ConfigCase):
    def scan(self, env):
        return inspect([self.config(json.dumps({**QUIET, "env": env}), "settings.json")])

    def found(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def env_unchecked(self, report):
        text = render(report, "markdown")
        return any(gap.endswith(ENV_GAP) for gap in report["inspection_gaps"]) or ENV_ITEM in text

    # Why: #1495, #1437
    def test_env_storage_warning_and_advice_in_shareable_reports(self):
        cases = (({"ANTHROPIC_API_KEY": SECRETS["ANTHROPIC_API_KEY"]}, False),
                 ({"ANTHROPIC_API_KEY": SECRETS["ANTHROPIC_API_KEY"]}, True),
                 ({"DATABASE_URL": SECRETS["DATABASE_URL"]}, True),
                 ({"GH_TOKEN": "fixture-github-value", "OPENAI_API_KEY": "fixture-openai-value"}, True))
        for credentials, scrub in cases:
            with self.subTest(names=tuple(credentials), scrub=scrub):
                env = dict(credentials)
                if scrub:
                    env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"] = "1"
                settings = {**QUIET, "env": env}
                path = self.config(json.dumps(settings), "settings.json")
                home = agent_home(self.root)
                args = ("--agent", "claude", "--config", str(path))
                options = {"cwd": self.root, "STAY_SAFE_TEST_NO_NETWORK": "1"}
                names = " and ".join(f"`{name}`" for name in credentials)
                storage = f"Claude can expose {names} by reading this settings file"
                for output in ("markdown", "json", "sarif"):
                    with self.subTest(output=output):
                        run = run_home(home, *args, "--format", output, **options)
                        self.assertFalse(any(value in run.stdout or value in run.stderr for value in credentials.values()),
                                         "Report disclosed an env value")
                        self.assertEqual(run.returncode, 0)
                        self.assertTrue(all(part in run.stdout for part in (
                            storage, "settings-1", "plain text",
                        )), "Report omitted the named file-storage warning")
                findings = self.found(inspect([path]))
                self.assertEqual(len(findings), 1, "Expected one credential finding for the settings file")
                risk, = findings
                removal = re.match(r"Remove (.+?) from `([^`]+)`\.", risk["advice"])
                self.assertIsNotNone(removal, "Advice should start with the settings edit")
                names_to_remove, section_name = removal.groups()
                for name in re.findall(r"`([^`]+)`", names_to_remove):
                    del settings[section_name][name]
                self.assertIn("only to the program that needs it", risk["advice"])
                self.assertNotIn("apiKeyHelper", risk["advice"])
                self.assertNotIn("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", risk["advice"])
                self.config(json.dumps(settings), path.name)
                after = run_home(home, *args, "--format", "json", **options)
                self.assertFalse(any(value in after.stdout or value in after.stderr for value in credentials.values()),
                                 "Rescan disclosed an env value")
                self.assertEqual(after.returncode, 0)
                report = json.loads(after.stdout)
                self.assertEqual(report["risks"], [])
                self.assertNotIn("settings-1:apiKeyHelper", [entry["id"] for entry in report["catalog"]])

    # Why: #1437
    def test_scrubbed_keys_are_not_reported_as_reaching_commands(self):
        for name in ("ANTHROPIC_API_KEY", "AWS_SECRET_ACCESS_KEY"):
            with self.subTest(name=name):
                report = self.scan({name: "inert-fixture", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
                risk, = self.found(report)
                storage = (f"Claude can expose `{name}` by reading this settings file, "
                           "where `env` stores it in plain text.")
                scrub = ("`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` is on in this `env`. It removes credentials it recognizes "
                         "by name or by the shape of their value from Bash commands, hooks and stdio MCP servers, "
                         f"and leaves GitHub tokens and proxy settings in place. It removes `{name}` from those subprocesses.")
                with self.subTest(output="finding"):
                    self.assertEqual(risk["explanation"], f"{storage} {scrub}")
                with self.subTest(output="markdown"):
                    markdown = with_claude_finding_titles(render(report, "markdown"))
                    finding = markdown.partition("\n### Claude Code finding 1\n\n")[2]
                    self.assertEqual(finding.split("\n\n", 1)[0], f"**{storage}** {scrub}")

    # Why: #1437, #1440
    def test_env_storage_warning_survives_when_command_inheritance_is_uncertain(self):
        for scrub, command in ((False, "Every command Claude runs"),
                               (True, "`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` is on")):
            with self.subTest(scrub=scrub):
                env = {"GH_TOKEN": "offline-fixture-token"}
                if scrub:
                    env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"] = "1"
                settings = {**QUIET, "env": env, "sandbox": {"network": {"httpProxyPort": None}}}
                path = self.config(json.dumps(settings), "settings.json")
                report = inspect([path])
                risk, = self.found(report)
                self.assertIn("by reading this settings file", risk["explanation"])
                self.assertIn(f"If Claude Code loads this file, {command[0].lower()}{command[1:]}", risk["explanation"])
                if scrub:
                    self.assertIn("leaves `GH_TOKEN` in place, so commands still get it", risk["explanation"])
                self.assertEqual(render(report, "markdown").count("Claude Code may not load this settings file."), 1)
                del settings["sandbox"]
                self.config(json.dumps(settings), path.name)
                repaired, = self.found(inspect([path]))
                self.assertIn(command, repaired["explanation"])
                self.assertNotIn("If Claude Code loads this file", repaired["explanation"])

    # Why: #998
    def test_anthropic_auth_token_warns_in_all_formats_without_its_value(self):
        token = "gateway-token-value-to-withhold"
        report = self.scan({"ANTHROPIC_AUTH_TOKEN": token})
        self.assertEqual(len(self.found(report)), 1, "Auth token finding is missing")
        risk, = self.found(report)
        self.assertIn("Every command Claude runs", risk["explanation"])
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("ANTHROPIC_AUTH_TOKEN", text)
                self.assertIn(RULE, text)
                self.assertNotIn(token, text)
                self.assertNotIn("other names in", text)
                self.assertNotIn("env was checked only", text)
                self.assertNotIn("env has other names", text)

    # Why: #998
    def test_scrub_removes_anthropic_auth_token_only_when_recognized(self):
        findings = self.found(self.scan({"ANTHROPIC_AUTH_TOKEN": "fixture", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertEqual(len(findings), 1, "Auth token finding is missing with scrub on")
        risk, = findings
        self.assertIn("removes `ANTHROPIC_AUTH_TOKEN` only when it recognizes it", risk["explanation"])

    # Why: #1495, #726
    def test_credential_names_in_env_warn_in_all_five_formats_without_their_values(self):
        for env, names in (({"ANTHROPIC_API_KEY": SECRETS["ANTHROPIC_API_KEY"]}, ["ANTHROPIC_API_KEY"]),
                           ({"DATABASE_URL": SECRETS["DATABASE_URL"]}, ["DATABASE_URL"]),
                           (SECRETS, ["ANTHROPIC_API_KEY", "DATABASE_URL"])):
            with self.subTest(names=names):
                report = self.scan(env)
                risk, = self.found(report)
                self.assertEqual(risk["incidents"], ["I36", "I23"])
                self.assertEqual(risk["entry"], "settings-1:env")
                for name in names:
                    self.assertIn(f"`{name}`", risk["explanation"])
                for words in ("every command claude runs", "every program it starts", "without asking"):
                    self.assertIn(words, risk["explanation"].lower())
                for words in ("Remove", "`env`", "only to the program that needs it"):
                    self.assertIn(words, risk["advice"])
                for output in FORMATS:
                    with self.subTest(output=output):
                        text = render(report, output)
                        self.assertIn(names[0], text)
                        self.assertIn(RULE if output == "json" else f"docs/rules.md#{RULE}", text)
                        for value in SECRETS.values():
                            self.assertNotIn(value, text)
                        for part in ("hunter2", "prod.example.com", "sk-ant"):
                            self.assertNotIn(part, text)
                        if output != "sarif":
                            self.assertIn("I36", text)
                            self.assertIn("I23", text)
                self.assertIn("*Check:* Look at the names under `env` in `<settings-1>`. Other settings files",
                              render(report, "markdown"))

    # Why: #726
    def test_unrecognized_names_give_no_finding_keep_env_not_checked_and_stay_private(self):
        report = self.scan({"DISABLE_AUTO_COMPACT": "1"})
        self.assertEqual(self.found(report), [])
        self.assertTrue(self.env_unchecked(report))
        mixed = self.scan({"MY_PRIVATE_SERVICE_TOKEN": "x", "GH_TOKEN": "ghp_private_value"})
        risk, = self.found(mixed)
        self.assertIn("`GH_TOKEN`", risk["explanation"])
        self.assertTrue(self.env_unchecked(mixed))
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(mixed, output)
                self.assertNotIn("MY_PRIVATE_SERVICE_TOKEN", text)
                self.assertNotIn("ghp_private_value", text)

    # Why: #726
    def test_only_recognized_names_give_the_finding_and_take_env_off_not_checked(self):
        for env in ({"ANTHROPIC_API_KEY": "a"}, {"GH_TOKEN": "a", "GITHUB_TOKEN": "b", "OPENAI_API_KEY": "c"},
                    {"DATABASE_URL": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}):
            with self.subTest(env=sorted(env)):
                report = self.scan(env)
                self.assertEqual(len(self.found(report)), 1)
                self.assertFalse(self.env_unchecked(report))
                self.assertNotIn("not evaluated: env", render(report, "markdown"))

    # Why: #1495, #726, #1690
    def test_scrub_on_says_what_it_removes_and_leaves(self):
        report = self.scan({**SECRETS, "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        risk, = self.found(report)
        text = risk["explanation"] + " " + risk["advice"]
        for words in ("`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`", "is on", "by name", "value", "GitHub tokens",
                      "proxy settings"):
            self.assertIn(words, text)
        self.assertIn("and leaves GitHub tokens and proxy settings in place.", risk["explanation"])
        for output in ("markdown", "plain", "html", "json"):
            with self.subTest(output=output):
                self.assertIn("proxy settings", render(report, output))
        off, = self.found(self.scan(SECRETS))
        self.assertEqual(risk["advice"], off["advice"])
        self.assertNotIn("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", risk["advice"])
        disabled, = self.found(self.scan({**SECRETS, "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "0"}))
        self.assertEqual(disabled["advice"], off["advice"])
        self.assertNotIn("is on", off["explanation"] + " " + off["advice"])
        self.assertNotIn("proxy settings", off["explanation"])
        self.assertIn("removes `ANTHROPIC_API_KEY` from those subprocesses", risk["explanation"])

    # Why: #726
    def test_my_story_moving_the_key_out_clears_the_warning(self):
        home = agent_home(self.root, claude=json.dumps({**QUIET, "env": {"ANTHROPIC_API_KEY": "sk-story"}}))
        before = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertNotIn("sk-story", before.stdout + before.stderr)
        self.assertEqual([risk["rule"] for risk in json.loads(before.stdout)["risks"]], [RULE])
        self.assertEqual(before.returncode, 0)
        (home / ".claude" / "settings.json").write_text(json.dumps({**QUIET, "env": {}}), encoding="utf-8")
        after = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual((after.returncode, json.loads(after.stdout)["risks"]), (0, []))

    # Why: #1495, #726
    def test_github_tokens_reach_commands_with_the_scrub_on_or_off(self):
        off, = self.found(self.scan({"GH_TOKEN": "ghp_x"}))
        self.assertNotIn("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", off["advice"])
        self.assertIn("Remove `GH_TOKEN` from `env`.", off["advice"])
        self.assertNotIn("each", off["advice"])
        lead, = [line for line in with_claude_finding_titles(render(self.scan({"GH_TOKEN": "ghp_x"}), "markdown")).splitlines()
                 if line.startswith("**Claude can expose `GH_TOKEN`")]
        for words in ("pays", "database"):
            self.assertNotIn(words, lead)
        on, = self.found(self.scan({"GH_TOKEN": "ghp_x", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("leaves `GH_TOKEN` in place, so commands still get it", on["explanation"])
        self.assertNotIn("unless", on["explanation"])
        mixed, = self.found(self.scan({"GITHUB_TOKEN": "a", "OPENAI_API_KEY": "b"}))
        self.assertIn("Remove `GITHUB_TOKEN` and `OPENAI_API_KEY` from `env`.", mixed["advice"])
        self.assertNotIn("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", mixed["advice"])
        mixed_on, = self.found(self.scan({"GITHUB_TOKEN": "a", "OPENAI_API_KEY": "b",
                                         "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("leaves `GITHUB_TOKEN` in place, so commands still get it", mixed_on["explanation"])
        self.assertEqual(mixed_on["advice"], mixed["advice"])

    # Why: #726
    def test_with_the_scrub_on_anthropic_api_key_is_removed_from_subprocesses(self):
        alone = self.scan({"ANTHROPIC_API_KEY": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        risk, = self.found(alone)
        self.assertIn("removes `ANTHROPIC_API_KEY` from those subprocesses", risk["explanation"])
        self.assertNotIn("commands still get", risk["explanation"])
        self.assertFalse(self.env_unchecked(alone))
        risk, = self.found(self.scan({"ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "b",
                                      "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("removes `ANTHROPIC_API_KEY` from those subprocesses", risk["explanation"])
        self.assertNotIn("removes `ANTHROPIC_API_KEY` only when", risk["explanation"])
        self.assertIn("`OPENAI_API_KEY`", risk["explanation"])
        self.assertIn("removes `OPENAI_API_KEY` only when it recognizes it", risk["explanation"])

    def test_gemini_and_aws_key_names_in_env_warn_and_take_env_off_not_checked(self):
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "AWS_SECRET_ACCESS_KEY"):
            with self.subTest(name=name):
                report = self.scan({name: "private-key-value"})
                found = self.found(report)
                self.assertEqual(len(found), 1)
                risk = found[0]
                self.assertEqual(risk["entry"], "settings-1:env")
                self.assertIn(f"gets `{name}` from `env`", risk["explanation"])
                self.assertIn("every command claude runs", risk["explanation"].lower())
                self.assertFalse(self.env_unchecked(report))
                self.assertNotIn("private-key-value", render(report, "markdown"))

    def test_with_the_scrub_on_aws_secret_access_key_is_removed_from_subprocesses(self):
        alone = self.scan({"AWS_SECRET_ACCESS_KEY": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        risk, = self.found(alone)
        self.assertIn("removes `AWS_SECRET_ACCESS_KEY` from those subprocesses", risk["explanation"])
        self.assertNotIn("commands still get", risk["explanation"])
        self.assertFalse(self.env_unchecked(alone))
        risk, = self.found(self.scan({"AWS_SECRET_ACCESS_KEY": "a", "OPENAI_API_KEY": "b",
                                      "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("removes `AWS_SECRET_ACCESS_KEY` from those subprocesses", risk["explanation"])
        self.assertNotIn("removes `AWS_SECRET_ACCESS_KEY` only when", risk["explanation"])
        self.assertIn("`OPENAI_API_KEY`", risk["explanation"])

    def test_with_the_scrub_on_gemini_names_are_removed_only_when_recognized(self):
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            with self.subTest(name=name):
                report = self.scan({name: "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
                found = self.found(report)
                self.assertEqual(len(found), 1)
                risk = found[0]
                self.assertIn(f"`{name}`", risk["explanation"])
                self.assertIn(f"removes `{name}` only when it recognizes it", risk["explanation"])
                self.assertFalse(self.env_unchecked(report))

    def test_other_names_get_their_own_env_item_that_names_none_of_them(self):
        for env, finding in (({"DATABASE_URL": SECRETS["DATABASE_URL"], "MY_SERVICE_FLAG": "1"}, True),
                             ({"MY_SERVICE_FLAG": "1"}, False)):
            with self.subTest(env=sorted(env)):
                report = self.scan(env)
                self.assertEqual(len(self.found(report)), int(finding))
                markdown = render(report, "markdown")
                not_checked = markdown.split("## Claude Code not checked", 1)[1].split("\n## ", 1)[0]
                self.assertIn(f"{ENV_ITEM}\n\n*What to do:* {ENV_STEP}", not_checked)
                self.assertNotIn(GENERIC, markdown)
                for output in FORMATS:
                    with self.subTest(output=output):
                        text = render(report, output)
                        self.assertNotIn("MY_SERVICE_FLAG", text)
                        self.assertNotIn("not evaluated: env", text)
                        self.assertIn(ENV_CHECKED[output], text)
        other = render(inspect([self.config(json.dumps({**QUIET, "worktree": {"a": 1},
                                                        "env": {"MY_SERVICE_FLAG": "1"}}), "settings.json")]),
                       "markdown")
        self.assertIn(ENV_ITEM, other)
        self.assertIn(f"{GENERIC}: worktree.", other)
        self.assertNotIn("MY_SERVICE_FLAG", other)

    def test_credential_names_in_another_case_warn_by_the_name_as_written(self):
        for env, names in (({"database_url": "a"}, ["database_url"]),
                           ({"openai_api_key": "a", "Gh_Token": "b"}, ["Gh_Token", "openai_api_key"])):
            with self.subTest(env=sorted(env)):
                report = self.scan(env)
                found = self.found(report)
                self.assertEqual(len(found), 1)
                risk = found[0]
                self.assertEqual(risk["configured_evidence"], [f"names: {', '.join(names)}"])
                for name in names:
                    self.assertIn(f"`{name}`", risk["explanation"])
                self.assertFalse(self.env_unchecked(report))

    def test_the_scrub_classifies_names_and_its_switch_by_exact_spelling(self):
        found = self.found(self.scan({"anthropic_api_key": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertEqual(len(found), 1)
        risk = found[0]
        self.assertIn("`anthropic_api_key`", risk["explanation"])
        self.assertIn("removes `anthropic_api_key` only when it recognizes it", risk["explanation"])
        kept, = self.found(self.scan({"gh_token": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("removes `gh_token` only when it recognizes it", kept["explanation"])
        lower = self.scan({"DATABASE_URL": "a", "claude_code_subprocess_env_scrub": "1"})
        off, = self.found(lower)
        self.assertNotIn("is on", off["explanation"] + " " + off["advice"])
        self.assertTrue(self.env_unchecked(lower))

    def test_both_database_incident_sentences_say_a_user_reported_them(self):
        claude = render(self.scan({"DATABASE_URL": "a"}), "markdown")
        self.assertIn(f"*How it has gone wrong:* A user reported that Claude ran about 192 paid image calls with a "
                      f"Gemini key it found in its commands' environment, without asking. {I23} [I36]", claude)
        codex_report = render(codex.inspect([self.config("", "config.toml")]), "markdown")
        self.assertIn(f"*How it has gone wrong:* {I23} [I23]", codex_report)
