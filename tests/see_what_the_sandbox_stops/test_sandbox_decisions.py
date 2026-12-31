from html import unescape
import json
import re

from stay_safe.report import inspect, render
from stay_safe.short_report import short_lines
from tests.support import ConfigCase


SOURCES = ("harnesses/codex.md, approvals_reviewer, sandbox_mode and approval_policy rows, including "
           "https://learn.chatgpt.com/docs/sandboxing/auto-review and https://github.com/openai/codex/pull/68884")
BASE = 'sandbox_mode = "workspace-write"\napproval_policy = "on-request"\n'
UNKNOWN = "We couldn't determine who decides."


class SandboxDecisions(ConfigCase):
    def scan(self, reviewer):
        setting = "" if reviewer is None else f'approvals_reviewer = "{reviewer}"\n'
        return inspect([self.config(BASE + setting)])

    # Why: #1905
    def test_short_screen_names_the_reviewer_for_leaving_the_sandbox(self):
        for reviewer, answer in (("user", "You decide."), ("auto_review", "Another AI decides."),
                                 ("guardian_subagent", "Another AI decides."), (None, UNKNOWN), ("invalid", UNKNOWN)):
            with self.subTest(reviewer=reviewer):
                lines, _ = short_lines([(self.scan(reviewer), {})])
                screen = "\n".join(lines)
                self.assertIn(answer, screen, SOURCES + "\n" + screen)
                self.assertIn("sandbox", screen.lower())
                if reviewer is None:
                    self.assertIn("0.180.0", screen)
                    self.assertIn("eligible workspace-write sessions", screen)
                if reviewer != "user":
                    self.assertNotIn("You decide.", screen)
                self.assertIn("/status", screen)

    # Why: #1905
    def test_exported_ai_review_finding_distinguishes_configured_and_conditional_review(self):
        for reviewer, answer in (("auto_review", "Another AI decides."), ("guardian_subagent", "Another AI decides."),
                                 (None, UNKNOWN)):
            with self.subTest(reviewer=reviewer):
                report = json.loads(render(self.scan(reviewer), "json"))
                finding, = [risk for risk in report["risks"] if risk["rule"] == "codex_ai_approval_reviewer"]
                self.assertEqual(finding.get("decision"), answer, SOURCES)
                self.assertIn(answer, finding["explanation"])
                self.assertIn("You decide.", finding["advice"])
                self.assertIn("does not revoke saved approvals", finding["advice"])

    # Why: #1905
    def test_never_separates_ordinary_reads_from_writes_requiring_an_exception(self):
        for mode, expected in (("workspace-write", "Already approved."), ("read-only", "Already approved."),
                               ("danger-full-access", "Already approved."), (None, UNKNOWN)):
            with self.subTest(mode=mode):
                config = 'approval_policy="never"\napprovals_reviewer="auto_review"\n'
                if mode:
                    config += f'sandbox_mode="{mode}"\n'
                report = inspect([self.config(config)])
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                result, = [item for item in results if item["ruleId"] == "commands_without_prompts"]
                properties = result["properties"]
                self.assertEqual(properties.get("decision"), expected)
                self.assertIn("project reads", properties["decisionFor"])
                self.assertIn("/status", properties["sessionCheck"])
                sarif = " ".join([*properties["sandboxDecisions"], properties["sessionCheck"]])
                for text in ("\n".join(short_lines([(report, {})])[0]), *formats(report, sarif=False), sarif):
                    self.assertIn("No approval requests", text, SOURCES)
                    self.assertIn(expected, text)
                    self.assertEqual("Blocked." in text, mode in ("workspace-write", "read-only"))
                    self.assertNotIn("Another AI decides.", text)
                    if mode in ("workspace-write", "read-only"):
                        self.assertIn("outside writable roots", text)
                        self.assertIn("Ordinary project reads", text)
                    if not mode:
                        self.assertNotIn("Already approved.", text)
                        self.assertIn("/status", text)

    # Why: #1905
    def test_ai_reviewer_edit_leaves_saved_approval_and_workspace_writes_independent(self):
        rules = self.config('prefix_rule(pattern=["synthetic"], decision="allow")\n', "default.rules")
        reviewer = 'approvals_reviewer = "auto_review"'
        path = self.config(BASE + reviewer)
        finding, = [risk for risk in inspect([path])["risks"] if risk["rule"] == "codex_ai_approval_reviewer"]
        edit = re.search(r'approvals_reviewer = "user"', finding["advice"])[0]
        for value, answer in ((reviewer, "Another AI decides."), (edit, "You decide."), ("", UNKNOWN)):
            for saved in (True, False):
                with self.subTest(reviewer=value, saved=saved):
                    path.write_text(BASE + value, encoding="utf-8")
                    report = inspect([path], rules_path=rules if saved else None)
                    ids = {risk["rule"] for risk in report["risks"]}
                    self.assertEqual("saved_approval" in ids, saved)
                    self.assertIn("workspace_write_without_prompts", ids)
                    self.assertEqual("codex_ai_approval_reviewer" in ids, value != edit)
                    for text in ("\n".join(short_lines([(report, {})])[0]), *formats(report, sarif=value != edit)):
                        self.assertIn(answer, text, SOURCES)
                        self.assertIn("/status", text)
                        if value == edit:
                            self.assertNotIn("Another AI decides.", text)

    # Why: #1905
    def test_a_managed_policy_excluding_never_leaves_the_session_decision_open(self):
        policy = {"allowed_approval_policies": {"configured_allowed": ["on-request"],
                                                "source": "/etc/codex/requirements.toml"}}
        report = inspect([self.config(BASE.replace("on-request", "never"))], system_requirements=policy)
        screen = "\n".join(short_lines([(report, {})])[0])
        self.assertIn(UNKNOWN, screen, SOURCES)
        self.assertIn("managed", screen)
        self.assertNotIn("Already approved.", screen)
        self.assertNotIn("Blocked.", screen)


def formats(report, sarif=True):
    for name in ("plain", "markdown", "html", "json"):
        yield unescape(render(report, name))
    if sarif:
        results = json.loads(render(report, "sarif"))["runs"][0]["results"]
        yield " ".join(result["message"]["text"] for result in results)
