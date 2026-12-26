import io
import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from stay_safe.cli import main
from tests.codex_requirements import RequirementsCase
from tests.managed_settings import ManagedSettingsCase
from tests.support import run_home


class SourceInventoryTests(RequirementsCase):
    def sources(self, report):
        self.assertEqual(report["format_version"], 3)
        self.assertTrue(report["scope"])
        sources = report["sources"]
        for item in sources:
            self.assertIn(item["status"], ("read", "skipped"))
            if item["status"] == "skipped":
                self.assertTrue(item["reason"].strip())
        return sources

    # Why: #1540, #1604
    def test_selected_snapshots_keep_private_names_and_contents_out_of_source_entries(self):
        for agent, prefix, content in (
            ("codex", "config", '[mcp_servers.demo]\ncommand="demo"\nargs=["private-argument"]'),
            ("claude", "settings", '{"mcpServers":{"demo":{"command":"demo","args":["private-argument"]}}}'),
        ):
            with self.subTest(agent=agent):
                selected = self.root / "private-input"
                selected.write_text(content, encoding="utf-8")
                result = run_home(self.root, "--format", "json", "--agent", agent, "--config", str(selected),
                                  "--config=private-missing", "--config", ".credentials.json",
                                  f"--config={selected}")
                self.assertEqual(result.returncode, 2)
                report = json.loads(result.stdout)
                self.assertTrue(any(gap.startswith(prefix + "-2:") for gap in report["inspection_gaps"]))
                if agent == "claude":
                    self.assertEqual(report["sources_read"], ["settings-1", "settings-4"])
                self.assertEqual(self.sources(report), [
                    {"source": prefix + "-1", "status": "read"},
                    {"source": prefix + "-3", "status": "skipped", "reason": "Account and credential files are excluded."},
                    {"source": prefix + "-4", "status": "read"},
                ])

    # Why: #1540, #1604
    def test_combined_discovery_separates_private_project_settings_from_shared_settings_and_codex(self):
        project = self.root / "private-project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text("{}", encoding="utf-8")
        local = folder / "settings.local.json"
        local.write_text("private-contents", encoding="utf-8")
        (project / ".mcp.json").write_text("{}", encoding="utf-8")
        (project / "CLAUDE.md").write_text("private-instructions", encoding="utf-8")
        for present in (True, False):
            if not present:
                local.unlink()
            result = run_home(self.root, "--format", "json", cwd=project)
            codex, claude = json.loads(result.stdout)["reports"]
            configs, settings = self.sources(codex), self.sources(claude)
            self.assertIn({"source": "~/.codex/config.toml", "status": "read"}, configs)
            self.assertNotIn("~/.codex/rules/default.rules", [row["source"] for row in configs])
            self.assertNotIn(".claude/", json.dumps(configs))
            self.assertNotIn(".codex/", json.dumps(settings))
            self.assertNotIn("private-", json.dumps([configs, settings]))
            for name in (".claude/settings.json", ".mcp.json", "CLAUDE.md"):
                self.assertEqual([row for row in settings if row["source"] == name],
                                 [{"source": name, "status": "read"}])
            name = ".claude/settings.local.json"
            expected = [{"source": name, "status": "skipped",
                         "reason": "Discovery excludes private project settings."}] if present else []
            self.assertEqual([row for row in settings if row["source"] == name], expected)

    # Why: #1604
    def test_invalid_project_mcp_is_skipped_while_parent_mcp_stays_out_of_inventory(self):
        project = self.root / "project"
        project.mkdir()
        (self.root / ".mcp.json").write_text("{}", encoding="utf-8")
        (project / ".mcp.json").write_text("private-invalid", encoding="utf-8")
        run = run_home(self.root, "--agent", "claude", "--format", "json", cwd=project)
        self.assertEqual(run.returncode, 2)
        report = json.loads(run.stdout)
        self.assertNotIn("private-invalid", run.stdout + run.stderr)
        self.assertTrue(any(".mcp.json should be a regular file" in gap for gap in report["inspection_gaps"]))
        self.assertEqual(report["sources_read"], ["mcp-2"])
        self.assertEqual([row for row in self.sources(report) if row["source"].endswith(".mcp.json")],
                         [{"source": ".mcp.json", "status": "skipped",
                           "reason": "Could not read a JSON object within the size limit."}])

    # Why: #1604
    def test_marked_session_lists_the_process_only_when_its_launch_options_were_read(self):
        (self.root / ".claude").mkdir()
        (self.root / ".claude/settings.json").write_text("{}", encoding="utf-8")
        gap = "Claude Code start-up flags: stay-safe found no Claude Code process above this scan."
        read = {"source": "Claude Code process", "status": "read"}
        for options, status, expected in ((None, 2, []), ([], 0, [read])):
            with self.subTest(options=options), patch.dict(os.environ, {**self.env, "CLAUDECODE": "1"}, clear=True), \
                    patch("stay_safe.claude_startup.running_options", return_value=options), \
                    patch("sys.stdout", io.StringIO()) as output, patch("sys.stderr", io.StringIO()):
                self.assertEqual(main(["--agent", "claude", "--format", "json"]), status)
                report = json.loads(output.getvalue())
                self.assertEqual(gap in report["inspection_gaps"], options is None)
                self.assertEqual([row for row in self.sources(report) if row["source"] == "Claude Code process"],
                                 expected)

    # Why: #1604
    def test_parent_reads_and_gaps_stay_out_of_inventory_but_keep_their_report_roles(self):
        parent = self.root / "private-parent"
        project = parent / "child"
        for folder in (self.root, parent, project):
            (folder / ".claude").mkdir(parents=True)
            (folder / ".claude/settings.json").write_text("{}", encoding="utf-8")
        (self.root / ".claude.json").write_text("{}", encoding="utf-8")
        (parent / ".claude/settings.local.json").write_text("private", encoding="utf-8")
        (parent / "CLAUDE.md").mkdir()
        (parent / "AGENTS.md").write_text("private", encoding="utf-8")
        (project / ".mcp.json").write_text("{}", encoding="utf-8")
        for content, extra in (("{}", ["mcp-2"]), ("private-invalid", [])):
            (parent / ".mcp.json").write_text(content, encoding="utf-8")
            run = run_home(self.root, "--agent", "claude", "--format", "json", cwd=project)
            self.assertEqual(run.returncode, 2)
            report = json.loads(run.stdout)
            self.assertEqual(report["sources_read"], ["settings-1", "settings-2", "mcp-1", *extra,
                                                      "user-mcp", "local-mcp", "global-config"])
            gaps = " ".join(report["inspection_gaps"])
            self.assertIn("../CLAUDE.md", gaps)
            self.assertEqual("../.mcp.json" in gaps, not extra)
            names = [item["source"] for item in report["sources"]]
            self.assertFalse(any(name.startswith("../") for name in names))
            for name in ("~/.claude/settings.json", ".claude/settings.json", ".mcp.json", "~/.claude.json"):
                self.assertEqual(names.count(name), 1)

    # Why: #1604
    def test_codex_parent_instructions_keep_read_gaps_without_inventory_rows(self):
        project = self.root / "repository"
        child = project / "middle/child"
        child.mkdir(parents=True)
        (project / ".git").mkdir()
        (project / "AGENTS.md").write_bytes(b"\xff")
        (child.parent / "AGENTS.md").write_text("middle", encoding="utf-8")
        (child / "AGENTS.md").write_text("current", encoding="utf-8")
        run = run_home(self.root, "--agent", "codex", "--format", "json", cwd=child)
        self.assertEqual(run.returncode, 2)
        report = json.loads(run.stdout)
        self.assertIn("Repository root: AGENTS.md", " ".join(report["inspection_gaps"]))
        self.assertFalse(any("AGENTS.md" in row["source"] for row in report["sources"]))
        (project / "AGENTS.md").write_text("root", encoding="utf-8")
        run = run_home(self.root, "--agent", "codex", "--format", "json", cwd=child)
        self.assertEqual(run.returncode, 0)
        report = json.loads(run.stdout)
        self.assertEqual([row for row in report["sources"] if "AGENTS.md" in row["source"]],
                         [{"source": "Current folder: AGENTS.md", "status": "read"}])

    # Why: #1540, #1604
    @skipUnless(sys.platform in ("darwin", "linux"), "Unix system requirements discovery")
    def test_legacy_config_has_no_row_until_present_then_shows_skip_or_read_on_rescan(self):
        legacy = self.system / "managed_config.toml"
        name = "/etc/codex/managed_config.toml"
        for content, expected in ((None, None),
                                  ("private-invalid", {"status": "skipped", "reason": "The file must contain valid UTF-8 TOML."}),
                                  ('approval_policy = "never"', {"status": "read"})):
            if content is not None:
                legacy.write_text(content, encoding="utf-8")
            report = json.loads(self.scan("json", expected_status=2 if content is not None else 0))
            sources = self.sources(report)
            self.assertEqual([row for row in sources if row["source"] == name],
                             [{"source": name, **expected}] if expected else [])
            self.assertNotIn("/etc/codex/requirements.toml", [item["source"] for item in sources])

    # Why: #1540, #1604
    def test_bad_settings_and_missing_selected_rules_are_distinct_from_a_read_with_field_gaps(self):
        self.settings.write_text("private-invalid", encoding="utf-8")
        args = ("--config", str(self.settings), "--rules", "private-rules")
        report = json.loads(self.scan("json", *args, expected_status=2))
        self.assertEqual(self.sources(report), [
            {"source": "config-1", "status": "skipped", "reason": "Invalid TOML."},
        ])
        self.assertTrue(any(gap.startswith("rules-1:") for gap in report["inspection_gaps"]))
        self.settings.write_text('sandbox_mode = "private-invalid"', encoding="utf-8")
        report = json.loads(self.scan("json", *args, expected_status=2))
        self.assertTrue(any(gap.startswith("config-1:") for gap in report["inspection_gaps"]))
        self.assertEqual(self.sources(report)[0], {"source": "config-1", "status": "read"})

    # Why: #1604
    def test_selected_rules_keep_reads_and_unreadable_inputs_under_numbered_labels(self):
        path = self.root / "private-rules"
        for contents, outcome in ((b"", {"status": "read"}),
                                  (b"\xff", {"status": "skipped", "reason": "Invalid UTF-8."})):
            path.write_bytes(contents)
            report = json.loads(self.scan("json", "--rules", str(path), expected_status=2 if contents else 0))
            self.assertEqual(self.sources(report), [{"source": "rules-1", **outcome}])

    # Why: #1540, #1604
    def test_discovery_names_the_skipped_profile_and_records_sibling_rules_and_override_selection(self):
        home = self.settings.parent
        (home / "private-profile.config.toml").write_text("", encoding="utf-8")
        (home / "rules").mkdir()
        (home / "rules/private-name.rules").write_text("", encoding="utf-8")
        (home / "AGENTS.md").write_text("private", encoding="utf-8")
        (home / "AGENTS.override.md").write_text("use this", encoding="utf-8")
        rows = self.sources(json.loads(self.scan("json", "--agent", "codex", expected_status=2)))
        self.assertNotIn("private", json.dumps(rows))
        self.assertIn({"source": "Codex profile 1 (name withheld)", "status": "skipped",
                       "reason": "Discovery excludes profile settings."}, rows)
        self.assertIn({"source": "Sibling rules file 1 (name withheld)", "status": "read"}, rows)
        self.assertIn({"source": "Codex home: AGENTS.md", "status": "skipped",
                       "reason": "AGENTS.override.md takes precedence."}, rows)
        self.assertIn({"source": "Codex home: AGENTS.override.md", "status": "read"}, rows)


class ManagedSourceTests(ManagedSettingsCase):
    # Why: #1540, #1604
    def test_managed_inventory_omits_missing_settings_but_shows_drop_in_read_and_metadata_only_mcp(self):
        self.write_drop_in("private-drop-in.json", {})
        (self.system / "managed-mcp.json").write_text("private-contents", encoding="utf-8")
        rows = json.loads(self.scan().stdout)["sources"]
        self.assertNotIn("managed-settings.json", [item["source"] for item in rows])
        self.assertIn({"source": "Managed drop-in 1 (name withheld)", "status": "read"}, rows)
        self.assertIn({"source": "managed-mcp.json", "status": "skipped",
                       "reason": "Only file metadata was checked."}, rows)
        self.assertNotIn("private-", json.dumps(rows))

    # Why: #1540, #1604
    def test_unreachable_managed_folder_skips_mcp_until_the_folder_can_be_checked(self):
        real = self.fake_root / "private-real"
        self.system.rename(real)
        (real / "managed-mcp.json").write_text("{}", encoding="utf-8")
        self.system.symlink_to(real, target_is_directory=True)

        def check(code, status, reason=None):
            run = self.scan()
            self.assertEqual(run.returncode, code, run.stderr)
            self.assertNotIn("private-real", run.stdout + run.stderr)
            rows = json.loads(run.stdout)["sources"]
            expected = {"source": "managed-mcp.json", "status": status}
            if reason:
                expected["reason"] = reason
            self.assertEqual([item for item in rows if item["source"] == "managed-mcp.json"],
                             [expected] if status else [])

        check(2, "skipped", "A folder in its path is a symbolic link or is not a directory.")
        self.system.unlink()
        real.rename(self.system)
        check(0, "skipped", "Only file metadata was checked.")
        (self.system / "managed-mcp.json").unlink()
        check(0, None)
        self.managed.write_text("invalid", encoding="utf-8")
        check(2, None)
