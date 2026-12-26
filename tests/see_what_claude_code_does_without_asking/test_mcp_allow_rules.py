import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import without_bold
from tests.support import ConfigCase, agent_home, closing_line, plugin_home, run_home, section, with_claude_finding_titles

RULE = "approved_mcp_tools"
GAP = "settings-1: permissions.allow contains rules for tools outside reader coverage; they were not evaluated."
EVERY = "every tool on this server"
WHY = ("Claude Code can use these tools without asking, and text from a web page or an issue could steer it to "
       "call them.")
OVERRIDDEN = ("Claude Code checks deny and ask rules before allow rules, so this allow rule has no effect while "
              "that rule stays.")
PRIVATE = ("sk-private-server", "ghp_private-tool", "private-marker")


class McpAllowRules(ConfigCase):
    # Why: #1260, #1345
    def test_restoring_the_permission_request_script_restores_the_mcp_grant_note(self):
        home = agent_home(self.root, claude=json.dumps({
            "permissions": {"defaultMode": "default", "allow": ["mcp__github"],
                            "ask": ["mcp__github__delete_repo"]},
            "hooks": {"PermissionRequest": [{"matcher": "mcp__github__.*", "hooks": [
                {"type": "command", "command": "~/grant.sh"},
            ]}]},
        }))
        lead = ("Rule 1 in `permissions.ask` (`mcp__github__delete_repo`) makes Claude Code "
                "ask before some of these tools")
        grant = ", unless a `PermissionRequest` hook grants the permission first. stay-safe found such a hook."
        env = {"USERPROFILE": str(home), "STAY_SAFE_TEST_NO_NETWORK": "1"}
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    (home / "grant.sh").touch()
                markdown = run_home(home, "--agent", "claude", **env)
                report = run_home(home, "--agent", "claude", "--format", "json", **env)
                self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
                self.assertEqual((report.returncode, report.stderr), (0, ""))
                parsed = json.loads(report.stdout)
                self.assertEqual(parsed["inspection_gaps"], [])
                finding, = [risk for risk in parsed["risks"] if risk["rule"] == RULE]
                expected = lead + (grant if present else ".")
                self.assertTrue(finding["explanation"].endswith(f"{expected} {WHY}"), finding)
                self.assertIn(expected + " " + WHY, section(markdown.stdout, "Claude Code findings"))
                evidence = "ask rule 1 (`mcp__github__delete_repo`) asks before some of these tools"
                if present:
                    evidence += " unless a PermissionRequest hook grants it"
                self.assertEqual(finding["configured_evidence"][2:], [evidence])

    def scan(self, permissions, *others):
        files = [self.config(json.dumps({"permissions": {"defaultMode": "default", **permissions}}), "settings.json")]
        files += [self.config(json.dumps({"permissions": other}), f"other-{n}.json") for n, other in enumerate(others)]
        report = inspect(files)
        text = render(report, "markdown")
        return report, [risk for risk in report["risks"] if risk["rule"] == RULE], text

    # Why: #727, #1345
    def test_whole_server_rules_say_every_tool_on_the_server(self):
        report, risks, text = self.scan({"allow": ["mcp__stripe__*", "mcp__github"]})
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual([(risk["entry"], risk["configured_evidence"], risk["incidents"]) for risk in risks], [
            ("settings-1:permissions.allow.1", ["server: stripe", EVERY], ["I7", "I8", "I15"]),
            ("settings-1:permissions.allow.2", ["server: github", EVERY], ["I7", "I8", "I15"]),
        ])
        self.assertEqual([risk["explanation"] for risk in risks], [
            f"This file lets Claude Code use every tool on the `stripe` MCP server without asking. {WHY}",
            f"This file lets Claude Code use every tool on the `github` MCP server without asking. {WHY}",
        ])
        findings = section(with_claude_finding_titles(text), "Claude Code findings")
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

    # Why: #727, #1345
    def test_a_single_tool_rule_names_its_tool(self):
        report, risks, text = self.scan({"allow": ["mcp__github__get_issue"]})
        risk, = risks
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(risk["configured_evidence"], ["server: github", "tool: get_issue"])
        self.assertEqual(risk["explanation"],
                         f"This file lets Claude Code use the `get_issue` tool on the `github` MCP server without asking. {WHY}")
        self.assertIn("*What to do:* If this tool can write or delete data, move rule 1 from `permissions.allow` to "
                      "`permissions.ask`.", section(text, "Claude Code findings"))
        self.assertIn("- Allow rule 1: MCP server `github`, tool `get_issue`", section(text, "Claude Code setup"))

    # Why: #727, #1345
    def test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form(self):
        report, (risk,), _ = self.scan({"allow": ["mcp__reports__v2__*"]})
        self.assertEqual((report["inspection_gaps"], risk["configured_evidence"]),
                         ([], ["server: reports__v2", EVERY]))
        self.assertEqual(risk["explanation"],
                         f"This file lets Claude Code use every tool on the `reports__v2` MCP server without asking. {WHY}")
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

    # Why: #727, #1122
    def test_the_summary_heading_says_connected_tools(self):
        _, _, text = self.scan({"allow": ["mcp__github"]})
        self.assertIn("**Connected tools**\n\n1. [", text)
        self.assertNotIn("**Network access**", text)
        _, _, text = self.scan({"allow": ["mcp__github", "WebFetch"]})
        self.assertIn("**Network access and connected tools**\n\n1. [", text)
        path = self.config(json.dumps({
            "permissions": {"defaultMode": "default", "allow": ["mcp__github"]},
            "sandbox": {"enabled": True, "failIfUnavailable": True,
                        "network": {"allowedDomains": ["private-host.invalid"]}},
        }), "settings.json")
        text = render(inspect([path]), "markdown")
        self.assertIn("**Network access and connected tools**\n\n1. [", text)

    # Why: #727, #1345
    def test_a_name_outside_the_shareable_rule_is_withheld(self):
        allow = ["mcp__sk-private-server__*", "mcp__github__ghp_private-tool", "mcp__sk-private-server__get_issue",
                 "mcp__sk-private-server"]
        report, risks, text = self.scan({"allow": allow, "deny": ["mcp__sk-private-server__private-marker"]})
        self.assertEqual([risk["configured_evidence"][:2] for risk in risks], [
            ["server: name withheld", EVERY], ["server: name withheld", "one tool (name withheld)"],
            ["server: name withheld", "one tool (name withheld)"], ["server: name withheld", EVERY]])
        self.assertEqual(risks[0]["explanation"],
                         "This file lets Claude Code use every tool on an MCP server without asking. "
                         f"stay-safe withheld the server's name. Rule 1 in `permissions.deny` blocks some of these tools. {WHY}")
        self.assertEqual(risks[1]["explanation"],
                         f"This file lets Claude Code use one MCP tool without asking. stay-safe withheld its name. {WHY}")
        for output in (json.dumps(report), text, render(report, "plain"), render(report, "sarif")):
            for private in PRIVATE:
                self.assertNotIn(private, output)
        self.assertIn("- Allow rule 2: MCP server (name withheld), one tool (name withheld)",
                      section(text, "Claude Code setup"))

    # Why: #727, #1345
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
                why = WHY if "some of these tools" in note else OVERRIDDEN
                self.assertEqual(risk["explanation"], f"{lead} {why}")
                self.assertIn(f", {note}", section(text, "Claude Code setup"))
        _, (risk,), text = self.scan({"allow": ["mcp__github"], "deny": ["mcp__github"]})
        findings = section(text, "Claude Code findings")
        self.assertIn("Claude Code checks deny and ask rules before allow rules, so this allow rule has no effect "
                      "while that rule stays.", findings)
        self.assertIn("*What to do:* Leave rule 1 in `permissions.deny` to keep these tools blocked. You can remove "
                      "rule 1 from `permissions.allow` without lifting the block.", findings)
        self.assertNotIn(WHY, findings)

    # Why: #1380
    def test_a_same_file_mcp_allowance_checks_the_ask_rule_it_reaches(self):
        home = agent_home(self.root)
        path = self.config('{"permissions":{"allow":["mcp__github"],"ask":["mcp__github__create_pull_request"]}}')
        run = run_home(home, "--agent", "claude", "--config", str(path), "--format", "markdown")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("stay-safe checked every Claude Code setting it supports", section(run.stdout, "Claude Code not checked"))
        self.assertIn("Rule 1 in `permissions.ask` (`mcp__github__create_pull_request`) makes Claude Code "
                      "ask before some of these tools.", section(run.stdout, "Claude Code findings"))

    # Why: #727, #1345, #1380
    def test_rules_for_another_server_tool_or_file_are_not_named(self):
        report, (risk,), _ = self.scan({"allow": ["mcp__github__get_issue"],
                                        "deny": ["mcp__stripe", "mcp__github__create_issue", "Bash", "Read"],
                                        "ask": ["mcp__githubby__*"]})
        self.assertEqual(risk["configured_evidence"], ["server: github", "tool: get_issue"])
        self.assertEqual(report["inspection_gaps"], ["settings-1: Rule 1 in permissions.ask was not checked.",
                                                    "settings-1: Rules 1 and 2 in permissions.deny were not checked."])
        for prefix in ({"deny": ["mcp__git"]}, {"ask": ["mcp__git__*"]}, {"deny": ["mcp__git__hub"]}):
            with self.subTest(prefix=prefix):
                _, (risk,), _ = self.scan({"allow": ["mcp__github"], **prefix})
                self.assertEqual((risk["configured_evidence"], risk["explanation"]), (
                    ["server: github", EVERY],
                    f"This file lets Claude Code use every tool on the `github` MCP server without asking. {WHY}"))
        report, risks, _ = self.scan({"allow": ["mcp__github"]}, {"deny": ["mcp__github"]})
        risk, = risks
        self.assertEqual(risk["configured_evidence"], ["server: github", EVERY])
        self.assertEqual(report["inspection_gaps"], ["settings-2: Rule 1 in permissions.deny was not checked."])

    # Why: #727, #1380
    def test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked(self):
        permissions = {"allow": ["mcp__github"], "deny": ["mcp__*"], "ask": ["mcp__github__get_*"]}
        report, (risk,), text = self.scan(permissions)
        self.assertEqual(risk["configured_evidence"],
                         ["server: github", EVERY, "deny rule 1 not checked", "ask rule 1 not checked"])
        self.assertIn("stay-safe didn't check whether rule 1 in `permissions.deny` and rule 1 in `permissions.ask` "
                      "match these tools.", risk["explanation"])
        messages = [f"Rule 1 in permissions.{key} was not checked." for key in ("ask", "deny")]
        self.assertEqual(report["inspection_gaps"], [f"settings-1: {message}" for message in messages])
        for message in messages:
            self.assertIn(message, section(text, "Claude Code not checked"))
        home = agent_home(self.root)
        run = run_home(home, "--agent", "claude", "--config", str(self.root / "settings.json"))
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))

    # Why: #727, #1502
    def test_the_coverage_gap_goes_only_when_every_allow_rule_is_read(self):
        report, risks, text = self.scan({"allow": ["mcp__stripe__*", "mcp__github__get_issue", "mcp__github"]})
        self.assertEqual((len(risks), report["inspection_gaps"]), (3, []))
        self.assertNotIn("Not checked: some allow rules", text)
        for other in ("Read", "mcp__*", "mcp__github__get_*", "mcp__git*__get_issue", "mcp__github__get_issue(x)",
                      "mcp__", "mcp__github__", "mcp__a__b__c"):
            with self.subTest(other=other):
                report, risks, text = self.scan({"allow": ["mcp__stripe__*", other]})
                if other == "Read":
                    gap = "Rule 2 in permissions.allow was not checked (Read)."
                    self.assertEqual((len(risks), report["inspection_gaps"]), (1, ["settings-1: " + gap]))
                    self.assertIn("**Not checked:** " + gap, text)
                else:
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

    # Why: #1345
    def test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first(self):
        hook = {"PermissionRequest": [{"matcher": "*", "hooks": [{"type": "command", "command": "private-marker"}]}]}
        unless = ", unless a `PermissionRequest` hook grants the permission first."
        found = " stay-safe found such a hook."
        local = " `.claude/settings.local.json`, which stay-safe didn't read, can add one."
        all_lead = ("Rule 1 in `permissions.ask` (`mcp__github__*`) makes Claude Code ask before the MCP tools that allow "
                    "rule 1 covers")
        some_lead = ("This file lets Claude Code use every tool on the `github` MCP server without asking. Rule 1 in "
                     "`permissions.ask` (`mcp__github__create_issue`) makes Claude Code ask before some of these tools")
        all_note = "ask rule 1 (`mcp__github__*`) asks first"
        some_note = "ask rule 1 (`mcp__github__create_issue`) asks before some of these tools"
        granted = " unless a PermissionRequest hook grants it"
        for ask, allow, lead, note in ((["mcp__github__*"], "mcp__github__get_issue", all_lead, all_note),
                                       (["mcp__github__create_issue"], "mcp__github", some_lead, some_note)):
            with self.subTest(ask=ask, hook="same file"):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [allow], "ask": ask},
                                               "hooks": hook}), "settings.json")
                report = inspect([path])
                risk, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(risk["explanation"], f"{lead}{unless}{found} " + (OVERRIDDEN if note == all_note else WHY))
                self.assertEqual(risk["configured_evidence"][2:], [note + granted])
                text = render(report, "markdown")
                self.assertIn(without_bold(lead + unless + found), without_bold(section(with_claude_finding_titles(text), "Claude Code findings")))
                self.assertIn(f", {note}{granted}", section(text, "Claude Code setup"))
            for name, other, folder_files, sentence in (
                    ("project hook", {"hooks": hook}, {}, unless + found),
                    ("unread local settings", {}, {"settings.local.json": {}}, unless + local),
                    ("hook and unread local settings", {"hooks": hook}, {"settings.local.json": {}},
                     unless + found + local),
                    ("hook turned off", {"hooks": hook, "disableAllHooks": True}, {}, "."),
                    ("no hook", {}, {}, ".")):
                with self.subTest(ask=ask, name=name):
                    self.setUp()
                    home = agent_home(self.root, claude=json.dumps(
                        {"permissions": {"defaultMode": "default", "allow": [allow], "ask": ask}}))
                    folder = self.root / "work"
                    (folder / ".claude").mkdir(parents=True)
                    (folder / ".claude" / "settings.json").write_text(json.dumps(other), encoding="utf-8")
                    for file, content in folder_files.items():
                        (folder / ".claude" / file).write_text(json.dumps(content), encoding="utf-8")
                    data = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=folder).stdout)
                    risk, = [risk for risk in data["risks"] if risk["rule"] == RULE]
                    self.assertEqual(risk["explanation"], f"{lead}{sentence} " + (OVERRIDDEN if note == all_note else WHY))
                    self.assertEqual(risk["configured_evidence"][2:], [note + (granted if sentence != "." else "")])
        with self.subTest(name="hook in another selected file"):
            first = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": ["mcp__github__get_issue"],
                                                            "ask": ["mcp__github__*"]}}), "first.json")
            second = self.config(json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hook}), "second.json")
            risk, = [risk for risk in inspect([first, second])["risks"] if risk["rule"] == RULE]
            self.assertEqual(risk["explanation"], f"{all_lead}. {OVERRIDDEN}")
            self.assertEqual(risk["configured_evidence"][2:], [all_note])
        with self.subTest(name="deny rule beside a hook"):
            path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": ["mcp__github__*"],
                                                           "deny": ["mcp__github"]}, "hooks": hook}), "deny.json")
            risk, = [risk for risk in inspect([path])["risks"] if risk["rule"] == RULE]
            self.assertEqual(risk["explanation"],
                             f"Rule 1 in `permissions.deny` (`mcp__github`) blocks the MCP tools that allow rule 1 covers. {OVERRIDDEN}")

    # Why: #1345
    def test_a_permission_request_hook_counts_only_when_its_matcher_can_match_an_mcp_tool(self):
        qualified = ("Rule 1 in `permissions.ask` (`mcp__github__*`) makes Claude Code ask before the MCP tools that "
                     "allow rule 1 covers, unless a `PermissionRequest` hook grants the permission first. stay-safe "
                     "found such a hook.")
        plain = ("Rule 1 in `permissions.ask` (`mcp__github__*`) makes Claude Code ask before the MCP tools that allow "
                 "rule 1 covers.")
        note = "ask rule 1 (`mcp__github__*`) asks first"
        for matcher, sentence, evidence in (("Bash", plain, note), ("Bash|Edit", plain, note),
                                            ("Bash, Edit", plain, note),
                                            ("*", qualified, note + " unless a PermissionRequest hook grants it"),
                                            ("", qualified, note + " unless a PermissionRequest hook grants it"),
                                            ("mcp__.*", qualified, note + " unless a PermissionRequest hook grants it"),
                                            ("mcp__github__get_issue", qualified,
                                             note + " unless a PermissionRequest hook grants it"),
                                            (None, qualified, note + " unless a PermissionRequest hook grants it")):
            with self.subTest(matcher=matcher):
                group = {"hooks": [{"type": "command", "command": "private-marker"}]}
                if matcher is not None:
                    group["matcher"] = matcher
                path = self.config(json.dumps({
                    "permissions": {"defaultMode": "default", "allow": ["mcp__github__get_issue"],
                                    "ask": ["mcp__github__*"]},
                    "hooks": {"PermissionRequest": [group]}}), f"settings-{len(str(matcher))}.json")
                report = inspect([path])
                risk, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(risk["explanation"], f"{sentence} {OVERRIDDEN}")
                self.assertEqual(risk["configured_evidence"][2:], [evidence])
                self.assertIn(f"- Allow rule 1: MCP server `github`, tool `get_issue`, {evidence}",
                              section(render(report, "markdown"), "Claude Code setup"))

    # Why: #905, #903
    def test_tool_warnings_keep_server_state_even_when_names_are_withheld(self):
        self.require_no_system_folder()
        rules = ["mcp__off", "mcp__local__*", "mcp__sk-private-server__write", "mcp__rejected",
                 "mcp__on__ghp_private-tool", "mcp__sk-private-active", "mcp__unknown", "mcp__computer-use"]
        settings = {"permissions": {"defaultMode": "default", "allow": rules}, "disabledMcpjsonServers": ["rejected"]}
        home = agent_home(self.root, claude=json.dumps(settings))
        folder = self.root / "work"
        folder.mkdir()
        server = {"type": "http", "url": "https://seed.example"}
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {"rejected": server}}), encoding="utf-8")
        servers = dict.fromkeys(("off", "sk-private-server", "on", "sk-private-active", "computer-use"), server)
        for enabled, builtin in (([], "turned off"), (["computer-use"], ""), ("invalid", "state unknown")):
            with self.subTest(enabled=enabled):
                project = {"mcpServers": {"local": server}, "enabledMcpServers": enabled,
                           "disabledMcpServers": ["off", "local", "sk-private-server", "unknown"]}
                data = {"mcpServers": servers, "projects": {str(folder.resolve()): project}}
                (home / ".claude.json").write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                for secret in (*PRIVATE, "sk-private-active"):
                    self.assertNotIn(secret, run.stdout)
                ids = [f"settings-1:permissions.allow.{number}" for number in range(1, len(rules) + 1)]
                self.assertEqual([e["id"] for e in report["catalog"] if e["kind"] == "allow rule"], ids)
                risks = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual([risk["entry"] for risk in risks], ids)
                states = ["turned off for this project"] * 3 + ["disabledMcpjsonServers", "", "", "state unknown", builtin]
                for risk, state in zip(risks, states):
                    if state:
                        self.assertIn(state, risk.get("state_note", ""))
                    else:
                        self.assertNotIn("state_note", risk)
        selected = run_home(home, "--agent", "claude", "--config", str(home / ".claude/settings.json"),
                            "--format", "json", cwd=folder)
        self.assertEqual([r["entry"] for r in json.loads(selected.stdout)["risks"] if r["rule"] == RULE], ids)

    # Why: #905
    def test_switches_match_configured_names_and_allowances_match_tool_names(self):
        self.require_no_system_folder()
        rules = ["mcp__my_server__*", "mcp__plugin_convex_db__query", "mcp__sk-private_tool", "mcp__unknown"]
        home = plugin_home(self.root, {"permissions": {"defaultMode": "default", "allow": rules}}, {})
        install = home / ".claude/plugins/cache/seed-market/convex/1.0.0"
        (install / ".mcp.json").write_text(json.dumps({"db": {"command": "node"}}), encoding="utf-8")
        folder = self.root / "work"
        folder.mkdir()
        for collision, disabled, off in (
                (False, [], []),
                (False, ["my.server", "plugin:convex:db", "sk-private tool"], [1, 2, 3]),
                (False, ["my_server", "plugin_convex_db", "sk-private_tool"], []),
                (True, [], []),
                (True, ["my_server"], []),
                (True, ["my_server", "my.server"], [1])):
            with self.subTest(collision=collision, disabled=disabled):
                servers = {"my.server": {"command": "node"}, "sk-private tool": {"command": "node"}}
                if collision:
                    servers["my_server"] = {"command": "npx"}
                data = {"mcpServers": servers, "projects": {str(folder.resolve()): {"disabledMcpServers": disabled}}}
                (home / ".claude.json").write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                self.assertNotIn("sk-private", run.stdout)
                warnings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual([risk["entry"] for risk in warnings],
                                 [f"settings-1:permissions.allow.{n}" for n in range(1, 5)])
                self.assertEqual([n for n, risk in enumerate(warnings, 1)
                                  if "turned off for this project" in risk.get("state_note", "")], off)
                self.assertIn("state unknown", warnings[3].get("state_note", ""))
                programs = [risk["entry"] for risk in report["risks"] if risk["rule"] == "configured_program"]
                self.assertEqual("user-mcp:mcpServers.my.server" in programs, "my.server" not in disabled)
                self.assertEqual("plugin-1-mcp:mcpServers.db" in programs, "plugin:convex:db" not in disabled)

    # Why: #905
    def test_disabling_a_server_keeps_the_ask_rules_hook_exception_in_setup(self):
        self.require_no_system_folder()
        user = {"permissions": {"defaultMode": "default", "allow": ["mcp__jobs__create"], "ask": ["mcp__jobs"]}}
        for case, matcher in (("matching", "*"), ("unrelated", "Bash"), ("unread", None)):
            root = self.root / case
            root.mkdir()
            home = agent_home(root, claude=json.dumps(user))
            folder = root / "project"
            settings = folder / ".claude"
            settings.mkdir(parents=True)
            if matcher is None:
                (settings / "settings.local.json").write_text("{}", encoding="utf-8")
            else:
                group = {"matcher": matcher, "hooks": [{"type": "command", "command": "private-marker"}]}
                data = {"hooks": {"PermissionRequest": [group]}}
                (settings / "settings.json").write_text(json.dumps(data), encoding="utf-8")
            note = "ask rule 1 (`mcp__jobs`) asks first"
            if matcher != "Bash":
                note += " unless a PermissionRequest hook grants it"
            for disabled in ([], ["jobs"]):
                account = {"mcpServers": {"jobs": {"command": "npx"}},
                           "projects": {str(folder.resolve()): {"disabledMcpServers": disabled}}}
                (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
                for kind in ("json", "markdown"):
                    with self.subTest(case=case, disabled=disabled, kind=kind):
                        run = run_home(home, "--agent", "claude", "--format", kind, cwd=folder)
                        self.assertNotIn("private-marker", run.stdout)
                        if kind == "json":
                            report = json.loads(run.stdout)
                            risk, = [r for r in report["risks"] if r["rule"] == RULE]
                            self.assertEqual("turned off for this project" in risk.get("state_note", ""), bool(disabled))
                            self.assertEqual(risk["configured_evidence"], ["server: jobs", "tool: create", note])
                            rule, = [e for e in report["catalog"] if e["kind"] == "allow rule"]
                            self.assertEqual(rule["observations"], ["server: jobs", "tool: create", note])
                        else:
                            self.assertIn(RULE, run.stdout)
                            findings = section(run.stdout, "Claude Code findings")
                            self.assertEqual("turned off for this project" in findings, bool(disabled))
                            setup = section(run.stdout, "Claude Code setup")
                            self.assertIn(f"- Allow rule 1: MCP server `jobs`, tool `create`, {note}", setup.splitlines())

    # Why: #905
    def test_an_unread_project_or_parent_file_keeps_the_allowance_warning_for_a_disabled_user_server(self):
        self.require_no_system_folder()
        settings = {"permissions": {"defaultMode": "default", "allow": ["mcp__off__*"]}}
        home = agent_home(self.root, claude=json.dumps(settings))
        for location in ("project", "parent"):
            for case, content, possible in (
                    ("absent", None, False), ("empty", '{"mcpServers":{}}', False), ("unread", "{", True),
                    ("bad-list", '{"mcpServers":[]}', True),
                    ("unknown-type", '{"mcpServers":{"off":{"type":"custom"}}}', True),
                    ("active", '{"mcpServers":{"off":{"command":"node"}}}', True),
                    ("unrelated", '{"mcpServers":{"other":{"command":5}}}', False)):
                with self.subTest(location=location, case=case):
                    folder = self.root / location / case / "project"
                    folder.mkdir(parents=True)
                    account = {"mcpServers": {"off": {"command": "npx"}},
                               "projects": {str(folder.resolve()): {"disabledMcpServers": ["off"]}}}
                    (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
                    path = (folder if location == "project" else folder.parent) / ".mcp.json"
                    if content:
                        path.write_text(content, encoding="utf-8")
                    run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                    report = json.loads(run.stdout)
                    incomplete = case in ("unread", "bad-list", "unknown-type", "unrelated")
                    self.assertEqual(run.returncode, 2 if incomplete else 0)
                    if incomplete:
                        self.assertTrue(any(gap.startswith("mcp-1: ") for gap in report["inspection_gaps"]))
                    entry, = [e for e in report["catalog"] if e["id"] == "user-mcp:mcpServers.off"]
                    self.assertIn("disabled for this project", " ".join(entry["observations"]))
                    self.assertNotIn(entry["id"], [r["entry"] for r in report["risks"]])
                    warning, = [r for r in report["risks"] if r["rule"] == RULE]
                    self.assertEqual(warning["entry"], "settings-1:permissions.allow.1")
                    if case == "active":
                        self.assertNotIn("state_note", warning)
                        self.assertIn("mcp-1:mcpServers.off", [risk["entry"] for risk in report["risks"]])
                    elif possible:
                        self.assertIn("state unknown", warning.get("state_note", ""))
                        self.assertIn(".mcp.json", warning["state_note"])
                    else:
                        self.assertIn("turned off for this project", warning.get("state_note", ""))

    # Why: #905
    def test_an_unread_account_can_supply_a_server_rejected_only_in_the_project_file(self):
        self.require_no_system_folder()
        user = {"permissions": {"defaultMode": "default", "allow": ["mcp__off__*"]}, "disabledMcpjsonServers": ["off"]}
        home = agent_home(self.root, claude=json.dumps(user))
        folder = self.root / "project"
        folder.mkdir()
        (folder / ".mcp.json").write_text('{"mcpServers":{"off":{"command":"node"}}}', encoding="utf-8")
        for content, possible in ((None, False), ("{}", False), ("{", True), ('{"mcpServers":[]}', True),
                                 ('{"projects":[]}', True), ('{"mcpServers":{"off":{"command":"npx"}}}', True)):
            with self.subTest(content=content):
                if content:
                    (home / ".claude.json").write_text(content, encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                warning, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                if content and "npx" in content:
                    self.assertNotIn("state_note", warning)
                elif possible:
                    self.assertIn("state unknown", warning.get("state_note", ""))
                    self.assertIn(".claude.json", warning["state_note"])
                else:
                    self.assertIn("disabledMcpjsonServers", warning.get("state_note", ""))
                self.assertNotIn("mcp-1:mcpServers.off", [r["entry"] for r in report["risks"]])

    # Why: #905
    def test_an_unread_plugin_can_supply_only_its_own_scoped_tools(self):
        self.require_no_system_folder()
        names = ["plugin_convex_db", "plugin_other_db", "off"]
        user = {"permissions": {"defaultMode": "default", "allow": [f"mcp__{name}__*" for name in names]},
                "disabledMcpjsonServers": names}
        home = plugin_home(self.root, user, {})
        folder = self.root / "project"
        folder.mkdir()
        servers = dict.fromkeys(names, {"command": "node"})
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        path = home / ".claude/plugins/cache/seed-market/convex/1.0.0/.mcp.json"
        for content in (None, "{}", "{", '{"db":{"command":"node"}}'):
            with self.subTest(content=content):
                if content:
                    path.write_text(content, encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                warnings = [r for r in report["risks"] if r["rule"] == RULE]
                self.assertEqual([r["entry"] for r in warnings],
                                 [f"settings-1:permissions.allow.{n}" for n in range(1, 4)])
                for n, warning in enumerate(warnings):
                    if n == 0 and content == "{":
                        self.assertIn("state unknown", warning.get("state_note", ""))
                        self.assertIn("plugin", warning["state_note"])
                    elif n == 0 and content and "node" in content:
                        self.assertNotIn("state_note", warning)
                    else:
                        self.assertIn("disabledMcpjsonServers", warning.get("state_note", ""))

    # Why: #905
    def test_a_missing_home_or_an_unknown_matching_switch_keeps_an_uncertain_allowance_warning(self):
        self.require_no_system_folder()
        folder = self.root / "work"
        (folder / ".claude").mkdir(parents=True)
        settings = {"permissions": {"defaultMode": "default", "allow": ["mcp__vault__*"]},
                    "disabledMcpjsonServers": ["vault"]}
        (folder / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        servers = {"mcpServers": {"vault": {"command": "node"}}}
        (folder / ".mcp.json").write_text(json.dumps(servers), encoding="utf-8")
        home = agent_home(self.root, claude="{}")
        for case, expected in (("no-home", "home"), ("absent", "disabledMcpjsonServers"),
                               ("malformed", ".claude.json"), ("active", ""),
                               ("vault", "enabledMcpServers"), ("other", "disabledMcpjsonServers"),
                               ("empty", "disabledMcpjsonServers"), ("no-project", "enabledMcpServers")):
            with self.subTest(case=case):
                if case == "no-project":
                    (folder / ".mcp.json").unlink()
                if case not in ("no-home", "absent"):
                    switch = [] if case == "empty" else ["other" if case == "other" else "vault"]
                    account = {"projects": {str(folder.resolve()): {"enabledMcpServers": switch}}}
                    text = "{" if case == "malformed" else json.dumps(servers if case == "active" else account)
                    (home / ".claude.json").write_text(text, encoding="utf-8")
                run = run_home("" if case == "no-home" else home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                risk, = [r for r in report["risks"] if r["rule"] == RULE]
                self.assertEqual(risk["configured_evidence"], ["server: vault", EVERY])
                self.assertNotIn("mcp-1:mcpServers.vault", [r["entry"] for r in report["risks"]])
                note = risk.get("state_note", "")
                self.assertIn(expected, note)
                unknown = case in ("no-home", "malformed", "vault", "no-project")
                self.assertEqual("state unknown" in note, unknown)
                self.assertEqual(bool(note), case != "active")
                if unknown:
                    self.assertEqual(run.returncode, 2)
                    self.assertTrue(report["inspection_gaps"])

    # Why: #905
    def test_short_allowance_keeps_its_warning_and_its_own_servers_state(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["mcp__audit__*"]}}')
        folder = self.root / "work"
        folder.mkdir()
        for off in (["audit"], [], ["audit", "audit__v2"]):
            with self.subTest(off=off):
                account = {"mcpServers": {"audit": {"command": "node"}, "audit__v2": {"command": "node"}},
                           "projects": {str(folder.resolve()): {"disabledMcpServers": off}}}
                (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                report = json.loads(run.stdout)
                risk, = [r for r in report["risks"] if r["rule"] == RULE]
                self.assertEqual(risk["configured_evidence"], ["server: audit", EVERY])
                self.assertEqual("turned off for this project" in risk.get("state_note", ""), "audit" in off)
                self.assertEqual("user-mcp:mcpServers.audit__v2" in [r["entry"] for r in report["risks"]],
                                 "audit__v2" not in off)

    # Why: #905
    def test_disabled_tool_warning_and_header_gap_carry_the_same_note_in_five_formats(self):
        path = self.config('{"permissions":{"defaultMode":"default","allow":["mcp__jobs"]}}', "settings.json")
        account = self.config(json.dumps({"mcpServers": {"jobs": {"type": "http", "headersHelper": "private-marker"}},
                                          "projects": {"work": {"disabledMcpServers": ["jobs"]}}}), ".claude.json")
        files = {"settings-1": "~/.claude/settings.json"}
        report = inspect([path], discovered=True, scopes=["user"], discovered_files=files,
                         account_file=(account, "~/.claude.json", "work"))
        warning, = [r for r in report["risks"] if r["rule"] == RULE]
        gap, = [g for g in report["inspection_gaps"] if "headersHelper" in g]
        note = warning.get("state_note", "")
        self.assertIn("turned off for this project", note)
        self.assertEqual(report["gap_notes"][gap], note)
        self.assertEqual(warning["incidents"], ["I7", "I8", "I15"])
        for kind in ("json", "markdown", "plain", "html", "sarif"):
            with self.subTest(kind=kind):
                text = render(report, kind, files)
                self.assertNotIn("private-marker", text)
                self.assertIn("headersHelper", text)
                self.assertGreaterEqual(text.count(note), 2)
                if kind == "sarif":
                    run, = json.loads(text)["runs"]
                    result, = [r for r in run["results"] if r["ruleId"] == RULE]
                    self.assertIn(note, result["message"]["text"])
                    notices = run["invocations"][0]["toolExecutionNotifications"]
                    self.assertTrue(any(note in n["message"]["text"] and gap in n["message"]["text"] for n in notices))
