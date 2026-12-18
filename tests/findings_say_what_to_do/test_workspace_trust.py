import json

from tests.workspace_trust_support import ALLOW, DEFAULT, MARKED, WorkspaceTrustCase


class ProjectTrustAdvice(WorkspaceTrustCase):
    # Why: #924
    def test_trust_note_keeps_a_user_deny_and_the_allow_rule_edit_advice(self):
        self.mark(True)
        (self.home / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"defaultMode": "default", "deny": ["Bash"]}}), encoding="utf-8")
        self.write_settings(permissions={**DEFAULT["permissions"], "allow": ["Bash(git status)"]})
        markdown, report = self.reports()
        block, explanation = self.finding(markdown, report, ALLOW)
        self.assertIn("permissions.allow", block.partition("*Change it:*")[2])
        for text in (block, explanation):
            self.assertIn("blocks Claude Code", text)
            self.assertIn(MARKED, text)
