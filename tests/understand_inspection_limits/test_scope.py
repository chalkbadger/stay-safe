import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

from stay_safe import claude, claude_report, claude_startup
from stay_safe.instructions import read_instructions
from stay_safe.report import inspect, render
from tests.support import ConfigCase, agent_home, copy_checkout, full_scope, run_checkout, run_home, section


class ScopeTests(ConfigCase):
    def test_the_full_scope_holds_every_scope_line(self):
        report = inspect([self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n')])
        self.assertIn("docs/report.md#full-scope)", render(report, "markdown"))
        full = " ".join(full_scope().split())
        self.assertIn("Connection reachability, authentication, active tools and effective permissions are not tested.",
                      full)
        for line in report["scope"] + ["Local modifications to the checkout or unzipped release are not checked; the JSON report's "
                                       "`tool_revision` and `rules_revision` fingerprints identify the files that ran."]:
            with self.subTest(limit=line):
                if line.startswith("Codex Goal token budget ("):
                    line = line.split(". ", 1)[1]
                self.assertIn(" ".join(line.split()), full)

    # Why: #1344
    def test_claude_selected_fixture_scope_is_short_and_links_to_the_full_scope(self):
        fixtures = Path(__file__).resolve().parents[1] / "report_size_fixtures"
        heading = "What the Claude Code report can't see"
        for fixture in sorted(fixtures.glob("cc-*.json")):
            with self.subTest(fixture=fixture.name):
                report = claude_report.inspect([fixture])
                limits = section(render(report, "markdown"), heading).split("\n\n---", 1)[0]
                self.assertLessEqual(len(limits), 1024)
                self.assertIn("[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/"
                              + report["provenance"]["source_revision"] + "/docs/report.md#full-scope)", limits)
                self.assertNotIn("Discovery checks", limits)
                self.assertNotIn(".claude/setup.mjs", limits)
                self.assertNotIn("Claude Code start-up flags weren't visible", limits)

    # Why: #1344
    def test_claude_scope_points_to_the_guide_when_the_revision_is_unknown(self):
        report = claude_report.inspect([self.config("{}")])
        report["provenance"]["source_revision"] = None
        self.assertIn("Full scope of this report: see the Full scope section of stay-safe's docs/report.md.",
                      section(render(report, "markdown"), "What the Claude Code report can't see"))

    # Why: #1344
    def test_the_full_scope_holds_every_claude_code_scope_line(self):
        config = self.config('{"permissions":{"defaultMode":"default"}}', "settings.json")
        mcp = self.config('{"mcpServers":{}}', ".mcp.json")
        self.config("These are project instructions.", "CLAUDE.md")
        instructions, _ = read_instructions(self.root, self.root, self.root)
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json", {"policyHelper": "fixture-helper"})
        with patch.dict(os.environ, {}, clear=True), patch.object(claude, "windows_managed_paths", return_value=None), \
                patch.object(claude, "MANAGED_SETTINGS_DIRS", {sys.platform: self.root}), \
                patch.object(claude, "read_managed_documents", return_value=[policy]), \
                patch.object(claude, "managed_admin_groups", return_value={0}):
            reports = [
                claude_report.inspect([config]),
                claude_report.inspect([config], discovered=True, cloud=True),
                claude_report.inspect([config], discovered=True, discovered_files={},
                                      instructions=instructions,
                                      mcp_files=[("../.mcp.json", mcp)]),
            ]
            with patch.object(claude, "windows_managed_paths", return_value=(self.root, self.root / "legacy.json")), \
                    patch.object(claude, "read_windows_managed_documents", return_value=[]):
                reports.append(claude_report.inspect([config], discovered=True))
            with patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                    patch.object(claude_startup, "running_options") as launch, \
                    patch.object(claude_startup, "live_mode") as live:
                launch.return_value, live.return_value = [], None
                reports.append(claude_report.inspect([config], discovered=True))
                launch.return_value, live.return_value = [b"--permission-mode", b"plan"], "acceptEdits"
                reports.append(claude_report.inspect([config], discovered=True))

        full = " ".join(full_scope().split())
        for report in reports:
            for line in json.loads(render(report, "json"))["scope"]:
                with self.subTest(limit=line):
                    if line.startswith("Claude Code started with `--permission-mode "):
                        line = re.sub(r"(?<=--permission-mode )\w+(?=`\.$)", "<mode>", line)
                    elif line.startswith("Claude Code reported `"):
                        line = re.sub(r"(?<=reported `)\w+(?=`)", "<mode>", line)
                    elif line.startswith("stay-safe read `"):
                        line = re.sub(r"^stay-safe read .*? for ", "stay-safe read `<files>` for ", line)
                        line = re.sub(r"what else (?:it asks|they ask) Claude", "what else `<it asks or they ask>` Claude", line)
                    elif line.startswith("Discovery also looks for `.mcp.json`"):
                        line = line.split(" It found ", 1)[0] + " It found"
                    line = re.sub(r"\[I36\]\(https://github.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/incidents.md"
                                  r"(#i36-paid-api-key-in-the-environment-used-without-asking)\)",
                                  r"[I36](../incidents.md\1)", line)
                    line = line.replace("See I36 (reported, not verified).",
                                        "See [I36](../incidents.md#i36-paid-api-key-in-the-environment-used-without-asking) "
                                        "(reported, not verified).")
                    self.assertIn(" ".join(line.split()), full)

    # Why: #272, #1344, #1615
    def test_permission_scope_distinguishes_discovery_from_explicit_files(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        discovery = "Discovery checks user and project settings together."
        selected = "Files selected with `--config` are independent snapshots."
        for selection in ((), ("--config", str(home / ".claude/settings.json"))):
            with self.subTest(selection=selection):
                args = ("--agent", "claude", *selection)
                data = run_home(home, *args, "--format", "json")
                scope = json.loads(data.stdout)["scope"]
                line, = [line for line in scope if line.startswith(discovery)]
                self.assertIn(line[len(discovery):], (" Files selected with --config are independent snapshots.",
                                                     " Files you select with --config are independent snapshots."))
                markdown = run_home(home, *args, "--format", "markdown").stdout
                self.assertIn(line, " ".join(full_scope().split()))
                limits = section(markdown, "What the Claude Code report can't see")
                if selection:
                    self.assertIn(selected, limits)
                    self.assertNotIn(discovery, limits)
                else:
                    self.assertIn(discovery, limits)
                    self.assertNotIn(selected, limits)
                    for repeated_limit in claude_startup.LIMIT:
                        self.assertNotIn(repeated_limit, limits)

    # Why: #799, #1344
    def test_instruction_file_scope_appears_in_claude_discovery_only(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        (home / "CLAUDE.md").write_text("Project context.", encoding="utf-8")
        instruction_files = "It reads `CLAUDE.md`"
        observed = "stay-safe read `CLAUDE.md` for instructions"
        discovery = run_home(home, "--agent", "claude", "--format", "json")
        self.assertIn(instruction_files, "\n".join(json.loads(discovery.stdout)["scope"]))

        settings = home / ".claude/settings.json"
        selected = run_home(home, "--agent", "claude", "--config", str(settings), "--format", "json")
        selected_scope = "\n".join(json.loads(selected.stdout)["scope"])
        self.assertIn("A scan with --config checks the selected files.", selected_scope)
        self.assertNotIn(instruction_files, selected_scope)

        heading = "What the Claude Code report can't see"
        for args in ((), ("--config", str(settings))):
            markdown = run_home(home, "--agent", "claude", *args, "--format", "markdown")
            limits = section(markdown.stdout, heading)
            self.assertEqual(observed in limits, not args)
            self.assertNotIn(instruction_files, limits)

    # Why: #1619
    def test_unread_instruction_files_share_one_list_with_the_read_files(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        project = home / "project"
        project.mkdir()
        (home / "CLAUDE.md").write_bytes(b"\xff")
        (project / "CLAUDE.local.md").write_bytes(b"\xff")
        for readable in (False, True):
            if readable:
                (project / "AGENTS.md").write_text("Never push.", encoding="utf-8")
            instructions, gaps = read_instructions(project, project, home)
            report = claude_report.inspect([home / ".claude/settings.json"], discovered=True,
                                           instructions=instructions, gaps=gaps)
            for output in ("markdown", "plain", "html", "json"):
                with self.subTest(readable=readable, output=output):
                    text = render(report, output)
                    if output == "json":
                        text = "\n".join(json.loads(text)["scope"])
                    else:
                        self.assertEqual(text.count("Read this instruction file yourself."), 2)
                    if output == "markdown":
                        gaps = section(text, "Claude Code not checked").split("\n---\n")
                        for name in ("../CLAUDE.md", "CLAUDE.local.md"):
                            gap, = [block for block in gaps if f"**Not checked: `{name}`.**" in block]
                            self.assertIn("regular UTF-8 file of at most 1 MiB", gap)
                            self.assertIn("without a symbolic link", gap)
                            self.assertIn("*What to do:* Read this instruction file yourself.", gap)
                    for kind in ("instructions not to push", "edit a folder, delete outside the project or use the network",
                                 "instructions to run programs while skipping review", "instructions to ask before committing",
                                 "instructions restricting direct database changes", "approving a pull request or acting"):
                        self.assertEqual(text.count(kind), 1, kind)

    # Why: #119
    def test_selected_rules_file_is_named_when_it_has_no_saved_approvals(self):
        checkout = copy_checkout(self.root / "checkout")
        cleared = self.config("", "cleared.rules")
        commented = self.config("  # removed\n\n", "commented.rules")
        saved = self.config('prefix_rule(pattern=["git"], decision="allow")\n', "saved.rules")
        unsupported = self.config("unsupported_rule()\n", "unsupported.rules")
        missing = self.root / "missing.rules"
        refused = self.root / "link.rules"
        refused.symlink_to(saved)
        quiet = 'approval_policy="on-request"\nsandbox_mode="read-only"\nshell_environment_policy={inherit="none"}\n'
        for config, rules, status, named, empty in (
            (None, cleared, 0, True, True), (None, commented, 0, True, True),
            (quiet, cleared, 0, True, True), (quiet + "unknown_setting=true\n", cleared, 2, True, True),
            (quiet, None, 0, False, False), (None, saved, 0, True, False), (None, unsupported, 2, True, False),
            (None, missing, 2, False, False), (None, refused, 2, False, False),
        ):
            with self.subTest(config=config, rules=rules):
                args = ["--config", str(self.config(config))] if config is not None else []
                if rules is not None:
                    args.extend(["--rules", str(rules)])
                run = run_checkout(checkout, *args, "--format", "markdown", cwd=self.root)
                self.assertEqual(run.returncode, status)
                intro, heading, _ = run.stdout.partition("\n\n## Findings (")
                self.assertTrue(heading)
                self.assertEqual("your saved approvals (`rules-1`)" in intro, named)
                self.assertEqual("your Codex settings (`config-1`)" in intro, config is not None)
                self.assertEqual("no saved approvals" in intro.lower(), empty)
                if status == 0:
                    self.assertIn("0 things not checked", intro)
                if rules in (missing, refused):
                    reason = "doesn't exist" if rules == missing else "couldn't read it"
                    self.assertIn(reason, section(run.stdout, "Not checked"))
                if rules == saved:
                    self.assertIn("rules-1:prefix_rule.1", section(run.stdout, "Findings"))
