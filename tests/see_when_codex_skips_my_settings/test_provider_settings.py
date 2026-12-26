import json
from itertools import product

from stay_safe.report import inspect, render
from tests.report_support import ReportLayoutCase
from tests.support import section


BASE = ('approval_policy = "on-request"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\n'
        'shell_environment_policy.inherit = "none"\n')
BEDROCK = '[model_providers.amazon-bedrock]\n'
RUNTIME = '[model_providers.amazon-bedrock-runtime]\n'
CUSTOM = '[model_providers.custom]\nname = "PRIVATE_FIXTURE"\n'
AUTH = 'auth = {command = "PRIVATE_FIXTURE"}\n'
AWS = 'aws = {}\n'
AUTH_GAP = "Model-provider command-backed authentication is outside reader coverage."
EXPORT_GAP = ("Model-provider setting aws.credential_export is for a credential command. "
              "Stay-safe did not check its value.")
REFRESH_GAP = ("Model-provider setting aws.auth_refresh is for a credential command. "
               "Stay-safe did not check its value.")
LOAD_ERROR = "Codex cannot load this configuration because "
PAIRS = (
    ("custom AWS", CUSTOM, AWS, "", "custom", ("aws", "amazon-bedrock", "amazon-bedrock-runtime"), ()),
    ("Bedrock WebSockets with AWS", BEDROCK + AWS, "supports_websockets = true\n",
     "supports_websockets = false\n", "amazon-bedrock", ("supports_websockets",), ()),
    ("Bedrock WebSockets without AWS", BEDROCK, "supports_websockets = true\n",
     "supports_websockets = false\n", "amazon-bedrock", ("supports_websockets",), ()),
    ("Runtime OpenAI login with AWS", RUNTIME + AWS, "requires_openai_auth = true\n",
     "requires_openai_auth = false\n", "amazon-bedrock-runtime", ("requires_openai_auth",), ()),
    ("Bedrock environment key with AWS", BEDROCK + AWS, 'env_key = ""\n', "",
     "amazon-bedrock", ("env_key",), ()),
    ("Runtime bearer token with AWS", RUNTIME + AWS, 'experimental_bearer_token = "PRIVATE_FIXTURE"\n', "",
     "amazon-bedrock-runtime", ("experimental_bearer_token",), ()),
    ("Bedrock AWS and auth", BEDROCK + AUTH, AWS, "", "amazon-bedrock", ("aws", "auth"), (AUTH_GAP,)),
    ("Runtime credential export and profile",
     RUNTIME + 'aws.auth_refresh = {command = "aws", args = ["PRIVATE_FIXTURE"]}\n'
     'aws.credential_export = {command = "PRIVATE_FIXTURE"}\n',
     'aws.profile = "PRIVATE_FIXTURE"\n', "", "amazon-bedrock-runtime",
     ("aws.credential_export", "aws.profile"), (EXPORT_GAP, REFRESH_GAP)),
    ("custom auth and environment key", CUSTOM + AUTH, 'env_key = "PRIVATE_FIXTURE"\n', "",
     "custom", ("auth", "env_key"), (AUTH_GAP,)),
    ("custom auth and bearer token", CUSTOM + AUTH, 'experimental_bearer_token = ""\n', "",
     "custom", ("auth", "experimental_bearer_token"), (AUTH_GAP,)),
    ("custom auth and OpenAI login", CUSTOM + AUTH, "requires_openai_auth = true\n",
     "requires_openai_auth = false\n", "custom", ("auth", "requires_openai_auth"), (AUTH_GAP,)),
)


class ProviderSettingsTests(ReportLayoutCase):
    # Why: #1252
    def test_provider_flags_require_booleans_without_revealing_private_names(self):
        for field, value in product(("requires_openai_auth", "supports_websockets"), ('"PRIVATE_FIXTURE"', "1")):
            for table, label in ((CUSTOM, "model_providers.custom"),
                                 ('[model_providers."sk-private"]\n', "table 1 (name withheld)")):
                with self.subTest(field=field, label=label, value=value):
                    name_gaps = (["config-1: model_providers contains a name that cannot be included in a shareable report."]
                                 if label.endswith("(name withheld)") else [])
                    run = self.run_cli(BASE + table + f"{field} = {value}\n", "json")
                    report = json.loads(run.stdout)
                    self.assertEqual(run.returncode, 2)
                    self.assertCountEqual(report["inspection_gaps"], [
                        *name_gaps,
                        f"config-1: Codex cannot load this configuration file because {label}.{field} is not a boolean.",
                    ])
                    markdown = render(report)
                    problems = section(markdown, "Problems in your config file")
                    self.assertIn(f"`{label}.{field}` must be `true` or `false` without quotes.", problems)
                    self.assertIn(f"Set `{label}.{field}` to `true` or `false` without quotes.", problems)
                    unchecked = "1 thing" if name_gaps else "0 things"
                    self.assertIn(f"1 config problem, 0 findings, {unchecked} not checked.", markdown)
                    for private in ("sk-private", "PRIVATE_FIXTURE"):
                        self.assertNotIn(private, run.stdout + markdown)
                    for boolean in ("true", "false"):
                        control = self.run_cli(BASE + table + f"{field} = {boolean}\n", "json")
                        self.assertEqual(control.returncode, 2 if name_gaps else 0)
                        fixed = json.loads(control.stdout)
                        self.assertEqual(fixed["inspection_gaps"], name_gaps)
                        self.assertEqual([risk["rule"] for risk in fixed["risks"]], ["legacy_sandbox_credential_reads"])

    # Why: #251
    def test_rejected_provider_settings_are_named_and_controls_keep_only_credential_gaps(self):
        for case, shared, malformed, control, provider, fields, credential_gaps in PAIRS:
            for conflicts, setting in ((True, malformed), (False, control)):
                with self.subTest(case=case, conflicts=conflicts):
                    report = inspect([self.config(BASE + shared + setting)])
                    gaps = [gap.removeprefix("config-1: ") for gap in report["inspection_gaps"]]
                    errors = [gap for gap in gaps if gap.startswith(LOAD_ERROR)]
                    self.assertCountEqual([gap for gap in gaps if gap not in errors], credential_gaps)
                    self.assertEqual(len(errors), int(conflicts), gaps)
                    if conflicts:
                        for name in (provider, *fields):
                            self.assertRegex(errors[0], rf"\b{name.replace('.', r'[.]')}\b")
                    self.assertNotIn("PRIVATE_FIXTURE", json.dumps(report))
                    if case in ("Bedrock WebSockets without AWS", "Bedrock environment key with AWS",
                                "Runtime bearer token with AWS", "Runtime OpenAI login with AWS") and conflicts:
                        self.assertNotRegex(errors[0], r"\baws\b")

    # Why: #251
    def test_report_names_each_conflict_with_an_edit_and_withholds_private_provider_names(self):
        settings = (BASE + '[model_providers]\nskipped = "not a table"\n'
                    + BEDROCK + 'supports_websockets = true\nenv_key = "PRIVATE_FIXTURE"\n'
                    '[model_providers."sk-private-first"]\n' + AWS
                    + '[model_providers."sk-private-second"]\n' + AWS)
        run = self.run_cli(settings)
        self.assertEqual(run.returncode, 2)
        problems = section(run.stdout, "Problems in your config file")
        self.assertIn("`supports_websockets`", problems)
        self.assertIn("`env_key`", problems)
        self.assertIn("remove `supports_websockets`", problems.lower())
        self.assertIn("remove `env_key`", problems.lower())
        self.assertIn("Bedrock provider `model_providers.amazon-bedrock` sets `supports_websockets`.", problems)
        self.assertEqual(problems.count("sets `aws`, which requires `amazon-bedrock` or `amazon-bedrock-runtime`."), 2)
        self.assertIn("table 3 (name withheld)", problems)
        self.assertIn("table 4 (name withheld)", problems)
        self.assertEqual(problems.lower().count("remove `aws`"), 2)
        self.assertNotIn("Codex cannot load this configuration", problems)
        self.assertNotIn("sk-private", run.stdout)
        self.assertNotIn("PRIVATE_FIXTURE", run.stdout)
        self.assertEqual(self.run_cli(BASE + BEDROCK + "supports_websockets = false\n").returncode, 0)

    # Why: #251
    def test_markdown_names_the_rejected_pair_and_offers_to_remove_either_setting(self):
        run = self.run_cli(BASE + CUSTOM + AUTH + 'env_key = "PRIVATE_FIXTURE"\n')
        self.assertEqual(run.returncode, 2)
        problems = section(run.stdout, "Problems in your config file")
        self.assertIn("`model_providers.custom`", problems)
        self.assertIn("Provider `model_providers.custom` sets both `auth` and `env_key`.", problems)
        self.assertRegex(problems.lower(), r"remove (?:either )?`auth` or `env_key`")
        self.assertNotIn("PRIVATE_FIXTURE", run.stdout)
        run = self.run_cli(BASE + BEDROCK + 'aws.profile = "PRIVATE_FIXTURE"\n'
                           'aws.credential_export = {command = "PRIVATE_FIXTURE"}\n')
        self.assertEqual(run.returncode, 2)
        problems = section(run.stdout, "Problems in your config file")
        self.assertIn("remove either `aws.credential_export` or `aws.profile`", problems.lower())
        self.assertNotIn("PRIVATE_FIXTURE", run.stdout)
