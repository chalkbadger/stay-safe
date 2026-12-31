import re
from html import unescape

from stay_safe.report import render
from stay_safe.short_report import short_lines
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.sharing_support import INSTALL, PUSH, SHARE, SharingCase


# Why: #1914. See harnesses/claude-code.md, MCP tool names and permission precedence.
DELETE = "mcp__team_git__delete_file"
TITLE = "Delete a GitHub repository file"
LOCAL = "Bash(rm -rf *)"


def screen(report):
    return "\n".join(short_lines([(report, {"settings-1": "~/.claude/settings.json"})])[0])


class GithubDelete(SharingCase):
    def test_local_and_repository_deletion_close_independently(self):
        for local in (False, True):
            for remote in (False, True):
                with self.subTest(local=local, remote=remote):
                    allow = ([LOCAL] if local else []) + ([DELETE] if remote else [])
                    ask = ([] if local else [LOCAL]) + ([] if remote else [DELETE])
                    text = screen(self.github(settings(*allow, ask=ask), "team.git"))
                    rows = re.findall(r"^\d+\. (.+?)  +", text, re.M)
                    self.assertCountEqual(rows, (["Delete files"] if local else []) + ([TITLE] if remote else []))
                    self.assertEqual(text.count(TITLE), 1)
                    if not remote:
                        self.assertIn(TITLE + "  asks first", text)

    def test_moving_one_rule_keeps_other_approvals_and_independent_sharing(self):
        original = self.github(settings(LOCAL, INSTALL, DELETE), "team.git")
        text = screen(original)
        self.assertIn("can do 3 risky things", text)
        for title in (TITLE, "Delete files", "Install packages", SHARE):
            self.assertEqual(text.count(title), 1)
        self.assertIn(DELETE, render(original).split("## Claude Code findings")[0])
        for field, state in (("ask", "asks first"), ("deny", "blocked by deny")):
            for extra in ([], [PUSH]):
                data = settings(LOCAL, INSTALL, *extra, **{field: [DELETE]})
                text = screen(self.github(data, "team.git"))
                self.assertIn(f"can do {2 + len(extra)} risky things", text)
                self.assertIn("Delete files", text)
                self.assertIn("Install packages", text)
                self.assertIn(TITLE + "  " + state, text)
                self.assertEqual(text.count(SHARE), len(extra))

    def test_configured_control_reaches_details_without_private_arguments(self):
        for rules, state in (({"ask": [DELETE]}, "asks first"), ({"deny": [DELETE]}, "blocked by deny"),
                             ({"allow": [DELETE], "deny": ["mcp__team_git__*"]}, "blocked by deny"),
                             ({"ask": [DELETE], "deny": ["mcp__team_git"]}, "blocked by deny")):
            data = settings(**rules)
            data["permissions"]["allow"].append("Bash(rm private-repository)")
            report = self.github(data, "team.git")
            for fmt in ("plain", "markdown", "json", "html", "sarif"):
                with self.subTest(rules=rules, fmt=fmt):
                    text = render(report, fmt)
                    self.assertNotIn("private-repository", text)
                    if fmt == "html":
                        text = unescape(re.sub("<[^>]+>", "", text))
                    self.assertRegex(text, TITLE + r"[^\n]{0,90}" + state)
                    self.assertIn("delete_file", text)
            self.assertIn(TITLE + "  " + state, screen(report))

    def test_only_recognized_exact_writable_deletion_is_ranked(self):
        actions = ["mcp__team_git__" + name for name in ("get_file_contents", "merge_pull_request")]
        text = screen(self.github(settings(DELETE, *actions), "team.git"))
        for title in ("Read a GitHub repository file", "Merge a GitHub pull request", TITLE):
            self.assertIn(title, text)
        for host, tool in (("api.githubcopilot.com.invalid/mcp", DELETE),
                           ("api.githubcopilot.com/mcp/readonly", DELETE),
                           ("api.githubcopilot.com/mcp", "mcp__team_git__unknown"),
                           ("api.githubcopilot.com/mcp", "mcp__team_git__*")):
            text = screen(self.github(settings(tool), "team.git", "https://" + host))
            self.assertNotRegex(text, r"\d+\. " + TITLE)
        for block in ("mcp__team_git", "mcp__team_git__*", DELETE):
            text = screen(self.github(settings(DELETE, ask=[block]), "team.git"))
            self.assertIn(TITLE + "  asks first", text)
            self.assertNotIn("can do 1 risky thing", text)
        data = settings(ask=[DELETE])
        data["hooks"] = {"PermissionRequest": [{"hooks": [{"type": "command", "command": "true"}]}]}
        self.assertIn("ask rule, hook may approve", screen(self.github(data, "team.git")))
