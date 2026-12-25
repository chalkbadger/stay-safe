import json
import unittest

from stay_safe.report import inspect
from tests.support import CHATGPT_APPS, REVIEWER_UNSET, ConfigCase

DEFAULTS = {"approvals_reviewer": REVIEWER_UNSET, "shell_environment_policy": ["inherit: all (default)", "ignore_default_excludes: true (default)"],
            "features.apps": CHATGPT_APPS}
SHELL_RISK = ("environment_inheritance", "config-1:shell_environment_policy")
ON_REQUEST = 'approval_policy="on-request"\n'

SANDBOX = (ON_REQUEST + 'sandbox_mode="workspace-write"\n[sandbox_workspace_write]\nnetwork_access=true\n')
SANDBOX_CATALOG = {"approval_policy": ["on-request"], "sandbox_mode": ["workspace-write"],
                   "sandbox_workspace_write.network_access": ["true", "workspace-write option"], **DEFAULTS}
SANDBOX_RISKS = {("network_access", "config-1:sandbox_workspace_write.network_access"),
                 ("workspace_write_without_prompts", "config-1:sandbox_mode"), SHELL_RISK}

APP = ["configured enabled", "destructive tools enabled by Codex default", "tool approval: auto (default)"]
APP_CATALOG = {"approval_policy": ["on-request"], "sandbox_mode": ["read-only"], "apps.files": APP, **DEFAULTS}
APP_RISKS = {("destructive_tools", "config-1:apps.files"), ("self_described_tools", "config-1:apps.files"), SHELL_RISK}

PROFILES = "config-1: Named permission profiles are outside reader coverage; sandbox settings are not effective-permission evidence."
UNHANDLED = "config-1: approval_policy has a known but unhandled value; its behavior is not evaluated."
CATEGORIES = ("sandbox_approval", "rules", "mcp_elicitations", "request_permissions", "skill_approval")


def catalog(report):
    return {e["name"]: e["observations"] for e in report["catalog"]}


def risks(report):
    return {(r["rule"], r["entry"]) for r in report["risks"]}


class UnlistedSettingTests(ConfigCase):
    def test_sandbox_and_app_settings_no_rule_reads_give_no_entry_risk_or_gap(self):
        cases = [(SANDBOX + f"{key}={value}\n", SANDBOX_CATALOG, SANDBOX_RISKS)
                 for key in ("exclude_slash_tmp", "exclude_tmpdir_env_var")
                 for value in ("true", "false")]
        base = ON_REQUEST + 'sandbox_mode="read-only"\n'
        app_settings = [("open_world_enabled", value) for value in ("true", "false")]
        app_settings.append(("approvals_reviewer", '"user"'))
        for key, value in app_settings:
            cases.append((base + f"[apps.files]\n{key}={value}\n", APP_CATALOG, APP_RISKS))
            cases.append((base + f"[apps._default]\n{key}={value}\n[apps.files]\n",
                          {**APP_CATALOG, "apps._default": ["configured enabled", "tool approval: auto (default)"]}, APP_RISKS))
        for text, expected_catalog, expected_risks in cases:
            with self.subTest(config=text):
                report = inspect([self.config(text)])
                self.assertEqual(catalog(report), expected_catalog)
                self.assertEqual(risks(report), expected_risks | {
                    ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                    ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
                })
                self.assertEqual(report["inspection_gaps"], [])

    # Why: #35
    def test_active_writable_roots_give_a_gap_and_no_entry_or_risk(self):
        writable = ("config-1: sandbox_workspace_write.writable_roots lists extra folders commands may write, "
                    "some possibly outside the workspace. Their paths are withheld. "
                    "No --workspace was supplied to check project .codex. The folders' other effects were not assessed.")
        invalid = "config-1: sandbox_workspace_write.writable_roots is invalid; its value was withheld."
        read_only = SANDBOX.replace('"workspace-write"', '"read-only"')
        read_only_catalog = {**SANDBOX_CATALOG, "sandbox_mode": ["read-only"],
                             "sandbox_workspace_write.network_access": ["true", "inactive or selection unknown"]}
        cases = [(SANDBOX + 'writable_roots=["/var/run/docker.sock"]\n', SANDBOX_CATALOG, SANDBOX_RISKS, [writable]),
                 (SANDBOX + 'writable_roots=["/srv/a", "/srv/b"]\n', SANDBOX_CATALOG, SANDBOX_RISKS, [writable]),
                 (SANDBOX + 'writable_roots=["./inproject-logs"]\n', SANDBOX_CATALOG, SANDBOX_RISKS, [writable]),
                 (SANDBOX + "writable_roots=[]\n", SANDBOX_CATALOG, SANDBOX_RISKS, []),
                 (read_only + 'writable_roots=["/var/run/docker.sock"]\n', read_only_catalog, {SHELL_RISK}, [])]
        cases += [(base + f"writable_roots={value}\n", catalog_, risks_, [invalid])
                  for base, catalog_, risks_ in ((SANDBOX, SANDBOX_CATALOG, SANDBOX_RISKS),
                                                 (read_only, read_only_catalog, {SHELL_RISK}))
                  for value in ('"/var/run/docker.sock"', "7", "[7]")]
        for text, expected_catalog, expected_risks, expected_gaps in cases:
            with self.subTest(config=text):
                report = inspect([self.config(text)])
                self.assertEqual(catalog(report), expected_catalog)
                self.assertEqual(risks(report), expected_risks | {
                    ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                    ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
                })
                self.assertEqual(report["inspection_gaps"], expected_gaps)
                self.assertNotIn("docker.sock", json.dumps(report))
                self.assertNotIn("/srv/", json.dumps(report))
                self.assertNotIn("inproject-logs", json.dumps(report))

    def test_default_permissions_gives_no_entry_and_keeps_its_gaps(self):
        report = inspect([self.config(ON_REQUEST + 'default_permissions="team-profile"\n')])
        self.assertEqual(catalog(report), {"approval_policy": ["on-request"], **DEFAULTS})
        self.assertEqual(risks(report), {SHELL_RISK, ("codex_ai_approval_reviewer", "config-1:approvals_reviewer")})
        self.assertEqual(report["inspection_gaps"], [PROFILES])

    def test_granular_approval_policy_gives_no_entry_and_only_the_unhandled_gap(self):
        for name, body in [
            ("complete, all false", "".join(f"{c}=false\n" for c in CATEGORIES)),
            ("complete, all true", "".join(f"{c}=true\n" for c in CATEGORIES)),
            ("partial", "sandbox_approval=false\n"),
            ("invalid category value", "".join(f"{c}=false\n" for c in CATEGORIES[:-1]) + 'skill_approval="yes"\n'),
        ]:
            with self.subTest(granular=name):
                report = inspect([self.config('sandbox_mode="read-only"\n[approval_policy.granular]\n' + body)])
                self.assertEqual(catalog(report), {"sandbox_mode": ["read-only"], **DEFAULTS})
                self.assertEqual(risks(report), {SHELL_RISK,
                                                 ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                                                 ("legacy_sandbox_credential_reads", "config-1:sandbox_mode")})
                self.assertEqual(report["inspection_gaps"], [UNHANDLED])


if __name__ == "__main__":
    unittest.main()
