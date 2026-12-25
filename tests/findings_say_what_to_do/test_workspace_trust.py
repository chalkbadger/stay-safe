import json

from tests.support import with_claude_finding_titles
from tests.workspace_trust_support import ALLOW, DEFAULT, MARKED, WorkspaceTrustCase


class ProjectTrustAdvice(WorkspaceTrustCase):
    # Why: #924, #1345
    def test_trust_note_keeps_a_user_deny_and_the_allow_rule_edit_advice(self):
        self.mark(True)
        (self.home / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"defaultMode": "default", "deny": ["Bash"]}}), encoding="utf-8")
        self.write_settings(permissions={**DEFAULT["permissions"], "allow": ["Bash(git status)"]})
        markdown, report = self.reports()
        block, explanation = self.finding(with_claude_finding_titles(markdown), report, ALLOW)
        self.assertIn("permissions.allow", block.partition("*Change it:*")[2])
        self.assertIn("blocks all Bash commands", block)
        risk, = [risk for risk in report["risks"] if risk["rule"] == "saved_approval"]
        self.assertIn("blocks all Bash commands", risk["title"])
        self.assertIn("this allow rule has no effect", explanation)
        for text in (block, explanation):
            self.assertIn(MARKED, text)
