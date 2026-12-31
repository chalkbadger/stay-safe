import json

from stay_safe.report import inspect, render
from stay_safe.short_report import short_lines
from tests.support import ConfigCase


SOURCES = "harnesses/codex.md, approvals_reviewer rows and linked Codex sources for reviewer values and CLI defaults"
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
