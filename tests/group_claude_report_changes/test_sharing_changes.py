import json
from fnmatch import fnmatchcase

from stay_safe import claude_report
from tests.group_claude_report_changes.test_paste import GITHUB, merge
from stay_safe.report import render
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.paste_support import paste_settings
from tests.sharing_support import ASK_PUSH, PUBLISH_NEAR, GIT_OPTIONS, NPM_OPTIONS, PUBLISH, INSTALL, NEAR, PUSH, PREFIX, SCRIPT, SHARE, SHORT, SharingCase


class SharingPath(SharingCase):
    # Why: #1706
    def test_merged_block_leaves_only_script_or_package_access(self):
        for rules, remaining in (([INSTALL], INSTALL), (["WebFetch", PREFIX], "python3 (arguments withheld)")):
            commands = [PUSH, "Bash(gh pr merge *)", *PUBLISH, *GIT_OPTIONS]
            data = settings(*rules, PUSH, "Bash(gh pr merge:*)", "Bash(npm publish)")
            before = render(self.scan(data))
            self.assertIn(SHARE, before)
            block = paste_settings(before)
            self.assertCountEqual(block["permissions"]["ask"], commands)
            data["permissions"].update(block.pop("permissions"))
            data.update(block)
            after = render(self.scan(data))
            self.assertNotIn(SHARE, after)
            self.assertIn(f"{ASK_PUSH} {PUBLISH_NEAR}", after)
            self.assertIn(remaining, after)
            self.assertIn("could still push", after)
            self.assertNotIn("permissions.allow.3`", after.split("## Configuration")[0])

    # Why: #1706
    def test_mixed_readers_share_one_change_and_name_the_remaining_command(self):
        data = settings("WebFetch", "Bash(curl *)", SCRIPT, PUSH, "Bash(npm publish:*)", ask=["Bash(git *)"])
        report = self.scan(data)
        text = render(report)
        self.assertEqual(paste_settings(text)["permissions"]["ask"], PUBLISH)
        self.assertIn("npm and GitHub logins stay readable unless you block them", text)
        self.assertIn("as written", text)
        self.assertIn("aliases", text)
        self.assertEqual(sum(SHARE in str(risk) for risk in report["risks"]), 1)
        self.assertEqual(report["risks"][0]["explanation"].count(ASK_PUSH), 1)
        self.assertNotIn("git push", report["risks"][0]["explanation"].replace(ASK_PUSH, ""))
        self.assertIn("npm publish", report["risks"][0]["explanation"])

    # Why: #1706, #1827
    def test_blanket_bash_rescan_keeps_web_and_script_risk_after_direct_asks(self):
        data = settings("Bash(*)")
        before = render(self.scan(data))
        self.assertIn(SHARE, before)
        block = paste_settings(before)
        self.assertCountEqual(block["permissions"]["ask"], [
            PUSH, "Bash(gh pr merge *)", *PUBLISH, *GIT_OPTIONS, "Bash(pnpm publish *)",
            "Bash(yarn publish *)", "Bash(twine upload *)"])
        data["permissions"].update(block.pop("permissions"))
        data.update(block)
        report = self.scan(data)
        self.assertEqual(report["inspection_gaps"], [])
        after = render(report)
        self.assertEqual(report["risks"][0]["title"], SHARE)
        self.assertNotIn(NEAR, after)
        for phrase in (SHORT, "Bash(*)", "could still push", "outside auto mode"):
            self.assertIn(phrase, after)
        self.assertNotIn("Bash(git push *)", after.split("## Claude Code findings")[0])

    # Why: #1706
    def test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs(self):
        data = settings(defaultMode="auto")
        text = render(self.scan(data))
        block = paste_settings(text)
        asks = block["permissions"]["ask"]
        for rule in [PUSH, *GIT_OPTIONS, *PUBLISH]:
            self.assertEqual(asks.count(rule), 1)
        for command in ("git -C . push", "git --no-pager push", "npm --workspace demo publish",
                        "npm --silent publish"):
            for suffix in ("", " example"):
                self.assertTrue(any(fnmatchcase(command + suffix, rule[5:-1]) for rule in asks))
        for command in ("git stash push", "npm run publish", "git -C . pushx", "npm --silent publishx"):
            self.assertFalse(any(fnmatchcase(command, rule[5:-1]) for rule in asks))
        cost, = [line for line in text.splitlines() if "Sandboxing can stop tools or connections" in line]
        for phrase in ("Pushing and installing need allowed sites", "registry", "Bash", "for publishing", "other checks"):
            self.assertIn(phrase, cost)
        for phrase in ("push` argument", "Bash rules don't cover MCP tools", "npm publish", "git -C"):
            self.assertIn(phrase, text)
        merge(data, block)
        after = self.scan(data)
        self.assertFalse([gap for gap in after["inspection_gaps"] if "permissions.ask" in gap and "defaultMode" not in gap])
        self.assertNotIn("```json", render(after))

    # Why: #1706
    def test_existing_rules_cover_only_matching_prompts(self):
        for kind in ("ask", "deny"):
            data = settings(defaultMode="auto", **{kind: [GIT_OPTIONS[0], NPM_OPTIONS[1], "Bash(npm publish *)"]})
            asks = paste_settings(render(self.scan(data)))["permissions"]["ask"]
            self.assertEqual([rule for rule in asks if rule in GIT_OPTIONS + PUBLISH],
                             [GIT_OPTIONS[1], NPM_OPTIONS[0]])
            data = settings(defaultMode="auto", **{kind: ["Bash(npm:*)", "Bash(git *)"]})
            asks = paste_settings(render(self.scan(data)))["permissions"]["ask"]
            self.assertTrue(set(asks).isdisjoint(GIT_OPTIONS + PUBLISH + [PUSH]))

    # Why: #1706
    def test_only_configured_github_server_supplies_a_write_tool_template(self):
        path = self.config(json.dumps(settings(INSTALL, PUSH)))
        servers = {"team.git": {"type": "http", "url": "https://api.githubcopilot.com/mcp/?private-example"},
                   "local": {"command": "docker", "args": ["run", "ghcr.io/github/github-mcp-server"]},
                   "hidden name": {"type": "http", "url": "https://api.githubcopilot.com/mcp/"},
                   "tracker": {"type": "http", "url": "https://tracker.invalid/mcp"}}
        mcp = self.config(json.dumps({"mcpServers": servers}), ".mcp.json")
        report = claude_report.inspect([path], discovered=True, scopes=["user"], plugin_home=(self.root, "~/.claude"),
                                       discovered_files={"settings-1": "user"}, mcp_files=[(".mcp.json", mcp)])
        text = render(report)
        for phrase in ("team.git", "mcp__team_git__<tool>", "mcp__local__<tool>", "permissions.ask", "write tool", "tool list"):
            self.assertIn(phrase, text)
        for phrase in ("mcp__tracker__", "mcp__hidden_name__", "private-example"):
            self.assertNotIn(phrase, text)
        self.assertNotIn("team_git", render(self.scan(settings(INSTALL, PUSH))))
        path.write_text(json.dumps(settings()), encoding="utf-8")
        quiet = claude_report.inspect([path], discovered=True, scopes=["user"], plugin_home=(self.root, "~/.claude"),
                                      discovered_files={"settings-1": "user"}, mcp_files=[(".mcp.json", mcp)])
        self.assertIn("mcp__team_git__<tool>", render(quiet))

    # Why: #1706
    def test_auto_mode_explains_what_matching_publish_asks_change(self):
        for existing in ([], [PUSH, PUBLISH[0]]):
            text = render(self.scan(settings(defaultMode="auto", ask=existing)))
            self.assertIn("Without these rules, auto mode may approve", text)
            self.assertIn("Matching `npm publish` commands normally prompt", text)
            self.assertNotIn("Auto mode may approve matching `npm publish` forms without asking", text)

    # Why: #1706, #1771
    def test_publish_prompts_remain_after_git_and_github_are_covered(self):
        github = [PUSH, "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)"]
        for git in ([], GIT_OPTIONS):
            for allow in ([], [INSTALL], ["WebFetch", SCRIPT]):
                with self.subTest(git=git, allow=allow):
                    data = settings(*allow, defaultMode="auto", ask=github + git + ["Bash(rm *)", "Bash(claude plugin*)"])
                    before = render(self.scan(data))
                    block = paste_settings(before)
                    self.assertEqual(block["permissions"]["ask"], ([] if git else GIT_OPTIONS) + PUBLISH)
                    self.assertIn("Matching `npm publish` commands normally prompt", before)
                    merge(data, block)
                    after = render(self.scan(data))
                    self.assertNotIn("Matching `npm publish` commands normally prompt", after)
                    self.assertNotIn("```json", after)
                    self.assertIn("strictAllowlist", after)
                    if allow:
                        self.assertIn("could still push", after)
                        self.assertIn(f"{ASK_PUSH} {PUBLISH_NEAR}", after)
                    if SCRIPT in allow:
                        self.assertIn(f"Outside auto mode, a script could still push. {ASK_PUSH} {PUBLISH_NEAR}", after)
                        self.assertNotIn("running scripts", after)

    # Why: #1706
    def test_overlapping_implicit_auto_and_sharing_show_option_cost_once(self):
        data = settings("Bash(curl *)", SCRIPT, PUSH, "Bash(gh pr merge *)", PUBLISH[0], INSTALL, "Bash(git status)")
        del data["permissions"]["defaultMode"]
        text = render(self.scan(data))
        self.assertIn(SHARE, text)
        for note in ("another Git command with a `push` argument", "Bash rules don't cover MCP tools"):
            self.assertEqual(text.count(note), 1)

    # Why: #1706
    def test_middle_wildcards_and_option_prefixes_cover_only_option_forms(self):
        for rules in (["Bash(git * push)", "Bash(git * push *)", "Bash(npm * publish)", "Bash(npm * publish *)"],
                      ["Bash(git -*)", "Bash(npm -*)"], ["Bash(git * fetch)", "Bash(npm * install)"]):
            for key in ("ask", "deny"):
                report = self.scan(settings(INSTALL, PUSH, PUBLISH[0], **{key: rules}))
                unrelated = "fetch" in rules[0]
                self.assertEqual(bool(report["inspection_gaps"]), unrelated)
                expected = [PUSH, PUBLISH[0]] + (GIT_OPTIONS + NPM_OPTIONS if unrelated else [])
                self.assertCountEqual(paste_settings(render(report))["permissions"]["ask"], expected)

    # Why: #1706
    def test_github_mcp_block_prompts_for_remaining_writes(self):
        rules = ["mcp__github__" + name for name in
                 ("merge_pull_request", "push_files", "create_or_update_file", "delete_file")]
        for allowance in ("mcp__github", "mcp__github__*", rules[1]):
            data = settings("WebFetch", PREFIX, allowance, ask=rules[:1], deny=rules[-1:])
            before = render(self.github(data))
            self.assertIn(SHARE, before)
            self.assertIn(allowance, before.split("## Configuration")[0])
            self.assertNotIn("mcp__github__<tool>", before)
            block = paste_settings(before)
            self.assertCountEqual(block["permissions"]["ask"], rules[1:2] if allowance == rules[1] else rules[1:3])
            merge(data, block)
            after = render(self.github(data))
            self.assertNotIn(SHARE, after)
            self.assertIn("could still push", after)

    # Why: #1706
    def test_bypass_offers_matching_interactive_prompts_and_rescans(self):
        mode = "bypassPermissions"
        data = settings(defaultMode=mode, deny=GITHUB[:1], ask=GITHUB[1:2])
        before = render(self.scan(data))
        self.assertIn("interactive", before)
        self.assertIn("1. Leave bypass mode. These rules prompt for matching calls even in interactive bypass mode.", before)
        self.assertIn("While bypass is on, scripts could still push if network access permits.", before)
        self.assertNotIn("Without these rules, auto mode may approve publication.", before)
        discovered = render(self.discovery(settings(defaultMode=mode), {}, {}))
        self.assertNotIn("Bash(gh pr merge *)", discovered)
        block = paste_settings(before)
        self.assertCountEqual(block["permissions"]["ask"], GITHUB[2:])
        merge(data, {"permissions": {"ask": block["permissions"]["ask"]}})
        self.assertNotIn("Bash(gh pr merge *)", render(self.scan(data)).split("## Configuration")[0])
        self.assertIn("Claude can skip permission prompts.", render(self.scan(data)))
        disabled = settings(defaultMode=mode, disableBypassPermissionsMode="disable")
        self.assertNotIn("Bash(gh pr merge *)", render(self.scan(disabled)))

    # Why: #1706
    def test_enabling_sandbox_names_cache_and_staging_costs(self):
        text = render(self.scan(settings(defaultMode="auto")))
        self.assertIn("On Linux with Claude Code 2.1.358", text)
        for phrase in ("writable cache", "git add -A", "by name"):
            self.assertIn(phrase, text)

    # Why: #1706
    def test_sandbox_advice_names_readable_logins_once_for_install_and_curl(self):
        note = "In the sandbox, npm and GitHub logins stay readable unless you block them."
        for first in ("Bash(npm install:*)", "Bash(curl *)"):
            with self.subTest(first=first):
                data = {"permissions": {"allow": [first, SCRIPT, "Bash(git push:*)"]}}
                text = render(self.scan(data))
                self.assertIn(SHARE, text)
                self.assertIn("Use the sandbox settings below", text)
                self.assertEqual(text.count(note), 1)

    # Why: #1706
    def test_script_warning_stays_with_selected_bypass_after_direct_asks(self):
        note = "While bypass is on, scripts could still push if network access permits."
        data = settings(defaultMode="bypassPermissions")
        before = self.scan(data)
        merge(data, {"permissions": {"ask": paste_settings(render(before))["permissions"]["ask"]}})
        for report in (before, self.scan(data)):
            text = render(report)
            self.assertEqual(text.count(note), 1)
            finding, = [risk for risk in report["risks"] if risk["rule"] == "commands_without_prompts"]
            self.assertIn(note, finding["explanation"])
        self.assertNotIn(note, render(self.scan(settings(defaultMode="auto"))))
