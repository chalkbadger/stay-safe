import json
from pathlib import Path

from stay_safe import claude_report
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

    # Why: #272
    def test_permission_scope_distinguishes_discovery_from_explicit_files(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        expected = ("Discovery checks user and project settings together. Files selected with --config are "
                    "independent snapshots.")
        for selection in ((), ("--config", str(home / ".claude/settings.json"))):
            with self.subTest(selection=selection):
                args = ("--agent", "claude", *selection)
                data = run_home(home, *args, "--format", "json")
                self.assertIn(expected, json.loads(data.stdout)["scope"])
                markdown = run_home(home, *args, "--format", "markdown").stdout
                self.assertIn("- " + expected, markdown)

    # Why: #799
    def test_instruction_file_scope_appears_in_claude_discovery_only(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        instruction_files = "It reads `CLAUDE.md`"
        discovery = run_home(home, "--agent", "claude", "--format", "json")
        self.assertIn(instruction_files, "\n".join(json.loads(discovery.stdout)["scope"]))

        settings = home / ".claude/settings.json"
        selected = run_home(home, "--agent", "claude", "--config", str(settings), "--format", "json")
        selected_scope = "\n".join(json.loads(selected.stdout)["scope"])
        self.assertIn("A scan with --config checks the selected files.", selected_scope)
        self.assertNotIn(instruction_files, selected_scope)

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
