import json
import re

from tests.overview_lists_findings_first.test_overview import Targets
from tests.support import REPORT, ConfigCase, copy_checkout, run_checkout, run_home, section

ABILITIES = "## What Claude can do without asking you"
CHANGES = "## What to change"
MODE = "This file selects auto mode, where a classifier, not you, approves Bash commands."
SANDBOX = "The Bash sandbox is off."
READ_TITLE = "Bash commands outside the sandbox can read, delete or change any file your account can, including your credential files."
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}


class ClaudeOpeningTests(ConfigCase):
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
    def test_auto_markdown_moves_the_conditions_and_links_each_title_once(self):
        result = self.scan(AUTO)
        self.assertEqual(result.returncode, 2, result.stderr)
        markdown = result.stdout
        self.assertEqual(markdown.split("\n\n", 3)[2], ABILITIES)
        top = markdown.split(ABILITIES + "\n\n", 1)[1].split(CHANGES, 1)[0]
        self.assertIn(f"{MODE} {SANDBOX}\n\n**Shell commands and permission mode**", top)
        self.assertEqual(markdown.count(MODE), 1)
        self.assertEqual(markdown.count(SANDBOX), 1)
        titles = re.findall(r"(?m)^(\d+)\. \[(.*)\]\(#claude-code-finding-(\d+)\)$", top)
        self.assertEqual([(number, target) for number, _, target in titles],
                         [(str(number), str(number)) for number in range(1, 8)])
        self.assertEqual(titles[0][1], READ_TITLE)
        for number, title, _ in titles:
            self.assertEqual(markdown.count(title), 1)
            detail = section(markdown, f"Claude Code finding {number}")
            for text in ("*How it has gone wrong:*", "*What to do:*", "*Change it:*", "*Check:*", "*Rule "):
                self.assertIn(text, detail)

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
        self.assertEqual(len(risks), 13)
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
                                + changes["individual_findings"]), list(range(1, 14)))

    # Why: #1249
    def test_no_findings_omit_both_sections(self):
        quiet = {"permissions": {"defaultMode": "default"}}
        result = self.scan(quiet)
        self.assertIn("0 findings,", result.stdout)
        self.assertNotIn(ABILITIES, result.stdout)
        self.assertNotIn(CHANGES, result.stdout)
        report = json.loads(self.scan(quiet, output="json").stdout)
        self.assertEqual(report["grouped_changes"], {"edits": [], "individual_findings": []})

    # Why: #1249
    def test_saved_page_has_both_sections_and_working_links(self):
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--agent", "claude", *self.settings_args([AUTO]), "--save",
                           cwd=self.root, env={"HOME": str(self.home)})
        self.assertEqual(run.returncode, 2, run.stderr)
        page = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertIn(">What Claude can do without asking you</h2>", page)
        self.assertIn(">What to change</h2>", page)
        self.assertEqual(page.count(READ_TITLE), 1)
        self.assertNotIn("<strong>Fix first</strong>", page)
        targets = Targets(page)
        for number in range(1, 8):
            target = f"claude-code-finding-{number}"
            self.assertEqual(targets.ids.count(target), 1)
            self.assertEqual(targets.overview_links.count(f"#{target}"), 2)
