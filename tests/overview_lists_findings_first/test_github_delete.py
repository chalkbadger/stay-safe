import re
from html import unescape

from stay_safe.report import render
from stay_safe.short_report import short_lines
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.sharing_support import INSTALL, PUSH, SHARE, SharingCase


DELETE = "mcp__team_git__delete_file"
TITLE = "Delete a GitHub repository file"
LOCAL = "Bash(rm -rf *)"


def screen(report):
    return "\n".join(short_lines([(report, {"settings-1": "~/.claude/settings.json"})])[0])


class GithubDelete(SharingCase):
    # Why: #1914
    def test_deletion_controls_identify_the_restricted_route(self):
        other = "mcp__gh__delete_file"
        for rule, alias, open_rule in ((DELETE, "team_git", other), (other, "gh", DELETE)):
            for key, state in (("ask", "asks first"), ("deny", "blocked by deny")):
                for allow in ([open_rule], [open_rule, rule]):
                    with self.subTest(rule=rule, key=key, allow=allow):
                        data = settings(*allow, **{key: [rule]})
                        report = self.github(data, "team.git", alias="gh")
                        text = screen(report)
                        self.assertIn("can do 1 risky thing", text)
                        self.assertEqual(text.count("1. " + TITLE), 1)
                        self.assertIn(f"{TITLE}  via {alias}: {state}", text)
                        self.assertNotIn(f"{TITLE}  {state}", text)
                        for fmt in ("plain", "markdown", "html", "json", "sarif"):
                            self.assertIn(f"via {alias}: {state}", render(report, fmt))
        for allow, ask, deny in (([DELETE, other], [], []), ([], [DELETE], [other])):
            text = screen(self.github(settings(*allow, ask=ask, deny=deny), "team.git", alias="gh"))
            if allow:
                self.assertIn("can do 1 risky thing", text)
                self.assertEqual(text.count(TITLE), 1)
            else:
                self.assertNotRegex(text, r"(?m)^\d+\. " + TITLE)
                self.assertIn("via team_git: asks first", text)
                self.assertIn("via gh: blocked by deny", text)
        data = settings(DELETE, other, deny=["mcp__gh__*"])
        text = screen(self.github(data, "team.git", alias="gh"))
        self.assertIn("via gh: blocked by deny", text)
        self.assertIn("1. " + TITLE, text)

    # Why: #1914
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

    # Why: #1914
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

    # Why: #1914
    def test_configured_control_reaches_details_without_private_arguments(self):
        for field in ("ask", "deny"):
            with self.subTest(lookalike=field):
                report = self.github(settings(**{field: [DELETE]}), "team.git",
                                     "https://api.githubcopilot.com.invalid/mcp")
                self.assertNotIn(TITLE, screen(report))
                for fmt in ("plain", "markdown", "html", "json", "sarif"):
                    self.assertNotIn(TITLE, render(report, fmt))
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

    # Why: #1914, #1956
    def test_dontask_resolves_deletion_rules_while_plan_stays_open(self):
        unknown = "We couldn't determine who decides."
        for mode in ("dontAsk", "plan"):
            for rule in ("allow", "ask", "deny"):
                with self.subTest(mode=mode, rule=rule):
                    report = self.github(settings(defaultMode=mode, **{rule: [DELETE]}), "team.git")
                    text = screen(report)
                    if mode == "dontAsk":
                        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
                        full = render(report, "plain")
                        self.assertIn("delete_file", full)
                        if rule == "allow":
                            self.assertIn("1. " + TITLE, text, docs)
                            self.assertIn("Already approved.", full, docs)
                        else:
                            self.assertIn(TITLE + "  Blocked.", text, docs)
                            self.assertNotRegex(text, r"(?m)^\d+\. " + TITLE)
                            self.assertIn("Blocked.", full, docs)
                            self.assertNotIn("asks first", text)
                        continue
                    self.assertIn(TITLE + "  " + unknown, text)
                    self.assertNotRegex(text, r"(?m)^\d+\. " + TITLE)
                    full = render(report, "plain")
                    self.assertIn(unknown, full)
                    self.assertIn("delete_file", full)
                    self.assertNotRegex(full, r"(?im)^.*delete_file.*(?:without asking|asks first|blocked by deny)")

    # Why: #1914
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
