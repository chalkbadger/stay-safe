import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section

RULE = "approved_mcp_tools"
GAP = "settings-1: permissions.allow contains rules for tools outside reader coverage; they were not evaluated."
EVERY = "every tool on this server"
WHY = ("Claude Code can use these tools without asking, and text from a web page or an issue could steer it to "
       "call them.")
PRIVATE = ("sk-private-server", "ghp_private-tool", "private-marker")


class McpAllowRules(ConfigCase):
    def scan(self, permissions, *others):
        files = [self.config(json.dumps({"permissions": {"defaultMode": "default", **permissions}}), "settings.json")]
        files += [self.config(json.dumps({"permissions": other}), f"other-{n}.json") for n, other in enumerate(others)]
        report = inspect(files)
        text = render(report, "markdown")
        return report, [risk for risk in report["risks"] if risk["rule"] == RULE], text

    # Why: #727
    def test_whole_server_rules_say_every_tool_on_the_server(self):
        report, risks, text = self.scan({"allow": ["mcp__stripe__*", "mcp__github"]})
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual([(risk["entry"], risk["configured_evidence"], risk["incidents"]) for risk in risks], [
            ("settings-1:permissions.allow.1", ["server: stripe", EVERY], ["I7", "I8", "I15"]),
            ("settings-1:permissions.allow.2", ["server: github", EVERY], ["I7", "I8", "I15"]),
        ])
        self.assertEqual([risk["explanation"] for risk in risks], [
            "This file lets Claude Code use every tool on the `stripe` MCP server without asking.",
            "This file lets Claude Code use every tool on the `github` MCP server without asking.",
        ])
        findings = section(text, "Claude Code findings")
        self.assertIn("**This file lets Claude Code use every tool on the `stripe` MCP server without asking.** "
                      + WHY, findings)
        self.assertIn("*What to do:* Move tools that can write or delete data to `permissions.ask`, such as "
                      "`mcp__stripe__<tool>`, or replace this rule with rules for the read-only tools you use.",
                      findings)
        for incident in ("I7", "I8", "I15"):
            self.assertIn(f"[{incident}](", text)
        setup = section(text, "Claude Code setup")
        self.assertIn(f"- Allow rule 1: MCP server `stripe`, {EVERY}", setup)
        self.assertIn(f"- Allow rule 2: MCP server `github`, {EVERY}", setup)

    # Why: #727
    def test_a_single_tool_rule_names_its_tool(self):
        report, risks, text = self.scan({"allow": ["mcp__github__get_issue"]})
        risk, = risks
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(risk["configured_evidence"], ["server: github", "tool: get_issue"])
        self.assertEqual(risk["explanation"],
                         "This file lets Claude Code use the `get_issue` tool on the `github` MCP server without asking.")
        self.assertIn("*What to do:* If this tool can write or delete data, move rule 1 from `permissions.allow` to "
                      "`permissions.ask`.", section(text, "Claude Code findings"))
        self.assertIn("- Allow rule 1: MCP server `github`, tool `get_issue`", section(text, "Claude Code setup"))

    # Why: #727
    def test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form(self):
        report, (risk,), _ = self.scan({"allow": ["mcp__reports__v2__*"]})
        self.assertEqual((report["inspection_gaps"], risk["configured_evidence"]),
                         ([], ["server: reports__v2", EVERY]))
        self.assertEqual(risk["explanation"],
                         "This file lets Claude Code use every tool on the `reports__v2` MCP server without asking.")
        for deny in ("mcp__reports", "mcp__reports__v2", "mcp__reports__*"):
            with self.subTest(deny=deny):
                _, (risk,), _ = self.scan({"allow": ["mcp__reports__v2__*"], "deny": [deny]})
                self.assertEqual(risk["configured_evidence"],
                                 ["server: reports__v2", EVERY, f"blocked by deny rule 1 (`{deny}`)"])
        _, (risk,), _ = self.scan({"allow": ["mcp__reports__v2__*"], "deny": ["mcp__reports__v3"]})
        self.assertEqual(risk["configured_evidence"], ["server: reports__v2", EVERY])

    # Why: #727
    def test_a_withheld_allowance_withholds_the_competing_rule_text_too(self):
        for allow, competing, note in (
                ("mcp__github__ghp_private-tool", {"deny": ["mcp__github"]}, "blocked by deny rule 1"),
                ("mcp__github__ghp_private-tool", {"ask": ["mcp__github__*"]}, "ask rule 1 asks first"),
                ("mcp__sk-private-server__*", {"deny": ["mcp__sk-private-server__private-marker"]},
                 "deny rule 1 blocks some of these tools")):
            with self.subTest(allow=allow, competing=competing):
                report, (risk,), text = self.scan({"allow": [allow], **competing})
                self.assertEqual(risk["configured_evidence"][2:], [note])
                for output in (json.dumps(report), text, render(report, "plain"), render(report, "sarif")):
                    self.assertNotIn("mcp__github", output)
                    for private in PRIVATE:
                        self.assertNotIn(private, output)

    # Why: #727
    def test_the_summary_heading_says_connected_tools(self):
        _, _, text = self.scan({"allow": ["mcp__github"]})
        self.assertIn("**Connected tools**\n\n1. [", text)
        self.assertNotIn("**Network access**", text)
        _, _, text = self.scan({"allow": ["mcp__github", "WebFetch"]})
        self.assertIn("**Network access and connected tools**\n\n1. [", text)

    # Why: #727
    def test_a_name_outside_the_shareable_rule_is_withheld(self):
        allow = ["mcp__sk-private-server__*", "mcp__github__ghp_private-tool", "mcp__sk-private-server__get_issue",
                 "mcp__sk-private-server"]
        report, risks, text = self.scan({"allow": allow, "deny": ["mcp__sk-private-server__private-marker"]})
        self.assertEqual([risk["configured_evidence"][:2] for risk in risks], [
            ["server: name withheld", EVERY], ["server: name withheld", "one tool (name withheld)"],
            ["server: name withheld", "one tool (name withheld)"], ["server: name withheld", EVERY]])
        self.assertEqual(risks[0]["explanation"],
                         "This file lets Claude Code use every tool on an MCP server without asking. "
                         "stay-safe withheld the server's name. Rule 1 in `permissions.deny` blocks some of these tools.")
        self.assertEqual(risks[1]["explanation"],
                         "This file lets Claude Code use one MCP tool without asking. stay-safe withheld its name.")
        for output in (json.dumps(report), text, render(report, "plain"), render(report, "sarif")):
            for private in PRIVATE:
                self.assertNotIn(private, output)
        self.assertIn("- Allow rule 2: MCP server (name withheld), one tool (name withheld)",
                      section(text, "Claude Code setup"))

    # Why: #727
    def test_a_same_file_deny_or_ask_rule_is_named_beside_the_allowance(self):
        cases = (
            ({"deny": ["mcp__github__delete_repo"]}, "mcp__github",
             "deny rule 1 (`mcp__github__delete_repo`) blocks some of these tools",
             "This file lets Claude Code use every tool on the `github` MCP server without asking. Rule 1 in "
             "`permissions.deny` (`mcp__github__delete_repo`) blocks some of these tools."),
            ({"ask": ["mcp__github__*"]}, "mcp__github__get_issue", "ask rule 1 (`mcp__github__*`) asks first",
             "Rule 1 in `permissions.ask` (`mcp__github__*`) makes Claude Code ask before the MCP tools that allow "
             "rule 1 covers."),
            ({"deny": ["mcp__github"]}, "mcp__github__*", "blocked by deny rule 1 (`mcp__github`)",
             "Rule 1 in `permissions.deny` (`mcp__github`) blocks the MCP tools that allow rule 1 covers."),
            ({"deny": ["mcp__github__get_issue"]}, "mcp__github__get_issue",
             "blocked by deny rule 1 (`mcp__github__get_issue`)",
             "Rule 1 in `permissions.deny` (`mcp__github__get_issue`) blocks the MCP tools that allow rule 1 covers."),
            ({"ask": ["mcp__github__create_issue"]}, "mcp__github",
             "ask rule 1 (`mcp__github__create_issue`) asks before some of these tools",
             "This file lets Claude Code use every tool on the `github` MCP server without asking. Rule 1 in "
             "`permissions.ask` (`mcp__github__create_issue`) makes Claude Code ask before some of these tools."),
        )
        for competing, allow, note, lead in cases:
            with self.subTest(competing=competing, allow=allow):
                _, (risk,), text = self.scan({"allow": [allow], **competing})
                self.assertEqual(risk["configured_evidence"][2:], [note])
                self.assertEqual(risk["explanation"], lead)
                self.assertIn(f", {note}", section(text, "Claude Code setup"))
        _, (risk,), text = self.scan({"allow": ["mcp__github"], "deny": ["mcp__github"]})
        findings = section(text, "Claude Code findings")
        self.assertIn("Claude Code checks deny and ask rules before allow rules, so this allow rule has no effect "
                      "while that rule stays.", findings)
        self.assertIn("*What to do:* Leave rule 1 in `permissions.deny` to keep these tools blocked. You can remove "
                      "rule 1 from `permissions.allow` without lifting the block.", findings)
        self.assertNotIn(WHY, findings)

    # Why: #727
    def test_rules_for_another_server_tool_or_file_are_not_named(self):
        _, (risk,), _ = self.scan({"allow": ["mcp__github__get_issue"],
                                   "deny": ["mcp__stripe", "mcp__github__create_issue", "Bash", "Read"],
                                   "ask": ["mcp__githubby__*"]})
        self.assertEqual(risk["configured_evidence"], ["server: github", "tool: get_issue"])
        for prefix in ({"deny": ["mcp__git"]}, {"ask": ["mcp__git__*"]}, {"deny": ["mcp__git__hub"]}):
            with self.subTest(prefix=prefix):
                _, (risk,), _ = self.scan({"allow": ["mcp__github"], **prefix})
                self.assertEqual((risk["configured_evidence"], risk["explanation"]), (
                    ["server: github", EVERY],
                    "This file lets Claude Code use every tool on the `github` MCP server without asking."))
        _, risks, _ = self.scan({"allow": ["mcp__github"]}, {"deny": ["mcp__github"]})
        risk, = risks
        self.assertEqual(risk["configured_evidence"], ["server: github", EVERY])

    # Why: #727
    def test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked(self):
        _, (risk,), _ = self.scan({"allow": ["mcp__github"], "deny": ["mcp__*"], "ask": ["mcp__github__get_*"]})
        self.assertEqual(risk["configured_evidence"],
                         ["server: github", EVERY, "deny rule 1 not checked", "ask rule 1 not checked"])
        self.assertIn("stay-safe didn't check whether rule 1 in `permissions.deny` and rule 1 in `permissions.ask` "
                      "match these tools.", risk["explanation"])

    # Why: #727
    def test_the_coverage_gap_goes_only_when_every_allow_rule_is_read(self):
        report, risks, text = self.scan({"allow": ["mcp__stripe__*", "mcp__github__get_issue", "mcp__github"]})
        self.assertEqual((len(risks), report["inspection_gaps"]), (3, []))
        self.assertNotIn("Not checked: some allow rules", text)
        for other in ("Read", "mcp__*", "mcp__github__get_*", "mcp__git*__get_issue", "mcp__github__get_issue(x)",
                      "mcp__", "mcp__github__", "mcp__a__b__c"):
            with self.subTest(other=other):
                report, risks, text = self.scan({"allow": ["mcp__stripe__*", other]})
                self.assertEqual((len(risks), report["inspection_gaps"]), (1, [GAP]))
                self.assertIn("Not checked: some allow rules", text)

    # Why: #727
    def test_my_story_narrowing_to_read_only_tools_lists_each_tool(self):
        home = agent_home(self.root, claude=json.dumps(
            {"permissions": {"defaultMode": "default", "allow": ["mcp__stripe__*", "mcp__github"]}}))
        before = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=self.root).stdout)
        self.assertEqual([risk["configured_evidence"] for risk in before["risks"] if risk["rule"] == RULE],
                         [["server: stripe", EVERY], ["server: github", EVERY]])
        (self.root / "after").mkdir()
        home = agent_home(self.root / "after", claude=json.dumps(
            {"permissions": {"defaultMode": "default",
                             "allow": ["mcp__stripe__list_charges", "mcp__github__get_issue"]}}))
        after = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=self.root).stdout)
        risks = [risk for risk in after["risks"] if risk["rule"] == RULE]
        self.assertEqual([risk["configured_evidence"] for risk in risks],
                         [["server: stripe", "tool: list_charges"], ["server: github", "tool: get_issue"]])
        self.assertTrue(all("every tool" not in risk["explanation"] for risk in risks))
