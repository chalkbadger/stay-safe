from stay_safe.report import render
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.paste_support import paste_settings
from tests.sharing_support import INSTALL, NEAR, PUSH, SCRIPT, SHARE, SHORT, SharingCase


class SharingPath(SharingCase):
    # Why: #1706
    def test_merged_block_leaves_only_script_or_package_access(self):
        for rules, remaining in (([INSTALL], INSTALL), (["WebFetch", SCRIPT], SCRIPT)):
            commands = [PUSH, "Bash(gh pr merge *)", "Bash(npm publish *)"]
            data = settings(*rules, PUSH, "Bash(gh pr merge:*)", "Bash(npm publish)")
            before = render(self.scan(data))
            self.assertIn(SHARE, before)
            block = paste_settings(before)
            self.assertCountEqual(block["permissions"]["ask"], commands)
            data["permissions"].update(block.pop("permissions"))
            data.update(block)
            after = render(self.scan(data))
            self.assertNotIn(SHARE, after)
            self.assertIn(NEAR, after)
            self.assertIn(remaining, after)
            self.assertIn("could still push", after)
            self.assertNotIn("permissions.allow.3`", after.split("## Configuration")[0])

    # Why: #1706
    def test_mixed_readers_share_one_change_and_name_the_remaining_command(self):
        data = settings("WebFetch", "Bash(curl *)", SCRIPT, PUSH, "Bash(npm publish:*)", ask=["Bash(git *)"])
        report = self.scan(data)
        text = render(report)
        self.assertEqual(paste_settings(text)["permissions"]["ask"], ["Bash(npm publish *)"])
        self.assertIn("npm and GitHub logins stay readable unless you block them", text)
        self.assertIn("as written", text)
        self.assertIn("aliases", text)
        self.assertEqual(sum(SHARE in str(risk) for risk in report["risks"]), 1)
        self.assertNotIn("git push", report["risks"][0]["explanation"])
        self.assertIn("npm publish", report["risks"][0]["explanation"])

    # Why: #1706
    def test_blanket_bash_rescan_keeps_web_and_script_risk_after_direct_asks(self):
        data = settings("Bash(*)")
        before = render(self.scan(data))
        self.assertIn(SHARE, before)
        block = paste_settings(before)
        self.assertCountEqual(block["permissions"]["ask"], [
            PUSH, "Bash(gh pr merge *)", "Bash(npm publish *)", "Bash(pnpm publish *)",
            "Bash(yarn publish *)", "Bash(twine upload *)"])
        data["permissions"].update(block.pop("permissions"))
        data.update(block)
        report = self.scan(data)
        self.assertEqual(report["inspection_gaps"], [])
        after = render(report)
        self.assertNotIn(SHARE, after)
        for phrase in (NEAR, SHORT, "Bash(*)", "could still push", "outside auto mode"):
            self.assertIn(phrase, after)
        self.assertNotIn("Bash(git push *)", after.split("## Claude Code findings")[0])
