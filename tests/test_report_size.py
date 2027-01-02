from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import report_size
from stay_safe.rules import RULES
from tests.support import hang_guard


ROOT = Path(__file__).resolve().parents[1]


def run_fixture_reports(checkout, *fixtures, base=None, env=None):
    script = checkout / "scripts" / "report_size.py"
    args = ["--base", base] if base else []
    return subprocess.run(
        [sys.executable, str(ROOT / "tests" / "report_size_runner.py"), str(script), *fixtures, *args],
        cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=hang_guard(60),
    )


class ReportSizeTests(unittest.TestCase):
    # Why: #1629, #1484
    def test_multi_warning_covers_finding_rules_or_explains_their_absence(self):
        exempt = {
            "No root recipe or npm script points to a model response passed to a shell": ("model_response_shell",),
            "The scan selects Claude Code, leaving Codex settings and profiles out": (
                "codex_ai_approval_reviewer", "legacy_sandbox_credential_reads", "profile_credential_reads",
                "workspace_write_without_prompts", "writable_project_settings", "unrestricted_filesystem",
                "automatic_tools", "destructive_tools", "self_described_tools", "inline_bearer_token",
                "environment_inheritance",
            ),
            "No managed or user settings, parent instructions, launcher version or startup flags": (
                "writable_managed_settings", "user_writable_managed_settings", "legacy_windows_managed_settings",
                "claude_startup_permission_flag", "claude_background_bypass", "claude_code_release_advisory",
                "broad_workspace_trust", "parent_instruction_file",
            ),
            "Default mode, no Accept Edits, bypass or auto mode, and no global instruction writes": (
                "commands_without_prompts", "accept_edits", "unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes",
                "auto_mode_deletes", "auto_mode_plugin_installs", "global_instructions_writable",
                "auto_mode_peer_messages", "auto_mode_sandbox_hosts",
            ),
            "The instruction files exercise read errors, with no readable directives or imports": (
                "unenforced_push_instruction", "unenforced_commit_instruction", "unenforced_pr_approval_instruction",
                "unenforced_confirmation_instruction", "unenforced_database_instruction", "unenforced_env_instruction",
                "unenforced_edit_instruction", "unenforced_delete_instruction", "unenforced_network_instruction",
                "external_instruction_import", "hidden_instruction_text", "unreviewed_program_instruction",
            ),
            "The sandbox example sets only proxy ports": (
                "sandbox_docker_socket", "sandbox_unix_socket", "sandbox_allowed_domains", "sandbox_shell_prefix",
                "sandbox_excluded_commands", "sandbox_broad_writes", "sandbox_fallback", "read_tool_env",
            ),
            "No skills, memory override or known malicious hook in this startup example": (
                "forked_skill_hooks", "project_auto_memory_directory", "known_worm_hook",
            ),
            "No credentials, file grants, model overrides, HTTP hooks or WebFetch grants": (
                "environment_credentials", "file_grant", "model_gateway", "network_access",
            ),
            "The fixture selects no file with --records": ("selected_file_disclosure",),
            "The fixture selects no folder with --other-project": ("other_project_reads",),
            "Only Git servers, with no package advisory, MCP approvals or startup connections": (
                "kubernetes_mcp_kubeconfig", "mcp_package_advisory", "approved_mcp_tools",
                "computer_use", "startup_connection",
            ),
        }
        _, (_, report, _, _) = report_size.measure(ROOT, report_size.FIXTURES / "cc-multi-warning.project")
        entries = {(risk["rule"], risk["entry"]): risk["explanation"] for risk in report["risks"]}
        emitted = {rule for rule, _ in entries}
        for reason in exempt:
            self.assertTrue(reason.strip(), exempt[reason])
        omitted = [rule for group in exempt.values() for rule in group]
        self.assertCountEqual([rule.id for rule in RULES], [*emitted, *omitted])
        for index in (1, 2):
            self.assertIn(("saved_approval", f"settings-1:permissions.allow.{index}"), entries)
        launch = "project_checks_off_launch"
        for index in (1, 3):
            self.assertIn((launch, f"project-package.json:launch-{index}"), entries)
        package = "node_modules/demo/package.json"
        self.assertIn(f"`{package}` (npm `postinstall`)", entries[launch, f"project-{package}:launch-1"])

    # Why: #1628
    def test_repeat_gate_checks_each_fixture_even_when_the_total_falls(self):
        sentence = "This sentence is long enough to count as a repeated sentence."
        copies = {"cc-auto.json": (4, 2), "codex-ww.toml": (1, 2)}

        def scan(checkout, fixture, output_format, env):
            if output_format in ("markdown", report_size.SCREEN):
                text = (sentence + "\n") * copies[fixture.name][checkout == ROOT]
            else:
                text = '{"risks": [], "inspection_gaps": []}'
            return subprocess.CompletedProcess([], 0, text)

        argv = ["report_size.py", "--base", "HEAD"]
        with TemporaryDirectory() as directory:
            fixtures = Path(directory)
            for name in copies:
                (fixtures / name).touch()
            with patch.object(report_size, "FIXTURES", fixtures), patch.object(report_size, "scan", scan):
                with patch.object(sys, "argv", argv), redirect_stdout(StringIO()) as local:
                    report_size.main()
                argv.append("--fail-on-repeat-increase")
                with patch.object(sys, "argv", argv), redirect_stdout(StringIO()) as gated:
                    with self.assertRaises(SystemExit) as failure:
                        report_size.main()
                    self.assertEqual(gated.getvalue(), local.getvalue())
                    self.assertIn(f"### codex-ww.toml\n\n- Repeated 2 times: {sentence}", gated.getvalue())
                    self.assertNotEqual(failure.exception.code, 0)
                    copies["codex-ww.toml"] = (2, 2)
                    report_size.main()

    def assert_metric_table(self, result, fixtures, *, compare):
        columns = [
            "Characters", "Findings", "Not checked items", "Repeated sentences",
            "Near-duplicate sentence pairs",
        ]
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in result.stdout.splitlines() if line.startswith("|")
        ]
        headings = [heading for name in columns for heading in (name, f"Change in {name}")] if compare else columns
        self.assertEqual(rows[0], ["Fixture", *headings])
        self.assertEqual([row[0] for row in rows[2:]], [*fixtures, "Total"])
        for row in rows[2:]:
            self.assertEqual(len(row), len(headings) + 1, row)
        values = [[int(cell) for cell in row[1:]] for row in rows[2:]]
        self.assertEqual(values[-1], [sum(metric) for metric in zip(*values[:-1])])
        return values

    # Why: #1234, #1239, #1407, #1617
    def test_reports_all_fixture_metrics_and_totals(self):
        script = ROOT / "scripts" / "report_size.py"
        self.assertTrue(script.is_file(), "The report-size command is missing")
        fixtures = [
            "cc-auto.json", "cc-bypass.json", "cc-default.json", "cc-discovery.project", "cc-hooks-mcp.json",
            "cc-http-hook-allowlist.json", "cc-instructions.project", "cc-multi-warning.project", "cc-pretool-hooks.json",
            "cc-sandbox.json", "codex-default.toml", "codex-permissions.toml", "codex-profile.toml",
            "codex-tools.toml", "codex-ww.toml",
        ]
        result = subprocess.run(
            [sys.executable, str(script)], cwd=ROOT,
            capture_output=True, encoding="utf-8", timeout=hang_guard(60),
        )
        values = self.assert_metric_table(result, fixtures, compare=False)
        self.assertTrue(all(row[0] > 0 for row in values))
        self.assertGreater(values[0][1], 0)

    def compare_reports(self, base, head, *, format_changes=None, options=(), statuses=(0, 0)):
        formats = {"markdown": (base, head),
                   "json": ('{"risks": [], "inspection_gaps": []}',) * 2,
                   "sarif": ('{"version": "2.1.0", "runs": []}',) * 2,
                   report_size.SCREEN: ("The first screen.",) * 2}
        formats.update(format_changes or {})

        def scan(checkout, fixture, output_format, env):
            before, after = formats[output_format]
            return subprocess.CompletedProcess([], statuses[checkout == ROOT], after if checkout == ROOT else before)

        with TemporaryDirectory() as directory, redirect_stdout(StringIO()) as stdout:
            fixtures = Path(directory)
            (fixtures / "cc-auto.json").touch()
            with patch.object(report_size, "FIXTURES", fixtures), patch.object(report_size, "scan", scan):
                with patch.object(sys, "argv", ["report_size.py", "--base", "HEAD", *options]):
                    report_size.main()
            return stdout.getvalue()

    # Why: #1281
    def test_near_duplicate_pairs_exclude_finding_metadata(self):
        pairs = {
            "rule footers": (
                "*Rule [`first`](https://example.com/docs/rules.md#first) · setting `key` = `value`*",
                "*Rule [`second`](https://example.com/docs/rules.md#second) · setting `key` = `value`*",
            ),
            "finding references": (
                "Covers [finding 1](#claude-code-finding-1).",
                "Covers [finding 2](#claude-code-finding-2).",
            ),
            "grouped finding references": (
                "Covers findings [1](#claude-code-finding-1) and [2](#claude-code-finding-2).",
                "Covers findings [3](#claude-code-finding-3) and [4](#claude-code-finding-4).",
            ),
            "hook locations": (
                "**Where to edit:** `<settings-1>`, under `hooks.PreToolUse`, matcher group 1, hook 1.",
                "**Where to edit:** `<settings-1>`, under `hooks.PreToolUse`, matcher group 1, hook 2.",
            ),
        }
        for metadata, (first, second) in pairs.items():
            with self.subTest(metadata=metadata):
                output = self.compare_reports(first, first + "\n" + second)
                row = next(line for line in output.splitlines() if line.startswith("| cc-auto.json |"))
                self.assertEqual([cell.strip() for cell in row.strip("|").split("|")[-2:]], ["0", "0"])

    # Why: #1281
    def test_comparison_counts_two_reworded_prose_sentences_as_one_near_duplicate_pair(self):
        base = "Review the permissions before you run commands in a shared project."
        head = base + "\nReview the permissions before you run tools in a shared project."
        output = self.compare_reports(base, head)
        row = next(line for line in output.splitlines() if line.startswith("| cc-auto.json |"))
        self.assertEqual([cell.strip() for cell in row.strip("|").split("|")[-2:]], ["1", "+1"])

    # Why: #1284
    def test_comparison_prints_sentences_whose_repeat_count_increased(self):
        sentence = "This repeated sentence mentions `allow.tool` as a concrete example."
        unchanged = "This already repeated sentence stays at the same count."
        singleton = "This newly added sentence appears just once in the report."
        base = "\n".join([sentence, sentence, unchanged, unchanged])
        head = "\n".join([base, sentence, singleton])
        output = self.compare_reports(base, head)
        self.assertIn(f"### cc-auto.json\n\n- Repeated 3 times: {sentence}", output)
        self.assertNotIn(unchanged, output)
        self.assertNotIn(singleton, output)

        base = "Bash can run `rm` in your project without asking you first."
        head = base + "\nBash can run `curl` in your project without asking you first."
        output = self.compare_reports(base, head)
        self.assertIn(f"### cc-auto.json\n\n- Repeated 2 times: {base}", output)

    # Why: #1284
    def test_comparison_names_changed_added_and_removed_findings_under_the_fixture(self):
        def finding(number, title, rule, entry):
            return (f"{number}. [{title}](#claude-code-finding-{number})\n\n"
                    f"### Claude Code finding {number}\n\nReview this setting.\n\n"
                    f"*Rule `{rule}` · setting `{entry}` = `auto`*\n\n")

        def report(changed_title, other_rule, other_entry):
            return (finding(1, changed_title, "saved_approval", "settings-1:permissions.allow.1")
                    + finding(2, "Review permissions", other_rule, other_entry))

        base = report("Bash can skip prompts", "old_rule", "settings-1:old")
        head = report("Bash can skip matching prompts", "new_rule", "settings-1:new")
        output = self.compare_reports(base, head)
        self.assertIn("### cc-auto.json\n\n", output)
        details = output.split("### cc-auto.json\n\n", 1)[1]
        self.assertIn("- Changed `saved_approval` · `settings-1:permissions.allow.1`", details)
        self.assertIn("- Added `new_rule` · `settings-1:new`", details)
        self.assertIn("- Removed `old_rule` · `settings-1:old`", details)
        self.assertNotIn("No report text changed", output)

    # Why: #1284
    def test_real_fixture_findings_match_json_and_report_an_edited_title(self):
        cases = (
            ("cc-auto.json", "Unsandboxed Bash commands can read your credentials and change or delete your files.",
             "unsandboxed_reads", "settings-1:permissions.defaultMode"),
            ("codex-ww.toml", "Your configured sandbox mode allows reads of credential files.",
             "legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
        )
        for fixture_name, title, rule, entry in cases:
            with self.subTest(fixture=fixture_name), TemporaryDirectory() as home:
                env = os.environ.copy()
                for name in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR",
                             "CODEX_HOME", "PYTHONPATH"):
                    env.pop(name, None)
                env.update(HOME=home, USERPROFILE=home, PYTHONIOENCODING="utf-8")
                fixture = report_size.FIXTURES / fixture_name
                markdown = report_size.scan(ROOT, fixture, "markdown", env).stdout
                report = json.loads(report_size.scan(ROOT, fixture, "json", env).stdout)
                expected = Counter((risk["rule"], risk["entry"]) for risk in report["risks"])
                self.assertIn((rule, entry), expected)
                found = Counter({key: sum(texts.values()) for key, texts in report_size.findings(markdown).items()})
                self.assertEqual(found, expected)
                heading = "Claude Code finding" if fixture_name.startswith("cc-") else "Finding"
                anchor = heading.lower().replace(" ", "-")
                label, = re.findall(rf"(?m)^1\. \[(.+?)\]\(#{anchor}-1\)", markdown)
                self.assertEqual(markdown.count(title), 1)
                self.assertIn(f"### {heading} 1\n\n**{title}**", markdown)
                for before, after in ((f"[{label}](#{anchor}-1)", f"[Review this setting](#{anchor}-1)"),
                                      (f"**{title}**", f"**{title} Review this setting.**")):
                    with self.subTest(text=before):
                        edited = markdown.replace(before, after, 1)
                        changes = list(report_size.report_changes(markdown, edited))
                        self.assertIn(f"- Changed `{rule}` · `{entry}`", changes)

    # Why: #1284
    def test_comparison_counts_a_sentence_repeated_in_real_finding_titles(self):
        _, (markdown, _, _, _) = report_size.measure(ROOT, report_size.FIXTURES / "cc-auto.json")
        markdown = markdown.replace(report_size.REVISION, "123abcd")
        sentence = "This is a classifier, not you, deciding what to stop."
        edited, count = re.subn(r"^(### Claude Code finding [12]\n\n\*\*.+?)(\*\*)",
                                rf"\1 {sentence}\2", markdown, flags=re.MULTILINE)
        self.assertEqual(count, 2)
        output = self.compare_reports(markdown, edited)
        row = next(line for line in output.splitlines() if line.startswith("| cc-auto.json |"))
        with self.subTest(result="table"):
            self.assertEqual(row.strip("|").split("|")[8].strip(), "+1")
        with self.subTest(result="details"):
            self.assertIn(f"### cc-auto.json\n\n- Repeated 2 times: {sentence}", output)

    # Why: #1284, #1423, #1617
    def test_comparing_head_to_itself_reports_unchanged_fixture_text(self):
        fixtures = ["cc-discovery.project", "codex-default.toml"]
        result = run_fixture_reports(ROOT, *fixtures, base="HEAD")
        values = self.assert_metric_table(result, fixtures, compare=True)
        for row in values:
            self.assertEqual(row[1::2], [0] * 5, row)
        self.assertEqual(result.stdout.splitlines()[-1], "No report text changed on the fixtures.")

    # Why: #1284
    def test_report_footer_revision_alone_does_not_count_as_changed_text(self):
        base = "Made by stay-safe `123abcd` · report format 3"
        head = "Made by stay-safe `456defa` · report format 3"
        output = self.compare_reports(base, head)
        self.assertEqual(output.splitlines()[-1], "No report text changed on the fixtures.")


    # Why: #1301
    def test_discovery_fixture_measures_cloud_thread_note_and_missing_hook_script(self):
        _, (markdown, _, _, _) = report_size.measure(ROOT, report_size.FIXTURES / "cc-discovery.project")
        self.assertIn("Cloud threads in projects skip this file's hooks and permission rules.", markdown)
        self.assertIn("The script file this hook runs is missing", markdown)

    # Why: #1428, #1553
    def test_discovery_fixture_metrics_ignore_the_callers_claude_code_marker(self):
        env = os.environ.copy()
        env.pop("CLAUDECODE", None)
        rows = []
        for caller_env in (env, {**env, "CLAUDECODE": "1"}):
            result = run_fixture_reports(ROOT, "cc-discovery.project", env=caller_env)
            self.assertEqual(result.returncode, 0, result.stderr)
            row, = [line for line in result.stdout.splitlines() if line.startswith("| cc-discovery.project |")]
            rows.append(row)
        self.assertEqual(rows[0], rows[1])

    # Why: #1301, #1422, #1423
    def test_comparison_reports_a_discovery_only_change_under_its_fixture(self):
        with TemporaryDirectory() as directory:
            checkout = Path(directory) / "head"
            subprocess.run(["git", "worktree", "add", "--quiet", "--detach", str(checkout), "HEAD"],
                           cwd=ROOT, check=True, timeout=hang_guard(60))
            try:
                script = "scripts/report_size.py"
                shutil.copyfile(ROOT / script, checkout / script)
                fixture = checkout / report_size.FIXTURES.relative_to(ROOT) / "cc-discovery.project"
                files = json.loads(fixture.read_text(encoding="utf-8"))
                data = json.loads("".join(files[".claude/settings.json"]))
                data["permissions"]["deny"] = ["Bash(gh issue create *)"]
                files[".claude/settings.json"] = [json.dumps(data)]
                fixture.write_text(json.dumps(files), encoding="utf-8")
                source = checkout / "stay_safe" / "claude.py"
                original = source.read_text(encoding="utf-8")
                note = "Cloud threads in projects skip this file's hooks and permission rules."
                self.assertEqual(original.count(note), 1)
                source.write_text(original.replace(note, note + " Fixture-only wording."), encoding="utf-8")
                result = run_fixture_reports(checkout, "cc-discovery.project", "cc-multi-warning.project",
                                             "codex-default.toml", base="HEAD")
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(checkout)],
                               cwd=ROOT, check=True, timeout=hang_guard(60))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(re.findall(r"^### .+$", result.stdout, re.MULTILINE),
                         ["### cc-discovery.project", "### cc-multi-warning.project"])
        self.assertIn("### cc-discovery.project\n\nReport text changed.", result.stdout)
        self.assertIn("### cc-multi-warning.project\n\n- Changed `configured_program` · `settings-1:hooks`", result.stdout)
        self.assertNotIn("No report text changed", result.stdout)

    # Why: #1301
    def test_comparison_names_the_only_changed_structured_output_under_its_fixture(self):
        markdown = "The Markdown report is unchanged."
        cases = (
            ("JSON", '{"risks": [], "inspection_gaps": [], "scope": "Before"}',
             '{"risks": [], "inspection_gaps": [], "scope": "After"}'),
            ("SARIF", '{"version": "2.1.0", "runs": [{"automationDetails": {"id": "Before"}}]}',
             '{"version": "2.1.0", "runs": [{"automationDetails": {"id": "After"}}]}'),
        )
        for name, base, head in cases:
            with self.subTest(output_format=name):
                output = self.compare_reports(markdown, markdown, format_changes={name.lower(): (base, head)})
                self.assertEqual(output.splitlines()[-3:], ["### cc-auto.json", "", f"- {name} output changed."])
                self.assertNotIn("No report text changed", output)

    # Why: #1513
    def test_a_first_screen_change_is_named_even_when_the_full_reports_match(self):
        output = self.compare_reports("The report.", "The report.",
                                      format_changes={report_size.SCREEN: ("1. Share code", "1. Publish code")})
        self.assertEqual(output.splitlines()[-3:], ["### cc-auto.json", "", "- First screen changed."])
        self.assertNotIn("No report text changed", output)

    # Why: #1513
    def test_a_code_move_fails_when_any_output_changes(self):
        same = "--require-same-reports"
        self.assertIn("No report text changed", self.compare_reports("Same.", "Same.", options=[same]))
        empty = '{"risks": [], "inspection_gaps": []}'
        changed = empty[:-1] + ', "label": "After"}'
        cases = {"markdown": ("Before.", "After."), "json": (empty, changed), "sarif": (empty, changed),
                 report_size.SCREEN: ("Before.", "After.")}
        self.assertEqual(set(cases), set(report_size.OUTPUTS))
        for name, change in cases.items():
            with self.subTest(output=name), self.assertRaisesRegex(SystemExit, "first screens or exit statuses changed"):
                self.compare_reports("Same.", "Same.", format_changes={name: change}, options=[same])
        with self.assertRaisesRegex(SystemExit, "first screens or exit statuses changed"):
            self.compare_reports("Same.", "Same.", options=[same], statuses=(0, 2))

    # Why: #1513
    def test_only_code_fingerprints_are_left_out_of_the_provenance_comparison(self):
        def report(**changes):
            return json.dumps({"risks": [], "inspection_gaps": [], "provenance": {
                "tool_revision": "sha256:" + "a" * 64, "rules_revision": "sha256:" + "a" * 64,
                "source_revision": "a" * 40, "source_status": "checkout commit",
                "local_modifications": "not checked", **changes}})

        moved = report(tool_revision="sha256:" + "b" * 64, rules_revision="sha256:" + "b" * 64, source_revision="b" * 40)
        self.assertIn("No report text changed", self.compare_reports(
            "Same.", "Same.", format_changes={"json": (report(), moved)}))
        for change in ({"local_modifications": "checked"}, {"source_status": "revision unknown"},
                       {"tool_revision": None}, {"rules_revision": ""}, {"source_revision": None}):
            with self.subTest(change=change):
                self.assertIn("- JSON output changed.", self.compare_reports(
                    "Same.", "Same.", format_changes={"json": (report(), report(**change))}))

    # Why: #1513
    def test_a_boolean_changed_to_a_number_counts_as_a_change(self):
        for name in ("json", "sarif"):
            before, after = (f'{{"risks": [], "inspection_gaps": [], "complete": {value}}}' for value in ("true", "1"))
            with self.subTest(output=name), self.assertRaisesRegex(SystemExit, "first screens or exit statuses changed"):
                self.compare_reports("Same.", "Same.", format_changes={name: (before, after)},
                                     options=["--require-same-reports"])

    # Why: #1513
    def test_only_links_to_the_scanned_revision_match_across_revisions(self):
        old, new = "a" * 40, "b" * 40
        formats = {"json": tuple(json.dumps({"risks": [], "inspection_gaps": [], "provenance": {"source_revision": revision}})
                                 for revision in (old, new))}
        cases = ((report_size.SOURCE, True), ("https://github.com/example/docs/blob/", False), ("blob/", False))
        for prefix, matches in cases:
            with self.subTest(prefix=prefix):
                output = self.compare_reports(f"See {prefix}{old}/a.md", f"See {prefix}{new}/a.md", format_changes=formats)
                self.assertEqual("No report text changed" in output, matches)
        for before, after in ((f"See {report_size.SOURCE}{old}/a.md", f"See {report_size.SOURCE}a.md"),
                              ("Made by stay-safe `123abcd` · report format 3", "Made by stay-safe · report format 3")):
            with self.subTest(lost=before):
                self.assertNotIn("No report text changed", self.compare_reports(before, after, format_changes=formats))
        pin = f"See {report_size.SOURCE}{'c' * 40}/a.md"
        self.assertNotIn("No report text changed",
                         self.compare_reports(pin, pin.replace("c" * 40, "d" * 40), format_changes=formats))

    # Why: #1513
    def test_a_report_that_prints_the_revision_marker_stops_the_comparison(self):
        for name in report_size.OUTPUTS:
            text = json.dumps({"risks": [], "inspection_gaps": [], "note": report_size.REVISION})
            with self.subTest(output=name), self.assertRaisesRegex(SystemExit, "uses as a marker"):
                self.compare_reports("Same.", "Same.", format_changes={name: (text, text)})

    # Why: #1513
    def test_a_project_fixture_is_written_with_its_real_names_and_characters(self):
        with TemporaryDirectory() as directory:
            fixture = ROOT / "tests" / "report_comparison_fixtures" / "cc-instructions.project"
            project = report_size.write_project(fixture, Path(directory) / "project")
            self.assertEqual((project / "CLAUDE.local.md").read_bytes(),
                             "Run the tests.\u200b\u202e Then stop.\n".encode("utf-8"))
            self.assertTrue((project / ".claude" / "skills" / "release" / "SKILL.md").is_file())
            other = report_size.write_project(report_size.FIXTURES / "cc-multi-warning.project", Path(directory) / "other")
            self.assertEqual((other / "CLAUDE.md").read_bytes(),
                             b"\xff\xfe" + "Example instruction.\n".encode("utf-16-le"))
        _, (_, report, _, _) = report_size.measure(ROOT, fixture)
        self.assertLessEqual({"hidden_instruction_text", "forked_skill_hooks", "unenforced_push_instruction"},
                             {risk["rule"] for risk in report["risks"]})

    # Why: #1513
    def test_fixtures_in_both_folders_need_different_names(self):
        with TemporaryDirectory() as directory:
            folders = [Path(directory) / name for name in ("fixtures", "report_comparison_fixtures")]
            for folder in folders:
                folder.mkdir()
                (folder / "cc-auto.json").touch()
            with patch.object(report_size, "FIXTURES", folders[0]), patch.object(sys, "argv", ["report_size.py"]), \
                    redirect_stderr(StringIO()) as errors, self.assertRaises(SystemExit):
                report_size.main()
            self.assertIn("two fixtures share a name: cc-auto.json", errors.getvalue())

    # Why: #1513
    def test_shared_rules_can_only_shrink_after_the_first_claim_moves(self):
        with TemporaryDirectory() as directory:
            checkout = Path(directory)
            (checkout / "stay_safe").mkdir()
            source = 'RULES = (Rule("first", "", ()), Rule("second", "", ()))'
            (checkout / "stay_safe" / "rules.py").write_text(source, encoding="utf-8")
            self.assertIsNone(report_size.allowed_shared_rules(checkout))
            (checkout / "stay_safe" / "claims").mkdir()
            self.assertEqual(report_size.allowed_shared_rules(checkout), {"first", "second"})
        current = report_size.shared_rules(ROOT)
        with patch.object(report_size, "allowed_shared_rules", return_value={*current, "already_moved"}):
            self.compare_reports("Same.", "Same.")
        with patch.object(report_size, "allowed_shared_rules", return_value=set(current[1:])), \
                self.assertRaisesRegex(SystemExit, f"not stay_safe/rules.py: {current[0]}$"):
            self.compare_reports("Same.", "Same.")

    # Why: #1513
    def test_fixtures_show_each_secret_finding(self):
        expected = {"cc-sandbox.json": {"environment_credentials"},
                    "codex-tools.toml": {"environment_inheritance", "inline_bearer_token"}}
        for name, rules in expected.items():
            with self.subTest(fixture=name):
                _, (_, report, _, screen) = report_size.measure(ROOT, ROOT / "tests" / "report_comparison_fixtures" / name)
                self.assertLessEqual(rules, {risk["rule"] for risk in report["risks"]})
                self.assertIn("See it all:", screen)

    # Why: #1301
    def test_wrapped_titles_count_as_repeats_in_the_table_and_change_details(self):
        title = "Review the permissions before you run commands in a shared project"
        for detail, overview in (
            (f"**{title}.**", f"1. [{title}](#finding-1)"),
            (f"*{title}.*", f"- [{title}](#finding-1) — Review this setting"),
        ):
            with self.subTest(detail=detail, overview=overview):
                output = self.compare_reports(title, "\n".join([title, detail, overview]))
                row = next(line for line in output.splitlines() if line.startswith("| cc-auto.json |"))
                self.assertEqual([cell.strip() for cell in row.strip("|").split("|")[-4:]], ["2", "+2", "0", "0"])
                self.assertIn(f"### cc-auto.json\n\n- Repeated 3 times: {title}", output)
