import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home

RULE = "environment_credentials"
QUIET = {"permissions": {"defaultMode": "default"}}
SECRETS = {"ANTHROPIC_API_KEY": "sk-ant-api03-value-that-must-stay-private",
           "DATABASE_URL": "postgres://admin:hunter2@prod.example.com/main"}
ENV_GAP = "Settings outside reader coverage were not evaluated: env."
FORMATS = ("markdown", "plain", "html", "json", "sarif")


class EnvCredentials(ConfigCase):
    def scan(self, env):
        return inspect([self.config(json.dumps({**QUIET, "env": env}), "settings.json")])

    def found(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def env_unchecked(self, report):
        return any(gap.endswith(ENV_GAP) for gap in report["inspection_gaps"])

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
                for words in ("remove", "`env`", "`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`", "`1`"):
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

    def test_only_recognized_names_give_the_finding_and_take_env_off_not_checked(self):
        for env in ({"ANTHROPIC_API_KEY": "a"}, {"GH_TOKEN": "a", "GITHUB_TOKEN": "b", "OPENAI_API_KEY": "c"},
                    {"DATABASE_URL": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}):
            with self.subTest(env=sorted(env)):
                report = self.scan(env)
                self.assertEqual(len(self.found(report)), 1)
                self.assertFalse(self.env_unchecked(report))
                self.assertNotIn("not evaluated: env", render(report, "markdown"))

    def test_scrub_on_says_what_it_removes_and_leaves(self):
        report = self.scan({**SECRETS, "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        risk, = self.found(report)
        text = risk["explanation"] + " " + risk["advice"]
        for words in ("`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`", "is on", "by name", "value", "GitHub tokens",
                      "proxy settings"):
            self.assertIn(words, text)
        for output in ("markdown", "plain", "html", "json"):
            with self.subTest(output=output):
                self.assertIn("proxy settings", render(report, output))
        off = self.found(self.scan({**SECRETS, "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "0"}))[0]
        self.assertNotIn("is on", off["explanation"] + " " + off["advice"])
        self.assertNotIn("proxy settings", off["explanation"])
        self.assertNotIn("ANTHROPIC_API_KEY", risk["explanation"])

    def test_my_story_moving_the_key_out_clears_the_warning(self):
        home = agent_home(self.root, claude=json.dumps({**QUIET, "env": {"ANTHROPIC_API_KEY": "sk-story"}}))
        before = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertNotIn("sk-story", before.stdout + before.stderr)
        self.assertEqual([risk["rule"] for risk in json.loads(before.stdout)["risks"]], [RULE])
        self.assertEqual(before.returncode, 0)
        (home / ".claude" / "settings.json").write_text(json.dumps({**QUIET, "env": {}}), encoding="utf-8")
        after = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual((after.returncode, json.loads(after.stdout)["risks"]), (0, []))

    def test_github_tokens_reach_commands_with_the_scrub_on_or_off(self):
        off, = self.found(self.scan({"GH_TOKEN": "ghp_x"}))
        self.assertNotIn("CLAUDE_CODE_SUBPROCESS_ENV_SCRUB", off["advice"])
        self.assertIn("remove it from `env`", off["advice"])
        self.assertNotIn("each", off["advice"])
        lead, = [line for line in render(self.scan({"GH_TOKEN": "ghp_x"}), "markdown").splitlines()
                 if line.startswith("**Every command")]
        for words in ("pays", "database"):
            self.assertNotIn(words, lead)
        on, = self.found(self.scan({"GH_TOKEN": "ghp_x", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertIn("every command claude runs", on["explanation"].lower())
        self.assertNotIn("unless", on["explanation"])
        self.assertIn("leaves `GH_TOKEN` in place, so commands still get it", on["advice"])
        mixed, = self.found(self.scan({"GITHUB_TOKEN": "a", "OPENAI_API_KEY": "b"}))
        self.assertIn("`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` to `1`", mixed["advice"])
        self.assertIn("leaves `GITHUB_TOKEN` in place", mixed["advice"])

    def test_with_the_scrub_on_anthropic_api_key_is_left_out(self):
        alone = self.scan({"ANTHROPIC_API_KEY": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        self.assertEqual(self.found(alone), [])
        self.assertFalse(self.env_unchecked(alone))
        risk, = self.found(self.scan({"ANTHROPIC_API_KEY": "a", "OPENAI_API_KEY": "b",
                                      "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertNotIn("ANTHROPIC_API_KEY", risk["explanation"] + risk["advice"])
        self.assertIn("`OPENAI_API_KEY`", risk["explanation"])
        self.assertIn("removes `OPENAI_API_KEY` only when it recognizes it", risk["advice"])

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

    def test_with_the_scrub_on_aws_secret_access_key_is_left_out(self):
        alone = self.scan({"AWS_SECRET_ACCESS_KEY": "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
        self.assertEqual(self.found(alone), [])
        self.assertFalse(self.env_unchecked(alone))
        risk, = self.found(self.scan({"AWS_SECRET_ACCESS_KEY": "a", "OPENAI_API_KEY": "b",
                                      "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}))
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", risk["explanation"] + risk["advice"])
        self.assertIn("`OPENAI_API_KEY`", risk["explanation"])

    def test_with_the_scrub_on_gemini_names_are_removed_only_when_recognized(self):
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            with self.subTest(name=name):
                report = self.scan({name: "a", "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"})
                found = self.found(report)
                self.assertEqual(len(found), 1)
                risk = found[0]
                self.assertIn(f"`{name}`", risk["explanation"])
                self.assertIn("unless its credential scrub recognizes it", risk["explanation"])
                self.assertIn(f"removes `{name}` only when it recognizes it", risk["advice"])
                self.assertFalse(self.env_unchecked(report))
