import json
import sys

from tests.support import with_claude_finding_titles
from tests.managed_settings import MCP_FILE, MODE_RULE, ManagedSettingsCase


class ManagedPolicyAccessTests(ManagedSettingsCase):
    # Why: #978
    def test_policy_file_and_folder_warnings_name_the_path_and_untrusted_owner_or_mode(self):
        self.write_managed({})
        drop_in = self.write_drop_in("10-policy.json", {})
        mcp = self.system / MCP_FILE
        mcp.write_text("{}", encoding="utf-8")
        self.assert_findings({})

        drop_in.chmod(0o664)
        mcp.chmod(0o666)
        self.system.chmod(0o775)
        self.drop_ins.chmod(0o1777)
        self.system.parent.chmod(0o777)
        owners = {self.managed: (45678, 0), drop_in: (0, 45679), self.system: (0, 45679)}
        self.assert_findings({
            self.managed: "owned by an account other than root",
            drop_in: "group-write bit",
            mcp: "other-write bit",
            self.system: "group-write bit",
            self.drop_ins: "other-write bit",
            self.system.parent: "other-write bit",
        }, ownership=owners)

    # Why: #978
    def test_sticky_ancestors_protect_root_owned_children_but_empty_system_folders_can_accept_policy(self):
        self.system.parent.chmod(0o1777)
        self.system.chmod(0o1777)
        self.assert_findings({self.system: "other-write bit"})

        for path in self.drop_ins.iterdir():
            path.unlink()
        self.drop_ins.rmdir()
        self.assert_findings({self.system: "other-write bit"})

        self.system.chmod(0o755)
        self.assert_findings({
            self.system.parent: "other-write bit",
            self.system: "owned by an account other than root",
        }, ownership={self.system: (45678, 0)})
        self.assert_findings({})
        self.assert_findings({self.system.parent: "owned by an account other than root"},
                             ownership={self.system.parent: (45678, 0)})

    # Why: #978
    def test_group_write_by_root_group_or_macos_admin_group_is_allowed(self):
        if sys.platform == "darwin":
            import grp
            admin_group = grp.getgrnam("admin").gr_gid
        else:
            admin_group = 80
        self.write_managed({})
        self.managed.chmod(0o664)
        self.system.chmod(0o775)
        self.assert_findings({})
        self.assert_findings({} if sys.platform == "darwin" else {
            self.managed: "group-write bit",
            self.system: "group-write bit",
        }, ownership={self.managed: (0, admin_group), self.system: (0, admin_group)})

    def assert_findings(self, paths_and_causes, *, ownership=None):
        expected = {self.system_path(path): cause for path, cause in paths_and_causes.items()}
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt, expected=expected):
                run = self.scan(fmt, access="inventory", ownership=ownership)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                if fmt == "json":
                    report = json.loads(run.stdout)
                    explanations = [f"{risk['title']} {risk['explanation']}" for risk in report["risks"] if risk["rule"] == MODE_RULE]
                else:
                    findings = with_claude_finding_titles(run.stdout).partition("## Claude Code findings")[2].partition("## Claude Code not checked")[0]
                    explanations = [block for block in findings.split("### Claude Code finding ") if MODE_RULE in block]
                self.assertEqual(len(explanations), len(expected), explanations)
                for path, cause in expected.items():
                    self.assertTrue(any(f"`{path}`" in explanation and cause in explanation
                                        for explanation in explanations), (path, cause, explanations))
