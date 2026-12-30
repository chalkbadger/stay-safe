import json

from tests.support import ConfigCase, ReportRuns, gap_items, section

ISSUE = "https://github.com/openai/codex/issues/61669"
REPLY = ISSUE + "#issuecomment-7776971549"
TITLE = "**Not checked: whether your read limits hold on Windows.**"
CHECK = ("To check yours, put a dummy file outside your workspace and the folders your profile allows, "
         "then ask Codex to read it.")
PROFILES_ITEM = ("**Not checked: your permission profiles.** Filesystem rules beyond ~/.ssh and ~/.aws, network "
                 "domains, Unix socket entries other than Docker socket paths, workspace roots, and profile entries "
                 "in other configuration files are not checked. "
                 "This scan covers Codex settings only. An unverified report says ChatGPT Work mode on macOS ignored read denies."
                 "\n\n*What to do:* Review those settings in the files Codex uses.")
PROFILE = """approval_policy = "never"
default_permissions = "locked"

[permissions.locked.filesystem]
":root" = "deny"
"C:\\\\work" = "write"
"""
ELEVATED = '\n[windows]\nsandbox = "elevated"\n'
LEGACY = '\n[features]\nelevated_windows_sandbox = true\n'
FORUM = PROFILE + ELEVATED


class WindowsReadLimitTests(ConfigCase, ReportRuns):
    def scan(self, text):
        path = self.config(text)
        runs = {fmt: self.run_cli("--agent", "codex", "--config", str(path), "--format", fmt)
                for fmt in ("markdown", "json", "sarif")}
        for run in runs.values():
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertNotIn("C:\\\\work", run.stdout)
        report = json.loads(runs["json"].stdout)
        notices = [note["message"]["text"] for note in
                   json.loads(runs["sarif"].stdout)["runs"][0]["invocations"][0]["toolExecutionNotifications"]]
        return runs["markdown"].stdout, report, notices

    def items(self, markdown):
        return [item for item in gap_items(markdown) if item.startswith(TITLE)]

    # Why: #723
    def test_the_forum_config_says_read_limits_are_reported_not_to_hold_on_the_elevated_windows_sandbox(self):
        cases = [("forum config", FORUM),
                 ("profile picked in the app, not named by default_permissions",
                  FORUM.replace('default_permissions = "locked"', 'default_permissions = ":workspace"')),
                 ("no default_permissions", FORUM.replace('default_permissions = "locked"\n', "")),
                 ("deny nested in a table", PROFILE.replace('":root" = "deny"', '":root" = "read"\n'
                                                            '":workspace_roots" = { "secrets" = "deny" }') + ELEVATED),
                 ("older elevated_windows_sandbox setting", PROFILE + LEGACY),
                 ("older none spelling", FORUM.replace('":root" = "deny"', '":root" = "none"')),
                 ("second profile denies", PROFILE.replace('":root" = "deny"', '":root" = "read"')
                  + '\n[permissions.other.filesystem]\n":root" = "deny"\n' + ELEVATED)]
        for name, text in cases:
            with self.subTest(name):
                markdown, report, notices = self.scan(text)
                items = self.items(markdown)
                self.assertEqual(len(items), 1, gap_items(markdown))
                item = items[0]
                self.assertIn(f"]({ISSUE})", item)
                self.assertIn(f"]({REPLY})", item)
                self.assertIn("reported, not verified", item)
                self.assertIn("Users report", item)
                self.assertIn('`[windows] sandbox = "elevated"`', item)
                self.assertIn(CHECK, item)
                self.assertEqual(section(markdown, "Not checked").count(ISSUE + ")"), 1)
                for gaps in (report["inspection_gaps"], notices):
                    found = [gap for gap in gaps if ISSUE in gap]
                    self.assertEqual(len(found), 1, gaps)
                    self.assertIn("reported, not verified", found[0])
                    self.assertIn(REPLY, found[0])

    # Why: #723, #740
    def test_the_item_needs_the_elevated_windows_sandbox_and_a_deny_entry(self):
        cases = [("no windows table", PROFILE),
                 ("windows table without sandbox", PROFILE + '\n[windows]\nallow_mxc = false\n'),
                 ("unelevated", PROFILE + '\n[windows]\nsandbox = "unelevated"\n'),
                 ("mxc", PROFILE + '\n[windows]\nsandbox = "mxc"\n'),
                 ("unelevated overrides the older setting", PROFILE + LEGACY + '\n[windows]\nsandbox = "unelevated"\n'),
                 ("older setting turned off", PROFILE + '\n[features]\nelevated_windows_sandbox = false\n'),
                 ("no deny entry", PROFILE.replace('":root" = "deny"', '":root" = "read"') + ELEVATED),
                 ("deny outside filesystem", PROFILE.replace('":root" = "deny"', '":root" = "read"')
                  + '\n[permissions.locked.network]\nmode = "deny"\n' + ELEVATED),
                 ("no profiles", 'approval_policy = "never"\nsandbox_mode = "read-only"\n' + ELEVATED)]
        for name, text in cases:
            with self.subTest(name):
                markdown, report, notices = self.scan(text)
                self.assertEqual(self.items(markdown), [])
                self.assertNotIn("61669", markdown)
                self.assertFalse([gap for gap in report["inspection_gaps"] + notices if "61669" in gap])

    # Why: #723
    def test_the_forum_config_keeps_its_findings_and_permission_profiles_item(self):
        for name, text in (("elevated", FORUM), ("without windows", PROFILE)):
            with self.subTest(name):
                markdown, report, _ = self.scan(text)
                self.assertEqual([risk["rule"] for risk in report["risks"]],
                                 ["commands_without_prompts", "environment_inheritance"])
                self.assertEqual([item for item in gap_items(markdown) if PROFILES_ITEM in item], [PROFILES_ITEM + "\n\n*File `config-1`*"])
        elevated, without = self.scan(FORUM)[0], self.scan(PROFILE)[0]
        self.assertEqual(section(elevated, "Findings"), section(without, "Findings"))
