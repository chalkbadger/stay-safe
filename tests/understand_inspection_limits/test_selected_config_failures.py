from tests.support import without_rule_links
"""Issue #16: selected-file failures say which fix to try without exposing private input."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.codex import open_input
from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, closing_line, agent_home, run_home, section

MISSING = 'Selected config file is missing. Check the path supplied to --config.'
SYMLINK = 'Selected config file is a symlink and was not followed. Select its target file explicitly with --config.'
UNREADABLE = 'Selected config file could not be read. Check its permissions and that it is a readable regular file.'
UTF8 = 'Selected config file is not valid UTF-8. Save a copy as UTF-8 and select it with --config.'
TOML = 'Selected config file is not valid TOML. Fix the TOML syntax locally, then run stay-safe again.'


class SelectedConfigFailureTests(ConfigCase, ReportRuns):
    # Why: #1172
    def test_missing_claude_settings_lead_with_not_assessed_and_keep_the_gap(self):
        home = agent_home(self.root)
        broken = self.config("{bad", "bad.json")
        for args, reason, advice in (
            ((), "~/.claude was not found; no files in it were inspected.",
             "python3 -m stay_safe --agent claude --config ./settings.json"),
            (("--config", str(broken)), "The JSON parser stopped at line 1.",
             "Check the syntax around that line and run again."),
        ):
            with self.subTest(args=args):
                run = run_home(home, "--agent", "claude", "--format", "markdown", *args, cwd=self.root,
                               STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual((run.returncode, run.stderr),
                                 (2, "1 thing not checked. See Claude Code not checked in the report.\n"))
                self.assertEqual(run.stdout.splitlines()[0], "# Claude Code: not assessed.")
                self.assertNotIn("0 findings", run.stdout)
                self.assertNotIn("## Claude Code findings", run.stdout)
                self.assertNotIn("None of stay-safe's rules matched", run.stdout)
                gap = section(run.stdout, "Claude Code not checked")
                self.assertIn(reason, gap)
                self.assertIn(advice, gap)

        folder = self.root / ".claude"
        folder.mkdir()
        (folder / "settings.local.json").write_text('{"disableAllHooks":true}', encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "markdown", "--check-local-hooks", cwd=self.root,
                       STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.stdout.splitlines()[:3],
                         ["# Claude Code configuration diagnostic", "", "0 findings, 2 things not checked."])
        self.assertIn("None of stay-safe's rules matched your Claude Code settings.",
                      section(run.stdout, "Claude Code findings"))

    # Why: #915
    def test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings(self):
        good = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                           'shell_environment_policy.inherit = "none"')
        invalid = ("config-1: Selected hooks file is not a valid JSON object. "
                   "Fix the JSON syntax locally, then run stay-safe again.")
        hook_prefix = '{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"demo","timeout":'
        for number in ("NaN", "Infinity", "-Infinity"):
            for content in ('{"description":' + number + '}',
                            hook_prefix + number + '}]}]}}'):
                with self.subTest(content=content):
                    path = self.config(content, "hooks.json")
                    out, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        status = main(["--config", str(path), "--config", str(good), "--format", "json"])
                    report = json.loads(out.getvalue())
                    self.assertEqual((status, err.getvalue(), report["inspection_gaps"]),
                                     (2, closing_line(out.getvalue()), [invalid]))
                    self.assertEqual(report["top_level_settings"], {"config-2": {
                        "interpreted": 3, "not_checked": 0, "not_recognized": 0}})
                    self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                                     [("legacy_sandbox_credential_reads", "config-2:sandbox_mode")])
                    self.assertEqual({entry["source"] for entry in report["catalog"]}, {"config-2"})
        path = self.config(hook_prefix + 'NaN}]}]}}', "hooks.json")
        run = self.run_cli("--config", str(path), "--config", str(good), "--format", "markdown")
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertIn("stay-safe read one file: your Codex settings (`config-2`).", run.stdout)
        self.assertIn("`config-2` has 3 top-level settings: stay-safe interpreted 3, lists 0 under Not checked "
                      "and doesn't recognize 0.", run.stdout)
        self.assertNotIn("`config-1` has", run.stdout)
        self.assertIn("The selected file isn't a valid JSON object.", section(run.stdout, "Not checked"))
        self.assertIn("Fix the JSON syntax locally, then run stay-safe again.", section(run.stdout, "Not checked"))

    # Why: #915
    def test_selected_hook_with_numeric_timeout_still_shows_the_program(self):
        path = self.config('{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"demo",'
                           '"timeout":10}]}]}}', "hooks.json")
        run = self.run_cli("--config", str(path), "--format", "json")
        report = json.loads(run.stdout)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertEqual(report["inspection_gaps"], ["config-1: Hook execution policy is outside reader coverage."])
        self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                         [("configured_program", "config-1:hooks.PreToolUse")])

    # Why: #369
    def test_denied_config_read_leaves_inheritance_unknown_for_that_file(self):
        path = self.config('[shell_environment_policy]\ninherit = "all"')
        title = "Stay-safe couldn't read your Codex config file."
        unknown = "Stay-safe can't tell from this file whether Codex passes variables such as `GITHUB_TOKEN` to commands."
        for discovered in (False, True):
            with self.subTest(discovered=discovered):
                with patch("stay_safe.codex.open_input", side_effect=PermissionError):
                    report = inspect([path], discovered=discovered)
                markdown = render(report, "markdown")
                self.assertEqual(report["risks"], [])
                self.assertIn(title, markdown.split("\n\n")[2])
                self.assertIn(f"**{title}** {unknown}", section(markdown, "Not checked"))
                self.assertIn("only `--check-env` in the Codex session you want to check", section(markdown, "Not checked"))
                self.assertNotIn("No Codex config file found", markdown)
        missing = render(inspect([self.root / "missing.toml"]), "markdown")
        self.assertIn("The selected file is missing.", section(missing, "Not checked"))
        self.assertNotIn("GITHUB_TOKEN", missing)
        self.assertNotIn("--check-env", missing)

    # Why: #16
    def test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats(self):
        good = self.config('approval_policy="never"\nsandbox_mode="read-only"', 'good.toml')
        missing = self.root / 'alice@example.com-missing.toml'
        denied = self.config('', 'alice@example.com-denied.toml')
        bad_utf8 = self.root / 'alice@example.com-encoding.toml'
        bad_utf8.write_bytes(b'# private-content-marker\n\xff')
        bad_toml = self.config('private-content-marker = "unterminated', 'alice@example.com-syntax.toml')
        linked = self.root / 'alice@example.com-link.toml'
        linked.symlink_to(good)
        dangling = self.root / 'alice@example.com-dangling.toml'
        dangling.symlink_to(missing)

        def permission_failure(path):
            if path == denied:
                raise PermissionError(13, 'private-error-marker', str(path))
            return open_input(path)

        cases = [(missing, MISSING, "file is missing"), (linked, SYMLINK, "file is a symlink"),
                 (dangling, SYMLINK, "file is a symlink"), (denied, UNREADABLE, "couldn't read"),
                 (bad_utf8, UTF8, "isn't valid UTF-8"), (bad_toml, TOML, "isn't valid TOML")]
        for path, expected, words in cases:
            for format_name in ('json', 'markdown'):
                with self.subTest(path=path.name, format=format_name):
                    stdout, stderr = io.StringIO(), io.StringIO()
                    with patch('stay_safe.codex.open_input', side_effect=permission_failure), redirect_stdout(stdout), redirect_stderr(stderr):
                        status = main(['--config', str(path), '--config', str(good), '--format', format_name])
                    text = stdout.getvalue()
                    self.assertEqual((status, stderr.getvalue()), (2, closing_line(stdout.getvalue())))
                    if format_name == 'json':
                        report = json.loads(text)
                        self.assertEqual(report['inspection_gaps'], ['config-1: ' + expected])
                        self.assertEqual({(risk['rule'], risk['entry']) for risk in report['risks']}, {
                            ('commands_without_prompts', 'config-2:approval_policy'),
                            ('legacy_sandbox_credential_reads', 'config-2:sandbox_mode'),
                            ('environment_inheritance', 'config-2:shell_environment_policy'),
                        })
                        self.assertEqual({e['source'] for e in report['catalog']}, {'config-2'})
                    else:
                        self.assertIn(words, text)
                        self.assertIn(expected.split('. ', 1)[1], text.replace('`', ''))
                        self.assertIn('**With these settings, Codex runs commands without asking you.**', text)
                        self.assertIn('**By default, Codex passes environment variables to the commands it runs.**', text)
                        self.assertIn('Rule `commands_without_prompts` · setting `config-2:approval_policy`', without_rule_links(text))
                        self.assertIn('Rule `environment_inheritance` · setting `config-2:shell_environment_policy`', without_rule_links(text))
                    for private in (str(self.root), 'alice@example.com', 'private-content-marker', 'private-error-marker'):
                        self.assertNotIn(private, text)
                    self.assertNotIn('readlink', text)

    # Why: #361
    def test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input(self):
        home = agent_home(self.root)
        selected = self.root / 'private-filename.json'
        missing = "**stay-safe couldn't find the file you selected.**"
        listing = "**This file contains a list. Claude Code settings need a JSON object.**"
        syntax = "**stay-safe couldn't read this file.** The JSON parser stopped at line {}."
        repair = "Check the syntax around that line and run again."
        broken = '{"private-content":\n\nprivate-content}'
        for content, reason, action in (
            (None, missing, "Check the path after `--config` and run again."),
            (broken, syntax.format(3), repair),
            ("\n\n" + broken, syntax.format(5), repair),
            ('[]', listing, "Check that you selected the settings file you meant to inspect."),
            ('["private-content"]', listing, "Check that you selected the settings file you meant to inspect."),
        ):
            with self.subTest(content=content):
                if content is not None:
                    selected.write_text(content, encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--config", str(selected))
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                gaps = section(run.stdout, "Claude Code not checked").split("\n\n", 1)[1]
                self.assertEqual(gaps, f"{reason}\n\n*What to do:* {action}\n\n*File `settings-1`*")
                for private in (str(self.root), selected.name, "private-content", "Expecting value"):
                    self.assertNotIn(private, run.stdout)

    # Why: #361
    def test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order(self):
        home = agent_home(self.root)
        missing = self.root / "private-missing.json"
        good = self.config('{"permissions":{"defaultMode":"plan"},"apiKeyHelper":"private-content"}', 'good.json')
        for first, second, gap_source, finding_source in (
            (missing, good, "settings-1", "settings-2"),
            (good, missing, "settings-2", "settings-1"),
        ):
            with self.subTest(gap_source=gap_source):
                run = run_home(home, "--agent", "claude", "--config", str(first), "--config", str(second))
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                gap = section(run.stdout, "Claude Code not checked")
                self.assertIn("**stay-safe couldn't find the file you selected.**", gap)
                self.assertIn(f"*File `{gap_source}`*", gap)
                self.assertIn(f"setting `{finding_source}:apiKeyHelper`", section(run.stdout, "Claude Code findings"))

    # Why: #499
    def test_claude_mode_omission_only_exits_two_when_a_check_fails(self):
        home = agent_home(self.root, claude="{}")
        empty = self.config("{}", "empty.json")
        invalid_mode = self.config('{"permissions":{"defaultMode":"private-unrecognized-mode"}}', "invalid.json")
        malformed = self.config("{\n", "malformed.json")
        unreadable = self.root / "unreadable.json"
        unreadable.mkdir()
        unrelated = self.config('{"sandbox":{"enabled":null}}', "unrelated.json")
        cases = (
            ((), None, None),
            (("--config", str(empty)), None, None),
            (("--config", str(empty), "--config", str(invalid_mode)),
             "settings-2: permissions.defaultMode is unsupported or invalid; its value was withheld.",
             "Set it to one of the modes in Claude Code's permission docs."),
            (("--config", str(empty), "--config", str(malformed)),
             "settings-2: The JSON parser stopped at line 2.", "Check the syntax around that line and run again."),
            (("--config", str(empty), "--config", str(unreadable)),
             "settings-2: Settings file is missing, unreadable, a symlink, or not a JSON object; raw errors were withheld.",
             "Check that the file exists, is readable and holds a JSON object"),
            (("--config", str(unrelated)), "settings-1: sandbox.enabled has an invalid boolean; its behavior is unknown.",
             "Set it to `true` or `false`."),
        )
        for args, gap, guidance in cases:
            status = 2 if gap else 0
            for output in ("markdown", "json"):
                with self.subTest(args=args, output=output):
                    run = run_home(home, "--agent", "claude", *args, "--format", output, cwd=self.root)
                    self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if gap else ""))
                    self.assertNotIn("private-unrecognized-mode", run.stdout)
                    if output == "json":
                        report = json.loads(run.stdout)
                        self.assertEqual(report["inspection_gaps"], [gap] if gap else [])
                        self.assertEqual(report["file_inspection"], "incomplete" if gap else "complete for supported fields")
                        self.assertEqual([entry["source"] for entry in report["catalog"]
                                          if entry["name"] == "permission_mode_omitted"], ["settings-1"])
                    elif gap:
                        self.assertIn("1 thing not checked.", run.stdout)
                        notes = section(run.stdout, "Claude Code not checked")
                        self.assertIn(guidance, notes)
                        self.assertNotIn("This file omits", notes)
                    elif args:
                        self.assertIn("0 things not checked.", run.stdout)
                        self.assertEqual(section(run.stdout, "Claude Code not checked"),
                         "stay-safe checked every Claude Code setting it supports in the files it read.")
                    else:
                        self.assertIn("1 thing not checked.", run.stdout)
                        self.assertIn("Scripts started in auto mode", section(run.stdout, "Claude Code not checked"))
