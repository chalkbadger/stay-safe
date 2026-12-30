import io
import json
import os
from unittest.mock import patch

from stay_safe import claude_report
from stay_safe.cli import main
from tests.support import FEEDBACK, closing_line, ConfigCase, agent_home, copy_checkout, run_checkout, run_home, section
from tests.split_parts_support import COMPLETE


class StatusTests(ConfigCase):
    # Why: #231
    def test_app_tool_ai_reviewer_is_named_and_explains_policy_limits(self):
        checkout = copy_checkout(self.root / "checkout")
        base = COMPLETE + '[apps.calendar.tools."events/read"]\n'
        field = 'apps.calendar.tools."events/read".approvals_reviewer'
        named = (f"config-1: {field} requests AI review if this tool needs approval. "
                 "A policy can require human review. The effective reviewer was not checked.")
        generic = "config-1: tools contains fields outside reader coverage; their values were withheld."
        wording = ("If this tool needs approval, your file asks Codex to have an AI reviewer approve or deny "
                   "the request. Your organization can limit who may review requests. For example, if its policy "
                   "allows only human review, Codex may ask you to decide. Stay-safe can’t tell from this file "
                   "which policy applies to your run.")
        unknown = 'future_field="private-test-value"\n'
        for settings, expected in (
            ('approvals_reviewer="auto_review"', [named]),
            ('approvals_reviewer="guardian_subagent"', [named]),
            (unknown + 'approvals_reviewer="auto_review"', [named, generic]),
            (unknown, [generic]),
            ('approvals_reviewer="user"', []),
            (unknown + 'approvals_reviewer="user"', [generic]),
            ('approvals_reviewer="private-test-value"', [generic]),
            ('approvals_reviewer=["private-test-value"]', [generic]),
            ("", []),
        ):
            with self.subTest(settings=settings):
                path = str(self.config(base + settings))
                machine = run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root)
                human = run_checkout(checkout, "--config", path, "--format", "markdown", cwd=self.root)
                self.assertCountEqual(json.loads(machine.stdout)["inspection_gaps"], expected)
                unchecked = section(human.stdout, "Not checked")
                self.assertEqual(f"**Not checked: `{field}`.** {wording}" in unchecked, named in expected)
                self.assertEqual("Codex added this tool setting in 0.172.0." in unchecked, named in expected)
                self.assertEqual("some `tools` settings" in unchecked, generic in expected)
                for run in (machine, human):
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)) if expected else (0, ""))
                    self.assertNotIn("private-test-value", run.stdout)

    def test_app_auto_reviewer_is_named_as_unchecked(self):
        app = COMPLETE + 'shell_environment_policy={inherit="none"}\n[apps.calendar]\ndefault_tools_approval_mode="prompt"\n'
        gap = ("config-1: App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls "
               "instead of asking you.")
        cases = [(app + 'approvals_reviewer="auto_review"\n', [gap]),
                 (app + 'approvals_reviewer="guardian_subagent"\n', [gap]),
                 (app.replace("[apps.calendar]", '[apps._default]\napprovals_reviewer="auto_review"\n[apps.calendar]'), [gap]),
                 (app + 'approvals_reviewer="user"\n', []),
                 (app, [])]
        checkout = copy_checkout(self.root / "checkout")
        for text, expected in cases:
            with self.subTest(config=text):
                path = str(self.config(text))
                human = run_checkout(checkout, "--config", path, cwd=self.root)
                report = json.loads(run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root).stdout)
                self.assertEqual(report["inspection_gaps"], expected)
                self.assertEqual((human.returncode, human.stderr), (2, closing_line(human.stdout)) if expected else (0, ""))
                if expected:
                    self.assertIn("**Not checked: an app's approval reviewer.**", section(human.stdout, "Not checked"))

    def test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place(self):
        base = COMPLETE + 'shell_environment_policy={inherit="none"}\n[apps._default]\napprovals_reviewer="auto_review"\n'
        app = '[apps.calendar]\ndefault_tools_approval_mode="prompt"\n'
        advice = ("Check the reviewer on the App and on `apps._default`. If you remove the App's override, the App can "
                  "still inherit automatic review from `apps._default`.")
        gap = ("config-1: App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls "
               "instead of asking you.")
        checkout = copy_checkout(self.root / "checkout")
        overrides = ('[apps.calendar.links.account]\napprovals_reviewer="user"\n'
                     '[apps.calendar.tools.read]\napprovals_reviewer="user"\n')
        account_gap = "config-1: Per-account app policy is not evaluated; account identifiers were withheld."
        for name, text, expected in (("before", base + app + 'approvals_reviewer="auto_review"\n', [gap]),
                                     ("after", base + app, [gap]),
                                     ("specific", base + app + overrides, sorted([gap, account_gap]))):
            with self.subTest(run=name):
                path = str(self.config(text, f"{name}.toml"))
                human = run_checkout(checkout, "--config", path, cwd=self.root)
                report = json.loads(run_checkout(checkout, "--config", path, "--format", "json", cwd=self.root).stdout)
                self.assertEqual(report["inspection_gaps"], expected)
                self.assertEqual((human.returncode, human.stderr), (2, closing_line(human.stdout)))
                unchecked = section(human.stdout, "Not checked")
                self.assertIn("**Not checked: an app's approval reviewer.**", unchecked)
                self.assertIn("Check the tool and linked account first.", unchecked)
                self.assertIn(advice, unchecked)
                self.assertNotIn("main reviewer", human.stdout)

    # Why: #350
    def test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked(self):
        checkout = copy_checkout(self.root / "checkout")
        one = self.config(COMPLETE + 'shell_environment_policy.inherit="none"\nprivate_key = "secret-value"\n',
                          "private-input-name.toml")
        three = self.config('private_key = "secret-value"\n', "private-three.toml")
        problem = self.config(COMPLETE + 'shell_environment_policy.inherit="none"\n[mcp_servers.demo]\n'
                              'command = "fixture-server"\nhttp_headers = { A = "b" }\n', "private-problem.toml")
        both = self.config(COMPLETE + 'shell_environment_policy.inherit="none"\nprivate_key = "secret-value"\n'
                           '[mcp_servers.demo]\ncommand = "fixture-server"\nhttp_headers = { A = "b" }\n',
                           "private-both.toml")
        cases = (
            (one, ["--format", "markdown"], "Not checked (1)", "1 thing not checked. See Not checked in the report.\n"),
            (one, ["--save"], "Not checked (1)", "1 thing not checked. See Not checked in the report.\n"),
            (three, ["--format", "markdown"], "Not checked (3)", "3 things not checked. See Not checked in the report.\n"),
            (one, ["--format", "json"], 1, "1 thing not checked. See inspection_gaps in the report.\n"),
            (three, ["--format", "json"], 3, "3 things not checked. See inspection_gaps in the report.\n"),
            (three, ["--format", "sarif"], 3, "3 things not checked. See toolExecutionNotifications in the report.\n"),
            (problem, ["--format", "markdown"], "Problems in your config file (1)",
             "1 config problem. See Problems in your config file in the report.\n"),
            (both, ["--format", "markdown"], "Problems in your config file (1)",
             "1 config problem and 1 thing not checked. "
             "See Problems in your config file and Not checked in the report.\n"),
            (problem, ["--format", "json"], 1, "1 config problem. See inspection_gaps in the report.\n"),
            (problem, ["--format", "sarif"], 1, "1 config problem. See toolExecutionNotifications in the report.\n"),
            (both, ["--format", "json"], 2,
             "1 config problem and 1 thing not checked. See inspection_gaps in the report.\n"),
            (both, ["--format", "sarif"], 2,
             "1 config problem and 1 thing not checked. See toolExecutionNotifications in the report.\n"),
        )
        for config, args, shown, expected in cases:
            with self.subTest(config=config.name, args=args):
                run = run_checkout(checkout, "--config", str(config), *args, cwd=self.root)
                self.assertEqual((run.returncode, run.stderr), (2, expected))
                self.assertNotIn("incomplete", run.stderr.lower())
                self.assertNotIn(expected.strip(), run.stdout)
                for secret in (str(config), config.stem, "secret-value"):
                    self.assertNotIn(secret, run.stdout + run.stderr)
                if "json" in args:
                    self.assertEqual(len(json.loads(run.stdout)["inspection_gaps"]), shown)
                elif "sarif" in args:
                    notes = json.loads(run.stdout)["runs"][0]["invocations"][0]["toolExecutionNotifications"]
                    self.assertEqual(len(notes), shown)
                else:
                    self.assertIn(f"## {shown}", run.stdout)

    # Why: #350
    def test_one_closing_line_counts_the_unchecked_things_of_every_report_in_the_run(self):
        self.require_no_system_folder()
        checkout = copy_checkout(self.root / "checkout")
        (self.root / ".codex").mkdir()
        (self.root / ".codex" / "config.toml").write_text(
            COMPLETE + 'shell_environment_policy.inherit="none"\nprivate_key = "secret-value"\n', encoding="utf-8")
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text(
            '{"permissions": {"defaultMode": "secret-value"}}', encoding="utf-8")
        work = self.root / "work"
        work.mkdir()
        args = ("--agent", "codex", "--agent", "claude")
        env = {"HOME": str(self.root)}
        reports = json.loads(run_checkout(checkout, *args, "--format", "json", cwd=work, env=env).stdout)["reports"]
        counts = [len(report["inspection_gaps"]) for report in reports]
        self.assertEqual([report["harness"] for report in reports], ["Codex", "Claude Code"])
        self.assertTrue(all(counts), counts)
        total = sum(counts)
        markdown_line = f"{total} things not checked. See Not checked and Claude Code not checked in the report.\n"
        cases = (
            (["--format", "markdown"], markdown_line),
            (["--save"], markdown_line),
            (["--format", "json"], f"{total} things not checked. See inspection_gaps in the report.\n"),
            (["--format", "sarif"], f"{total} things not checked. See toolExecutionNotifications in the report.\n"),
        )
        for options, expected in cases:
            with self.subTest(options=options):
                run = run_checkout(checkout, *args, *options, cwd=work, env=env)
                self.assertEqual((run.returncode, run.stderr), (2, expected))
                self.assertNotIn("secret-value", run.stdout + run.stderr)
                if "sarif" in options:
                    notes = [note for sarif_run in json.loads(run.stdout)["runs"]
                             for note in sarif_run["invocations"][0]["toolExecutionNotifications"]]
                    self.assertEqual(len(notes), total)
                elif "json" not in options:
                    self.assertIn(f"\n## Not checked ({counts[0]})\n", run.stdout)
                    self.assertIn("\n## Claude Code not checked\n", run.stdout)

    # Why: #350
    def test_claude_code_closing_line_names_the_claude_code_not_checked_heading(self):
        checkout = copy_checkout(self.root / "checkout")
        config = self.root / "private-claude.json"
        config.write_text('{"permissions": {"defaultMode": "secret-value"}, "sandbox": 5}', encoding="utf-8")
        args = ("--agent", "claude", "--config", str(config))
        report = json.loads(run_checkout(checkout, *args, "--format", "json", cwd=self.root).stdout)
        total = len(report["inspection_gaps"])
        self.assertGreater(total, 1)
        for options in (["--format", "markdown"], ["--save"]):
            with self.subTest(options=options):
                run = run_checkout(checkout, *args, *options, cwd=self.root)
                self.assertEqual((run.returncode, run.stderr),
                                 (2, f"{total} things not checked. See Claude Code not checked in the report.\n"))
                self.assertIn("\n## Claude Code not checked\n", run.stdout)
                self.assertNotIn("\n## Not checked", run.stdout)
                self.assertNotIn("secret-value", run.stdout + run.stderr)

    # Why: #350
    def test_complete_reports_get_no_closing_line(self):
        checkout = copy_checkout(self.root / "checkout")
        config = self.config(COMPLETE)
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                run = run_checkout(checkout, "--config", str(config), "--format", format_name, cwd=self.root)
                self.assertEqual((run.returncode, run.stderr), (0, ""))

    # Why: #1601
    def test_fail_on_findings_ignores_startup_flags_but_counts_live_bypass(self):
        settings = self.config('{"permissions":{"defaultMode":"default"}}', "settings.json")
        for live, count, expected in ((None, "0 findings", 0), ("bypassPermissions", "1 finding", 3)):
            with self.subTest(live=live), patch.dict(os.environ, {"CLAUDECODE": "1"}), \
                    patch("stay_safe.claude_startup.running_options", return_value=[b"--dangerously-skip-permissions"]), \
                    patch("stay_safe.claude_startup.live_mode", return_value=live):
                report = claude_report.inspect([settings], discovered=True)
                for fmt in (None, "json", "sarif"):
                    args = ["--agent", "claude", "--fail-on-findings"]
                    if fmt:
                        args.extend(["--format", fmt])
                    with self.subTest(format=fmt), patch("stay_safe.cli.discover_runs", return_value=[(report, {})]), \
                            patch("sys.stdout", io.StringIO()) as output, patch("sys.stderr", io.StringIO()) as errors:
                        status = main(args if fmt else ["--full", *args])
                        self.assertEqual((status, errors.getvalue()), (expected, ""))
                        if fmt is None:
                            text = output.getvalue()
                            self.assertIn("Started with `--dangerously-skip-permissions`.",
                                          section(text, "This session's start-up flags"))
                            self.assertIn(f"{count}, 0 things not checked.", text)
                            if live:
                                self.assertIn("Claude Code reported bypass mode before this scan",
                                              section(text, "Claude Code findings"))

    # Why: #1537
    def test_fail_on_findings_counts_codex_when_claude_code_is_clean(self):
        home = agent_home(self.root, codex=COMPLETE + 'shell_environment_policy.inherit="none"\n',
                          claude='{"permissions":{"defaultMode":"default"}}')
        work = home / "work"
        work.mkdir()
        args = ("--agent", "claude", "--agent", "codex", "--format", "json")
        normal = run_home(home, *args, cwd=work)
        self.assertEqual((normal.returncode, normal.stderr), (0, ""))
        codex, claude = json.loads(normal.stdout)["reports"]
        self.assertEqual((codex["harness"], claude["harness"]), ("Codex", "Claude Code"))
        self.assertIn("legacy_sandbox_credential_reads", [risk["rule"] for risk in codex["risks"]])
        self.assertEqual(claude["risks"], [])
        flagged = run_home(home, *args, "--fail-on-findings", cwd=work)
        self.assertEqual((flagged.returncode, flagged.stderr), (3, ""))
        self.assertEqual(flagged.stdout, normal.stdout)

    # Why: #1537
    def test_fail_on_findings_keeps_the_gap_counts_and_report(self):
        checkout = copy_checkout(self.root / "checkout")
        config = self.config(COMPLETE + 'shell_environment_policy.inherit="none"\nprivate_key="secret-value"\n'
                             '[mcp_servers.demo]\ncommand="fixture-server"\nhttp_headers={A="b"}\n')
        sibling = self.config(COMPLETE + 'shell_environment_policy.inherit="none"\n', "valid.toml")
        args = ("--config", str(config), "--config", str(sibling), "--format", "json")
        line = "1 config problem and 1 thing not checked. See inspection_gaps in the report.\n"
        normal = run_checkout(checkout, *args, cwd=self.root)
        self.assertEqual((normal.returncode, normal.stderr), (2, line))
        self.assertIn("legacy_sandbox_credential_reads", [risk["rule"] for risk in json.loads(normal.stdout)["risks"]])
        self.assertNotIn("secret-value", normal.stdout)
        flagged = run_checkout(checkout, *args, "--fail-on-findings", cwd=self.root)
        self.assertEqual((flagged.returncode, flagged.stderr), (3, line))
        self.assertEqual(flagged.stdout, normal.stdout)

    # Why: #1537
    def test_fail_on_findings_clears_after_removing_the_command(self):
        checkout = copy_checkout(self.root / "checkout")
        settings = {"permissions": {"defaultMode": "default"}}
        command = {"id": "seed", "name": "sample", "command": "private-command"}
        for extra, rule, status, line in (
            ({"sshHostCommands": [command]}, "configured_program", 3, ""),
            ({"private_key": "secret-value"}, None, 2, "1 thing not checked. See inspection_gaps in the report.\n"),
            ({}, None, 0, ""),
        ):
            with self.subTest(status=status):
                config = self.config(json.dumps({**settings, **extra}), "settings.json")
                args = ("--agent", "claude", "--config", str(config), "--format", "json")
                normal = run_checkout(checkout, *args, cwd=self.root)
                self.assertEqual((normal.returncode, normal.stderr), (2 if line else 0, line))
                self.assertEqual([risk["rule"] for risk in json.loads(normal.stdout)["risks"]], [rule] if rule else [])
                self.assertNotIn("private-command", normal.stdout)
                self.assertNotIn("secret-value", normal.stdout)
                flagged = run_checkout(checkout, *args, "--fail-on-findings", cwd=self.root)
                self.assertEqual((flagged.returncode, flagged.stderr), (status, line))
                self.assertEqual(flagged.stdout, normal.stdout)

    # Why: #350, #619
    def test_invalid_arguments_print_no_report_and_exit_1(self):
        checkout = copy_checkout(self.root / "checkout")
        config = str(self.config(COMPLETE))
        cases = (
            (["--unknown"], "Invalid arguments. Use --help.\n"),
            (["--config", config, "--format", "sarif", "--sarif-repo-locations"],
             "Invalid arguments. Use --help.\n"),
            (["--format", "yaml"], "Invalid arguments. Use --help.\n"),
            (["--format", "json", "--save"], "--save can't be combined with --format json. Use --help.\n"),
            (["--config", config, "--agent", "codex", "--agent", "claude"],
             "--config needs one --agent: choose codex or claude.\n"),
            (["--check-env", "--config", config], "Use --check-env on its own for a private check.\n"),
        )
        for args, message in cases:
            with self.subTest(args=args):
                run = run_checkout(checkout, *args, cwd=self.root)
                self.assertEqual((run.returncode, run.stdout, run.stderr), (1, "", message + FEEDBACK))

    # Why: #619
    def test_help_omits_the_retired_sarif_location_option(self):
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--help", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("{markdown,json,sarif}", run.stdout)
        self.assertNotIn("--sarif-repo-locations", run.stdout)

    def test_report_is_flushed_before_the_explanation_is_written(self):
        config = self.config("")
        events = []

        class Output(io.StringIO):
            def flush(self):
                events.append(("flushed", self.getvalue()))

        class Errors(io.StringIO):
            def write(self, text):
                events.append(("stderr", text))
                return super().write(text)

        with patch("sys.stdout", Output()), patch("sys.stderr", Errors()):
            status = main(["--config", str(config), "--format", "json"])
        self.assertEqual(status, 2)
        self.assertEqual([kind for kind, text in events], ["flushed", "stderr"])
        self.assertTrue(json.loads(events[0][1])["inspection_gaps"])
        self.assertEqual(events[1][1], closing_line(events[0][1]))
