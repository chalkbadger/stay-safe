import json
import re

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER
from tests.support import items, section, with_claude_finding_titles


class AllowLinkTests(DirectLaunchCase):
    def report(self, rules, deny=()):
        permissions = {"defaultMode": "default", "allow": rules, "deny": deny}
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
        report = self.scan_project("claude", "markdown")
        return items(section(with_claude_finding_titles(report), "Claude Code findings"))

    def check_destination(self, blocks, position, location):
        rule, = [block for block in blocks if f"· setting `settings-1:permissions.allow.{position}`" in block]
        links = re.findall(r"\[Launch (\d+)\]\(#claude-code-finding-\1\)", rule)
        self.assertEqual(len(links), 1, rule)
        target, = [block for block in blocks if f"### Claude Code finding {links[0]}" in block.splitlines()]
        self.assertIn(location, target)
        self.assertIn("project_checks_off_launch", target)
        self.assertIn(f"Remove `{CLAUDE_OPTION}`", target)

    # Why: #1465
    def test_exact_script_and_target_point_to_their_direct_and_referenced_launches(self):
        command = f"claude {CLAUDE_OPTION}"
        scripts = {"other": "true", SOURCE_MARKER: command, "test": "sh check.sh"}
        (self.project / "package.json").write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
        (self.project / "check.sh").write_text(command, encoding="utf-8")
        (self.project / "Makefile").write_text(
            f"verify: other\n\t{command}\nother: ; sh check.sh\n", encoding="utf-8")
        blocks = self.report([f"Bash(npm run {SOURCE_MARKER})", "Bash(make verify)", "Bash(npm test)", "Bash(make other)"])
        for position, where in enumerate(("Script 2 in `package.json`", "Line 2 of `Makefile`",
                                          "Line 1 of `check.sh`", "Line 1 of `check.sh`"), 1):
            with self.subTest(position=position):
                self.check_destination(blocks, position, where)

    # Why: #1465
    def test_unrelated_ambiguous_and_blocked_rules_have_no_link(self):
        command = f"claude {CLAUDE_OPTION}"
        scripts = {"test": command, "safe": "true"}
        (self.project / "package.json").write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
        (self.project / "Makefile").write_text(f"test:\n\t{command}\n", encoding="utf-8")
        for rules, deny in ((["Bash(npm run safe)", "Bash(make tests)", "Bash(make test *)", "Bash(make test:*)",
                              "Bash(npm run te*)", "Bash(npm test:*)", "Bash(npm install)", "Bash(make *)"], []),
                            (["Bash(npm test)", "Bash(make test)"], ["Bash"])):
            blocks = self.report(rules, deny)
            self.assertIn("project_checks_off_launch", "".join(blocks))
            self.assertNotIn("[Launch ", "".join(blocks))
            if deny:
                self.assertNotIn("A matched command", "".join(blocks))
                self.assertIn("A deny rule blocks", "".join(blocks))

    # Why: #1465
    def test_launch_edit_removes_link_but_leaves_allowance(self):
        path = self.project / "Makefile"
        rules = ["Bash(make check)"]
        path.write_text(f"check:\n\tclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        self.check_destination(self.report(rules), 1, "Line 2 of `Makefile`")
        path.write_text("check:\n\tclaude\n", encoding="utf-8")
        after = "".join(self.report(rules))
        self.assertNotIn("project_checks_off_launch", after)
        self.assertNotIn("[Launch ", after)
        self.assertIn("saved_approval", after)
        self.assertIn("Remove it to withdraw this allowance.", after)

    # Why: #1465
    def test_competing_recipes_do_not_identify_a_launch_for_the_rule(self):
        (self.project / "Makefile").write_text(
            f"check:\n\tclaude {CLAUDE_OPTION}\ncheck:\n\ttrue\n", encoding="utf-8")
        report = "".join(self.report(["Bash(make check)"]))
        self.assertIn("Line 2 of `Makefile`", report)
        self.assertIn("saved_approval", report)
        self.assertNotIn("[Launch ", report)
