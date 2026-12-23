import json

from tests.support import ConfigCase, run_home

CHANGES = "## What to change"
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}


class GroupedChangesTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.home.mkdir()

    def settings_args(self, settings):
        return [arg for index, data in enumerate(settings, 1)
                for arg in ("--config", str(self.config(json.dumps(data), f"claude-{index}.json")))]

    def scan(self, *settings, output="markdown"):
        return run_home(self.home, "--agent", "claude", *self.settings_args(settings), "--format", output, cwd=self.root)

    # Why: #1249
    def test_markdown_groups_fixes_in_priority_order_and_links_the_rest(self):
        markdown = self.scan(AUTO).stdout
        summary = markdown.split(CHANGES + "\n\n", 1)[1].split("\n\nstay-safe read", 1)[0]
        link = "#claude-code-finding-"
        self.assertEqual(summary, "\n".join([
            "1. Set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
            "`sandbox.allowUnsandboxedCommands` to `false` in `<settings-1>`, and list credential paths such as "
            f"`~/.ssh` in `sandbox.filesystem.denyRead`. Covers [finding 1]({link}1).",
            f"2. Add `Edit(~/.claude/CLAUDE.md)` to `permissions.ask` in your user settings. Covers [finding 5]({link}5).",
            "3. Add `Bash(git push *)`, `Bash(gh pr create *)`, `Bash(gh release create *)` and `Bash(rm *)` "
            f"to `permissions.ask` in `<settings-1>`. Covers findings [3]({link}3) and [4]({link}4).",
            "4. Add `Bash(pkill *)` and `Bash(killall *)` to `permissions.deny` in `<settings-1>`. "
            f"Covers [finding 2]({link}2).",
            "",
            f"Findings [6]({link}6) and [7]({link}7) each have their own fix.",
        ]))

    # Why: #1249
    def test_json_keeps_independent_snapshots_and_deduplicates_user_rules(self):
        report = json.loads(self.scan(AUTO, {"permissions": {"defaultMode": "auto"}}, output="json").stdout)
        changes = report["grouped_changes"]
        risks = report["risks"]
        self.assertEqual(len(risks), 12)
        self.assertEqual([change["file"] for change in changes["edits"]],
                         ["settings-1", "settings-2", "user settings", "settings-1", "settings-2",
                          "settings-1", "settings-2"])
        ask_edits = [edit for edit in changes["edits"] if edit["setting"] == "permissions.ask"]
        self.assertEqual([(edit["file"], edit["rules"], edit["findings"]) for edit in ask_edits], [
            ("user settings", ["Edit(~/.claude/CLAUDE.md)"], [9, 10]),
            ("settings-1", ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh release create *)", "Bash(rm *)"], [5, 7]),
            ("settings-2", ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh release create *)", "Bash(rm *)"], [6, 8]),
        ])
        self.assertEqual(sorted([number for edit in changes["edits"] for number in edit["findings"]]
                                + changes["individual_findings"]), list(range(1, 13)))
