from stay_safe.report import inspect, render
from tests.report_support import ReportLayoutCase
from tests.support import section, without_rule_links


class ServerSettingsTests(ReportLayoutCase):
    # Why: #347
    def test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits(self):
        settings = ('approval_policy = "on-request"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\n'
                    'shell_environment_policy.inherit = "none"\n'
                    '[mcp_servers.docs]\ncommand = "fixture-program"\nenabled = {}\n'
                    '[mcp_servers.calendar]\nurl = "https://fixture.invalid"\nenabled = {}\n')
        for docs, calendar, broken in (('"false"', '"false"', {"docs", "calendar"}),
                                      ("false", '"false"', {"calendar"}), ("false", "false", set())):
            with self.subTest(broken=broken):
                run = self.run_cli(settings.format(docs, calendar))
                self.assertEqual(run.returncode, 2 if broken else 0)
                opening, heading, details = run.stdout.partition("## Findings (0)" if broken else "## Findings (1)")
                self.assertTrue(heading)
                total = len(broken)
                prefix = {2: "2 config problems, ", 1: "1 config problem, ", 0: ""}[total]
                self.assertIn(prefix + ("0 findings" if broken else "1 finding") + ", 0 things not checked.", opening.splitlines())
                self.assertEqual("Codex can't load your config file" in run.stdout, bool(broken))
                self.assertEqual("## Problems in your config file" in opening, bool(broken))
                if broken:
                    problems = section(run.stdout, "Problems in your config file")
                    self.assertIn("remove the quotes", problems.lower())
                for name in ("docs", "calendar"):
                    location = f"`[mcp_servers.{name}]`"
                    if name in broken:
                        self.assertEqual(problems.count(location), 1)
                        self.assertIn(f"Under {location}, remove the quotes and use `enabled = false` "
                                      "to turn the server off.", problems)
                    else:
                        self.assertNotIn(location, opening)
                        self.assertIn(f"MCP server `{name}`: off", details)
                self.assertNotIn("fixture-program", run.stdout)
                self.assertNotIn("fixture.invalid", run.stdout)

    def server_switch_report(self, value):
        settings = ('[mcp_servers."team.git"]\nurl = "https://fixture.invalid"\nenabled = ')
        return render(inspect([self.config(settings + value)]))

    # Why: #347
    def test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on(self):
        problem = section(self.server_switch_report('"true"'), "Problems in your config file")
        self.assertIn('Under `[mcp_servers."team.git"]`, remove the quotes and use `enabled = true` '
                      'to turn the server on.', problem)
        self.assertNotIn("`enabled = false`", problem)

    # Why: #347
    def test_an_unrecognized_switch_value_offers_both_unquoted_choices(self):
        for value in ('"private-setting-value"', '["private-setting-value"]', "1"):
            with self.subTest(value=value):
                report = self.server_switch_report(value)
                problem = section(report, "Problems in your config file")
                self.assertIn('Under `[mcp_servers."team.git"]`, use `enabled = false` to turn the server off '
                              'or `enabled = true` to turn it on.', problem)
                self.assertIn("unquoted", problem)
                self.assertNotIn("private-setting-value", report)

    # Why: #347
    def test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name(self):
        config = self.config('[mcp_servers]\nother = 1\n[mcp_servers.visible]\nurl = "example"\n'
                             '[mcp_servers."sk-private-first"]\nenabled = "false"\n'
                             '[mcp_servers."sk-private-second"]\nenabled = "true"\n')
        report = render(inspect([config]))
        problems = section(report, "Problems in your config file")
        self.assertIn("server table 2 (name withheld), remove the quotes and use `enabled = false`", problems)
        self.assertIn("server table 3 (name withheld), remove the quotes and use `enabled = true`", problems)
        self.assertNotIn("sk-private", report)

    # Why: #347
    def test_rejected_server_header_opens_with_the_edit_and_counts_once(self):
        settings = ('approval_policy = "on-request"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\n'
                    'shell_environment_policy.inherit = "none"\n[mcp_servers."team.git"]\n'
                    'command = "fixture-program"\nhttp_headers = { Accept = "private-value" }\n')
        run = self.run_cli(settings)
        self.assertEqual(run.returncode, 2)
        opening, heading, details = run.stdout.partition("## Findings (0)")
        self.assertTrue(heading)
        self.assertIn("1 config problem, 0 findings, 0 things not checked.", opening)
        self.assertIn("## Problems in your config file (1)", opening)
        self.assertIn("The `team.git` server uses `command` to start a program", opening)
        self.assertIn("only to servers that connect over HTTP", opening)
        self.assertIn('remove `http_headers` from `[mcp_servers."team.git"]`', opening)
        self.assertIn("## Not checked (0)", details)
        self.assertNotIn("http_headers", details.split("## Your setup")[0])
        self.assertNotIn("private-value", run.stdout)
        fixed = self.run_cli(settings.split("http_headers")[0])
        self.assertIn("Rule `legacy_sandbox_credential_reads`", without_rule_links(fixed.stdout))

    # Why: #347
    def test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program(self):
        settings = ('approval_policy = "on-request"\napprovals_reviewer = "user"\nshell_environment_policy.inherit = "none"\n'
                    '[mcp_servers.git]\ncommand = "fixture-program"\n')
        for header, counts, total in (("http_headers = {}\n", "1 config problem, 0 findings", 0),
                                      ("", "2 findings", 2)):
            with self.subTest(header=header):
                run = self.run_cli(settings + header)
                self.assertEqual(run.returncode, 2)
                opening, heading, details = run.stdout.partition(f"## Findings ({total})")
                self.assertTrue(heading)
                self.assertIn(counts + ", 1 thing not checked.", opening)
                self.assertIn("Which folders can Codex change?", opening)
                self.assertIn("leaves `sandbox_mode` unset", opening)
                self.assertIn("`/status`", opening)
                self.assertIn("folders the session can write to", opening)
                self.assertIn("## Not checked (1)", details)
                self.assertEqual("After fixing" in opening, bool(header))
                self.assertEqual("Problems in your config file" in opening, bool(header))
                self.assertEqual("remove `http_headers` from `[mcp_servers.git]`" in opening, bool(header))
                self.assertEqual("[Start the program for `mcp_servers.git`](#finding-" in opening, not header)
                self.assertEqual("Your `git` MCP server can start a program on your computer." in details, not header)

    # Why: #347
    def test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction(self):
        settings = 'approval_policy = "on-request"\napprovals_reviewer = "user"\nshell_environment_policy.inherit = "none"\n'
        broken = self.config(settings + '[mcp_servers.git]\ncommand = "fixture-program"\nhttp_headers = {}\n', "a.toml")
        valid = self.config(settings, "b.toml")
        for paths in ([broken, valid], [valid, broken]):
            with self.subTest(first=paths[0].name):
                opening = render(inspect(paths)).split("## Findings (", 1)[0]
                for index, path in enumerate(paths, 1):
                    start = f"**Which folders can Codex change?** `config-{index}`"
                    question = next(p for p in opening.split("\n\n") if p.startswith(start))
                    self.assertIn("`/status`", question)
                    self.assertEqual("After fixing" in question, path == broken)
