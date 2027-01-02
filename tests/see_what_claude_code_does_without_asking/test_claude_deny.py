import json

from tests.support import without_bold, SUBAGENT_LAUNCH
from tests.support import ConfigCase, ReportRuns, agent_home, items, run_home, section, with_claude_finding_titles

BROAD = "Any Bash command can run without asking when allow rule 1 applies."
SHARE = "A hijacked agent could reach other people through your account."
ALLOW_REASON = ("A web page could get Claude to share your project files. "
                "With `Bash(*)`, your settings allow commands. Blanket rules make every Bash command "
                "eligible to run without asking outside auto mode.")
BLANKET_PATH = (" Together, your settings allow installing arbitrary packages, running scripts and sharing via "
                "`git push`, `gh pr merge`, `npm publish`, `pnpm publish`, `yarn publish`, `twine upload` without asking "
                "outside auto mode. Outside text could get Claude to run code. "
                "When this approval applies, Claude Code may skip its prompt for a Keychain read with "
                "`security`. macOS controls access to the item. Stay Safe didn't check its prompts. "
                "See the reported incident credentials-bf682e.")
BLOCK_REASON = ("Claude Code checks deny rules before allow rules, so this allow rule has no effect while "
                "rule 1 of `permissions.deny` in this file stays.")
BYPASS_CONDITION = " This file selects bypassPermissions."
BYPASS_WHY = (" When bypassPermissions applies, Bash commands that can run do so without asking you, "
              "so injected or mistaken instructions could make Claude Code run code you didn't want.")
DENY_GAP = "settings-1: Rule 1 in permissions.deny was not checked."
PRIVATE = "private-synthetic-tool"


class ClaudeDenyTests(ConfigCase, ReportRuns):
    def scan(self, permissions, code=0, sandbox=None):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", **permissions},
                                       "sandbox": sandbox or {"enabled": False}}), "settings.json")
        args = ("--agent", "claude", "--config", str(path))
        data = self.run_cli(*args, "--format", "json")
        markdown = self.run_cli(*args, "--format", "markdown")
        for run in (data, markdown):
            self.assertEqual(run.returncode, code)
            self.assertEqual(bool(run.stderr), bool(code))
        for output in (data.stdout, markdown.stdout):
            self.assertNotIn(PRIVATE, output)
        report = json.loads(data.stdout)
        return report, [risk["explanation"] for risk in report["risks"]], markdown.stdout

    # Why: #1513
    def test_an_approval_beside_narrower_denies_says_to_check_the_overlap(self):
        for deny, rules in ((["Bash(rm *)"], "rule 1"), (["Bash(rm *)", "Bash(git push *)"], "rules 1 and 2")):
            with self.subTest(deny=deny):
                report, _, markdown = self.scan({"allow": [f"Bash({PRIVATE} *)"], "deny": deny})
                risk, = (risk for risk in report["risks"] if risk["rule"] == "saved_approval")
                advice = (f"Before relying on this allowance, check whether its pattern overlaps {rules} in "
                          "`permissions.deny`. A matching deny takes precedence.")
                self.assertTrue(risk["advice"].startswith(advice), risk["advice"])
                self.assertIn(advice, markdown)

    # Why: #387, #1345
    def test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block(self):
        for deny in ("Bash", "Bash(*)"):
            for allow, setup in (("Bash", "`Bash`, every command"), ("Bash(*)", "`Bash`, every command"),
                                 (f"Bash({PRIVATE} *)", "`Bash`")):
                with self.subTest(deny=deny, allow=allow):
                    report, leads, md = self.scan({"allow": ["WebFetch(domain:example.com)", allow],
                                                   "deny": [deny]})
                    self.assertEqual(report["inspection_gaps"], [])
                    self.assertEqual(leads, ["This file has a WebFetch allow rule for matching domains. "
                                             "Injected instructions could send your private data out in a request.",
                                             BLOCK_REASON])
                    details = section(with_claude_finding_titles(md), "Claude Code findings")
                    self.assertIn( "**A deny rule blocks all Bash commands, including allow rule 2.** Claude Code checks deny rules "
                                  "before allow rules, so this allow rule has no effect while rule 1 of "
                                  "`permissions.deny` in this file stays.", details)
                    self.assertIn(f"*What to do:* Leave `{deny}` in `permissions.deny` to keep it blocked. You can "
                                  "remove rule 2 from `permissions.allow` without lifting the block.", details)
                    setup_lines = section(md, "Claude Code setup").splitlines()
                    file_header = "**Settings file `settings-1`, the file you passed with `--config`**"
                    self.assertIn(file_header, setup_lines)
                    self.assertEqual([line for line in setup_lines[setup_lines.index(file_header) + 1:]
                                      if not line.startswith("- `crossSessionInbound`:")], [
                        "- Permission mode: `default` (asks before most actions)",
                        "- Deny rule 1: `Bash`, blocks Claude Code from using Bash",
                        "- Allow rule 1: `WebFetch`, some addresses (left out)",
                        f"- Allow rule 2: {setup}, blocked by deny rule 1 (`{deny}`)",
                        "- Sandbox: off",
                        "- " + SUBAGENT_LAUNCH,
                    ])

    # Why: #387
    def test_a_whole_bash_deny_takes_precedence_over_sandbox_approval_advice(self):
        report, _, md = self.scan({"allow": ["Bash"], "deny": ["Bash"]},
                                  sandbox={"enabled": True, "autoAllowBashIfSandboxed": True})
        advice = report["risks"][0].get("advice", "")
        self.assertIn("Leave `Bash` in `permissions.deny`", advice)
        self.assertIn("without lifting the block", advice)
        self.assertIn(f"*What to do:* {advice}", section(md, "Claude Code findings"))

    # Why: #387
    def test_removing_the_allowance_keeps_the_block_without_a_gap(self):
        report, leads, md = self.scan({"deny": ["Bash"]})
        self.assertEqual((report["inspection_gaps"], leads), ([], []))
        self.assertNotIn("Review this part of your setup yourself.", md)
        self.assertIn("\n- Deny rule 1: `Bash`, blocks Claude Code from using Bash\n", md)

    # Why: #387, #1345
    def test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers(self):
        for deny, note in (
                ([f"Bash({PRIVATE} status)"],
                 "Rule 1 in permissions.deny blocks matching Bash commands, and this allow rule still covers the "
                 "others. Its matches were not checked."),
                (["WebFetch", f"Bash({PRIVATE} status)", f"Bash({PRIVATE} push)"],
                 "Rules 2 and 3 in permissions.deny block matching Bash commands, and this allow rule still covers "
                 "the others. Their matches were not checked.")):
            with self.subTest(deny=deny):
                report, leads, md = self.scan({"allow": ["Bash(*)"], "deny": deny}, code=2)
                expected_gap = (DENY_GAP if len(deny) == 1 else
                                "settings-1: Rules 2 and 3 in permissions.deny were not checked.")
                self.assertEqual(report["inspection_gaps"], [expected_gap])
                self.assertEqual(leads, [f"{ALLOW_REASON}{BLANKET_PATH} {note}"])
                self.assertIn(f"1. [{SHARE}](#claude-code-finding-1)", md)
                self.assertIn(f"### Claude Code finding 1\n\n**{SHARE}**", md)
                self.assertIn(note, section(md, "Claude Code findings"))
                self.assertIn("every Bash command eligible to run without asking outside auto mode", md)
                self.assertIn("allow only the commands you run often", md)

    # Why: #387, #1345, #1506
    def test_scoped_rules_do_not_promise_that_other_calls_are_allowed(self):
        for rule in ("Bash(git status)", "WebFetch(domain:example.test)"):
            with self.subTest(rule=rule):
                report, (lead,), md = self.scan({"allow": [rule], "deny": [rule]}, code=2)
                self.assertEqual(report["inspection_gaps"], [DENY_GAP])
                self.assertIn("Rule 1 in permissions.deny", lead)
                self.assertIn("matches were not checked", lead)
                self.assertNotIn("still covers the others", lead)
                expected = ("Bash can skip prompts for a narrower set of `git` commands when allow rule 1 applies. "
                            + lead) if rule.startswith("Bash") else lead
                self.assertIn(without_bold(expected), without_bold(section(with_claude_finding_titles(md), "Claude Code findings")))

    # Why: #387
    def test_a_tool_wide_webfetch_deny_preserves_the_wildcard_sandbox_warning(self):
        _, (lead,), md = self.scan({"allow": ["WebFetch(domain:*)"], "deny": ["WebFetch"]})
        self.assertTrue(lead.startswith("This file blocks Claude Code from using WebFetch."))
        self.assertRegex(lead, r"From v2\.1\.186 it (?:also )?adds every host to the sandbox network allowlist\.")
        details = section(with_claude_finding_titles(md), "Claude Code findings")
        self.assertIn(without_bold(lead), without_bold(details))
        self.assertNotIn("has no effect", details)
        self.assertIn("without lifting the block", details)

    # Why: #387, #1345
    def test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged(self):
        report, leads, md = self.scan({"allow": ["Bash(*)"], "deny": ["WebFetch"]})
        self.assertEqual((report["inspection_gaps"], leads), ([], [ALLOW_REASON + BLANKET_PATH]))
        self.assertIn("\n- Deny rule 1: `WebFetch`, blocks Claude Code from using WebFetch\n"
                      "- Allow rule 1: `Bash`, every command\n", md)

        report, leads, _ = self.scan({"allow": ["Bash(*)"], "deny": [f"Read({PRIVATE})"]}, code=2)
        self.assertEqual((report["inspection_gaps"], leads), ([DENY_GAP], [ALLOW_REASON + BLANKET_PATH]))

        report, leads, md = self.scan({"allow": ["Bash(*)", "WebFetch"], "deny": ["WebFetch"]})
        self.assertEqual((report["inspection_gaps"], leads),
                         ([], [ALLOW_REASON + BLANKET_PATH, "This file blocks Claude Code from using WebFetch. Claude Code checks deny "
                                            "rules before allow rules, so this allow rule cannot permit WebFetch calls "
                                            "while rule 1 of `permissions.deny` stays."]))
        self.assertIn("*What to do:* Leave `WebFetch` in `permissions.deny` to keep it blocked. You can remove "
                      "rule 2 from `permissions.allow` without lifting the block.", md)

    # Why: #387, #1345
    def test_a_possible_credential_stays_named_when_bash_is_blocked(self):
        report, leads, md = self.scan({"allow": [f"Bash(mysql -p{PRIVATE})"], "deny": ["Bash"]})
        self.assertEqual((report["inspection_gaps"], leads), ([], [
            "Rule 1 in permissions.allow may contain a credential. Anyone who can read the file could copy the stored value. "
            "The Bash deny is rule 1 in `permissions.deny` in this file."]))
        self.assertIn("blocks all Bash commands", report["risks"][0]["title"])

    # Why: #387, #1345
    def test_a_same_file_ask_does_not_offer_approval_for_blocked_bash(self):
        rules = {"allow": ["Bash"], "ask": ["Bash"]}
        report, (lead,), md = self.scan({**rules, "deny": ["Bash"]})
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(lead, BLOCK_REASON)
        details = without_bold(section(with_claude_finding_titles(md), "Claude Code findings"))
        self.assertIn("A deny rule blocks all Bash commands, including allow rule 1. " + lead, details)
        report, leads, md = self.scan({**rules, "deny": []})
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(leads, [])
        self.assertNotIn(BROAD, md)

    # Why: #387, #1345
    def test_a_whole_bash_deny_keeps_the_literal_colon_explanation_and_pattern_edit(self):
        report, (lead,), md = self.scan({"allow": ["Bash(git:* fetch)"], "deny": ["Bash"]})
        self.assertIn("blocks all Bash commands", report["risks"][0]["title"])
        self.assertIn("reads a `:*`", lead)
        self.assertIn("as text", lead)
        expected = "A deny rule blocks all Bash commands, including allow rule 1. " + lead
        self.assertIn(expected, without_bold(section(with_claude_finding_titles(md), "Claude Code findings")))
        advice = report["risks"][0]["advice"]
        self.assertIn("replace that `:*` with a space and `*`", advice)
        self.assertIn("without lifting the block", advice)
        self.assertNotIn("can still allow matching commands", advice)
        self.assertIn(f"*What to do:* {advice}", md)

    # Why: #387
    def test_only_recognized_webfetch_deny_specifiers_are_called_blocks(self):
        unknown = f"WebFetch(unknown:{PRIVATE})"
        known = "WebFetch(domain:example.test)"
        for deny in ([unknown], [known], [unknown, known]):
            with self.subTest(deny=deny):
                report, (lead,), md = self.scan({"allow": ["WebFetch"], "deny": deny}, code=2)
                self.assertIn(without_bold(lead), without_bold(section(with_claude_finding_titles(md), "Claude Code findings")))
                if unknown in deny:
                    self.assertTrue(any("rule 1 in permissions.deny" in gap.lower() and "unsupported WebFetch" in gap
                                        for gap in report["inspection_gaps"]))
                    self.assertNotIn("Rule 1 in permissions.deny blocks", lead)
                    self.assertNotIn("Rules 1 and 2 in permissions.deny block", lead)
                if known in deny:
                    self.assertIn(f"Rule {deny.index(known) + 1} in permissions.deny blocks matching web fetches", lead)
                    self.assertIn("matches were not checked", lead)
                else:
                    self.assertNotIn("blocks matching web fetches", lead)

    # Why: #387, #1345
    def test_empty_or_padded_bash_denies_leave_command_coverage_unchecked(self):
        for rule in ("Bash()", "Bash( * )"):
            for allow, extra in ((rule, []), ("Bash(*)", ["Bash(git status)"])):
                with self.subTest(allow=allow, deny=rule, extra=extra):
                    report, (lead,), md = self.scan({"allow": [allow], "deny": [rule, *extra]}, code=2)
                    self.assertNotIn("still covers the others", lead)
                    self.assertNotIn("blocks Claude Code from using Bash", lead)
                    self.assertNotIn("Rule 1 in permissions.deny blocks", lead)
                    gaps = " ".join(report["inspection_gaps"]).lower()
                    self.assertIn("rule 1 of permissions.deny", gaps)
                    if allow == rule:
                        self.assertIn("rule 1 of permissions.allow", gaps)
                        self.assertNotIn("for every Bash command", lead)
                    title = ("Bash allow rule 1 can skip prompts, but stay-safe couldn't determine its scope." if allow == rule else
                             SHARE)
                    self.assertIn(title + " " + lead,
                                  without_bold(section(with_claude_finding_titles(md), "Claude Code findings")))
                    if extra:
                        self.assertIn("Rule 2 in permissions.deny blocks matching Bash commands", lead)

    # Why: #387
    def test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked(self):
        for rule in ("Bash(git status)", "WebFetch(domain:example.test)"):
            with self.subTest(rule=rule):
                report, _, md = self.scan({"allow": [rule], "deny": [rule]}, code=2)
                advice = report["risks"][0].get("advice", "")
                self.assertIn("rule 1 in `permissions.deny`", advice)
                self.assertIn("whether", advice)
                self.assertIn("overlap", advice)
                self.assertIn(f"*What to do:* {advice}", md)
                self.assertNotIn("can still allow matching", md)
                self.assertNotIn("Keep this shortcut", md)
                _, _, control = self.scan({"allow": [rule]})
                self.assertIn("can still allow matching", section(control, "Claude Code findings"))

    # Why: #387
    def test_changing_permission_mode_leaves_the_same_file_whole_bash_deny_in_place(self):
        for mode in ("bypassPermissions", "auto"):
            for deny, auto, blocked in ((["Bash"], True, True), (["Bash(*)"], None, True),
                                       ([], True, False), (["Bash(git status)"], True, False)):
                with self.subTest(mode=mode, deny=deny, auto=auto):
                    permissions = {"defaultMode": mode, "allow": ["Bash", "Bash(git status)"], "deny": deny}
                    sandbox = {"enabled": True}
                    if auto is not None:
                        sandbox["autoAllowBashIfSandboxed"] = auto
                    code = 2 if mode == "auto" or auto is None or deny == ["Bash(git status)"] else 0
                    report, leads, md = self.scan(permissions, code=code, sandbox=sandbox)
                    if mode == "auto":
                        note = next(g for g in report["inspection_gaps"] if "permissions.defaultMode is auto" in g)
                        rendered = section(md, "Claude Code not checked")
                    else:
                        note = next(r["explanation"] for r in report["risks"] if r["rule"] == "commands_without_prompts")
                        rendered = section(md, "Claude Code findings")
                    for output in (note, rendered):
                        if blocked:
                            self.assertIn("rule 1 in permissions.deny keeps Bash blocked", output)
                            self.assertNotIn("without a prompt", output)
                        else:
                            self.assertIn("eligible sandboxed Bash commands can still run without a prompt", output)

    # Why: #387, #1287, #1345
    def test_a_whole_bash_deny_in_one_selected_snapshot_does_not_change_another_mode_finding(self):
        paths = []
        for name, deny in (("blocked.json", ["Bash"]), ("control.json", [])):
            paths.append(self.config(json.dumps({
                "permissions": {"defaultMode": "bypassPermissions", "deny": deny},
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}), name))
        args = ("--agent", "claude", "--config", str(paths[0]), "--config", str(paths[1]))
        data = self.run_cli(*args, "--format", "json")
        md = self.run_cli(*args)
        self.assertEqual((data.returncode, md.returncode), (0, 0))
        blocked, control = [r["explanation"] for r in json.loads(data.stdout)["risks"]
                            if r["rule"] == "commands_without_prompts"]
        self.assertIn("rule 1 in permissions.deny keeps Bash blocked", blocked)
        self.assertNotIn("without a prompt", blocked)
        self.assertIn("eligible sandboxed Bash commands can still run without a prompt", control)
        details = items(section(with_claude_finding_titles(md.stdout), "Claude Code findings"))
        for number, note in enumerate((blocked, control), 1):
            self.assertIn(f"`settings-{number}` selects bypassPermissions,",
                          section(md.stdout, "What Claude can do without asking you"))
            finding, = [item for item in details if f"`settings-{number}:permissions.defaultMode`" in item
                        and "`commands_without_prompts`" in item]
            expected = ("Claude can skip permission prompts. "
                        + note.removesuffix(BYPASS_CONDITION))
            self.assertIn(expected, without_bold(finding))

    def discover(self, name, user, project, code=0):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(user))
        folder = root / "repo"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        data = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder)
        self.assertEqual((data.returncode, markdown.returncode), (code, code), data.stderr)
        report = json.loads(data.stdout)
        return report, {risk["rule"]: risk for risk in report["risks"]}, markdown.stdout

    # Why: #387, #1345
    def test_a_project_bash_deny_blocks_the_mode_advice_and_leaves_the_user_allowance(self):
        user = {"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash"]},
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        for deny in ("Bash", "Bash(*)"):
            with self.subTest(deny=deny):
                report, risks, md = self.discover(deny.strip("(*)") + str(len(deny)), user,
                                                  {"permissions": {"deny": ["WebFetch", deny]}})
                mode = (" If the settings checked apply after the mode change, rule 2 in permissions.deny in "
                        ".claude/settings.json keeps Bash blocked, including sandboxed commands. Check "
                        ".claude/settings.local.json, --settings and managed settings for overrides.")
                self.assertTrue(risks["commands_without_prompts"]["explanation"].removesuffix(BYPASS_WHY + BYPASS_CONDITION).endswith(mode))
                self.assertIn(mode.strip(), section(md, "Claude Code findings"))
                allowance = risks["saved_approval"]
                self.assertEqual(allowance["title"], BROAD)
                self.assertTrue(allowance["explanation"].startswith("Your project settings"))
                self.assertIn("eligible sandboxed Bash commands can still run without asking", allowance["advice"])
                self.assertNotIn("in .claude/settings.json", " ".join(allowance["configured_evidence"]))
                for output in (section(with_claude_finding_titles(md), "Claude Code findings"), json.dumps(report["risks"])):
                    self.assertNotIn("without a prompt", output)
                    self.assertNotIn("blocks Claude Code from using Bash", output)
                    self.assertNotIn("without lifting", output)

    # Why: #387
    def test_without_a_project_whole_bash_deny_the_sandbox_warning_stays(self):
        user = {"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash"]},
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        for name, deny, code in (("none", [], 0), ("scoped", ["Bash(rm *)"], 0), ("other", ["WebFetch"], 0)):
            with self.subTest(name=name):
                report, risks, md = self.discover(name, user, {"permissions": {"deny": deny}}, code)
                self.assertIn("eligible sandboxed Bash commands can still run without asking",
                              risks["saved_approval"]["advice"])
                self.assertIn("eligible sandboxed Bash commands can still run without a prompt",
                              risks["commands_without_prompts"]["explanation"])
                self.assertNotIn("blocks Claude Code from using Bash", risks["saved_approval"]["explanation"])

    # Why: #387, #1345
    def test_a_user_bash_deny_blocks_a_project_allowance(self):
        report, risks, md = self.discover("project-allow", {"permissions": {"defaultMode": "default", "deny": ["Bash"]}},
                                          {"permissions": {"allow": ["Bash(npm test)"]}})
        block = ("The Bash deny is rule 1 in `permissions.deny` in `~/.claude/settings.json`. "
                 "Claude Code checks deny rules before allow rules, so this allow rule has no effect while that deny rule stays.")
        advice = ("Leave rule 1 in `permissions.deny` in `~/.claude/settings.json` to keep Bash blocked. "
                  "You can remove rule 1 from `permissions.allow` without lifting that block.")
        self.assertEqual(risks["saved_approval"]["explanation"], block)
        self.assertEqual(risks["saved_approval"]["advice"], advice)
        findings = section(with_claude_finding_titles(md), "Claude Code findings")
        self.assertIn("**A deny rule blocks all Bash commands, including allow rule 1 in `.claude/settings.json` "
                      "(starts with `npm`).** The Bash deny is rule 1 in `permissions.deny` in `~/.claude/settings.json`. "
                      "Claude Code checks deny rules before allow rules, so this allow rule has no effect while that "
                      "deny rule stays.", findings)
        self.assertIn(f"*What to do:* {advice}", findings)

    # Why: #387
    def test_a_bash_deny_in_the_other_file_leaves_a_webfetch_allowance_unchanged(self):
        wildcard = {"permissions": {"defaultMode": "default", "allow": ["WebFetch(domain:*)"]}}
        deny = {"permissions": {"defaultMode": "default", "deny": ["Bash"]}}
        for name, user, project in (("user-deny", deny, wildcard), ("project-deny", wildcard, deny)):
            with self.subTest(name=name):
                report, risks, md = self.discover(name, user, project)
                self.assertIn("The domain wildcard (v2.1.172+) can also allow every sandbox host from v2.1.186.",
                              risks["network_access"]["explanation"])
                for output in (section(md, "Claude Code findings"), json.dumps(report["risks"])):
                    self.assertNotIn("blocks Claude Code from using Bash", output)
                    self.assertNotIn("without lifting", output)

    # Why: #387, #1287, #1345
    def test_an_invalid_sandbox_keeps_the_other_files_bash_deny_visible(self):
        mode = {"defaultMode": "bypassPermissions"}
        deny = {"permissions": {"deny": ["WebFetch", "Bash"]}}
        for name, field, bad in (("enabled", "sandbox.enabled", {"enabled": "bad"}), ("table", "sandbox", "bad")):
            for direction, user, project, broken, denier, gap in (
                    ("user-deny", {"permissions": {**mode, **deny["permissions"]}}, {"sandbox": bad},
                     ".claude/settings.json", "~/.claude/settings.json", "settings-2: "),
                    ("project-deny", {"permissions": mode, "sandbox": bad}, deny,
                     "~/.claude/settings.json", ".claude/settings.json", "settings-1: ")):
                with self.subTest(name=name, direction=direction):
                    report, risks, md = self.discover(f"{name}-{direction}", user, project, 2)
                    lead = risks["commands_without_prompts"]["explanation"]
                    self.assertIn(f" stay-safe can't read {field} in {broken}. Rule 2 in permissions.deny in "
                                  f"{denier} still denies all of Bash. If that rule applies after you switch "
                                  f"to default, it keeps Bash blocked, including sandboxed commands. Correct {field} "
                                  f"in {broken} using a text editor and run stay-safe again.", lead)
                    self.assertNotIn("can't tell whether eligible", lead)
                    self.assertIn("`~/.claude/settings.json` selects bypassPermissions,",
                                  section(md, "What Claude can do without asking you"))
                    expected = ("Claude can skip permission prompts. "
                                + lead.removesuffix(BYPASS_CONDITION))
                    self.assertIn(expected, without_bold(with_claude_finding_titles(md)))
                    self.assertTrue(any(found.startswith(gap) and "sandbox" in found
                                        for found in report["inspection_gaps"]))

    # Why: #387, #1287, #1345
    def test_a_deny_in_the_file_with_the_invalid_sandbox_leaves_the_result_uncertain(self):
        permissions = {"defaultMode": "bypassPermissions", "deny": ["Bash"]}
        for name, user, project in (
                ("same-file", {"permissions": permissions, "sandbox": {"enabled": "bad"}}, {}),
                ("both-enabled", {"permissions": permissions, "sandbox": {"enabled": "bad"}},
                 {"sandbox": {"enabled": "bad"}}),
                ("both-table", {"permissions": permissions, "sandbox": "bad"}, {"sandbox": {"enabled": "bad"}})):
            with self.subTest(name=name):
                report, risks, md = self.discover(name, user, project, 2)
                lead = risks["commands_without_prompts"]["explanation"]
                self.assertIn("can't tell whether eligible sandboxed Bash commands", lead)
                self.assertNotIn("keeps Bash blocked", lead)
                self.assertIn("`~/.claude/settings.json` selects bypassPermissions,",
                              section(md, "What Claude can do without asking you"))
                expected = ("Claude can skip permission prompts. "
                                + lead.removesuffix(BYPASS_CONDITION))
                self.assertIn(expected, without_bold(with_claude_finding_titles(md)))
