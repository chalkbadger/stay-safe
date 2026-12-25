import json
import re
import subprocess

from tests.support import ConfigCase, run_home, section, without_rule_links

ABILITIES = "What Claude can do without asking you"
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}
BYPASS = {"permissions": {"defaultMode": "bypassPermissions"}}
DEFAULT = {"permissions": {"defaultMode": "default"}}
SANDBOX_REFERENCE = "See Claude Code setup for the sandbox state of the other files."


class ClaudeSnapshotLabelTests(ConfigCase):
    def scan(self, *snapshots):
        args = []
        for number, snapshot in enumerate(snapshots, 1):
            path = self.config(json.dumps(snapshot), f"snapshot-{number}.json")
            args.extend(("--config", str(path)))
        return run_home(self.root, "--agent", "claude", *args, "--format", "markdown", cwd=self.root).stdout

    # Why: #1268
    def test_repeated_titles_label_each_link_to_its_own_snapshot(self):
        markdown = self.scan(AUTO, BYPASS)
        opening = section(markdown, ABILITIES)
        details = without_rule_links(section(markdown, "Claude Code findings"))
        lines = opening.splitlines()
        reads = "Unsandboxed Bash commands can read your credentials and change or delete your files."
        instructions = "Claude can rewrite `~/.claude/CLAUDE.md` without asking."
        for number, source, title, rule in (
            (2, 1, reads, "unsandboxed_reads"),
            (3, 2, reads, "unsandboxed_reads"),
            (8, 1, instructions, "global_instructions_writable"),
            (9, 2, instructions, "global_instructions_writable"),
        ):
            with self.subTest(number=number):
                entry = f"settings-{source}:permissions.defaultMode"
                self.assertIn(f"{number}. [{title}](#claude-code-finding-{number}) In `settings-{source}`.", lines)
                detail = details.split(f"\n### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
                self.assertIn(f"*Rule `{rule}` · setting `{entry}`", detail)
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
    def test_discovery_uses_the_project_path_and_leaves_out_the_setup_pointer(self):
        home = self.root / "home"
        project = self.root / "project"
        (home / ".claude").mkdir(parents=True)
        (project / ".claude").mkdir(parents=True)
        (home / ".claude" / "settings.json").write_text(json.dumps(AUTO), encoding="utf-8")
        self.config('{"permissions":{"defaultMode":"default","allow":["WebFetch"]}}',
                    "project/.claude/settings.json")
        subprocess.run(["git", "init", "--quiet", "--template="], cwd=project, check=True)
        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project)
        opening = section(run.stdout, ABILITIES)
        self.assertRegex(opening, r"(?m)^\d+\. \[This file has a WebFetch allow rule for every web address\.\]"
                         r"\(#claude-code-finding-\d+\) In `\.claude/settings\.json`\.$")
        self.assertNotIn(SANDBOX_REFERENCE, opening)

    # Why: #1268
    def test_mcp_labels_precede_the_state_note(self):
        mcp = {"permissions": {"defaultMode": "default", "allow": ["mcp__github"]}}
        opening = section(self.scan(mcp, mcp), ABILITIES)
        for number in (1, 2):
            self.assertIn(f"{number}. [This file lets Claude Code use every tool on the `github` MCP server "
                          f"without asking.](#claude-code-finding-{number}) In `settings-{number}`. "
                          "Server state unknown. No matching definition was found in the files checked.",
                          opening.splitlines())

    # Why: #1391
    def test_sandbox_sentences_cover_both_selected_files_without_a_setup_pointer(self):
        sandboxed = {**AUTO, "sandbox": {"enabled": True}}
        unsandboxed = {**AUTO, "sandbox": {"enabled": False}}
        opening = section(self.scan(sandboxed, unsandboxed), ABILITIES)
        self.assertIn("The Bash sandbox is on in `settings-1`,", opening)
        self.assertIn("The Bash sandbox is off in `settings-2`.", opening)
        self.assertNotIn(SANDBOX_REFERENCE, opening)

    # Why: #1391
    def test_sandbox_sentences_keep_the_setup_pointer_for_an_unmentioned_third_file(self):
        sandboxed = {**AUTO, "sandbox": {"enabled": True}}
        unsandboxed = {**AUTO, "sandbox": {"enabled": False}}
        opening = section(self.scan(sandboxed, unsandboxed, DEFAULT), ABILITIES)
        self.assertIn("The Bash sandbox is on in `settings-1`,", opening)
        self.assertIn(f"The Bash sandbox is off in `settings-2`. {SANDBOX_REFERENCE}", opening)
        self.assertNotIn("`settings-3`", opening)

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
