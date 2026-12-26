from tests.support import ReportRuns
from tests.support import REVIEWER_UNSET, ConfigCase


class SnapshotTests(ReportRuns, ConfigCase):
    # Why: #1615
    def test_two_files_are_separate_snapshots_without_tested_effective_permissions(self):
        lines = {"json": ["Connection reachability, authentication, active tools and effective permissions are not tested."],
                 "markdown": ["These files are read as separate snapshots, not combined: Codex may apply several of "
                              "them together, so a setting in one can change what another allows.",
                              "Whether connections work or what Codex allows at runtime. Stay-safe reads your settings "
                              "from files and doesn't start Codex. Watch what Codex asks before it acts."]}
        approvals = {"json": (["config-1:approval_policy", "config-1:approvals_reviewer"],
                              ["config-2:approval_policy", "config-2:approvals_reviewer"]),
                     "markdown": (["Approval: `never` (doesn't ask before commands)",
                                   'Approval reviewer: not set, with `approval_policy = "never"`, Codex sends no '
                                   "approval requests"],
                                  ["Approval: `on-request` (Codex can ask before commands)",
                                   f"Approval reviewer: not set ({REVIEWER_UNSET[1]})"])}
        user = self.config('approval_policy="never"\nsandbox_mode="read-only"\n', "user.toml")
        project = self.config('approval_policy="on-request"\nsandbox_mode="workspace-write"\n', "project.toml")
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                run = self.run_cli("--config", str(user), "--config", str(project), "--format", format_name)
                scope, groups = self.scope_and_setup(run, format_name)
                if format_name == "json":
                    snapshots, = [line for line in scope if line.startswith("Selected files are independent snapshots")]
                    selection, rules = snapshots.split(". ")
                    self.assertRegex(selection, r"\ASelected files are independent snapshots and (?:are not|aren't) merged\Z")
                    self.assertRegex(rules, r"\AOther rules files in the Codex folder are checked only for unbalanced "
                                            r"brackets and quotes; their rules (?:are not|aren't) read\.\Z")
                for line in lines[format_name]:
                    self.assertIn(line, scope)
                self.assertEqual(([i for i in groups["config-1"] if "pproval" in i], [i for i in groups["config-2"] if "pproval" in i]),
                                 approvals[format_name])
