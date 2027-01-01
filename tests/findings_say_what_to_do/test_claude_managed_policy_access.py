import json

from tests.support import with_claude_finding_titles
from tests.managed_settings import MODE_RULE, ManagedSettingsCase


class ManagedPolicyAdviceTests(ManagedSettingsCase):
    # Why: #978, #1345
    def test_owner_mode_and_link_findings_give_the_administrator_the_matching_fix(self):
        self.write_managed({})
        self.system.chmod(0o777)
        group_writable = self.write_drop_in("10-group.json", {})
        group_writable.chmod(0o664)
        other_writable = self.write_drop_in("20-other.json", {})
        other_writable.chmod(0o646)
        linked = self.drop_ins / "30-linked.json"
        linked.symlink_to(self.root / "private-link-target.json")
        ownership = {self.managed: (45678, 0), group_writable: (0, 45679)}
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory", ownership=ownership)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("1 thing not checked", run.stderr)
                if fmt == "json":
                    findings = [(f"{risk['title']} {risk['explanation']}", risk["advice"]) for risk in json.loads(run.stdout)["risks"]
                                if risk["rule"] == MODE_RULE]
                else:
                    block = with_claude_finding_titles(run.stdout).partition("## Claude Code findings")[2].partition("## Claude Code not checked")[0]
                    findings = [(item, item.partition("*What to do:* ")[2].split("\n", 1)[0])
                                for item in block.split("### Claude Code finding ") if MODE_RULE in item]
                for path in (self.system, self.managed, group_writable, other_writable, linked):
                    with self.subTest(path=path.name):
                        label = "Managed drop-in 3 (name withheld)" if path == linked else self.system_path(path)
                        matching = [finding for finding in findings if f"`{label}`" in finding[0]]
                        self.assertEqual(len(matching), 1, matching)
                        (explanation, advice), = matching
                        self.assertIn("Ask your administrator", advice)
                        if path == linked:
                            self.assertIn("Claude Code reads policy through the link", explanation)
                            self.assertIn("replace the link with a file in the system folder", advice)
                        else:
                            self.assertIn("Depending on ACLs and other access controls", explanation)
                            kind = "folder" if path == self.system else "file"
                            self.assertIn(f"The {kind} should be owned by root and writable only by administrators", advice)
