import json

from tests.support import closing_line
from tests.support import finding_items, FIRST, SECOND, ConfigCase, ROOT, run_checkout, items, section

PROGRAM = "If that program or your config file were tampered with, it could run code you didn't intend."
DESTRUCTIVE = "A mistaken operation could change or delete data in the connected service."
SOURCE_ONLY = "Based on Codex's source code, not yet seen in a live run."
AUTO = ("A read-only label can clear this check. Without it, the server must explicitly say the tool "
        "is non-destructive and closed to outside interactions (open-world hint false). " + SOURCE_ONLY)
DEFAULT_AUTO = "With `default_tools_approval_mode` unset, Codex uses `auto`. " + AUTO
HOW = {
    "codex_ai_approval_reviewer": "An incident report describes a reviewer approving a command that changed SSH access.",
    "workspace_write_without_prompts":
        "A Codex user reported losing 78 backups during a cleanup.",
    "legacy_sandbox_credential_reads":
        "In a related incident, an OpenAI coding agent tried to use credentials after a tool sign-in failed. "
        "OpenAI did not identify the sandbox mode.",
    "saved_approval": "A Codex user reported that a saved approval for `curl` let later `curl` commands run without "
                      "asking, even after restarting in another workspace. A Claude Code user reported that a broad "
                      "Railway approval let a command print secrets into the transcript while commands to release a new "
                      "version stayed blocked.",
    "commands_without_prompts": "Agents running commands without approval have run a delete command aimed at a home "
                                "directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance.",
    "unrestricted_filesystem": "Agents have deleted a home directory and wiped a whole drive with one mistaken delete "
                               "command. A Claude Code user reported losing SSH keys and cloud credentials when a "
                               "PowerShell cleanup deleted files in their home directory. GitHub Copilot was tricked into "
                               "editing its own approval settings. Intruders changed project settings that Claude Code "
                               "used at startup.",
    "configured_program": "Flaws in other agents let repository settings run commands on collaborators' machines, "
                          "and a worm wrote itself into an agent's settings so its code ran at every start. "
                          "Google reported that intruders changed project settings so Claude Code would download a "
                          "backdoor at startup.",
    "automatic_tools": "Hidden instructions in public GitHub issues could take over agents using a GitHub MCP server, "
                       "and injected text got another agent to turn off its own approvals.",
    "destructive_tools": "Agents have deleted production data with a token they found, and changed a database after "
                         "being told to stop.",
    "network_access": "Instructions hidden in public GitHub issues and issue comments could take over agents that "
                      "read them. Researchers showed that a Docker socket reachable from inside the sandbox let "
                      "agents in Codex, Cursor and Gemini CLI escape their sandboxes.",
    "self_described_tools": "Instructions hidden in public GitHub issues and issue comments could take over agents "
                            "that read them.",
    "environment_inheritance": "A user reported that an agent that could read a production database URL dropped all "
                               "22 production tables with a migration command.",
}

RULES = 'prefix_rule(pattern=["git", "seed-rule-word"], decision="allow")\n'
SEEDS = ["seed-notify-program", "seed-notify-arg", "seed-github-command", "seed-search-host", "seed-wiki-host",
         "seed-docs-host", "seed-hook-command", "seed-rule-word"]

EXPECTED = {
    ("codex_ai_approval_reviewer", "config-2:approvals_reviewer"):
        "**Repository text can steer Codex's AI reviewer into approving a command outside the sandbox.** "
        "Requests to leave the sandbox: We couldn't determine who decides. "
        "From Codex CLI 0.180.0, an AI reviewer answers approval requests by default in eligible workspace-write sessions. "
        "Check /status in Codex CLI.",
    ("workspace_write_without_prompts", "config-2:sandbox_mode"):
        "**Commands Codex runs without asking can delete or change files in your workspace and its writable folders, "
        "including files other programs run later.**",
    ("legacy_sandbox_credential_reads", "config-2:sandbox_mode"):
        "**Your configured sandbox mode allows reads of credential files.** When Codex uses this mode, "
        "sandboxed commands can read credential files your account can read, including files in ~/.ssh and ~/.aws.",
    ("commands_without_prompts", "config-1:approval_policy"):
        "**With these settings, Codex runs commands without asking you.** It won't ask before any command it's "
        "allowed to run, so injected or mistaken instructions could make it run code you didn't want. "
        "No approval requests (never). Ordinary project reads with no matching rule: Already approved. "
        "Check /status in Codex CLI.",
    ("automatic_tools", "config-1:approval_policy"):
        "**Codex can skip a prompt that an MCP server or app tool requests.** "
        'Top-level `approval_policy = "never"` with `sandbox_mode = "danger-full-access"` can allow a call '
        "without asking even when a server or tool requests approval with `prompt`.",
    ("automatic_tools", "config-1:apps.calendar"):
        "**Codex can use tools of your `calendar` app without asking by default.** "
        'The setting is `default_tools_approval_mode = "approve"` under `[apps.calendar]`.',
    ("destructive_tools", "config-1:apps.calendar"):
        f"**Your `calendar` app's tools that can change or delete data are turned on.** {DESTRUCTIVE}",
    ("destructive_tools", "config-1:apps.drive"):
        f"**Your `drive` app's tools that can change or delete data are turned on.** {DESTRUCTIVE}",
    ("self_described_tools", "config-1:apps.drive"):
        "**Codex can use tools of your `drive` app without asking based on how the server labels the tool.** "
        + DEFAULT_AUTO,
    ("automatic_tools", "config-1:apps.files.tools.delete"):
        "**Codex can use the `delete` tool of your `files` app without asking.** "
        'The setting is `approval_mode = "approve"` under `[apps.files.tools.delete]`.',
    ("destructive_tools", "config-1:apps.files.tools.delete"):
        f"**The `delete` tool of your `files` app is turned on, even if it can change or delete data.** {DESTRUCTIVE}",
    ("destructive_tools", "config-1:apps.files.tools.read"):
        f"**The `read` tool of your `files` app is turned on, even if it can change or delete data.** {DESTRUCTIVE}",
    ("self_described_tools", "config-1:apps.files.tools.read"):
        "**Codex can use the `read` tool of your `files` app without asking based on how the server labels the tool.** "
        'The setting is `approval_mode = "auto"` under `[apps.files.tools.read]`. ' + AUTO,
    ("configured_program", "config-1:hooks.PreToolUse"):
        f"**Your `PreToolUse` hooks can start a program on your computer.** {PROGRAM}",
    ("self_described_tools", "config-1:mcp_servers.docs.tools.lookup"):
        "**Codex can use the `lookup` tool of your `docs` MCP server without asking when the server labels it read-only.** "
        'The setting is `approval_mode = "writes"` under `[mcp_servers.docs.tools.lookup]`. ' + SOURCE_ONLY,
    ("automatic_tools", "config-1:mcp_servers.docs.tools.publish"):
        "**Codex can use the `publish` tool of your `docs` MCP server without asking.** "
        'The setting is `approval_mode = "approve"` under `[mcp_servers.docs.tools.publish]`.',
    ("configured_program", "config-1:mcp_servers.github"):
        f"**Your `github` MCP server can start a program on your computer.** {PROGRAM}",
    ("self_described_tools", "config-1:mcp_servers.github"):
        "**Codex can use tools of your `github` MCP server without asking based on how the server labels the tool.** "
        + DEFAULT_AUTO,
    ("automatic_tools", "config-1:mcp_servers.search"):
        "**Codex can use tools of your `search` MCP server without asking by default.** "
        'The setting is `default_tools_approval_mode = "approve"` under `[mcp_servers.search]`.',
    ("self_described_tools", 'config-1:mcp_servers."team.wiki"'):
        "**Codex can use tools of your `team.wiki` MCP server without asking based on how the server labels the tool.** "
        + DEFAULT_AUTO,
    ("configured_program", "config-1:notify"):
        f"**Your `notify` setting can start a program on your computer.** {PROGRAM}",
    ("unrestricted_filesystem", "config-1:sandbox_mode"):
        "**Your config turns off Codex’s sandbox.** A mistaken command could damage files outside your project. "
        "A command could also change Codex’s own settings, saved approvals, or instructions if your account can "
        "edit those files. A later Codex run could then follow different instructions or run a command without "
        "the approval it would otherwise need.",
    ("environment_inheritance", "config-1:shell_environment_policy"):
        "**By default, Codex passes environment variables to the commands it runs.** For example, a command that "
        "receives `GITHUB_TOKEN` can read code from private repositories the token has permission to read.",
    ("network_access", "config-2:sandbox_workspace_write.network_access"):
        "**With these settings, commands Codex runs can use the network.** Your sandbox allows network access, so "
        "injected instructions could send your private data to an outside service. On a Mac, commands can also connect "
        "to local programs such as Docker Desktop, which run outside the sandbox and can reach your whole machine. "
        "Pillar Security showed this. OpenAI says current Codex blocks these connections unless a permission profile "
        "allows them. stay-safe hasn't checked which Codex versions are affected.",
    ("saved_approval", "rules-1:prefix_rule.1"):
        "**A saved approval on line 1 of your rules file says matching commands may run outside the sandbox "
        "without asking you.** It covers every command that starts with its saved words. A rule that asks first or "
        "forbids the command can override it, and stay-safe doesn't check whether one does.",
}
ALL_RULES = {"saved_approval", "commands_without_prompts", "unrestricted_filesystem", "configured_program",
             "automatic_tools", "destructive_tools", "network_access", "self_described_tools",
             "environment_inheritance", "legacy_sandbox_credential_reads", "workspace_write_without_prompts",
             "codex_ai_approval_reviewer"}


class PlainFindingTests(ConfigCase):
    def run_cli(self, *args, env=None):
        run = run_checkout(ROOT, *args, cwd=self.root, env=env)
        self.assertEqual(run.stderr, closing_line(run.stdout) if run.returncode == 2 else "")
        return run

    # Why: #159
    def test_unchecked_rules_put_the_startup_check_beside_each_saved_approval(self):
        for unchecked in ('prefix_rule(', 'prefix_rule(pattern=["demo"], decision="prompt")'):
            with self.subTest(unchecked=unchecked):
                rules = self.config(RULES + unchecked + '\n' +
                                    'prefix_rule(pattern=["private-program"], decision="allow")\n')
                run = self.run_cli("--rules", str(rules), "--format", "markdown")
                self.assertEqual(run.returncode, 2)
                first, third = finding_items(run.stdout)
                for item, line, description in ((first, 1, " for a `git` command"), (third, 3, "")):
                    self.assertTrue(item.startswith(f"**The approval on line {line} may not apply.** "
                                                    f"Stay-safe found a saved approval{description}, but couldn't "
                                                    "check every rule in this file."), item)
                    self.assertIn("*What to check:* Look for a rules error when you start Codex. "
                                  "If you see one, Codex didn't use any of your saved approvals.", item)
                self.assertIn("rules that ask first or forbid a command", section(run.stdout, "Not checked"))
                for private in ("private-program", "seed-rule-word"):
                    self.assertNotIn(private, run.stdout)

    # Why: #159
    def test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file(self):
        (self.root / "rules").mkdir()
        rules = self.config(RULES, "rules/default.rules")
        settings = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'
        for config, status in ((self.config(settings), 0),
                               (self.config(settings + 'unknown_option=true\n', "extra.toml"), 2)):
            with self.subTest(config=config.name):
                run = self.run_cli("--config", str(config), "--rules", str(rules))
                self.assertEqual(run.returncode, status)
                self.assertIn(EXPECTED["saved_approval", "rules-1:prefix_rule.1"], run.stdout)
                self.assertNotIn("Look for a rules error", run.stdout)
        self.config("# another file\n", "rules/other.rules")
        discovered = self.run_cli("--format", "markdown", env={"HOME": str(self.root), "CODEX_HOME": str(self.root)})
        self.assertEqual(discovered.returncode, 2)
        self.assertIn("other rules files", section(discovered.stdout, "Not checked"))
        self.assertIn(EXPECTED["saved_approval", "rules-1:prefix_rule.1"], discovered.stdout)
        self.assertNotIn("Look for a rules error", discovered.stdout)
        rules.write_text("prefix_rule(\n")
        run = self.run_cli("--rules", str(rules))
        self.assertEqual(run.returncode, 2)
        self.assertIn("some lines in your rules file", section(run.stdout, "Not checked"))
        self.assertNotIn("### Finding ", run.stdout)
        self.assertNotIn("Look for a rules error", run.stdout)

    # Why: #1300, #1620
    def test_each_finding_leads_with_its_meaning_then_incidents_next_step_and_trace_and_sources_close_the_report(self):
        args = ["--config", str(self.config(FIRST, "first.toml")), "--config", str(self.config(SECOND, "second.toml")),
                "--rules", str(self.config(RULES, "selected.rules"))]
        report = json.loads(self.run_cli(*args, "--format", "json").stdout)
        markdown = self.run_cli(*args).stdout
        self.assertEqual({r["rule"] for r in report["risks"]}, ALL_RULES)
        self.assertCountEqual([(r["rule"], r["entry"]) for r in report["risks"]], EXPECTED)
        self.assertTrue(report["incident_links"], "This checkout must link its incidents for the links to be checked.")
        expected = []
        for risk in report["risks"]:
            lead = EXPECTED[(risk["rule"], risk["entry"])]
            citations = ", ".join(f"[{i}]({report['incident_links'][i]})" for i in risk["incidents"])
            kind = "rules entry" if risk["entry"].startswith("rules-") else "setting"
            expected.append([
                lead,
                f"*How it has gone wrong:* {HOW[risk['rule']]} {citations} (reported, not verified).",
                f"*Rule `{risk['rule']}` · {kind} `{risk['entry']}` = `{'; '.join(risk['configured_evidence'])}`*",
            ])
        found = [item.split("\n\n") for item in finding_items(markdown)]
        first = {}
        for number, paragraphs in enumerate(found, 1):
            rule = paragraphs[-1].split("`")[1]
            story = HOW[rule]
            target = first.setdefault(story, number)
            if target != number:
                reference = f"See [Finding {target}](#finding-{target})."
                self.assertTrue(paragraphs[1].startswith(f"*How it has gone wrong:* {reference} "))
                paragraphs[1] = paragraphs[1].replace(reference, story, 1)
        self.assertCountEqual([paragraphs[:2] + paragraphs[-1:] for paragraphs in found], expected)
        for paragraphs in found:
            self.assertTrue(paragraphs[2].startswith("*What to do:*"), paragraphs[2])
        meanings, = {r["interpretation_source"] for r in report["risks"]}
        self.assertEqual(section(markdown, "Sources"),
                         f"- [What each Codex setting means, with official evidence]({meanings}) (`harnesses/codex.md`)")
        for seed in SEEDS:
            self.assertNotIn(seed, markdown)
