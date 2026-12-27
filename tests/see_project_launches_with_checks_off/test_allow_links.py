import json
import re

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER
from tests.support import approval_details, items, section, with_claude_finding_titles


class AllowLinkTests(DirectLaunchCase):
    def report(self, rules, deny=()):
        permissions = {"defaultMode": "default", "allow": rules, "deny": deny}
        (self.home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
        report = self.scan_project("claude", "markdown")
        return items(section(with_claude_finding_titles(report), "Claude Code findings"))

    def check_destination(self, blocks, position, location, option=CLAUDE_OPTION):
        rule, = [detail for block in blocks for detail in approval_details(block)
                 if f"· setting `settings-1:permissions.allow.{position}`" in detail]
        links = re.findall(r"\[Launch (\d+)\]\(#claude-code-finding-\1\)", rule)
        self.assertEqual(len(links), 1, rule)
        target, = [block for block in blocks if f"### Claude Code finding {links[0]}" in block.splitlines()]
        self.assertIn(location, target)
        self.assertIn(f"Remove `{option}`", target)
        guidance = target
        if option != CLAUDE_OPTION:
            number, = re.findall(r"\[Shared incident\]\(#claude-code-finding-(\d+)\)", target)
            guidance, = [block for block in blocks if f"### Claude Code finding {number}" in block.splitlines()]
            self.assertIn(f"Remove `{CLAUDE_OPTION}`", guidance)
            self.assertIn("Claude Code's bypass mode.", guidance)
            self.assertIn("monitor-1b7b58", guidance)
        self.assertIn("project_checks_off_launch", guidance)
        return target

    # Why: #1465, #1704
    def test_exact_script_and_target_point_to_their_direct_and_referenced_launches(self):
        command = f"claude {CLAUDE_OPTION}"
        scripts = {"other": "true", SOURCE_MARKER: command, "test": "sh check.sh"}
        (self.project / "package.json").write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
        (self.project / "check.sh").write_text(command, encoding="utf-8")
        (self.project / "Makefile").write_text(
            f"verify: other\n\t{command}\nother: ; sh check.sh\n", encoding="utf-8")
        blocks = self.report([f"Bash(npm run {SOURCE_MARKER})", "Bash(make verify)", "Bash(npm test)", "Bash(make other)"])
        group, = [block for block in blocks if ":permissions.allow." in block]
        self.assertEqual(group.count("### Claude Code finding "), 1)
        self.assertEqual(len(approval_details(group)), 4)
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

    def check_unlinked_recipe(self):
        report = "".join(self.report(["Bash(make check)"]))
        self.assertIn("Line 2 of `Makefile`", report)
        self.assertIn(f"Remove `{CLAUDE_OPTION}`", report)
        self.assertIn("Remove it to withdraw this allowance.", report)
        self.assertNotIn("[Launch ", report)

    # Why: #1465
    def test_competing_target_in_a_list_withholds_the_link(self):
        path = self.project / "Makefile"
        launch = f"check:\n\tclaude {CLAUDE_OPTION}\n"
        for names in ("check lint", "lint check"):
            with self.subTest(names=names):
                path.write_text(launch + f"{names}:\n\ttrue\n", encoding="utf-8")
                self.check_unlinked_recipe()
        path.write_text(launch + "lint:\n\ttrue\n", encoding="utf-8")
        self.check_destination(self.report(["Bash(make check)"]), 1, "Line 2 of `Makefile`")

    # Why: #1465
    def test_higher_priority_makefile_withholds_the_link(self):
        path = self.project / "Makefile"
        path.write_text(f"check:\n\tclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        for name in ("GNUmakefile", "makefile"):
            with self.subTest(name=name):
                other = self.project / name
                if other.exists() and other.samefile(path):
                    self.check_destination(self.report(["Bash(make check)"]), 1, "Line 2 of `Makefile`")
                    continue
                other.write_text("check:\n\ttrue\n", encoding="utf-8")
                try:
                    self.check_unlinked_recipe()
                finally:
                    other.unlink()
        self.check_destination(self.report(["Bash(make check)"]), 1, "Line 2 of `Makefile`")

    # Why: #1465
    def test_script_link_reaches_a_grouped_launch_row(self):
        package = self.project / "node_modules/foo"
        package.mkdir(parents=True)
        (package / "package.json").write_text('{"name":"foo","version":"1.0.0","scripts":{"postinstall":"sh run.sh"}}',
                                               encoding="utf-8")
        command = f"claude {CLAUDE_OPTION}"
        (package / "run.sh").write_text(command, encoding="utf-8")
        scripts = {"test": "sh node_modules/foo/run.sh"}
        for grouped in (True, False):
            with self.subTest(grouped=grouped):
                data = {"scripts": {**scripts, "lint": command} if grouped else scripts, "dependencies": {"foo": "1.0.0"}}
                (self.project / "package.json").write_text(json.dumps(data), encoding="utf-8")
                blocks = self.report(["Bash(npm test)"])
                target = self.check_destination(blocks, 1, "Line 1 of `node_modules/foo/run.sh`")
                self.assertEqual("Script 2 in `package.json`" in target, grouped)

    # Why: #1529
    def test_exact_approvals_reach_grouped_print_requests(self):
        command = f"claude {CLAUDE_OPTION}"
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "first": command, "test": f"claude --print 'Run {command}.'",
        }}), encoding="utf-8")
        (self.project / "Makefile").write_text(
            f"review:\n\tclaude -p 'Run {command}.' --model sonnet\n", encoding="utf-8")
        blocks = self.report(["Bash(npm test)", "Bash(make review)"])
        npm = self.check_destination(blocks, 1, "Script 2 in `package.json`")
        make = self.check_destination(blocks, 2, "Line 2 of `Makefile`")
        self.assertEqual(npm, make)

    # Why: #1572
    def test_approved_aliases_link_to_their_own_locations(self):
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "first": f"claude {CLAUDE_OPTION}", "test": f"gemini -y {SOURCE_MARKER}",
        }}), encoding="utf-8")
        (self.project / "Makefile").write_text("review:\n\tcodex --yolo\n", encoding="utf-8")
        blocks = self.report(["Bash(npm test)", "Bash(make review)"])
        npm = self.check_destination(blocks, 1, "Script 2 in `package.json` (Gemini CLI): Remove `-y`.", "-y")
        make = self.check_destination(blocks, 2, "Line 2 of `Makefile` (Codex): Remove `--yolo`.", "--yolo")
        self.assertNotEqual(npm, make)
        self.assertNotIn("Remove these. Rescan.", "".join(blocks))
        self.assertNotIn("Line 2 of `Makefile`", npm)
        self.assertNotIn("Script 2 in `package.json`", make)
