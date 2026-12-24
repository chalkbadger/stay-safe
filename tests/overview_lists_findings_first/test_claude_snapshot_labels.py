import json
import re

from tests.support import ConfigCase, run_home, section, without_rule_links

ABILITIES = "What Claude can do without asking you"
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}
BYPASS = {"permissions": {"defaultMode": "bypassPermissions"}}
DEFAULT = {"permissions": {"defaultMode": "default"}}
SANDBOX_REFERENCE = "See Claude Code setup for the sandbox state of the other files."


class ClaudeSnapshotLabelTests(ConfigCase):
    def scan(self, *snapshots, output="markdown"):
        args = []
        for number, snapshot in enumerate(snapshots, 1):
            path = self.config(json.dumps(snapshot), f"snapshot-{number}.json")
            args.extend(("--config", str(path)))
        return run_home(self.root, "--agent", "claude", *args, "--format", output, cwd=self.root).stdout

    # Why: #1268
    def test_repeated_titles_label_each_link_to_its_own_snapshot(self):
        markdown = self.scan(AUTO, BYPASS)
        opening = section(markdown, ABILITIES)
        details = without_rule_links(section(markdown, "Claude Code findings"))
        report = json.loads(self.scan(AUTO, BYPASS, output="json"))
        sarif = json.loads(self.scan(AUTO, BYPASS, output="sarif"))["runs"][0]["results"]
        lines = opening.splitlines()
        reads = "Unsandboxed Bash commands can read your credentials and change or delete your files."
        instructions = "Claude can rewrite `~/.claude/CLAUDE.md` without asking."
        for number, source, title, rule, export_title in (
            (2, 1, reads, "unsandboxed_reads", reads),
            (3, 2, reads, "unsandboxed_reads", reads),
            (8, 1, instructions, "global_instructions_writable",
             "When this setting starts Claude Code in `auto`, Claude can rewrite `~/.claude/CLAUDE.md` without asking."),
            (9, 2, instructions, "global_instructions_writable",
             "When this setting starts Claude Code in `bypassPermissions`, Claude can rewrite `~/.claude/CLAUDE.md` without asking."),
        ):
            with self.subTest(number=number):
                entry = f"settings-{source}:permissions.defaultMode"
                self.assertIn(f"{number}. [{title}](#claude-code-finding-{number}) In `settings-{source}`.", lines)
                detail = details.split(f"\n### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
                self.assertIn(f"*Rule `{rule}` · setting `{entry}`", detail)
                risk, = (risk for risk in report["risks"] if (risk["rule"], risk["entry"]) == (rule, entry))
                self.assertEqual(risk["title"], export_title)
                result, = (item for item in sarif if item["ruleId"] == rule
                           and item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry)
                self.assertTrue(result["message"]["text"].startswith(f"{export_title} "))
        self.assertIn("1. [Claude can skip permission prompts.](#claude-code-finding-1)", lines)
        self.assertIn("The Bash sandbox is off in `settings-1` and `settings-2`.", opening)
        self.assertNotIn(SANDBOX_REFERENCE, opening)

    # Why: #1268
    def test_this_file_titles_name_their_snapshots_even_when_distinct(self):
        broad = {"permissions": {"defaultMode": "default", "allow": ["WebFetch"]}}
        scoped = {"permissions": {"defaultMode": "default", "allow": ["WebFetch(domain:example.com)"]}}
        for other, scope in ((broad, "every web address"), (scoped, "matching domains")):
            with self.subTest(scope=scope):
                opening = section(self.scan(broad, other), ABILITIES)
                self.assertEqual(re.findall(r"(?m)^\d+\. .+$", opening), [
                    "1. [This file has a WebFetch allow rule for every web address.]"
                    "(#claude-code-finding-1) In `settings-1`.",
                    f"2. [This file has a WebFetch allow rule for {scope}.]"
                    "(#claude-code-finding-2) In `settings-2`.",
                ])

    # Why: #1268
    def test_sandbox_sentence_points_to_setup_when_it_leaves_out_a_selected_file(self):
        markdown = self.scan(AUTO, DEFAULT)
        opening = section(markdown, ABILITIES)
        self.assertIn(f"The Bash sandbox is off in `settings-1`. {SANDBOX_REFERENCE}", opening)
        self.assertNotIn("The Bash sandbox is off.", opening)
        self.assertNotIn("`settings-2`", opening)
        setup = section(markdown, "Claude Code setup")
        self.assertIn("**Settings file `settings-2`, the file you passed with `--config`**\n"
                      "- Permission mode: `default` (asks before most actions)\n"
                      "- Sandbox: off (Claude Code's default)", setup)
