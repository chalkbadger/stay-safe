import json
import re

from stay_safe.report import inspect, render
from tests.see_where_commands_reach_credentials.test_codex_legacy_reads import PROFILE
from tests.support import ConfigCase, finding_items, gap_items

RULE = "profile_credential_reads"
LEGACY = "legacy_sandbox_credential_reads"
FILESYSTEM = 'default_permissions = "restricted"\n[permissions.restricted.filesystem]\n'
ROOT_READ = '":root" = "read"\n'
UNCHECKED_SCOPE = ("network domains, Unix socket entries other than Docker socket paths, workspace roots, "
                   "and profile entries in other configuration files are not checked.")
GAP = "Filesystem rules beyond ~/.ssh and ~/.aws, " + UNCHECKED_SCOPE
UNRESOLVED_GAP = "Filesystem rules, including rules for ~/.ssh and ~/.aws, " + UNCHECKED_SCOPE
DENY_NOTE = " This scan covers Codex settings only. An unverified report says ChatGPT Work mode on macOS ignored read denies."
READS = ("With your selected permission profile, sandboxed commands can read credential files your account can read, "
         "including files in ")


class CodexProfileReadTests(ConfigCase):
    def check_warning(self, config, directories, gap=GAP + DENY_NOTE):
        report = inspect([self.config(config)])
        markdown = render(report, "markdown")
        shown = json.loads(render(report, "json"))
        self.assert_no_finding(shown, LEGACY)
        self.assertNotIn(LEGACY, markdown)
        self.assertIn("config-1: " + gap, shown["inspection_gaps"])
        item, = [item for item in gap_items(markdown) if "Not checked: your permission profiles." in item]
        self.assertIn(gap, item)
        if not directories:
            self.assert_no_finding(shown, RULE)
            self.assertNotIn(RULE, markdown)
            return None
        self.assertEqual(len(self.findings_for_rule(shown, RULE)), 1)
        finding = self.assert_finding(shown, RULE, "config-1:default_permissions", incidents=["credentials-bf682e"])
        item, = [item for item in finding_items(markdown) if f"Rule `{RULE}`" in item]
        self.assertIn("setting `config-1:default_permissions`", item)
        expected = READS + directories + "."
        self.assertIn(expected, " ".join(finding.get(key, "") for key in ("title", "explanation")))
        self.assertIn(expected, item)
        self.assertIn("filesystem", finding["advice"])
        self.assertIn("deny", finding["advice"])
        self.assertIn(finding["advice"], item)
        return finding

    # Why: #1144
    def test_builtin_profiles_warn_about_both_credential_directories(self):
        for builtin in (":workspace", ":read-only"):
            with self.subTest(builtin=builtin):
                self.check_warning(f'default_permissions = "{builtin}"\n', "~/.ssh and ~/.aws", GAP)

    # Why: #1144
    def test_denying_each_directory_takes_it_out_of_the_warning(self):
        self.check_warning(FILESYSTEM + ROOT_READ + '"~/.ssh" = "deny"\n', "~/.aws")
        self.check_warning(PROFILE, None)

    # Why: #1153
    def test_a_child_deny_preserves_root_reads_from_the_builtin(self):
        self.check_warning('default_permissions = "restricted"\n'
                           '[permissions.restricted]\nextends = ":workspace"\n'
                           '[permissions.restricted.filesystem]\n"~/.ssh" = "deny"\n', "~/.aws")

    # Why: #1144
    def test_partial_denies_still_leave_the_directory_readable(self):
        self.check_warning(FILESYSTEM + ROOT_READ + '"~/.ssh/id_example" = "deny"\n', "~/.ssh and ~/.aws")

    # Why: #1144
    def test_minimal_and_workspace_only_access_gives_no_warning(self):
        self.check_warning(FILESYSTEM + '":minimal" = "read"\n":workspace_roots" = "write"\n', None, GAP)

    # Why: #1144
    def test_unchecked_absolute_and_glob_denies_keep_the_gap_without_the_warning(self):
        for key in ('"/Users/example/.ssh"', '"/etc/private"', '"~/**"', '"~" = { ".*" = "deny" }',
                    '":workspace_roots" = "deny"', '"~/.ssh" = "unknown"'):
            with self.subTest(key=key):
                entry = key if " = " in key else key + ' = "deny"'
                self.check_warning(FILESYSTEM + ROOT_READ + entry + "\n", None, UNRESOLVED_GAP + (DENY_NOTE if "deny" in entry else ""))

    # Why: #1144
    def test_home_denies_inherit_and_specific_reads_reopen_a_directory(self):
        self.check_warning(FILESYSTEM + ROOT_READ + '"~" = "deny"\n', None)
        self.check_warning(FILESYSTEM + ROOT_READ + '"~" = "deny"\n"~/.ssh" = "read"\n', "~/.ssh")

    # Why: #1144
    def test_scoped_and_direct_entries_at_the_same_path_honor_deny_before_write_or_read(self):
        self.check_warning(FILESYSTEM + ROOT_READ + '"~/.ssh" = "write"\n"~" = { ".ssh" = "deny" }\n', "~/.aws")
        self.check_warning(FILESYSTEM + ROOT_READ + '"~/.ssh" = "deny"\n"~" = { ".ssh" = "read" }\n', "~/.aws")
        self.check_warning(FILESYSTEM + '"~" = { ".ssh" = "write" }\n', "~/.ssh", GAP)

    # Why: #1153
    def test_following_the_builtin_profile_advice_clears_the_warning(self):
        for builtin in (":workspace", ":read-only"):
            with self.subTest(builtin=builtin):
                finding = self.check_warning(f'default_permissions = "{builtin}"\n', "~/.ssh and ~/.aws", GAP)
                lines = re.findall(r"`(default_permissions = .*?|\[permissions\..*?\]|extends = .*?|"
                                   r'"~/\.(?:ssh|aws)" = "deny")`', finding["advice"])
                self.assertEqual(len(lines), 6, finding["advice"])
                self.assertIn(f'extends = "{builtin}"', lines)
                self.check_warning("\n".join(lines) + "\n", None)
