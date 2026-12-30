import json
import re

from tests.support import ConfigCase, copy_checkout, run_checkout, section, without_rule_links


BASE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
        'shell_environment_policy.inherit = "none"\n')
SIBLING = '[apps.notes]\ndestructive_enabled = true\ndefault_tools_approval_mode = "approve"\n'
SIBLING_OBSERVATIONS = ["configured enabled", "destructive tools enabled by destructive_enabled", "tool approval: approve"]
SIBLING_RULES = {"automatic_tools", "destructive_tools"}
AUTO_REVIEW_GAP = ("config-1: App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's "
                   "tool calls instead of asking you.")


class AppReviewerTests(ConfigCase):
    # Why: #182
    def test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats(self):
        checkout = copy_checkout(self.root / "checkout")
        for name, settings, observation in (
            ("calendar", "", "Codex cannot load this configuration file"),
            ("calendar", "enabled = false\n", "disabled"),
            ("_default", "", "Codex cannot load this configuration file"),
        ):
            label = f"apps.{name}.approvals_reviewer"
            message = f"Codex cannot load this configuration file because {label} is not user, auto_review or guardian_subagent."
            for value in ('"human"', "7"):
                withheld = re.escape(value.strip('"'))
                path = self.config(BASE + f"[apps.{name}]\n{settings}approvals_reviewer = {value}\n" + SIBLING)
                for fmt in ("json", "markdown"):
                    with self.subTest(name=name, settings=settings, value=value, fmt=fmt):
                        run = run_checkout(checkout, "--agent", "codex", "--config", str(path), "--format", fmt, cwd=self.root)
                        self.assertEqual(run.returncode, 2, run.stderr)
                        self.assertNotRegex(run.stdout + run.stderr, rf"\b{withheld}\b")
                        if fmt == "markdown":
                            problems = section(run.stdout, "Problems in your config file")
                            self.assertIn(f'Your `{label}` value isn\'t `"user"`, `"auto_review"` or `"guardian_subagent"`', problems)
                            self.assertEqual(problems.count("Codex can't load your config file."), 1)
                            self.assertIn(f'Set `{label} = "user"` to answer requests yourself, or `"auto_review"` for an AI reviewer.',
                                          problems)
                            findings = section(without_rule_links(run.stdout), "Findings")
                            self.assertIn("## Findings (0)", run.stdout)
                            self.assertNotIn("Rule `", findings)
                            corrected = self.config(path.read_text().replace(value, '"user"'), "corrected.toml")
                            fixed = run_checkout(checkout, "--config", str(corrected), "--format", fmt, cwd=self.root)
                            self.assertEqual(fixed.returncode, 0)
                            findings = section(without_rule_links(fixed.stdout), "Findings")
                            for rule in SIBLING_RULES:
                                self.assertIn(f'Rule `{rule}` · setting `config-1:apps.notes` = `{"; ".join(SIBLING_OBSERVATIONS)}`',
                                              findings)
                            continue
                        report = json.loads(run.stdout)
                        self.assertEqual(report["inspection_gaps"], ["config-1: " + message])
                        rows = {row["name"]: row["observations"] for row in report["catalog"]}
                        self.assertIn(observation, rows[f"apps.{name}"])
                        self.assertEqual(rows["apps.notes"], SIBLING_OBSERVATIONS)
                        self.assertEqual(report["risks"], [])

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
