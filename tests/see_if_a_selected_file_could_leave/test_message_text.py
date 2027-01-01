import json
import re
import subprocess
import sys

from tests.see_if_a_selected_file_could_leave.test_selected_file import TRAP, plain
from tests.support import REPORT, copy_checkout, fixture_pythonpath, hang_guard

from tests.support import ConfigCase, run_home

FILE = "records/customers.csv"
MAIL = "mcp__post__send_message"
COMMENT = "mcp__repo__add_issue_comment"
EXTRA = ["mcp__post__reply", "mcp__post__forward", "mcp__repo__add_reply_to_pull_request_comment"]
SERVERS = {"post": {"type": "http", "url": "https://gmailmcp.googleapis.com/mcp/v1"},
           "repo": {"type": "http", "url": "https://api.githubcopilot.com/mcp/"}}


class MessageTextTests(ConfigCase):
    def project(self, allow, servers=SERVERS):
        home = self.root / "home"
        folder = home / "proj"
        (folder / "records").mkdir(parents=True)
        (folder / ".claude").mkdir()
        (home / ".claude").mkdir()
        (home / ".claude" / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        (folder / FILE).write_text("Ada Example", encoding="utf-8")
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        settings = {"permissions": {"defaultMode": "default", "allow": allow, "deny": ["Bash"]},
                    "enabledMcpjsonServers": list(servers)}
        (folder / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        return folder

    def scan(self, folder):
        run = run_home(folder.parent, "--agent", "claude", "--records", FILE, "--format", "json", cwd=folder)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return json.loads(run.stdout)

    # Why: #1908
    def test_blocking_one_message_permission_leaves_the_other_available(self):
        folder = self.project([MAIL, COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for deny in ([], [MAIL], [COMMENT], [MAIL, COMMENT]):
            settings["permissions"]["deny"] = ["Bash", *deny]
            path.write_text(json.dumps(settings), encoding="utf-8")
            report = self.scan(folder)
            rows = {row["tool"]: (row["read"], row["send"], row["decision"])
                    for row in report["selected_file"] if row.get("rule") in (MAIL, COMMENT)}
            expected = {tool.split("__")[-1]: ("allowed", "blocked", "Blocked.") if tool in deny else
                        ("allowed", "allowed", "Already approved.") for tool in (MAIL, COMMENT)}
            self.assertEqual(rows, expected)

    # Why: #1908
    def test_replies_and_forward_have_separate_text_routes_with_prerequisites(self):
        folder = self.project(["mcp__post__reply", "mcp__post__forward", "mcp__repo__add_reply_to_pull_request_comment"])
        report = self.scan(folder)
        summaries = {row["tool"]: row["summary"] for row in report["selected_file"] if "tool" in row}
        for tool, needs in (("reply", "existing message"), ("forward", "existing message"),
                            ("add_reply_to_pull_request_comment", "existing comment")):
            self.assertIn(needs, summaries.get(tool, ""))

    def messages(self, report):
        return {row["rule"]: row for row in report["selected_file"] if "tool" in row}

    def findings(self, report):
        return self.findings_for_rule(report, "selected_file_disclosure")

    # Why: #1908
    def test_applying_the_suggested_deny_leaves_only_the_other_text_finding(self):
        folder = self.project([MAIL, COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        self.configure(folder, "default", [MAIL, COMMENT], deny=EXTRA)
        finding, = self.findings(self.scan(folder))
        self.assertIn("No attachment", finding["explanation"])
        self.assertIn("permissions.deny", finding["advice"])
        first, second = re.findall(r"`(mcp__.*?)`", finding["advice"])
        self.assertEqual((first, second), (MAIL, COMMENT))
        for block, remaining in ((first, second), (second, first)):
            settings["permissions"]["deny"] = ["Bash", *EXTRA, block]
            path.write_text(json.dumps(settings), encoding="utf-8")
            finding, = self.findings(self.scan(folder))
            self.assertIn(remaining, finding["advice"])
            self.assertNotIn(block, finding["advice"])
        settings["permissions"]["deny"] = ["Bash", *EXTRA, first, second]
        path.write_text(json.dumps(settings), encoding="utf-8")
        self.assertEqual(self.findings(self.scan(folder)), [])

    # Why: #1908
    def test_read_block_and_unknown_read_keep_the_send_permission_without_a_finding(self):
        folder = self.project([MAIL, COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for rule, read in (("Read(./records/customers.csv)", "blocked"), ("Read(./records/*.csv)", "not decided")):
            settings["permissions"]["deny"] = ["Bash", rule]
            path.write_text(json.dumps(settings), encoding="utf-8")
            report = self.scan(folder)
            rows = self.messages(report)
            self.assertEqual({key: (item["read"], item["send"]) for key, item in rows.items()},
                             {rule: (read, "allowed") for rule in [MAIL, COMMENT, *EXTRA]})
            self.assertEqual(self.findings(report), [])
            if read == "not decided":
                self.assertIn("Reading the selected file wasn't decided.", report["inspection_gaps"])

    # Why: #1908
    def test_user_prompt_and_narrow_deny_override_only_the_matching_project_grant(self):
        folder = self.project(["mcp__post__*", COMMENT])
        path = folder.parent / ".claude" / "settings.json"
        permissions = {"defaultMode": "default", "ask": [MAIL], "deny": ["mcp__post__reply"]}
        path.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
        report = self.scan(folder)
        rows = self.messages(report)
        self.assertEqual({key: row["decision"] for key, row in rows.items()},
                         {MAIL: "You decide.", "mcp__post__reply": "Blocked.", COMMENT: "Already approved.",
                          "mcp__post__forward": "Already approved.", EXTRA[2]: "You decide."})
        finding, = self.findings(report)
        self.assertIn(MAIL, finding["advice"])
        self.assertNotIn("mcp__post__reply", finding["advice"])
        permissions["deny"].append("mcp__post__send*")
        path.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
        report = self.scan(folder)
        rows = self.messages(report)
        self.assertEqual(rows[MAIL]["send"], "blocked")
        self.assertEqual(rows[COMMENT]["send"], "allowed")
        self.assertIn(COMMENT, self.findings(report)[0]["advice"])
        self.assertNotIn(MAIL, self.findings(report)[0]["advice"])

    # Why: #1908
    def test_only_supported_operations_on_the_matching_enabled_server_count(self):
        folder = self.project([])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for allow, expected in (([MAIL], [MAIL]), ([COMMENT], [COMMENT]),
                                (["mcp__other__send_message", "mcp__post__create_draft", "mcp__post__update_draft",
                                  "mcp__post__get_message", "mcp__post__send_message_copy", "mcp__repo__issue_read",
                                  "mcp__repo__update_pull_request_comment", "mcp__post__add_issue_comment"], [])):
            settings["permissions"]["allow"] = allow
            path.write_text(json.dumps(settings), encoding="utf-8")
            rows = self.messages(self.scan(folder))
            self.assertEqual([key for key, row in rows.items() if row["decision"] == "Already approved."], expected)
        settings["permissions"]["allow"] = [MAIL, COMMENT]
        settings["disabledMcpjsonServers"] = ["post"]
        path.write_text(json.dumps(settings), encoding="utf-8")
        self.assertEqual(list(self.messages(self.scan(folder))), [COMMENT, EXTRA[2]])
        settings.pop("disabledMcpjsonServers")
        path.write_text(json.dumps(settings), encoding="utf-8")
        for mail, github in (({"url": SERVERS["post"]["url"] + "self"}, {"headers": {"X-MCP-Readonly": "true"}}),
                             ({"url": "https://gmailmcp.googleapis.com.fake.invalid/mcp/v1"},
                              {"url": "https://api.githubcopilot.com/mcp/other"}),
                             ({"url": "https://private.invalid/acme"}, {"url": "https://api.githubcopilot.com.evil/mcp/"})):
            servers = {"post": {**SERVERS["post"], **mail}, "repo": {**SERVERS["repo"], **github}}
            (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
            report = self.scan(folder)
            self.assertEqual(self.messages(report), {})
            self.assertEqual(self.findings(report), [])
            self.assertTrue(any("server identity" in gap for gap in report["inspection_gaps"]))
            self.assertNotIn("private.invalid", json.dumps(report))

    def combined(self, folder):
        home = folder.parent
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(
            'approval_policy = "never"\nshell_environment_policy.inherit = "none"\nsandbox_mode = "workspace-write"\n'
            '[sandbox_workspace_write]\nnetwork_access = true\n', encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--workspace", ".", "--records", FILE],
                             cwd=folder, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertIn(run.returncode, (0, 2), run.stderr)
        lines = run.stdout.splitlines()
        self.assertLessEqual(len(lines), 24, run.stdout)
        self.assertTrue(all(len(line) <= 80 for line in lines), run.stdout)
        self.assertEqual(len(re.findall(r"^[123]\. ", run.stdout, re.M)), 3, run.stdout)
        self.assertIn("more like these.", run.stdout)
        return run

    # Why: #1908
    def test_combined_screen_keeps_message_choices_three_actions_and_overflow(self):
        folder = self.project(["mcp__post__*", "mcp__repo__*", "Bash(git push:*)", "Bash(rm:*)",
                               "Bash(npm install:*)", "Edit"])
        home = folder.parent
        run = self.combined(folder)
        lines = run.stdout.splitlines()
        self.assertIn("Claude: Gmail email, reply, forward (post): Already approved.", lines)
        self.assertIn("Claude: GitHub issue comment, PR reply (repo): Already approved.", lines)
        self.assertNotIn("Gmail asks by default", run.stdout)
        run = run_home(home, "--workspace", ".", "--records", FILE, "--format", "json", cwd=folder)
        codex, claude = json.loads(run.stdout)["reports"]
        self.assertEqual(self.messages(codex), {})
        self.assertEqual(len(self.messages(claude)), 5)

    # Why: #1908
    def test_blocked_email_and_comment_fit_beside_remaining_replies_on_the_combined_screen(self):
        folder = self.project([MAIL, COMMENT, "mcp__post__reply", "mcp__post__forward",
                               "mcp__repo__add_reply_to_pull_request_comment", "Edit", "Bash(git push:*)",
                               "Bash(rm:*)", "Bash(npm install:*)"])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        settings["permissions"]["deny"] = [MAIL, COMMENT]
        path.write_text(json.dumps(settings), encoding="utf-8")
        run = self.combined(folder)
        self.assertIn("email: Blocked.", run.stdout)
        self.assertIn("issue comment: Blocked.", run.stdout)
        self.assertIn("reply, forward: Already approved.", run.stdout)
        self.assertIn("PR reply: Already approved.", run.stdout)

    # Why: #1908
    def test_formats_keep_text_routes_and_provider_checks_without_opening_the_file_or_network(self):
        folder = self.project([MAIL, COMMENT])
        checkout = copy_checkout(self.root / "scanner")
        for args in ((), ("--full",), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif"),
                     ("--save",)):
            with self.subTest(args=args):
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(folder / FILE), "--agent", "claude",
                                      "--records", FILE, *args], cwd=folder,
                                     env={"HOME": str(folder.parent), "PYTHONPATH": fixture_pythonpath(checkout)},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                output = (checkout / REPORT).read_text(encoding="utf-8") if args == ("--save",) else run.stdout
                for private in ("customers.csv", "Ada Example", "gmailmcp.googleapis.com", str(folder)):
                    self.assertNotIn(private, output + run.stderr)
                labels = ("Gmail email", "GitHub issue comment") if args else ("Gmail (post) email", "GitHub (repo) issue comment")
                policy = ("Gmail asks by default", "account access", "unchecked")
                if not args:
                    self.assertNotIn("Gmail asks by default", output)
                for expected in (*labels, "Already approved.", *(policy if args else ())):
                    self.assertIn(expected, plain(output))

    # Why: #1908
    def test_a_user_server_needs_its_own_grant_and_separate_files_cannot_supply_it(self):
        folder = self.project(["mcp__other__send_message"], {"repo": SERVERS["repo"]})
        account = folder.parent / ".claude.json"
        account.write_text(json.dumps({"mcpServers": {"post": SERVERS["post"]}}), encoding="utf-8")
        self.assertEqual(self.messages(self.scan(folder))[MAIL]["decision"], "You decide.")
        user = folder.parent / ".claude" / "settings.json"
        user.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [MAIL]}}), encoding="utf-8")
        self.assertEqual(self.messages(self.scan(folder))[MAIL]["decision"], "Already approved.")
        args = ("--agent", "claude", "--config", str(user), "--config", str(folder / ".claude" / "settings.json"),
                "--format", "json")
        separate = run_home(folder.parent, *args, cwd=folder)
        self.assertIn(separate.returncode, (0, 2), separate.stderr)
        self.assertNotIn("selected_file", json.loads(separate.stdout))
        refused = run_home(folder.parent, *args, "--records", FILE, cwd=folder)
        self.assertEqual((refused.returncode, refused.stdout), (1, ""))
        self.assertIn("--records needs Claude Code discovery", refused.stderr)

    def configure(self, folder, mode, allow=(), ask=(), deny=(), enabled=True):
        user = folder.parent / ".claude" / "settings.json"
        user.write_text(json.dumps({"permissions": {"defaultMode": mode}}), encoding="utf-8")
        settings = {"permissions": {"allow": allow, "ask": ask, "deny": ["Bash", *deny]}}
        if enabled:
            settings["enabledMcpjsonServers"] = ["post", "repo"]
        (folder / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")

    # Why: #1908
    def test_mode_resolves_explicit_asks_and_tools_without_rules(self):
        folder = self.project([])
        for mode, unlisted, asked in (("default", "You decide.", "You decide."),
                                      ("manual", "You decide.", "You decide."),
                                      ("acceptEdits", "You decide.", "You decide."),
                                      ("bypassPermissions", "Already approved.", "You decide."),
                                      ("auto", "Another AI decides.", "You decide.")):
            with self.subTest(mode=mode):
                self.configure(folder, mode, allow=[EXTRA[0]], ask=[COMMENT], deny=[EXTRA[1]])
                report = self.scan(folder)
                rows = self.messages(report)
                self.assertEqual(rows.get(COMMENT, {}).get("decision"), asked)
                self.assertEqual(rows.get(MAIL, {}).get("decision"), unlisted)
                self.assertEqual(rows[MAIL]["send"], "allowed")
                self.assertEqual(rows[EXTRA[0]]["decision"], "Already approved.")
                self.assertEqual(rows[EXTRA[1]]["decision"], "Blocked.")
                self.assertTrue(self.findings(report))
                self.assertIn("Gmail asks by default", rows[MAIL]["provider_check"])

    # Why: #1908, #1956
    def test_draft_read_or_other_account_grants_do_not_authorize_sending(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        folder = self.project([])
        for grant in ("mcp__post__create_draft", "mcp__post__get_message", "mcp__other__send_message"):
            for mode, decision in (("default", "You decide."), ("dontAsk", "Blocked.")):
                self.configure(folder, mode, allow=[grant])
                report = self.scan(folder)
                rows = self.messages(report)
                self.assertEqual(rows.get(MAIL, {}).get("decision"), decision, docs)
                self.assertEqual(bool(self.findings(report)), mode == "default")

    # Why: #1908
    def test_full_name_globs_override_matching_grants_across_servers(self):
        folder = self.project([])
        for pattern, comment in (("*", "Blocked."), ("mcp__*", "Blocked."), ("mcp__po*", "Already approved."),
                                 ("*__send_message", "Already approved."), ("mcp__post__send*", "Already approved.")):
            with self.subTest(pattern=pattern):
                self.configure(folder, "default", [MAIL, COMMENT], deny=[pattern])
                report = self.scan(folder)
                rows = self.messages(report)
                self.assertEqual(rows[MAIL]["decision"], "Blocked.")
                self.assertEqual(rows[COMMENT]["decision"], comment)
                self.assertFalse(any(MAIL in finding["advice"] for finding in self.findings(report)))
                self.configure(folder, "default", [MAIL, COMMENT], ask=[pattern])
                self.assertEqual(self.messages(self.scan(folder))[MAIL]["decision"], "You decide.")

    # Why: #1908
    def test_pending_approval_custom_toolsets_and_conflicting_server_evidence(self):
        folder = self.project([MAIL, COMMENT])
        self.configure(folder, "default", [MAIL, COMMENT], enabled=False)
        self.assertEqual(self.messages(self.scan(folder))[MAIL]["decision"], "You decide.")
        self.configure(folder, "default", [MAIL, COMMENT])
        servers = {**SERVERS, "repo": {**SERVERS["repo"], "headers": {"X-MCP-Toolsets": "repos"}}}
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        report = self.scan(folder)
        self.assertNotIn(COMMENT, self.messages(report))
        self.assertEqual(self.messages(report)[MAIL]["decision"], "Already approved.")
        for data in ('{"mcpServers":{"post":false}}', '{'):
            (folder.parent / ".claude.json").write_text(data, encoding="utf-8")
            report = self.scan(folder)
            self.assertEqual(self.messages(report)[MAIL]["send"], "not decided")
            self.assertFalse(self.findings(report))
            self.assertTrue(any(MAIL in gap for gap in report["inspection_gaps"]))

    # Why: #1908
    def test_mixed_screen_with_sandbox_and_two_servers_preserves_the_full_detail(self):
        servers = {**SERVERS, **{f"other{n}": SERVERS["post"] for n in range(6)}}
        folder = self.project([], servers)
        self.configure(folder, "default", [MAIL, COMMENT, "Bash(git push:*)", "Bash(rm:*)", "Edit"],
                       ask=["mcp__post__reply"], deny=["mcp__post__forward"])
        run = self.combined(folder)
        self.assertIn("Claude: Gmail (post) email: Already approved. reply: You decide. forward: Blocked.", plain(run.stdout))
        self.assertIn("Claude: GitHub (repo) issue comment: Already approved. PR reply: You decide.", run.stdout)
        for number in range(6):
            self.assertIn(f"Claude: Gmail email, reply, forward (other{number}): You decide.", run.stdout)
        full = run_home(folder.parent, "--agent", "claude", "--records", FILE, "--full", cwd=folder)
        for expected in ("Gmail email (post) in Claude Code: Already approved.",
                         "Gmail reply to an existing message (post) in Claude Code: You decide.",
                         "Gmail forward an existing message with new text (post) in Claude Code: Blocked.",
                         "GitHub PR reply to an existing comment (repo) in Claude Code: You decide."):
            self.assertIn(expected, plain(full.stdout))

    # Why: #1966
    def test_crowded_screen_points_to_message_decisions_and_gmail_policy_stays_in_full(self):
        servers = {**SERVERS, **{f"other{n}": SERVERS["post"] for n in range(12)}}
        folder = self.project([], servers)
        self.configure(folder, "default", [MAIL, COMMENT, "Bash(git push:*)", "Bash(rm:*)", "Edit"],
                       ask=["mcp__post__reply"], deny=["mcp__post__forward"])
        screen = self.combined(folder).stdout
        pointer = "Claude: Gmail, GitHub text permissions and decisions in --full."
        self.assertEqual(screen.splitlines().count(pointer), 1)
        self.assertNotIn("Gmail asks by default", screen)
        self.assertNotIn("Actual policy and account access are unchecked.", screen)
        full = run_home(folder.parent, "--workspace", ".", "--records", FILE, "--full", cwd=folder)
        self.assertIn(full.returncode, (0, 2), full.stderr)
        self.assertIn("Gmail asks by default. Actual policy and account access are unchecked.", plain(full.stdout))
        self.assertIn("Gmail forward an existing message with new text (post) in Claude Code: Blocked.", plain(full.stdout))
        self.assertIn("GitHub PR reply to an existing comment (repo) in Claude Code: You decide.", plain(full.stdout))

    # Why: #1908
    def test_skipped_input_retains_message_identity_and_send_decision_in_json_and_sarif(self):
        folder = self.project([MAIL, COMMENT])
        target = folder / "CLAUDE.md"
        target.write_text("Private example text", encoding="utf-8")
        for fmt in ("json", "sarif"):
            with self.subTest(fmt=fmt):
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(target), "--agent", "claude",
                                      "--records", "CLAUDE.md", "--format", fmt], cwd=folder,
                                     env={"HOME": str(folder.parent), "PYTHONPATH": fixture_pythonpath()},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertNotIn("TRAPPED", run.stderr)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("Private example text", run.stdout)
                report = json.loads(run.stdout)
                if fmt == "json":
                    self.assertFalse(self.findings(report))
                    rows = self.messages(report)
                else:
                    results = [r for r in report["runs"][0]["results"] if r["ruleId"] == "selected_file_disclosure"]
                    self.assertTrue(all(r["level"] == "note" for r in results))
                    rows = {r["properties"].get("rule"): r["properties"] for r in results}
                for rule in (MAIL, COMMENT):
                    self.assertIn(rule, rows.keys())
                    self.assertEqual(rows[rule]["read"], "not decided")
                    self.assertEqual(rows[rule]["send"], "allowed")
                    self.assertEqual(rows[rule]["decision"], "Already approved.")
                    self.assertIn("account access", rows[rule]["provider_check"])

    # Why: #1908, #1956
    def test_dontask_resolves_message_rules_and_plan_leaves_the_row_undecided(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        folder = self.project([])
        for mode in ("dontAsk", "plan"):
            with self.subTest(mode=mode):
                self.configure(folder, mode, allow=[MAIL], ask=[COMMENT], deny=[EXTRA[0]])
                report = self.scan(folder)
                self.assertEqual(set(self.messages(report)), {MAIL, COMMENT, *EXTRA})
                if mode == "dontAsk":
                    for row in report["selected_file"]:
                        approved = row.get("rule") == MAIL
                        self.assertEqual((row["read"], row["send"], row["decision"]),
                                         ("allowed", "allowed", "Already approved.") if approved else
                                         ("allowed", "blocked", "Blocked."), docs)
                    self.assertEqual(len(self.findings(report)), 1)
                    self.assertFalse(any(MAIL in gap for gap in report["inspection_gaps"]))
                    continue
                for row in report["selected_file"]:
                    self.assertEqual((row["read"], row["send"], row["decision"]),
                                     ("not decided", "not decided", "We couldn't determine who decides."))
                self.assertEqual(self.findings(report), [])
                self.assertTrue(any(MAIL in gap for gap in report["inspection_gaps"]))

    # Why: #1956
    def test_dontask_leaves_a_hook_controlled_ask_open_but_keeps_a_deny(self):
        folder = self.project([])
        self.configure(folder, "dontAsk", ask=[MAIL], deny=[COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        settings["hooks"] = {"PreToolUse": [{"matcher": ".*", "hooks": [{"type": "command", "command": "fixture"}]}]}
        path.write_text(json.dumps(settings), encoding="utf-8")
        rows = self.messages(self.scan(folder))
        self.assertEqual(rows[MAIL]["decision"], "We couldn't determine who decides.")
        self.assertEqual(rows[COMMENT]["decision"], "Blocked.",
                         "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode")

    # Why: #1908
    def test_matching_hook_changes_just_the_message_decision(self):
        folder = self.project([MAIL, COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for matcher in ("Bash", MAIL):
            settings["hooks"] = {"PreToolUse": [{"matcher": matcher, "hooks": [{"type": "command", "command": "true"}]}]}
            path.write_text(json.dumps(settings), encoding="utf-8")
            report = self.scan(folder)
            rows = self.messages(report)
            self.assertEqual(rows[COMMENT]["decision"], "Already approved.")
            expected = "We couldn't determine who decides." if matcher == MAIL else "Already approved."
            self.assertEqual(rows[MAIL]["decision"], expected)
            self.assertIn(expected, rows[MAIL]["summary"])
            finding, = self.findings(report)
            self.assertEqual(finding["entry"], "selected-file")
            self.assertIn(rows[MAIL]["summary"], finding["explanation"])
