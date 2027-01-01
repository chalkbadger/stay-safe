import json
import sys

from tests.support import with_claude_finding_titles
from tests.managed_settings import KEY, MCP_FILE, MODE_RULE, ManagedSettingsCase


class ManagedPolicyLinkTests(ManagedSettingsCase):
    # Why: #978, #1345
    def test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside(self):
        inside = self.system / "private-link-target-inside"
        outside = self.root / "private-link-target-outside"
        for target in (inside, outside):
            target.write_text(json.dumps({KEY: True}), encoding="utf-8")
        drop_in = self.drop_ins / "10-linked.json"
        mcp = self.system / MCP_FILE

        for path, target, warned in (
            (self.managed, inside.name, False),
            (self.managed, self.system_path(inside), False),
            (self.managed, outside, True),
            (self.managed, self.system_path(self.system) + "-backup/policy.json", True),
            (drop_in, "../" + inside.name, False),
            (drop_in, "../../" + outside.name, True),
            (drop_in, "another-folder/../" + inside.name, True),
            (mcp, inside.name, False),
            (mcp, outside, True),
        ):
            path.symlink_to(target)
            public_path = "Managed drop-in 1 (name withheld)" if path == drop_in else path.name
            for fmt in ("json", "markdown"):
                with self.subTest(path=path.name, target=target, format=fmt):
                    run = self.scan(fmt, access="inventory")
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertIn("1 thing not checked", run.stderr)
                    self.assertNotIn(KEY, run.stdout)
                    if fmt == "json":
                        report = json.loads(run.stdout)
                        gap, = report["inspection_gaps"]
                        warnings = [f"{risk['title']} {risk['explanation']}" for risk in report["risks"] if risk["rule"] == MODE_RULE]
                        finding = " ".join(warnings)
                    else:
                        gap = run.stdout.partition("## Claude Code not checked")[2]
                        finding = with_claude_finding_titles(run.stdout).partition("## Claude Code findings")[2].partition("## Claude Code not checked")[0]
                    self.assertIn(public_path, gap)
                    self.assertIn("symbolic link", gap)
                    self.assertEqual(MODE_RULE in run.stdout, warned)
                    if warned:
                        self.assertIn(public_path, finding)
                        self.assertIn("symbolic link", finding)
            path.unlink()

    # Why: #978, #1323, #1345
    def test_linux_overflow_ids_leave_one_ownership_gap_and_keep_the_other_write_warning(self):
        self.write_managed({})
        self.managed.chmod(0o664)
        self.system.chmod(0o775)
        self.drop_ins.chmod(0o1777)
        owners = {self.managed: (65534, 65534), self.system: (45678, 65534), self.drop_ins: (65534, 45679)}
        gap = "Stay Safe can't tell who owns the system policy files from where it runs."
        linux = sys.platform == "linux"
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory", ownership=owners)
                self.assertEqual(run.returncode, 2 if linux else 0, run.stderr)
                if linux:
                    self.assertIn("1 thing not checked", run.stderr)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertEqual(report["inspection_gaps"], [gap] if linux else [])
                    findings = [f"{risk['title']} {risk['explanation']}" for risk in report["risks"] if risk["rule"] == MODE_RULE]
                else:
                    findings, _, gaps = with_claude_finding_titles(run.stdout).partition("## Claude Code findings")[2].partition("## Claude Code not checked")
                    self.assertEqual(gaps.count(gap), int(linux))
                    findings = [block for block in findings.split("### Claude Code finding ") if MODE_RULE in block]
                self.assertEqual(len(findings), 1 if linux else 3, findings)
                self.assertTrue(any(self.system_path(self.drop_ins) in finding and "other-write bit" in finding
                                    for finding in findings), findings)
                self.assertEqual("owned by an account other than root" in " ".join(findings), not linux)
                self.assertEqual("group-write bit" in " ".join(findings), not linux)
