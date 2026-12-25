import json
import re

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section

RULE = "auto_mode_pushes"
MERGE = "Bash(gh pr merge *)"
OTHER_RULES = ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh release create *)"]
MCP_ASK = "mcp__<server>__<tool>"
SERVERS = {name: {"type": "http", "url": "https://tracker.invalid/mcp"}
           for name in ("team.tracker", "other-tracker")}


class SharedWrites(ConfigCase):
    def merge_findings(self, **permissions):
        config = self.config(json.dumps({"permissions": {"defaultMode": "auto", **permissions}}))
        return [risk for risk in inspect([config])["risks"] if risk["rule"] == RULE]

    # Why: #994
    def test_uncovered_merge_names_the_classifier_and_the_ask_rule(self):
        for extra in ([], ["Bash(gh pr merge 42 *)"], ["Bash(gh pr merge)"],
                      ["Bash(gh -R org/repo pr merge *)"], ["Bash(gh pr mergex*)"]):
            with self.subTest(extra=extra):
                findings = self.merge_findings(ask=OTHER_RULES + extra, allow=[MERGE])
                self.assertEqual(len(findings), 1, "The uncovered merge needs an auto-mode finding.")
                finding, = findings
                self.assertIn("try merging pull requests", finding["title"])
                self.assertIn("a classifier can approve", finding["explanation"])
                self.assertIn("without asking", finding["explanation"])
                self.assertIn("changes the shared branch", finding["explanation"])
                self.assertIn(f"Add `{MERGE}` to `permissions.ask`", finding["advice"])
                self.assertIn("as written", finding["advice"])
                self.assertIn("`gh api`", finding["advice"])
                self.assertIn("script", finding["advice"])
                for rule in OTHER_RULES:
                    self.assertNotIn(rule, finding["advice"])

    # Why: #994
    def test_merge_as_the_only_uncovered_push_or_pr_command_cites_the_deploy_incident(self):
        for rules in (OTHER_RULES, OTHER_RULES[:-1]):
            with self.subTest(rules=rules):
                config = self.config(json.dumps({"permissions": {"defaultMode": "auto", "ask": rules}}))
                report = inspect([config])
                finding, = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(finding["incidents"], ["I64"])
                block, = [block for block in section(render(report, "markdown"), "Claude Code findings").split("\n---\n")
                          if RULE in block]
                self.assertIn("starting a deploy.", block)
                self.assertIn("I64", block)
                self.assertNotIn("force push", block)
                self.assertNotIn("I67", block)

    # Why: #1421
    def test_merge_title_qualifies_only_the_classifier_gated_action(self):
        for covered, title in (
            (OTHER_RULES, "Claude can try merging pull requests."),
            (OTHER_RULES[::2], "Claude can open pull requests or try merging them."),
        ):
            with self.subTest(covered=covered):
                finding, = self.merge_findings(ask=covered)
                self.assertEqual(finding["title"], title)
                self.assertIn("a classifier can approve `gh pr merge` without asking", finding["explanation"])

    # Why: #994
    def test_recognized_ask_or_deny_removes_merge_advice(self):
        for key in ("ask", "deny"):
            for rule in (MERGE, "Bash(gh pr merge:*)", "Bash(gh pr merge*)",
                         "Bash(gh pr *)", "Bash(gh pr:*)", "Bash(gh *)", "Bash(gh:*)"):
                with self.subTest(key=key, rule=rule):
                    finding, = self.merge_findings(**{key: [rule]})
                    self.assertNotIn("try merging", finding["title"])
                    self.assertNotIn(MERGE, finding["advice"])
                    self.assertIn("Bash(git push *)", finding["advice"])

    # Why: #994
    def test_printed_bash_ask_rules_clear_the_finding_with_or_without_servers(self):
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "auto"}}))
        settings = home / ".claude" / "settings.json"
        for servers in ({}, SERVERS):
            with self.subTest(servers=bool(servers)):
                (home / ".claude.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
                settings.write_text(json.dumps({"permissions": {"defaultMode": "auto"}}), encoding="utf-8")
                before = run_home(home, "--agent", "claude", "--format", "json")
                self.assertEqual(before.returncode, 2, before.stderr)
                finding, = [risk for risk in json.loads(before.stdout)["risks"] if risk["rule"] == RULE]
                rules = re.findall(r"`(Bash\([^`]+\))`", finding["advice"].split(" to `permissions.ask`")[0])
                self.assertCountEqual(rules, [*OTHER_RULES, MERGE])
                settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", "ask": rules}}),
                                    encoding="utf-8")
                after = run_home(home, "--agent", "claude", "--format", "json")
                self.assertIn(after.returncode, (0, 2), after.stderr)
                report = json.loads(after.stdout)
                self.assertNotIn(RULE, [risk["rule"] for risk in report["risks"]])
                for name in servers:
                    self.assertIn(f"mcpServers.{name}", [entry["name"] for entry in report["catalog"]])

    # Why: #994
    def test_auto_mode_mcp_setup_names_an_exact_tool_ask_once(self):
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "auto"}}))
        account = home / ".claude.json"
        settings = home / ".claude" / "settings.json"
        for mode, servers in (("default", SERVERS), ("bypassPermissions", SERVERS), ("auto", {}), ("auto", SERVERS)):
            with self.subTest(mode=mode, servers=bool(servers)):
                account.write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
                settings.write_text(json.dumps({"permissions": {"defaultMode": mode, "ask": OTHER_RULES + [MERGE]}}),
                                    encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "markdown")
                self.assertIn(run.returncode, (0, 2), run.stderr)
                if mode == "auto" and servers:
                    setup = section(run.stdout, "Claude Code setup")
                    self.assertEqual(run.stdout.count(MCP_ASK), 1)
                    self.assertIn("the classifier can approve MCP write tools without asking", setup)
                    self.assertIn(f"`{MCP_ASK}` to `permissions.ask`", setup)
                    self.assertIn("for a tool that changes shared records", setup)
                else:
                    self.assertNotIn(MCP_ASK, run.stdout)
                for name in servers:
                    self.assertIn(f"MCP server `{name}`", run.stdout)

    # Why: #1421
    def test_copying_the_mcp_ask_example_preserves_existing_gaps_and_setup_tip(self):
        home = agent_home(self.root, claude="{}")
        project = self.root / "project"
        project.mkdir()
        (project / ".mcp.json").write_text(json.dumps({
            "mcpServers": {"github": {"type": "http", "url": "https://github.invalid/mcp"}},
        }), encoding="utf-8")
        settings = home / ".claude" / "settings.json"

        def scan(*rules, deny=(), output="json"):
            settings.write_text(json.dumps({"permissions": {"defaultMode": "auto", "ask": rules, "deny": deny}}),
                                encoding="utf-8")
            run = run_home(home, "--agent", "claude", "--format", output, cwd=project)
            self.assertEqual(run.returncode, 2, run.stderr)
            return run.stdout

        finding, = [risk for risk in json.loads(scan())["risks"] if risk["rule"] == RULE]
        rules = re.findall(r"`(Bash\([^`]+\))`", finding["advice"].split(" to `permissions.ask`")[0])
        self.assertCountEqual(rules, [*OTHER_RULES, MERGE])
        rules += ["Bash(pkill *)", "Bash(killall *)"]
        covered = json.loads(scan(*rules))
        self.assertNotIn(RULE, [risk["rule"] for risk in covered["risks"]])
        gaps = covered["inspection_gaps"]
        gap, = gaps
        self.assertIn("auto", gap)
        setup = section(scan(*rules, output="markdown"), "Claude Code setup")
        example, = re.findall(r"`(mcp__<server>__<tool>)` to `permissions.ask`", setup)
        rule = example.replace("<server>", "github").replace("<tool>", "merge_pull_request")
        self.assertEqual(json.loads(scan(*rules, rule))["inspection_gaps"], gaps)
        setup_after = section(scan(*rules, rule, output="markdown"), "Claude Code setup")
        self.assertIn(f"`{example}` to `permissions.ask`", setup_after)
        self.assertIn("MCP server `github`", setup_after)

        for unsupported in ("mcp__other__merge_pull_request", "mcp__github__*", "mcp__github__",
                            "mcp__github__merge_pull_request(*)", "mcp__github__merge.pull"):
            with self.subTest(rule=unsupported):
                self.assertCountEqual(json.loads(scan(*rules, unsupported))["inspection_gaps"], [
                    *gaps, "settings-1: Rule 7 in permissions.ask was not checked.",
                ])

        self.assertCountEqual(json.loads(scan(*rules, deny=[rule]))["inspection_gaps"], [
            *gaps, "settings-1: Rule 1 in permissions.deny was not checked.",
        ])
