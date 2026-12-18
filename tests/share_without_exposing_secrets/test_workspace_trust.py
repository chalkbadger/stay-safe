import json

from tests.support import REPORT, copy_checkout, run_checkout
from tests.workspace_trust_support import ALLOW, DEFAULT, MARKED, TRUST, WorkspaceTrustCase


class ProjectTrustPrivacy(WorkspaceTrustCase):
    # Why: #924
    def test_project_allow_trust_explanation_keeps_project_keys_and_account_values_private(self):
        self.write_settings(permissions={**DEFAULT["permissions"], "allow": ["Bash(git status)"]})
        other = self.root / "seed-other-private-project"
        self.account.write_text(json.dumps({"projects": {
            str(self.project.resolve()): {TRUST: True, "email": "seed-current-account"},
            str(other.resolve()): {TRUST: True, "email": "seed-other-account"},
        }, "primaryApiKey": "seed-private-key"}), encoding="utf-8")
        markdown, report = self.reports()
        sarif = self.scan("sarif")
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=self.project, env={"HOME": str(self.home)})
        self.assertEqual((sarif.returncode, saved.returncode), (0, 0))
        page = (checkout / REPORT).read_text(encoding="utf-8")
        for output in (markdown, json.dumps(report), sarif.stdout + sarif.stderr, saved.stdout + saved.stderr, page):
            for private in (self.project.name, other.name, "seed-current-account", "seed-other-account",
                            "seed-private-key"):
                self.assertNotIn(private, output)
        for text in (*self.finding(markdown, report, ALLOW), sarif.stdout, page):
            self.assertIn(MARKED, text)
