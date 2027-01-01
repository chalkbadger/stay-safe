from html import unescape
import json
import re

from stay_safe.report import inspect, render
from stay_safe.short_report import short_lines
from tests.overview_lists_findings_first import test_short
from tests.sharing_support import SHARE
from tests.support import ConfigCase, agent_home


BASE = """sandbox_mode = "read-only"
approval_policy = "on-request"
approvals_reviewer = "user"
shell_environment_policy = { inherit = "none" }
"""
LIVE = 'web_search = "live"\n'
TOOL = "apps.github.tools.create_issue"
APPROVE = f'{TOOL}.approval_mode = "approve"\n'
EDIT = 'apps.github.tools.create_issue.approval_mode = "prompt"'
SHORT = "A web page could steer what Codex posts to GitHub as you. See --full."
WARNING = "Live web results could influence what Codex posts through your GitHub account."
CLAUDE_RULES = ["Bash(curl *)", "Bash(gh api *)", "Bash(python3 *)", "Bash(git push *)", "Bash(npm publish *)"]


def opening(report):
    return "\n".join(short_lines([(report, {})])[0])


class SearchPosting(ConfigCase):
    scan = test_short.ShortReport.scan

    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.project.mkdir()
        self.home = agent_home(self.root, codex=BASE + LIVE + APPROVE)
        self.path = self.home / ".codex/config.toml"

    # Why: #1912
    def test_discovery_and_selection_show_one_consequence_outside_the_count(self):
        for args in [("--include-private",), ("--config", str(self.path))]:
            with self.subTest(args=args):
                result = self.scan(*args)
                text = result.stdout
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("1 risky thing without asking", text)
                self.assertIn("1. Open a GitHub issue", text)
                self.assertIn("Also found: 3 more.", text)
                self.assertEqual(text.splitlines().count(SHORT), 1, text)
                self.assertNotIn(EDIT, text)
                self.assertIn(EDIT, self.scan(*args, "--full").stdout)
                self.assertNotRegex(text, r"(?m)^\d+\. .*Live web")

    # Why: #1912
    def test_formats_keep_the_same_findings_and_show_the_edit_once(self):
        pair = BASE + LIVE + '[apps."github".tools."create_issue"]\napproval_mode = "approve"'
        report = inspect([self.config(pair)])
        control = inspect([self.config(pair.replace("live", "cached"))])
        self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]],
                         [(r["rule"], r["entry"]) for r in control["risks"]])
        for fmt in ("plain", "markdown", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt)
                if fmt == "html":
                    text = unescape(re.sub("<[^>]+>", "", text))
                if fmt in ("json", "sarif"):
                    data = json.loads(text)
                    rows = data["risks"] if fmt == "json" else data["runs"][0]["results"]
                    self.assertEqual(len(rows), 4)
                    text = str(data)
                else:
                    self.assertIn(WARNING, text.split("What to change")[0])
                self.assertEqual(text.count(WARNING), 1)
                self.assertIn(EDIT, text)
                self.assertIn('restore "approve"', text.lower())
                self.assertNotIn(WARNING, render(control, fmt))

    # Why: #1912
    def test_prompt_rescan_leaves_search_and_reviewer_visible(self):
        for reviewer, tool, sandbox_decision, issue_decision in (
            ("user", "", "You decide.", "You decide."),
            ("auto_review", "", "Another AI decides.", "Another AI decides."),
            ("user", f'{TOOL}.approvals_reviewer = "auto_review"\n', "You decide.", "Another AI decides."),
        ):
            with self.subTest(reviewer=reviewer, tool=tool):
                config = BASE.replace("user", reviewer) + LIVE + APPROVE + tool
                self.path.write_text(config, encoding="utf-8")
                before = opening(inspect([self.path]))
                self.assertIn(SHORT, before)
                self.assertIn(EDIT, render(inspect([self.path])))
                self.path.write_text(config.replace(APPROVE.strip(), EDIT), encoding="utf-8")
                report = inspect([self.path])
                text = opening(report)
                self.assertNotIn(SHORT, text)
                self.assertNotIn("Live web search", text)
                self.assertIn("Web search: `live`", render(report))
                self.assertIn(f"Open a GitHub issue  prompt. {issue_decision}", text.splitlines())
                self.assertIn("When Codex wants to leave its sandbox: " + sandbox_decision, text.splitlines())
                self.assertNotRegex(text, r"(?m)^\d+\. Open a GitHub issue")
                self.assertNotIn(WARNING, render(report))

    # Why: #1912
    def test_only_matching_live_and_explicit_approval_in_one_file_combine(self):
        for search in ("", 'web_search="cached"', 'web_search="disabled"', 'web_search="private-value"'):
            with self.subTest(search=search):
                report = inspect([self.config(BASE + search + "\n" + APPROVE)])
                text = opening(report)
                self.assertIn("1. Open a GitHub issue", text)
                self.assertNotIn(SHORT, text)
                if "private-value" in search:
                    self.assertIn("Not checked:", text)
                    self.assertNotIn("private-value", render(report))
        opaque = 'apps.connector_0123456789abcdef0123456789abcdef.tools."github.create_issue"'
        for approval in ("", "features.apps=false\n" + APPROVE, "apps.github.enabled=false\n" + APPROVE,
                         TOOL + ".enabled=false\n" + APPROVE, 'apps.github.enabled="private-value"\n' + APPROVE,
                         'apps.github.default_tools_approval_mode="approve"', APPROVE.replace("approve", "auto"),
                         APPROVE.replace("approve", "private-value"), APPROVE.replace("create_issue", "lookup"),
                         APPROVE.replace(TOOL, opaque)):
            with self.subTest(approval=approval):
                report = inspect([self.config(BASE + LIVE + approval)])
                text = opening(report)
                self.assertNotIn("Live web search", text)
                self.assertNotIn(SHORT, text)
                if opaque in approval:
                    self.assertIn("github.create_issue  approve, service identity not checked", text)
                for fmt in ("plain", "markdown", "html", "json", "sarif"):
                    raw = render(report, fmt)
                    self.assertNotIn(WARNING, raw)
                    self.assertNotIn("private-value", raw)
        first = self.config(BASE + LIVE, "first.toml")
        second = self.config(BASE + APPROVE, "second.toml")
        for index, paths in enumerate(([first, second], [second, first]), 1):
            report = inspect(paths)
            self.assertNotIn(SHORT, opening(report))
            self.assertNotIn(WARNING, render(report))
            self.assertIn("Open a GitHub issue", opening(report))
            self.assertNotIn("Live web search", opening(report))
        first.write_text(BASE + LIVE + APPROVE, encoding="utf-8")
        second.write_text(BASE + LIVE, encoding="utf-8")
        paired = inspect([second, first])
        self.assertEqual(opening(paired).splitlines().count(SHORT), 1)
        self.assertNotIn(EDIT, opening(paired))
        self.assertEqual(re.findall(r"Live search and issue approval in [^:]+:", render(paired)),
                         ["Live search and issue approval in config-2:"])
        second.write_text(BASE + 'web_search="private-value"\n', encoding="utf-8")
        mixed = inspect([second, first])
        self.assertIn("Not checked:", opening(mixed))
        self.assertEqual(opening(mixed).splitlines().count(SHORT), 1)
        self.assertNotIn(EDIT, opening(mixed))
        self.assertNotIn("private-value", opening(mixed))
        text = render(mixed)
        self.assertEqual(text.count(WARNING), 1)
        self.assertIn("Live search and issue approval in config-2:", text)
        self.assertNotIn("private-value", text)
        first.write_text(BASE + 'web_search="disabled"\n' + EDIT, encoding="utf-8")
        self.assertNotIn(SHORT, opening(inspect([first])))
        second.write_text(BASE + LIVE, encoding="utf-8")
        split_prompt = opening(inspect([first, second]))
        self.assertIn("Open a GitHub issue  prompt", split_prompt.splitlines())
        self.assertNotIn("Live web search", split_prompt)

    # Why: #1912
    def test_combined_screen_preserves_sharing_publishing_and_overflow(self):
        agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": CLAUDE_RULES}}))
        for mode in ("approve", "prompt"):
            self.path.write_text(BASE + LIVE + APPROVE.replace("approve", mode), encoding="utf-8")
            result = self.scan("--include-private")
            text = result.stdout
            self.assertEqual(result.returncode, 0, text + result.stderr)
            self.assertIn(SHARE, text)
            self.assertIn("Claude: Publish code", text)
            self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
            self.assertEqual(text.count(SHORT), int(mode == "approve"))
            if mode == "approve":
                self.assertIn("4 risky things", text)
                self.assertIn("1 more like these", text)
                self.assertNotIn(EDIT, text)
                full = self.scan("--include-private", "--full")
                self.assertEqual(full.returncode, 0, full.stderr)
                self.assertEqual(full.stdout.count(WARNING), 1)
                self.assertIn(EDIT, full.stdout)
                self.assertIn(WARNING, full.stdout.split("# Codex configuration")[0])
            else:
                self.assertNotIn("Live web search", text)
                self.assertIn("3 risky things", text)
            lines = (text + result.stderr).splitlines()
            self.assertLessEqual(len(lines), 24, text)
            self.assertLessEqual(max(map(len, lines)), 80, text)

    # Why: #1912, #1956
    def test_combined_screen_keeps_dontask_and_plan_separate_from_codex(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        for claude_mode in ("dontAsk", "plan"):
            settings.write_text(json.dumps({"permissions": {
                "defaultMode": claude_mode, "allow": CLAUDE_RULES,
            }}), encoding="utf-8")
            for issue_mode in ("approve", "prompt"):
                with self.subTest(claude_mode=claude_mode, issue_mode=issue_mode):
                    self.path.write_text(BASE + LIVE + APPROVE.replace("approve", issue_mode), encoding="utf-8")
                    result = self.scan("--include-private")
                    text = result.stdout
                    self.assertEqual(result.returncode, 0, text + result.stderr)
                    self.assertIn("Claude: Publish code", text)
                    self.assertEqual("We couldn't determine who decides." in text, claude_mode == "plan", docs)
                    self.assertEqual("risky things without asking you" in text, claude_mode == "dontAsk", docs)
                    if issue_mode == "approve":
                        self.assertIn(SHORT, text)
                        self.assertIn("3. Codex: Open a GitHub issue", text)
                    else:
                        self.assertIn("Codex: Open a GitHub issue  prompt. You decide.", text)
                        self.assertNotIn(SHORT, text)
                    lines = (text + result.stderr).splitlines()
                    self.assertLessEqual(len(lines), 24, text)
                    self.assertLessEqual(max(map(len, lines)), 80, text)
