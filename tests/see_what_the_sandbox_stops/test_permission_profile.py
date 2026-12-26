import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items


FULL = 'default_permissions = ":danger-full-access"\n'
PROFILE_GAP = ("config-1: Named permission profiles are outside reader coverage; sandbox settings are not "
               "effective-permission evidence.")
CONFLICT_GAP = "config-1: default_permissions and sandbox_mode conflict; effective sandbox selection is unknown."
SANDBOX_OFF = "**Your config turns off Codex’s sandbox.**"
RESOLVED_GAP = ("config-1: Filesystem rules beyond ~/.ssh and ~/.aws, network domains, Unix socket entries other "
                "than Docker socket paths, workspace roots, and profile entries in other configuration files are not checked.")
PROFILE_SELECTION = '`default_permissions = "credential-safe"`'
PROFILE_WORKSPACE = '`extends = ":workspace"`'
PROFILE_READ_ONLY = '`extends = ":read-only"`'
PROFILE_DENIES = '`"~/.ssh" = "deny"` and `"~/.aws" = "deny"`'
PROFILE_LINK = '[profile in Finding 1](#finding-1)'
PROFILE_EDIT = ('*Change it:* near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to use '
                'the credential-safe profile above; show only what you change."')


class FullAccessProfileTests(ConfigCase):
    def report(self, text):
        return inspect([self.config(text)])

    def risks(self, report):
        return [(r["rule"], r["entry"]) for r in report["risks"]]

    def finding(self, markdown, rule):
        return next(item for item in finding_items(markdown) if f"*Rule `{rule}` · " in item)

    def assert_links_to_profile_advice(self, markdown, recommendation):
        self.assertIn(PROFILE_LINK, recommendation)
        recipe = self.finding(markdown, "unrestricted_filesystem")
        for advice in (PROFILE_SELECTION, PROFILE_WORKSPACE, PROFILE_READ_ONLY, PROFILE_DENIES):
            self.assertIn(advice, recipe)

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
                for advice in (PROFILE_SELECTION, PROFILE_WORKSPACE, PROFILE_READ_ONLY, PROFILE_DENIES):
                    self.assertIn(advice, item)
                self.assertIn("Keep full access only if the task needs to change files you cannot limit to specific folders.", item)
                self.assertIn(PROFILE_EDIT, item)
                self.assertNotIn("sandbox_mode", item)

    def test_following_the_advice_clears_the_finding_and_keeps_the_not_checked_item(self):
        for profile in (":workspace", ":read-only"):
            with self.subTest(profile=profile):
                report = self.report(f'approval_policy = "on-request"\ndefault_permissions = "{profile}"\n')
                self.assertNotIn("unrestricted_filesystem", [rule for rule, _ in self.risks(report)])
                self.assertEqual(report["inspection_gaps"], [RESOLVED_GAP])
                self.assertNotIn(SANDBOX_OFF, render(report, "markdown"))

    # Why: #788, #1345
    def test_the_full_access_profile_replaces_each_recognized_mode_in_the_same_file(self):
        for mode in ("read-only", "workspace-write", "danger-full-access"):
            for approval in ("on-request", "never"):
                with self.subTest(mode=mode, approval=approval):
                    text = (f'approval_policy = "{approval}"\n' + FULL + 'web_search = "cached"\n'
                            '[mcp_servers.r]\nurl = "https://example.com"\n')
                    alone = self.report(text)
                    report = self.report(f'sandbox_mode = "{mode}"\n' + text)
                    self.assertEqual([risk for risk in self.risks(report) if risk[0] == "unrestricted_filesystem"],
                                     [("unrestricted_filesystem", "config-1:default_permissions")])
                    shown, baseline = (json.loads(render(scan, "json"))["risks"] for scan in (report, alone))
                    ignored = f'Codex ignores `sandbox_mode = "{mode}"` in this file because it sets `default_permissions`.'
                    finding, = [item for item in shown if item["rule"] == "unrestricted_filesystem"]
                    self.assertTrue(finding["explanation"].endswith(ignored), finding)
                    finding["explanation"] = finding["explanation"].removesuffix(f"\n\n{ignored}")
                    self.assertEqual(shown, baseline)
                    self.assertEqual(report["inspection_gaps"], alone["inspection_gaps"])
                    self.assertEqual(report["ruled_out"], alone["ruled_out"])
                    markdown = render(report, "markdown")
                    alone_markdown = render(alone, "markdown")
                    sandbox = self.finding(markdown, "unrestricted_filesystem")
                    self.assertEqual(sandbox.replace(ignored + "\n\n", ""),
                                     self.finding(alone_markdown, "unrestricted_filesystem"))
                    self.assertIn(ignored, sandbox)
                    rules = ["commands_without_prompts"]
                    if approval == "never":
                        rules.append("automatic_tools")
                    for rule in rules:
                        self.assertEqual(self.finding(markdown, rule), self.finding(alone_markdown, rule))
                    self.assertIn('switch to a restricted profile so full access no longer promotes it to live search',
                                  markdown)

    # Why: #788
    def test_the_ignored_read_only_mode_does_not_rule_out_risks_when_there_are_no_gaps(self):
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + FULL)
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(report["ruled_out"], [])

    # Why: #788
    def test_unresolved_selector_pairs_keep_their_exact_inspection_gaps(self):
        invalid = "config-1: sandbox_mode is unsupported or invalid; its value was withheld."
        cases = ((FULL, 'sandbox_mode = "unrecognized"', [PROFILE_GAP, invalid, CONFLICT_GAP]),
                 (FULL, "sandbox_mode = []", [PROFILE_GAP, invalid, CONFLICT_GAP]),
                 ('default_permissions = ":workspace"\n', 'sandbox_mode = "danger-full-access"', [PROFILE_GAP, CONFLICT_GAP]),
                 ('default_permissions = "custom"\n', 'sandbox_mode = "read-only"', [PROFILE_GAP, CONFLICT_GAP]))
        for profile, mode, gaps in cases:
            with self.subTest(profile=profile, mode=mode):
                report = self.report('approval_policy = "on-request"\n' + profile + mode)
                self.assertEqual(self.risks(report), [("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                                                     ("environment_inheritance", "config-1:shell_environment_policy")])
                self.assertEqual(report["inspection_gaps"], sorted(gaps))

    # Why: #788
    def test_a_recognized_pair_keeps_unrelated_gaps_and_reports_each_selected_file_separately(self):
        pair = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                           + FULL + "[permissions.locked]\n")
        other = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n', "other.toml")
        report = inspect([pair, other])
        self.assertEqual([risk for risk in self.risks(report) if risk[0] == "unrestricted_filesystem"],
                         [("unrestricted_filesystem", "config-1:default_permissions")])
        self.assertEqual(report["inspection_gaps"], [PROFILE_GAP])
        self.assertEqual(report["top_level_settings"], {
            "config-1": {"interpreted": 3, "not_checked": 1, "not_recognized": 0},
            "config-2": {"interpreted": 2, "not_checked": 0, "not_recognized": 0},
        })

    # Why: #788
    def test_the_ignored_read_only_mode_does_not_guide_advice_for_another_file(self):
        read_only = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
        full_access = self.config(read_only.replace('"read-only"', '"danger-full-access"'), "full-access.toml")
        for profile in (FULL, ""):
            with self.subTest(profile=profile):
                first = self.config(read_only + profile)
                markdown = render(inspect([first, full_access]), "markdown")
                for rule, setting in (("commands_without_prompts", "approval_policy"),
                                      ("unrestricted_filesystem", "sandbox_mode")):
                    item, = [item for item in finding_items(markdown)
                             if f"*Rule `{rule}` · setting `config-2:{setting}`" in item]
                    if rule == "unrestricted_filesystem":
                        target = 4 if profile else 3
                        self.assertIn(f"[Finding {target}](#finding-{target})", item)
                        item = finding_items(markdown)[target - 1]
                        self.assertIn("config-2:approval_policy", item)
                    if profile:
                        self.assertIn('*What to do:* Set `sandbox_mode = "workspace-write"`', item)
                        self.assertNotIn('as `config-1` does', item)
                    else:
                        self.assertIn('Set `sandbox_mode = "read-only"`, as `config-1` does', item)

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

    # Why: #787
    def test_misplaced_permission_settings_leave_the_top_level_sandbox_warning(self):
        for setting in ('sandbox_mode = "danger-full-access"\n', FULL):
            for configured in ('', setting):
                with self.subTest(setting=setting, configured=bool(configured)):
                    report = self.report('approval_policy = "on-request"\n' + configured
                                         + '[tui]\ndefault_permissions = ":danger-full-access"\n'
                                         'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n')
                    findings = [entry for rule, entry in self.risks(report) if rule == "unrestricted_filesystem"]
                    expected = ["config-1:" + setting.split()[0]] if configured else []
                    self.assertEqual(findings, expected)

    def test_the_profile_carries_the_full_access_approval_facts(self):
        server = '[mcp_servers.r]\nurl = "https://example.com"\n'
        on_request = self.report('approval_policy = "on-request"\n' + FULL)
        self.assertCountEqual(self.risks(on_request), [("commands_without_prompts", "config-1:approval_policy"),
                                                       ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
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
        self.assertIn('Keep `approval_policy = "on-request"`', commands)
        self.assert_links_to_profile_advice(markdown, commands)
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
        self.assert_links_to_profile_advice(never_markdown, tools)
        self.assertNotIn("sandbox_mode", tools)
        with self.subTest(approval="never", item="commands_without_prompts"):
            never_only = render(self.report('approval_policy = "never"\n' + FULL), "markdown")
            never_commands = self.finding(never_only, "commands_without_prompts")
            self.assertIn('`approval_policy = "on-request"`', never_commands)
            self.assert_links_to_profile_advice(never_only, never_commands)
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
            for advice in ('credential-safe [profile in Finding 1](#finding-1)', PROFILE_READ_ONLY, PROFILE_WORKSPACE):
                self.assertIn(advice, live_search)
            self.assertNotIn(PROFILE_SELECTION, live_search)
            self.assertNotIn("sandbox_mode", live_search)
