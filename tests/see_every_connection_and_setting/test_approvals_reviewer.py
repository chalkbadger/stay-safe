import json

from stay_safe.report import inspect, render
from tests.support import REVIEWER_UNSET, ConfigCase, section

SOURCES = (
    "Expected results come from OpenAI's Auto-review page, "
    "https://learn.chatgpt.com/docs/sandboxing/auto-review (read 2026-12-17): the requests the reviewer answers "
    "and no requests with approval_policy = \"never\". The CLI default changed in 0.180.0, see "
    "https://github.com/openai/codex/pull/68884. "
    "The top-level field and its values come from Codex rust-v0.177.4 "
    "(50c90d2e9294930c2a5ee77eb106498f1e2a096e): "
    "https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/config/src/config_toml.rs#L208-L211 "
    "(approvals_reviewer in config.toml), "
    "https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/protocol/src/config_types.rs#L190-L203 "
    "(user, auto_review and its alias guardian_subagent; any other value fails to deserialize), "
    "https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/core/src/config/mod.rs#L2400-L2409 "
    "(a deserialization error stops Codex from loading the configuration)."
)
BASE = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\nshell_environment_policy = { inherit = "none" }\n'
AI_ANSWERS = "an AI reviewer, not you, answers requests to run outside the sandbox or call tools that need approval"
NO_REQUESTS = "with approval_policy never, Codex sends no approval requests"
UNREAD = "Configuration contains fields outside reader coverage; their values were withheld."
INVALID = "Codex cannot load this configuration file because approvals_reviewer is not user, auto_review or guardian_subagent."


class ApprovalsReviewerTests(ConfigCase):
    def report(self, text):
        return inspect([self.config(text)])

    def reviewer(self, report):
        return next((e["observations"] for e in report["catalog"] if e["name"] == "approvals_reviewer"), None)

    def setup_lines(self, report):
        return [line for line in section(render(report, "markdown"), "Your setup").splitlines()
                if line.startswith("- Approval reviewer")]

    def test_an_ai_reviewer_answers_requests_instead_of_me(self):
        for value in ("auto_review", "guardian_subagent"):
            with self.subTest(value=value):
                report = self.report(BASE + f'approvals_reviewer = "{value}"\n')
                self.assertEqual(self.reviewer(report), [value, AI_ANSWERS])
                self.assertEqual(self.setup_lines(report), [f"- Approval reviewer: `{value}`, {AI_ANSWERS}"])
                data = json.loads(render(report, "json"))
                self.assertIn({"id": "config-1:approvals_reviewer", "source": "config-1", "name": "approvals_reviewer",
                               "kind": "permission", "observations": [value, AI_ANSWERS]}, data["catalog"])

    def test_a_recognized_reviewer_is_not_listed_as_an_unread_setting(self):
        report = self.report(BASE + 'approvals_reviewer = "auto_review"\n')
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(report["top_level_settings"]["config-1"],
                         {"interpreted": 4, "not_checked": 0, "not_recognized": 0})
        for format_name in ("markdown", "json", "sarif"):
            with self.subTest(format_name=format_name):
                text = render(report, format_name)
                self.assertNotIn("outside reader coverage", text)
                self.assertNotIn("aren't ones stay-safe reads", text)
        sarif = json.loads(render(report, "sarif"))
        self.assertEqual([risk["ruleId"] for risk in sarif["runs"][0]["results"]],
                         ["codex_ai_approval_reviewer", "legacy_sandbox_credential_reads", "workspace_write_without_prompts"])
        self.assertEqual(sarif["runs"][0]["invocations"][0].get("toolExecutionNotifications", []), [])

    def test_the_user_reviewer_says_codex_asks_me(self):
        report = self.report(BASE + 'approvals_reviewer = "user"\n')
        self.assertEqual(self.reviewer(report), ["user", "Codex asks you"])
        self.assertEqual(self.setup_lines(report), ["- Approval reviewer: `user`, Codex asks you"])
        self.assertNotIn("desktop app", render(report, "markdown"))
        self.assertNotIn("desktop app", render(report, "json"))

    # Why: #1032
    def test_without_the_setting_the_report_explains_the_cli_default(self):
        report = self.report(BASE)
        self.assertEqual(self.reviewer(report), REVIEWER_UNSET)
        self.assertEqual(self.setup_lines(report), [f"- Approval reviewer: not set ({REVIEWER_UNSET[1]})"])
        self.assertNotIn("desktop app", render(report, "json"))

    def test_with_approval_never_the_report_does_not_say_the_reviewer_answers(self):
        never = BASE.replace("on-request", "never")
        for reviewer in ('approvals_reviewer = "auto_review"\n', 'approvals_reviewer = "user"\n', ""):
            with self.subTest(reviewer=reviewer):
                report = self.report(never + reviewer)
                value = reviewer.split('"')[1] if reviewer else "not set"
                self.assertEqual(self.reviewer(report), [value, NO_REQUESTS])
                for format_name in ("markdown", "json"):
                    text = render(report, format_name)
                    self.assertNotIn("answers requests", text)
                    self.assertNotIn("Codex asks you", text)
                    self.assertNotIn("desktop app", text)
                self.assertTrue(self.setup_lines(report)[0].endswith(
                    'with `approval_policy = "never"`, Codex sends no approval requests'))

    # Why: #1252
    def test_another_reviewer_value_is_a_config_problem(self):
        for value in ('"human"', '"not set"', '"Auto_Review"', "1", "true", '["user"]'):
            for base in (BASE, BASE.replace("on-request", "never")):
                with self.subTest(value=value, base=base):
                    self.check_invalid_value(base, value)

    def check_invalid_value(self, base, value):
        report = self.report(base + f"approvals_reviewer = {value}\n")
        self.assertEqual(report["inspection_gaps"], [f"config-1: {INVALID}"])
        self.assertIsNone(self.reviewer(report))
        self.assertEqual(report["top_level_settings"]["config-1"],
                         {"interpreted": 4, "not_checked": 0, "not_recognized": 0})
        problems = section(render(report, "markdown"), "Problems in your config file")
        self.assertIn("`approvals_reviewer`", problems)
        if value == '"human"':
            self.assertNotIn("human", render(report, "markdown"))
        self.assertIn(INVALID, render(report, "sarif"))

    # Why: #1905
    def test_sandbox_answers_stay_with_their_files_and_leave_session_overrides_open(self):
        paths = [self.config(BASE + f'approvals_reviewer="{value}"', f"case-{i}.toml")
                 for i, value in enumerate(("user", "auto_review", "invalid-private"))]
        report = inspect(paths)
        exported = json.loads(render(report, "json"))
        answers = exported.get("sandbox_decisions", {})
        for source, expected in (("config-1", "You decide."), ("config-2", "Another AI decides."),
                                 ("config-3", "We couldn't determine who decides.")):
            self.assertIn(expected, " ".join(answers.get(source, [])), SOURCES)
        self.assertTrue(any("config-3" in gap and "approvals_reviewer" in gap for gap in report["inspection_gaps"]))
        for name in ("plain", "markdown", "json"):
            text = render(report, name)
            for word in ("Codex CLI", "/status", "host", "launch", "resume", "profile", "managed"):
                self.assertIn(word, text)
            self.assertNotIn("invalid-private", text)
