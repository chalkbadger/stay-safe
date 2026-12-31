import json
import re
import subprocess
import sys

from tests.paste_support import check_sandbox
from tests.sharing_support import GIT_OPTIONS, PUBLISH
from tests.support import approval_details, fixture_pythonpath, without_bold, hang_guard
from tests.support import ConfigCase, agent_home, items, run_home, section, with_claude_finding_titles
from tests.split_parts_support import CLAUDE_ADVICE_SETTINGS as SETTINGS


READ_ADVICE = ("*What to do:* With this fix, the sandbox applies `Read` deny rules to commands (Windows: WSL2 only), "
               "and Claude Code can't retry outside it or start without it.")


class ClaudeAdviceTests(ConfigCase):
    # Why: #1602
    def test_credential_read_advice_limits_windows_to_wsl2_on_every_scanning_os(self):
        home = agent_home(self.root, claude="{}")
        script = "import sys; import stay_safe.cli as cli; sys.platform = sys.argv.pop(1); sys.exit(cli.main())"
        for platform in ("win32", "linux", "darwin"):
            with self.subTest(platform=platform):
                run = subprocess.run([sys.executable, "-B", "-c", script, platform, "--full", "--agent", "claude",
                                      "--config", str(home / ".claude/settings.json")],
                                     cwd=home, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                                     text=True, capture_output=True, timeout=hang_guard())
                self.assertEqual(run.returncode, 0, run.stderr)
                block, = [b for b in section(run.stdout, "Claude Code findings").split("\n---\n")
                          if "`unsandboxed_reads`" in b]
                self.assertEqual([p for p in block.split("\n\n") if p.startswith("*What to do:*")], [READ_ADVICE])

    # Why: #351
    def test_command_edits_name_the_user_file_or_selected_snapshot(self):
        commands = {"apiKeyHelper": "private-key",
                    "fileSuggestion": {"type": "command", "command": "private-files"},
                    "statusLine": {"type": "command", "command": "private-status"}}
        settings = json.dumps({"permissions": {"defaultMode": "default"}, **commands})
        home = agent_home(self.root, claude=settings)
        second = self.config(settings, "private-settings.json")
        for args, command, paths in (
            ((), "the command from your user settings", ["~/.claude/settings.json"]),
            (("--config", str(home / ".claude/settings.json"), "--config", str(second)),
             "the selected file’s command", ["<settings-1>", "<settings-2>"]),
        ):
            with self.subTest(paths=paths):
                run = run_home(home, "--agent", "claude", *args)
                self.assertEqual(run.returncode, 0, run.stderr)
                blocks = items(section(run.stdout, "Claude Code findings"))
                self.assertEqual(len(blocks), len(paths) * len(commands))
                for number, path in enumerate(paths, 1):
                    for name in commands:
                        block, = [b for b in blocks if f"· setting `settings-{number}:{name}`" in b]
                        self.assertIn(f"To stop using {command}, remove `{name}` from `{path}`.", block)
                self.assertNotIn("private-", run.stdout)

    # Why: #163, #1287, #1346, #1384, #1700
    def test_bypass_off_sandbox_and_bash_webfetch_allow_rules_show_changes_locations_and_checks(self):
        home = agent_home(self.root, claude=SETTINGS)
        run = run_home(home, "--agent", "claude")
        self.assertEqual(run.returncode, 0, run.stderr)
        found = items(section(with_claude_finding_titles(run.stdout), "Claude Code findings").split("\n\n", 1)[1])
        opening = section(run.stdout, "What Claude can do without asking you")
        self.assertIn("[Skip permission prompts](#claude-code-finding-2)", opening)
        self.assertIn("**Claude can skip permission prompts.**", found[1])
        changes = section(run.stdout, "What to change")
        self.assertIn("1. Turn on the sandbox and list only the sites commands need. In user settings set "
                      "`sandbox.network.strictAllowlist` to `true`. Limit `sandbox.network.allowedDomains`. Clear `sandbox.excludedCommands`. "
                      "Use the sandbox settings below in `~/.claude/settings.json`.", changes)
        self.assertEqual(check_sandbox(self, changes)["permissions"]["deny"], ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        self.assertCountEqual(check_sandbox(self, changes)["permissions"]["ask"], [
            "Edit(~/.claude/CLAUDE.md)", "Bash(git push *)", "Bash(gh pr merge *)", *GIT_OPTIONS, *PUBLISH,
            "Bash(pnpm publish *)", "Bash(yarn publish *)", "Bash(twine upload *)"])
        self.assertIn("2. Add the ask rules below to `permissions.ask` in `~/.claude/settings.json`.", changes)
        steps = [[p for p in item.split("\n\n")
                  if p.startswith(("*What to do:*", "*Change it:*", "*Check:*", "[What to change step "))]
                 for block in found for item in approval_details(block)]
        self.assertEqual(len(found), 6)
        self.assertIn("sandbox.network.strictAllowlist", changes.splitlines()[0])
        self.assertIn("rule 1 of `permissions.allow` in `~/.claude/settings.json`", steps[0][1])
        self.assertIn("every Bash command", found[0])
        self.assertIn("Remove this rule and allow only the commands you run often", steps[0][0])
        self.assertIn("Check your other rules for overlapping allowances.", steps[0][0])
        self.assertEqual(steps[0][1:], [
            '*Change it:* rule 1 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: "Show me '
            'rule 1 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change."',
            "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."])
        self.assertEqual(steps[1:], [
            ["*What to do:* Set `permissions.defaultMode` to `default` to stop requesting bypass in this file. "
             "Review any separate allow rules for actions you want to approve yourself.",
             "*Change it:* `permissions.defaultMode` in `~/.claude/settings.json`, or ask Claude Code: \"Edit "
             "`~/.claude/settings.json` to set `permissions.defaultMode` to `default`; show only what you change.\"",
             "*Check:* Look for `defaultMode` under `permissions` in `~/.claude/settings.json`. A `--permission-mode` "
             "flag or managed settings can still choose another mode."],
            [READ_ADVICE,
             "*Change it:* Use [What to change step 1](#what-to-change) in `~/.claude/settings.json`.",
             "*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in `~/.claude/settings.json`. "
             "`.claude/settings.local.json`, `--settings` and managed settings can change them."],
            ["*What to do:* Use [What to change step 2](#what-to-change) to ask before Claude edits this file. "
             "Bash commands that run outside the sandbox can still change the file."],
            ["*What to do:* Keep this shortcut for commands you want Claude Code to run without asking. Remove it to "
             "withdraw this allowance. Your other rules can still allow matching commands.",
             "*Change it:* rule 2 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: \"Show me "
             "rule 2 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change.\"",
             "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."],
            ["*What to do:* Keep this rule if Claude Code needs to fetch from these domains without asking and you trust "
             "them. Remove it to withdraw this allowance. Your other rules can still allow matching fetches.",
             "*Change it:* rule 3 of `permissions.allow` in `~/.claude/settings.json`, or ask Claude Code: \"Show me "
             "rule 3 of `permissions.allow` in `~/.claude/settings.json` and remove it; show only what you change.\"",
             "*Check:* Look at `permissions.allow` in `~/.claude/settings.json`."],
        ])
        self.assertNotIn("seed-host", run.stdout)
        self.assertTrue(all(re.match(r"### Claude Code finding \d+\n\n", item) for item in found))

    # Why: #163
    def test_all_domain_rule_gets_broad_advice_and_distinct_evidence(self):
        home = agent_home(self.root)
        for rule, scope in (("WebFetch", "every address"), ("WebFetch(domain:*)", "every domain"),
                            ("WebFetch(domain:private.example)", "addresses withheld")):
            with self.subTest(rule=rule):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}))
                args = ("--agent", "claude", "--config", str(path))
                report = json.loads(run_home(home, *args, "--format", "json").stdout)
                risk, = report["risks"]
                self.assertIn(scope, risk["configured_evidence"])
                text = run_home(home, *args).stdout
                finding = section(with_claude_finding_titles(text), "Claude Code findings")
                advice = next(p for p in finding.split("\n\n") if p.startswith("*What to do:*"))
                if rule == "WebFetch":
                    self.assertIn("Remove", advice)
                    self.assertNotIn("domain:", advice)
                elif rule == "WebFetch(domain:*)":
                    self.assertIn("Remove", advice)
                    self.assertNotIn("limit it to", advice)
                    self.assertNotIn("domain:", advice)
                    for version in ("v2.1.172", "v2.1.186"):
                        self.assertIn(version, risk["explanation"])
                    self.assertIn(without_bold(risk["explanation"]), without_bold(with_claude_finding_titles(finding)))
                else:
                    self.assertIn("trust", advice)
                self.assertNotIn("private.example", text)

    # Why: #459, #1345, #1506
    def test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text(self):
        home = agent_home(self.root)
        rules = ["Bash(git:* seed-private-word)", "Bash(git seed-private-word:*)", "Bash(git:seed-private-word)",
                 "Bash(curl:* seed-private-host:*)"]
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules},
                                       "sandbox": {"enabled": False}}))
        args = ("--agent", "claude", "--config", str(path))
        plain = ("An allow rule can cover more than the command you remember. A rule for a program you use to "
                 "download a file can cover uploads too. Sandbox restrictions still apply when the command runs sandboxed.")
        colon = ("Claude Code reads a `:*` that isn't at the end of a rule as text, so this rule doesn't "
                 f"match the program its first word names. {plain}")
        data = json.loads(run_home(home, *args, "--format", "json").stdout)
        self.assertEqual(data["inspection_gaps"], [])
        self.assertEqual([(r["entry"], r["explanation"], r["configured_evidence"]) for r in data["risks"]], [
            ("settings-1:permissions.allow.1", colon, ["tool: Bash", "colon: read as text"]),
            ("settings-1:permissions.allow.2", plain, ["tool: Bash", "program: git", "narrower Git pattern"]),
            ("settings-1:permissions.allow.3", plain, ["tool: Bash"]),
            ("settings-1:permissions.allow.4", colon, ["tool: Bash", "colon: read as text"]),
        ])
        run = run_home(home, *args)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        found = items(section(with_claude_finding_titles(run.stdout), "Claude Code findings").split("\n\n", 1)[1])
        self.assertEqual(len(found), 1)
        found = approval_details(found[0])
        advice = [[p for p in item.split("\n\n") if p.startswith("*What to do:*")] for item in found]
        fix = ("*What to do:* If you meant a wildcard, replace that `:*` with a space and `*`, for example "
               "`Bash(git push *)`. Remove the rule if you don't need it. Your other rules can still allow matching "
               "commands.")
        shortcut = ("*What to do:* Keep this shortcut for commands you want Claude Code to run without asking. Remove "
                    "it to withdraw this allowance. Your other rules can still allow matching commands.")
        self.assertEqual(advice, [[fix], [shortcut], [], [fix]])
        self.assertEqual(run.stdout.count(plain), 1)
        self.assertIn(colon.removesuffix(" " + plain), without_bold(found[3]))
        self.assertIn("Matching Bash commands can skip prompts when allow rule 1 applies.", found[0])
        self.assertIn(colon.removeprefix(plain + " "), without_bold(found[0]))
        setup = [line for line in run.stdout.splitlines() if line.startswith("- Allow rule")]
        self.assertEqual(setup, ["- Allow rule 1: `Bash`, Claude Code reads its `:*` as text",
                                 "- Allow rule 2: `Bash`, narrower set of `git` commands",
                                 "- Allow rule 3: `Bash` (details left out)",
                                 "- Allow rule 4: `Bash`, Claude Code reads its `:*` as text"])
        self.assertNotIn("seed-private", run.stdout + json.dumps(data))
