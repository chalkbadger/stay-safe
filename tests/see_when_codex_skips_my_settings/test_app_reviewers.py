import json

from tests.support import ConfigCase, copy_checkout, run_checkout


BASE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
        'shell_environment_policy.inherit = "none"\n')
SIBLING = '[apps.notes]\ndestructive_enabled = true\ndefault_tools_approval_mode = "approve"\n'
SIBLING_OBSERVATIONS = ["configured enabled", "destructive tools enabled by destructive_enabled", "tool approval: approve"]
SIBLING_RULES = {"automatic_tools", "destructive_tools"}
AUTO_REVIEW_GAP = ("config-1: App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's "
                   "tool calls instead of asking you.")


class AppReviewerTests(ConfigCase):
    # Why: #182
    def test_accepted_app_reviewers_keep_the_same_configured_observations_as_omission(self):
        checkout = copy_checkout(self.root / "checkout")
        for name in ("calendar", "_default"):
            observations = ["configured enabled", "tool approval: auto (default)"]
            if name == "calendar":
                observations.insert(1, "destructive tools enabled by Codex default")
            baseline = None
            for value in (None, "user", "auto_review", "guardian_subagent"):
                with self.subTest(name=name, value=value):
                    setting = f'approvals_reviewer = "{value}"\n' if value else ""
                    path = self.config(BASE + f"[apps.{name}]\n" + setting + SIBLING)
                    run = run_checkout(checkout, "--agent", "codex", "--config", str(path), "--format", "json", cwd=self.root)
                    automatic = value in ("auto_review", "guardian_subagent")
                    self.assertEqual(run.returncode, 2 if automatic else 0, run.stderr)
                    report = json.loads(run.stdout)
                    self.assertEqual(report["inspection_gaps"], [AUTO_REVIEW_GAP] if automatic else [])
                    rows = {row["name"]: row["observations"] for row in report["catalog"]}
                    self.assertEqual(rows[f"apps.{name}"], observations)
                    self.assertEqual(rows["apps.notes"], SIBLING_OBSERVATIONS)
                    self.assertEqual({risk["rule"] for risk in report["risks"] if risk["entry"] == "config-1:apps.notes"},
                                     SIBLING_RULES)
                    if value is None:
                        baseline = report["risks"]
                        if name == "calendar":
                            self.assertEqual({risk["rule"] for risk in baseline if risk["entry"] == "config-1:apps.calendar"},
                                             {"destructive_tools", "self_described_tools"})
                    else:
                        self.assertEqual(report["risks"], baseline)
