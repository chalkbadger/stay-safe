import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items


FULL = 'default_permissions = ":danger-full-access"\n'
PROFILE_GAP = ("config-1: Named permission profiles are outside reader coverage; sandbox settings are not "
               "effective-permission evidence.")
CONFLICT_GAP = "config-1: default_permissions and sandbox_mode conflict; effective sandbox selection is unknown."
SANDBOX_OFF = "**Your config turns off Codex’s sandbox.**"
PROFILE_ADVICE = ('*What to do:* Set `default_permissions = ":workspace"` for everyday work (commands can write in '
                  'your workspace). For a repository you don\'t trust yet, use `default_permissions = ":read-only"` '
                  "(commands can't write files). Keep full access only if the task needs to change files you cannot "
                  "limit to specific folders.")
PROFILE_EDIT = ('*Change it:* near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to set '
                '`default_permissions = ":workspace"`; show only what you change."')


class FullAccessProfileTests(ConfigCase):
    def report(self, text):
        return inspect([self.config(text)])

    def risks(self, report):
        return [(r["rule"], r["entry"]) for r in report["risks"]]

    def finding(self, markdown, rule):
        return next(item for item in finding_items(markdown) if f"*Rule `{rule}` · " in item)

    def test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions(self):
        for extra, gaps, unchecked in [("", [], 0), ("[permissions.locked]\n", [PROFILE_GAP], 1)]:
            with self.subTest(extra=extra):
                report = self.report('approval_policy = "on-request"\n' + FULL + extra)
                self.assertIn(("unrestricted_filesystem", "config-1:default_permissions"), self.risks(report))
                self.assertEqual([e["observations"] for e in report["catalog"] if e["name"] == "default_permissions"],
                                 [[":danger-full-access"]])
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertEqual(report["top_level_settings"]["config-1"],
                                 {"interpreted": 2, "not_checked": unchecked, "not_recognized": 0})
                markdown = render(report, "markdown")
                self.assertIn(f"`config-1` has {2 + unchecked} top-level settings: stay-safe interpreted 2, lists "
                              f"{unchecked} under Not checked and doesn't recognize 0.", markdown)
                item = self.finding(markdown, "unrestricted_filesystem")
                self.assertTrue(item.startswith(SANDBOX_OFF), item)
                self.assertIn("setting `config-1:default_permissions` = `:danger-full-access`", item)
                self.assertIn(PROFILE_ADVICE, item)
                self.assertIn(PROFILE_EDIT, item)
                self.assertNotIn("sandbox_mode", item)

    def test_following_the_advice_clears_the_finding_and_keeps_the_not_checked_item(self):
        for profile in (":workspace", ":read-only"):
            with self.subTest(profile=profile):
                report = self.report(f'approval_policy = "on-request"\ndefault_permissions = "{profile}"\n')
                self.assertNotIn("unrestricted_filesystem", [rule for rule, _ in self.risks(report)])
                self.assertEqual(report["inspection_gaps"], [PROFILE_GAP])
                self.assertNotIn(SANDBOX_OFF, render(report, "markdown"))

    def test_both_selectors_in_one_file_stay_not_checked(self):
        for mode in ("read-only", "danger-full-access"):
            with self.subTest(mode=mode):
                report = self.report('approval_policy = "on-request"\n' + FULL + f'sandbox_mode = "{mode}"\n')
                self.assertEqual([rule for rule, _ in self.risks(report)], ["environment_inheritance"])
                self.assertEqual(report["inspection_gaps"], [PROFILE_GAP, CONFLICT_GAP])

    def test_the_profile_under_a_table_gets_no_finding(self):
        for table in ("[tui]", "[profiles.work]"):
            with self.subTest(table=table):
                report = self.report('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                                     f"{table}\n" + FULL)
                self.assertNotIn("unrestricted_filesystem", [rule for rule, _ in self.risks(report)])
                self.assertNotIn(SANDBOX_OFF, render(report, "markdown"))
            with self.subTest(table=table, sandbox_mode=None):
                report = self.report('approval_policy = "on-request"\n' + f"{table}\n" + FULL)
                rules = [rule for rule, _ in self.risks(report)]
                self.assertNotIn("unrestricted_filesystem", rules)
                self.assertNotIn("commands_without_prompts", rules)
                self.assertNotIn(SANDBOX_OFF, render(report, "markdown"))

    def test_the_profile_carries_the_full_access_approval_facts(self):
        server = '[mcp_servers.r]\nurl = "https://example.com"\n'
        on_request = self.report('approval_policy = "on-request"\n' + FULL)
        self.assertCountEqual(self.risks(on_request), [("commands_without_prompts", "config-1:approval_policy"),
                                                  ("environment_inheritance", "config-1:shell_environment_policy"),
                                                  ("unrestricted_filesystem", "config-1:default_permissions")])
        markdown = render(on_request, "markdown")
        self.assertIn("These settings turn off the filesystem sandbox.", markdown)
        self.assertIn("- Approval: `on-request` (Codex can ask before commands), but with `:danger-full-access` "
                      "ordinary commands can run without asking", markdown)
        self.assertIn("`on-request; with :danger-full-access, ordinary commands can run without asking`", markdown)
        self.assertNotIn("with danger-full-access", markdown)
        self.assertNotIn("with `danger-full-access`", markdown)
        commands = self.finding(markdown, "commands_without_prompts")
        self.assertIn('With `default_permissions = ":danger-full-access"`, ordinary commands can run without asking',
                      commands)
        self.assertIn('Set `default_permissions = ":workspace"` and keep `approval_policy = "on-request"`', commands)
        self.assertNotIn("sandbox_mode", commands)
        never = self.report('approval_policy = "never"\n' + FULL + server)
        self.assertIn(("automatic_tools", "config-1:approval_policy"), self.risks(never))
        never_markdown = render(never, "markdown")
        self.assertIn("- Approval: `never` (doesn't ask before commands), and with `:danger-full-access` MCP server "
                      "and app tools can run without asking", never_markdown)
        self.assertNotIn("with danger-full-access", never_markdown)
        self.assertNotIn("with `danger-full-access`", never_markdown)
        tools = self.finding(never_markdown, "automatic_tools")
        self.assertIn('`approval_policy = "never"` with `default_permissions = ":danger-full-access"`', tools)
        self.assertIn('without changing `default_permissions`', tools)
        self.assertIn('Set `default_permissions = ":workspace"`', tools)
        self.assertNotIn("sandbox_mode", tools)
        with self.subTest(approval="never", item="commands_without_prompts"):
            never_commands = self.finding(render(self.report('approval_policy = "never"\n' + FULL), "markdown"),
                                          "commands_without_prompts")
            self.assertIn('`approval_policy = "on-request"`', never_commands)
            self.assertIn('`default_permissions = ":workspace"`', never_commands)
            self.assertIn('`default_permissions = ":read-only"`', never_commands)
            self.assertIn("*Check:* Look for `approval_policy` and `default_permissions`", never_commands)
            self.assertNotIn("sandbox_mode", never_commands)
        cached = self.report('approval_policy = "on-request"\n' + FULL + 'web_search = "cached"\n')
        self.assertIn("Codex can switch this preference to live search with full access",
                      next(e for e in cached["catalog"] if e["name"] == "web_search")["observations"])
        self.assertTrue(any(gap.startswith("config-1: With cached web search and full access")
                            for gap in json.loads(render(cached, "json"))["inspection_gaps"]))
        with self.subTest(item="cached web search advice"):
            live_search = render(cached, "markdown").split("**Not checked: whether Codex can use live search.**")[1]
            live_search = live_search.split("\n## ")[0]
            self.assertIn('`default_permissions = ":read-only"`', live_search)
            self.assertNotIn("sandbox_mode", live_search)
