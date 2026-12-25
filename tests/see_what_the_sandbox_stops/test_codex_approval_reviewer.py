from html import unescape
import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase

RULE = "codex_ai_approval_reviewer"
INCIDENT = "injection-05c9ba"
TITLE = "Repository text can steer Codex's AI reviewer into approving a command outside the sandbox."
BASE = 'sandbox_mode = "workspace-write"\nshell_environment_policy = { inherit = "none" }\n'


class CodexApprovalReviewerTests(ConfigCase):
    def scan(self, approval, reviewer):
        policy = f'approval_policy = "{approval}"\n'
        setting = "" if reviewer is None else f'approvals_reviewer = "{reviewer}"\n'
        return inspect([self.config(BASE + policy + setting)])

    # Why: #1032
    def test_ai_review_warns_and_gives_the_human_reviewer_edit_in_every_format(self):
        for reviewer in ("auto_review", "guardian_subagent", None):
            with self.subTest(reviewer=reviewer):
                report = self.scan("on-request", reviewer)
                finding, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(finding["entry"], "config-1:approvals_reviewer")
                self.assertEqual(finding["title"], TITLE)
                self.assertEqual(finding["incidents"], [INCIDENT])
                self.assertIn('approvals_reviewer = "user"', finding["advice"])
                self.assertIn("repositories you don't control", finding["advice"])
                self.assertEqual("0.180.0" in finding["explanation"], reviewer is None)
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        if output == "json":
                            exported, = [risk for risk in json.loads(text)["risks"] if risk["rule"] == RULE]
                            text = " ".join((exported["title"], exported["explanation"], exported["advice"],
                                             *exported["incidents"]))
                        if output == "sarif":
                            results = json.loads(text)["runs"][0]["results"]
                            exported, = [risk for risk in results if risk["ruleId"] == RULE]
                            self.assertEqual(exported["properties"]["incidents"], [INCIDENT])
                            text = exported["message"]["text"]
                        if output == "html":
                            text = unescape(text)
                        self.assertIn(TITLE, text)
                        if output != "sarif":
                            self.assertIn(INCIDENT, text)
                        self.assertIn('approvals_reviewer = "user"', text)
                        if reviewer is None:
                            self.assertIn("0.180.0", text)

    # Why: #1032
    def test_human_review_or_no_approval_requests_produces_no_reviewer_finding(self):
        cases = [("on-request", "user")]
        cases.extend(("never", reviewer) for reviewer in ("auto_review", "guardian_subagent", "user", None))
        for approval, reviewer in cases:
            with self.subTest(approval=approval, reviewer=reviewer):
                self.assertNotIn(RULE, [risk["rule"] for risk in self.scan(approval, reviewer)["risks"]])

    # Why: #1032
    def test_only_the_omitted_reviewer_observes_known_sandbox_exclusions(self):
        for mode in ("read-only", "danger-full-access"):
            for reviewer in (None, "auto_review", "guardian_subagent", "user"):
                with self.subTest(mode=mode, reviewer=reviewer):
                    setting = "" if reviewer is None else f'approvals_reviewer = "{reviewer}"\n'
                    text = BASE.replace("workspace-write", mode) + 'approval_policy = "on-request"\n'
                    report = inspect([self.config(text + setting)])
                    findings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                    self.assertEqual(len(findings), int(reviewer in ("auto_review", "guardian_subagent")))

    # Why: #1032
    def test_unknown_sandbox_keeps_a_conditional_default_warning(self):
        for sandbox in ("", 'sandbox_mode = "unsupported"\n',
                        'sandbox_mode = "read-only"\ndefault_permissions = "custom"\n'):
            with self.subTest(sandbox=sandbox):
                report = inspect([self.config('approval_policy = "on-request"\n' + sandbox)])
                finding, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertIn("an AI reviewer answers approval requests by default", finding["explanation"])
                self.assertIn("eligible workspace-write sessions", finding["explanation"])
