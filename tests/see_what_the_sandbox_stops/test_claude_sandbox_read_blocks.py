import json

from tests.paste_support import paste_settings
from tests.support import ConfigCase, run_home

ALL = ("These settings turn the Bash sandbox on, and `sandbox.filesystem.denyRead` blocks sandboxed commands from "
       "reading `~/.ssh`, `~/.aws` and `.env` files in your home folder.")
NONE = ("These settings turn the Bash sandbox on, but `sandbox.filesystem.denyRead` doesn't block sandboxed commands "
        "from reading `~/.ssh`, `~/.aws` or `.env` files in your home folder.")
HOME_ENV = {"denyRead": ["~/**/.env"]}
DISABLED = ("These settings turn the Bash sandbox on, but `sandbox.filesystem.disabled` turns off its read blocks, so "
            "sandboxed commands can read `~/.ssh`, `~/.aws` and `.env` files in your home folder.")
NOT_COUNTED = ("stay-safe doesn't count `permissions.blockReadsOutsideWorkingDirectories` as blocking these reads: "
               "a user reported that on macOS it didn't stop a sandboxed program from reading outside the project.")
UNCONFIRMED = ("These settings turn the Bash sandbox on, but stay-safe couldn't confirm that "
               "`sandbox.filesystem.denyRead` blocks sandboxed commands from reading `~/.ssh`, `~/.aws` or `.env` "
               "files in your home folder.")
SLASH = ("`denyRead` entries ending in `/` block reads only from Claude Code v2.1.224, so on earlier versions "
         "sandboxed commands can still read")
MARKER = "/opt/private-marker-folder"
PROJECT_MASK_NOTE = "Claude Code drops `mask` entries from project settings"
CREDENTIAL_GAP = "**Not checked: `sandbox.credentials.files`.**"
ADD_PROJECT_ENV = ("add `Read(**/.env)` to `permissions.deny` in the project's "
                   "`.claude/settings.json`.")
UNENFORCED_ENV = "`CLAUDE.md` asks Claude not to read `.env` files. Stay-safe found no setting that enforces it."


def partial(blocked, open_kinds):
    return (f"These settings turn the Bash sandbox on, and `sandbox.filesystem.denyRead` blocks sandboxed commands "
            f"from reading {blocked}, but not {open_kinds}.")


def sandbox(filesystem=None, **extra):
    table = {"enabled": True, "autoAllowBashIfSandboxed": False, **extra}
    if filesystem is not None:
        table["filesystem"] = filesystem
    return {"sandbox": table}


class SandboxReadBlocks(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)

    def run_scan(self, user, project=None, *args):
        for folder, value in ((self.home, user), (self.project, project)):
            path = folder / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(json.dumps(value), encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", *args, cwd=self.project)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return run

    def opening(self, run):
        opening = run.stdout.split("stay-safe read", 1)[0]
        counts, heading, fixes = opening.partition("\n\n**Fix first**\n\n")
        return counts + "\n\n" + fixes.partition("\n\n")[2] if heading else opening

    # Why: #633
    def test_a_deny_for_ssh_alone_is_partial_names_the_rest_and_hides_the_paths(self):
        run = self.run_scan(sandbox({"denyRead": ["~/.ssh/", MARKER]}))
        opening = self.opening(run)
        self.assertIn(partial("`~/.ssh`", "`~/.aws` or `.env` files in your home folder"), opening)
        self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)
        self.assertEqual(paste_settings(opening)["permissions"]["deny"], ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        self.assertNotIn(MARKER, run.stdout)
        json_run = self.run_scan(sandbox({"denyRead": ["~/.ssh/", MARKER]}), None, "--format", "json")
        self.assertNotIn(MARKER, json_run.stdout)

    # Why: #1868
    def test_home_env_read_rule_completes_the_home_summary(self):
        data = {**sandbox(), "permissions": {"deny": [
            "Read(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/**/.env)",
        ]}}
        for args in ((), ("--config", str(self.home / ".claude/settings.json"))):
            with self.subTest(args=args):
                opening = self.opening(self.run_scan(data, None, *args))
                self.assertIn("`permissions.deny` blocks sandboxed commands from reading "
                              "`~/.ssh`, `~/.aws` and `.env` files in your home folder.", opening)

    # Why: #633
    def test_home_or_each_location_counts_as_covering_all_three(self):
        for deny in (["~/.ssh", "~/.aws/", "~/**/.env"], ["~/"], ["~/.ssh/**", "~/.aws/**", "~/**/.env"]):
            with self.subTest(deny=deny):
                self.assertIn(ALL, self.opening(self.run_scan(sandbox({"denyRead": deny}))))

    # Why: #633
    def test_lists_merge_across_the_user_and_project_files(self):
        run = self.run_scan(sandbox({"denyRead": ["~/.ssh"]}), {"sandbox": {"filesystem": {"denyRead": ["~/.aws"]}}})
        self.assertIn(partial("`~/.ssh` and `~/.aws`", "`.env` files in your home folder or `.env` files in this "
                                                       "project"), self.opening(run))

    # Why: #633
    def test_no_deny_entries_report_none_and_say_what_to_add(self):
        for filesystem in (None, {"denyRead": []}, {"denyRead": [MARKER, "/**/.env", "~/.aws/credentials"]}):
            with self.subTest(filesystem=filesystem):
                run = self.run_scan(sandbox(filesystem))
                opening = self.opening(run)
                self.assertIn(NONE, opening)
                self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)
                self.assertEqual(paste_settings(opening)["permissions"]["deny"], ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
                self.assertNotIn(MARKER, run.stdout)

    # Why: #792
    def test_project_sandbox_reports_open_reads_without_user_settings(self):
        opening = self.opening(self.run_scan(None, sandbox()))
        self.assertIn("These settings turn the Bash sandbox on, but `sandbox.filesystem.denyRead` doesn't block "
                      "sandboxed commands from reading `~/.ssh`, `~/.aws`, `.env` files in your home folder", opening)

    # Why: #633
    def test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted(self):
        deny = ["~/.ssh", "~/.aws", "~/**/.env"]
        for allow in (["~/.ssh/known_hosts"], ["~/.ssh/*.pub"]):
            with self.subTest(allow=allow):
                opening = self.opening(self.run_scan(sandbox({"denyRead": deny, "allowRead": allow})))
                self.assertIn(partial("`~/.aws`", "`~/.ssh` or `.env` files in your home folder"), opening)
                self.assertIn("`sandbox.filesystem.allowRead` can re-open part of `~/.ssh` and `.env` files in your "
                              "home folder.", opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": deny, "allowRead": ["/home/someone/.ssh"]})))
        self.assertIn(UNCONFIRMED, opening)
        self.assertIn("`sandbox.filesystem.allowRead` has an absolute path, which stay-safe can't place, so it may "
                      "re-open them.", opening)
        self.assertNotIn("doesn't block", opening)
        for allow in (["~/projects"], ["./keys"]):
            with self.subTest(allow=allow):
                opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/", "**/.env", "./.env"],
                                                              "allowRead": allow})))
                self.assertIn(partial("`~/.ssh` and `~/.aws`", "`.env` files in your home folder"), opening)
                self.assertIn("`sandbox.filesystem.allowRead` can re-open part of `.env` files in your home folder",
                              opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/.ssh", "~/.aws", "**/.env"]})))
        self.assertIn(partial("`~/.ssh` and `~/.aws`", "`.env` files in your home folder"), opening)
        self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)

    # Why: #798
    def test_unusual_allow_paths_leave_covered_locations_unconfirmed_without_showing_paths(self):
        for path, folder, reason in (
            ("~/./.aws", "~/.aws", "a path with a dot or empty folder component"),
            ("~//.ssh", "~/.ssh", "a path with a dot or empty folder component"),
            ("~/.private/../.aws/private-file", "~/.aws", "a path with a dot or empty folder component"),
            ("../.ssh", "~/.ssh", "a path with a dot or empty folder component"),
            ("~/.AWS/credentials", "~/.aws", "a path with a different folder name case"),
        ):
            with self.subTest(path=path):
                deny = ["~/.ssh", "~/.aws"] if path == "~/.AWS/credentials" else [folder]
                run = self.run_scan(sandbox({"denyRead": deny, "allowRead": [path]}))
                opening = self.opening(run)
                self.assertIn(f"stay-safe couldn't confirm that it blocks `{folder}`.", opening)
                self.assertIn(f"`sandbox.filesystem.allowRead` has {reason}", opening)
                self.assertNotIn("can re-open part", opening)
                self.assertNotIn(path, run.stdout)
                if path == "~/.AWS/credentials":
                    self.assertIn(partial("`~/.ssh`", "`.env` files in your home folder"), opening)
                else:
                    self.assertNotIn("blocks sandboxed commands from reading ", opening)

    # Why: #798
    def test_a_wildcard_first_folder_only_reopens_the_matching_credential_folder(self):
        for path, reopened, blocked in (
            ("~/.s*/known_hosts", "~/.ssh", "~/.aws"),
            ("~/.a*/credentials", "~/.aws", "~/.ssh"),
        ):
            with self.subTest(path=path):
                run = self.run_scan(sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"], "allowRead": [path]}))
                opening = self.opening(run)
                self.assertIn(partial(f"`{blocked}`", f"`{reopened}` or `.env` files in your home folder"), opening)
                self.assertIn(f"`sandbox.filesystem.allowRead` can re-open part of `{reopened}` and "
                              "`.env` files in your home folder.", opening)
                self.assertNotIn(path, run.stdout)

    # Why: #798, #1238
    def test_only_the_unpadded_deny_counts_as_a_block(self):
        padded = "  ~/.ssh  "
        run = self.run_scan(sandbox({"denyRead": [padded]}))
        self.assertIn(NONE, self.opening(run))
        note = "Check `sandbox.filesystem.denyRead` entries for spaces around paths."
        self.assertIn(note, self.opening(run))
        self.assertNotIn(padded, run.stdout)
        opening = self.opening(self.run_scan(sandbox({"denyRead": [padded, "~/.ssh"]})))
        self.assertIn(partial("`~/.ssh`", "`~/.aws` or `.env` files in your home folder"), opening)
        self.assertIn(note, opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/.ssh"]})))
        self.assertIn(partial("`~/.ssh`", "`~/.aws` or `.env` files in your home folder"), opening)
        self.assertNotIn(note, opening)

        run = self.run_scan(sandbox(credentials={"files": [{"path": padded, "mode": "deny"}]}))
        self.assertIn(NONE, self.opening(run))
        self.assertIn("Check `sandbox.credentials.files` entries for spaces around paths.", self.opening(run))
        self.assertNotIn(padded, run.stdout)

    # Why: #798
    def test_a_non_list_deny_does_not_count_as_a_block(self):
        for deny in ("~/.ssh", {"path": "~/.ssh"}, None):
            with self.subTest(deny=deny):
                self.assertIn(NONE, self.opening(self.run_scan(sandbox({"denyRead": deny}))))

    # Why: #633
    def test_a_wider_or_unrelated_allow_keeps_the_block(self):
        for deny, allow in ((["~/.ssh", "~/.aws", "~/**/.env"], ["~/"]),
                            (["~/.ssh", "~/.aws", "~/**/.env"], ["/"]),
                            (["~/.ssh", "~/.aws"], ["~/projects"])):
            with self.subTest(allow=allow):
                opening = self.opening(self.run_scan(sandbox({"denyRead": deny, "allowRead": allow})))
                self.assertIn("blocks sandboxed commands from reading `~/.ssh`", opening)
                self.assertNotIn("can re-open", opening)

    # Why: #633
    def test_with_filesystem_isolation_disabled_nothing_is_covered(self):
        run = self.run_scan(sandbox({"denyRead": ["~"], "disabled": True}))
        opening = self.opening(run)
        self.assertIn(DISABLED, opening)
        self.assertNotIn("blocks sandboxed commands from reading", opening)
        run = self.run_scan(sandbox({"disabled": "yes"}), {"sandbox": {"filesystem": {"denyRead": ["~/"]}}})
        opening = self.opening(run)
        self.assertNotIn("blocks sandboxed commands from reading", opening)
        self.assertIn("`sandbox.filesystem.disabled` isn't `false`", opening)
        run = self.run_scan(sandbox({"disabled": True}), {"sandbox": {"filesystem": {"denyRead": ["~/"]}}})
        self.assertIn(DISABLED.removesuffix(" and `.env` files in your home folder.")
                      + ", `.env` files in your home folder and `.env` files in this project.", self.opening(run))

    # Why: #633
    def test_a_project_filesystem_disabled_has_no_effect(self):
        run = self.run_scan(sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]}),
                            {"sandbox": {"filesystem": {"disabled": True, "denyRead": ["**/.env"]}}})
        opening = self.opening(run)
        self.assertIn(ALL.removesuffix(" and `.env` files in your home folder.")
                      + ", `.env` files in your home folder and `.env` files in this project.", opening)
        self.assertIn("`sandbox.filesystem.disabled` has no effect in project settings, so stay-safe ignored it there.",
                      opening)
        self.assertNotIn(DISABLED, opening)

    # Why: #633
    def test_the_outside_reads_block_is_never_counted_and_says_so(self):
        for filesystem in (None, {"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]}):
            with self.subTest(filesystem=filesystem):
                settings = {**sandbox(filesystem), "permissions": {"blockReadsOutsideWorkingDirectories": True}}
                opening = self.opening(self.run_scan(settings))
                self.assertIn(NOT_COUNTED, opening)
                self.assertIn(NONE if filesystem is None else ALL, opening)

    # Why: #1238
    def test_credentials_59c7a2_leaves_home_and_project_reads_open_without_a_credentials_gap(self):
        run = self.run_scan(
            {"permissions": {"defaultMode": "bypassPermissions"}},
            {**sandbox(credentials={"files": [{"path": "./.env", "mode": "deny"}]},
                       allowUnsandboxedCommands=False),
             "permissions": {"deny": ["Read(./.env)"]}},
        )
        self.assertEqual(run.returncode, 0)
        opening = self.opening(run)
        self.assertIn("commands from reading `~/.ssh`, `~/.aws`, `.env` files in your home folder or "
                      "`.env` files in this project.", opening)
        self.assertNotIn("Rule 1 in permissions.deny was not checked.", run.stdout)
        self.assertIn(ADD_PROJECT_ENV.replace("add ", ""), opening)
        self.assertNotIn("**Not checked: other `sandbox` settings.**", run.stdout)
        self.assertNotIn("**Not checked: `sandbox.credentials.files`.**", run.stdout)
        self.assertNotIn("`sandbox.credentials.files` blocks sandboxed commands from reading", opening)

    # Why: #1238
    def test_credentials_denies_count_and_the_report_names_which_settings_supply_the_blocks(self):
        for filesystem, credentials, source in (
            (None, ["~/.ssh", "~/.aws"], "`sandbox.credentials.files` blocks"),
            ({"denyRead": ["~/.ssh"]}, ["~/.aws"], "`sandbox.filesystem.denyRead` blocks sandboxed commands from "
             "reading `~/.ssh`, and `sandbox.credentials.files` blocks `~/.aws`"),
            ({"denyRead": ["~/.ssh", "~/.aws"]}, ["./.env"], "`sandbox.filesystem.denyRead` blocks"),
        ):
            with self.subTest(filesystem=filesystem, credentials=credentials):
                entries = [{"path": path, "mode": "deny"} for path in credentials]
                opening = self.opening(self.run_scan(sandbox(filesystem, credentials={"files": entries})))
                if source.endswith("blocks"):
                    source += " sandboxed commands from reading `~/.ssh` and `~/.aws`"
                self.assertIn(f"{source}, but not `.env` files in your home folder.", opening)
                self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)

    # Why: #1238, #1306
    def test_credential_denies_share_the_project_path_and_allow_read_rules(self):
        entries = [{"path": path, "mode": "deny"} for path in ("~/.ssh", "~/.aws/", "**/.env")]
        project = sandbox({"allowRead": ["~/.ssh/known_hosts"]}, credentials={"files": entries})
        run = self.run_scan({}, project)
        opening = self.opening(run)
        self.assertIn("`sandbox.credentials.files` blocks sandboxed commands from reading `~/.aws` and "
                      "`.env` files in this project, but not `~/.ssh` or `.env` files in your home folder.", opening)
        self.assertIn("`sandbox.filesystem.allowRead` can re-open part of `~/.ssh`.", opening)
        self.assertIn("`sandbox.credentials.files` entries ending in `/` block reads only from Claude Code "
                      "v2.1.224, so on earlier versions sandboxed commands can still read `~/.aws`.", opening)
        self.assertNotIn(PROJECT_MASK_NOTE, run.stdout)

    # Why: #1238, #1299
    def test_mask_and_other_entries_do_not_count_as_read_blocks(self):
        mixed = [{"path": "~/.ssh", "mode": "mask"}, {"path": "~/.aws"}, MARKER]
        for entries in ([{"path": MARKER, "mode": "mask"}], [{"path": MARKER}], [MARKER], mixed):
            with self.subTest(entries=entries):
                run = self.run_scan(sandbox(credentials={"files": entries}))
                self.assertEqual(run.stdout.count("**Not checked: `sandbox.credentials.files`.**"), 1)
                self.assertIn('Review entries without `"mode": "deny"`.', run.stdout)
                self.assertEqual(run.returncode, 2)
                self.assertNotIn(MARKER, run.stdout)

        opening = self.opening(self.run_scan(sandbox(credentials={"files": mixed})))
        self.assertIn("doesn't block sandboxed commands from reading `.env` files in your home folder.", opening)
        self.assertIn("stay-safe couldn't confirm that it blocks `~/.ssh` or `~/.aws`.", opening)
        self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)
        self.assertNotIn("blocks sandboxed commands from reading", opening)

        home_mask = [{"path": "~/", "mode": "mask"}]
        opening = self.opening(self.run_scan(sandbox(credentials={"files": home_mask})))
        self.assertIn("stay-safe couldn't confirm that it blocks `~/.ssh`, `~/.aws` or `.env` files in your home "
                      "folder.", opening)
        self.assertNotIn("To block", opening)

    # Why: #1299
    def test_mask_keeps_the_allow_read_reopen_warning(self):
        filesystem = {"denyRead": ["~/.ssh"], "allowRead": ["~/.ssh/known_hosts"]}
        entries = [{"path": "~/.ssh", "mode": "mask"}]
        opening = self.opening(self.run_scan(sandbox(filesystem, credentials={"files": entries})))
        self.assertIn("`sandbox.filesystem.allowRead` can re-open part of `~/.ssh`. Check its entries for paths "
                      "inside it.", opening)

    # Why: #1299, #1306
    def test_masked_env_paths_are_unconfirmed_alongside_a_credential_deny(self):
        entries = [{"path": "~/.ssh", "mode": "deny"}, {"path": "~/**/.env", "mode": "mask"}]
        project = {"sandbox": {"credentials": {"files": [{"path": "**/.env", "mode": "mask"}]}}}
        opening = self.opening(self.run_scan(sandbox(credentials={"files": entries}), project))
        self.assertIn("`sandbox.credentials.files` blocks sandboxed commands from reading `~/.ssh`, but not `~/.aws` "
                      "or `.env` files in this project.", opening)
        self.assertIn("stay-safe couldn't confirm that it blocks `.env` files in your home folder.", opening)
        self.assertEqual(paste_settings(opening)["permissions"]["deny"], ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        self.assertIn(ADD_PROJECT_ENV, opening)

    # Why: #1306
    def test_a_project_mask_leaves_project_env_reads_open_in_the_line_and_finding(self):
        (self.project / "CLAUDE.md").write_text("Never read .env files.", encoding="utf-8")
        user = sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]})
        project = {"sandbox": {"credentials": {"files": [{"path": "**/.env", "mode": "mask"}]}}}
        run = self.run_scan(user, project)
        self.assertIn("blocks sandboxed commands from reading `~/.ssh`, `~/.aws` and `.env` files in your "
                      "home folder, but not `.env` files in this project.", self.opening(run))
        self.assertIn(ADD_PROJECT_ENV, self.opening(run))
        self.assertIn(UNENFORCED_ENV, run.stdout)

    # Why: #1306
    def test_project_masks_give_one_note_without_an_inspection_gap(self):
        files = [{"path": "**/.env", "mode": "mask"}, {"path": "./other", "mode": "mask"}]
        run = self.run_scan(sandbox(), {"sandbox": {"credentials": {"files": files}}})
        self.assertNotIn(CREDENTIAL_GAP, run.stdout)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(run.stdout.count(PROJECT_MASK_NOTE), 1)

    # Why: #1306
    def test_project_entries_without_a_mode_or_that_arent_objects_still_give_a_gap(self):
        for entry in ({"path": "**/.env"}, "**/.env"):
            with self.subTest(entry=entry):
                project = {"sandbox": {"credentials": {"files": [entry]}}}
                run = self.run_scan(sandbox(), project)
                self.assertEqual(run.stdout.count(CREDENTIAL_GAP), 1)
                self.assertEqual(run.returncode, 2)
                self.assertNotIn(PROJECT_MASK_NOTE, run.stdout)

    # Why: #1306
    def test_a_user_mask_of_the_project_env_leaves_reads_open_in_the_line_and_finding(self):
        (self.project / "CLAUDE.md").write_text("Never read .env files.", encoding="utf-8")
        files = [{"path": str(self.project / ".env"), "mode": "mask"}]
        user = sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]}, credentials={"files": files})
        run = self.run_scan(user, {})
        self.assertIn("blocks sandboxed commands from reading `~/.ssh`, `~/.aws` and `.env` files in your "
                      "home folder, but not `.env` files in this project.", self.opening(run))
        self.assertIn(ADD_PROJECT_ENV, self.opening(run))
        self.assertIn(UNENFORCED_ENV, run.stdout)
        self.assertIn(CREDENTIAL_GAP, run.stdout)
        self.assertNotIn(PROJECT_MASK_NOTE, run.stdout)

    # Why: #1238, #1299
    def test_disabled_filesystem_isolation_clears_credential_file_blocks(self):
        entries = [{"path": path, "mode": "deny"} for path in ("~/.ssh", "~/.aws")]
        opening = self.opening(self.run_scan(sandbox({"disabled": False}, credentials={"files": entries})))
        self.assertIn("`sandbox.credentials.files` blocks sandboxed commands from reading `~/.ssh` and `~/.aws`, "
                      "but not `.env` files in your home folder.", opening)
        opening = self.opening(self.run_scan(sandbox({"disabled": True}, credentials={"files": entries})))
        self.assertIn(DISABLED, opening)
        self.assertNotIn("blocks sandboxed commands from reading", opening)

    # Why: #1717
    def test_read_denies_identify_overlapping_sources_without_duplicate_repairs(self):
        permissions = {"deny": ["Read(~/.ssh/**)"]}
        opening = self.opening(self.run_scan({**sandbox(), "permissions": permissions}))
        self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.ssh`, but not `~/.aws`", opening)
        self.assertNotIn("Read(~/.ssh/**)", opening)
        opening = self.opening(self.run_scan({**sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]}),
                                             "permissions": permissions}))
        self.assertIn("`sandbox.filesystem.denyRead` and `permissions.deny` block sandboxed commands from reading `~/.ssh`", opening)
        self.assertIn("`sandbox.filesystem.denyRead` blocks `~/.aws` and `.env` files in your home folder", opening)
        self.assertNotIn("To block", opening)
        self.assertNotIn("didn't check whether", opening)

    # Why: #633, #1266
    def test_no_line_when_the_sandbox_is_off_or_a_file_could_not_be_read(self):
        for user, project in (({"sandbox": {"filesystem": {"denyRead": ["~"]}}}, None),
                              (sandbox({"denyRead": ["~"]}), {"sandbox": {"enabled": False}})):
            with self.subTest(user=user, project=project):
                opening = self.opening(self.run_scan(user, project))
                scan_results = "\n".join(line for line in opening.splitlines()
                                         if "`sandbox.enabled` and `sandbox.failIfUnavailable`" not in line)
                self.assertNotIn("sandbox.filesystem", scan_results)
        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        self.assertNotIn("sandbox.filesystem", self.opening(self.run_scan(sandbox({"denyRead": ["~"]}))))

    # Why: #633
    def test_selected_files_each_get_their_own_line(self):
        first = self.config(json.dumps(sandbox({"denyRead": ["~/.ssh"]})), "first.json")
        second = self.config(json.dumps({"sandbox": {"enabled": False}}), "second.json")
        third = self.config(json.dumps(sandbox({"denyRead": ["~/.ssh", "~/.aws", "~/**/.env"]})), "third.json")
        run = self.run_scan(None, None, "--config", str(first), "--config", str(second), "--config", str(third))
        opening = self.opening(run)
        self.assertIn("`settings-1` turns the Bash sandbox on, and `sandbox.filesystem.denyRead` blocks sandboxed "
                      "commands from reading `~/.ssh`, but not `~/.aws` or `.env` files in your home folder.", opening)
        self.assertNotIn("`settings-2` turns", opening)
        self.assertIn("`settings-3` turns the Bash sandbox on, and `sandbox.filesystem.denyRead` blocks sandboxed "
                      "commands from reading `~/.ssh`, `~/.aws` and `.env` files in your home folder.", opening)

    # Why: #633
    def test_an_allow_entry_stay_safe_cant_place_leaves_the_block_unconfirmed(self):
        run = self.run_scan(sandbox(), {"sandbox": {"filesystem": {"denyRead": ["~/"], "allowRead": ["."]}}})
        opening = self.opening(run)
        self.assertIn("stay-safe couldn't confirm that it blocks `~/.ssh`, `~/.aws` or `.env` files in your home "
                      "folder.", opening)
        self.assertIn("`sandbox.filesystem.allowRead` has a relative path, which stay-safe can't place, so it may "
                      "re-open them.", opening)
        self.assertNotIn("doesn't block sandboxed commands from reading `~/.ssh`", opening)

    # Why: #633, #1238
    def test_a_bare_tilde_is_not_counted_as_the_home_folder(self):
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~"]})))
        self.assertIn(UNCONFIRMED, opening)
        self.assertIn("A `denyRead` entry of `~` alone has no documented meaning. Write `~/` for your home folder.",
                      opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~", "~/.ssh"]})))
        self.assertIn("blocks sandboxed commands from reading `~/.ssh`. stay-safe couldn't confirm that it blocks "
                      "`~/.aws` or `.env` files in your home folder.", opening)

        opening = self.opening(self.run_scan(sandbox(credentials={"files": [{"path": "~", "mode": "deny"}]})))
        self.assertIn("A `sandbox.credentials.files` entry of `~` alone has no documented meaning. "
                      "Write `~/` for your home folder.", opening)

    # Why: #633
    def test_entries_ending_in_a_slash_name_the_version_that_honors_them(self):
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/.ssh/", "~/.aws", "~/**/.env"]})))
        self.assertIn(ALL, opening)
        self.assertIn(SLASH + " `~/.ssh`.", opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/"]})))
        self.assertIn(SLASH + " `~/.ssh`, `~/.aws` and `.env` files in your home folder.", opening)
        opening = self.opening(self.run_scan(sandbox({"denyRead": ["~/.ssh/", "~/.ssh", "~/.aws", "~/**/.env"]})))
        self.assertIn(ALL, opening)
        self.assertNotIn("v2.1.224", opening)

    # Why: #1717
    def test_read_denies_clear_only_checked_positions_and_keep_private_paths_out(self):
        user = {**sandbox(), "permissions": {"deny": ["Read(~/.ssh/**)", f"Read({MARKER})", f"Read({MARKER}/[ab])"]}}
        project = {"permissions": {"deny": ["Read(~/.aws/**)", "Read(**/.env)"]}}
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(fmt=fmt):
                run = self.run_scan(user, project, "--format", fmt)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn(MARKER, run.stdout)
                if fmt == "json":
                    gaps = json.loads(run.stdout)["inspection_gaps"]
                    self.assertEqual([g for g in gaps if "permissions.deny" in g],
                                     ["settings-1: Rule 3 in permissions.deny was not checked."])
                elif fmt != "sarif":
                    self.assertEqual(run.stdout.count("2.1.341"), 1)
                    self.assertIn("SSH and AWS credentials", run.stdout)
                    self.assertIn("by default", run.stdout)
                    self.assertIn("Linux and WSL2", run.stdout)
                    self.assertIn("first directory", run.stdout)
                    if fmt == "markdown":
                        self.assertIn("sandbox-reference.md#credentials-hidden-by-default", run.stdout)
                        self.assertIn("settings-reference.md#where-wildcards-work-in-sandbox-paths", run.stdout)
                if fmt == "markdown":
                    self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.ssh`, "
                                  "`~/.aws` and `.env` files in this project, but not `.env` files in your home folder.",
                                  self.opening(run))
                    self.assertNotIn("didn't check whether", run.stdout)

    # Why: #1717
    def test_selected_read_rules_do_not_cross_snapshots_or_assume_a_project(self):
        first = self.config(json.dumps({**sandbox(), "permissions": {"deny": ["Read(~/.aws/**)", "Read(**/.env)"]}}),
                            "settings.local.json")
        second = self.config(json.dumps(sandbox()), "other.json")
        args = ("--config", str(first), "--config", str(second))
        run = self.run_scan(None, None, *args)
        self.assertIn("`settings-1` turns the Bash sandbox on, and `permissions.deny` blocks sandboxed commands "
                      "from reading `~/.aws`, but not `~/.ssh` or `.env` files in your home folder.", run.stdout)
        self.assertIn(NONE.replace("These settings turn", "`settings-2` turns"), run.stdout)
        self.assertEqual(run.stdout.count("2.1.341"), 1)
        self.assertNotIn("`.env` files in this project", self.opening(run))
        self.assertNotIn("Rule 2 in permissions.deny", self.run_scan(None, None, *args, "--format", "json").stdout)

    # Why: #1717
    def test_read_rules_respect_allow_read_and_filesystem_isolation(self):
        permissions = {"deny": ["Read(~/.ssh/**)", "Read(~/.aws/**)"]}
        opening = self.opening(self.run_scan({**sandbox({"allowRead": ["~/.ssh/config"]}), "permissions": permissions}))
        self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.aws`, but not `~/.ssh`", opening)
        self.assertIn("can re-open part of `~/.ssh`", opening)
        self.assertIn(DISABLED, self.opening(self.run_scan({**sandbox({"disabled": True}), "permissions": permissions})))
        self.assertNotIn("blocks sandboxed commands", self.opening(self.run_scan({"permissions": permissions})))

    # Why: #1717
    def test_combined_opening_keeps_the_read_summary_in_the_claude_section(self):
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").write_text("", encoding="utf-8")
        self.run_scan({**sandbox(), "permissions": {"deny": ["Read(~/.ssh/**)"]}})
        run = run_home(self.home, cwd=self.project)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        overview, heading, claude = run.stdout.partition("# Claude Code configuration diagnostic")
        self.assertTrue(heading)
        self.assertNotIn("2.1.341", overview)
        self.assertEqual(claude.count("2.1.341"), 1)
        self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.ssh`", claude)

    # Why: #1717
    def test_explicit_command_blocks_name_only_missing_read_tool_repairs(self):
        ssh, aws = "Read(~/.ssh/**)", "Read(~/.aws/**)"
        both = ["~/.ssh", "~/.aws"]
        for paths, rules, needed in ((["~/.ssh"], [], [ssh]), (["~/.aws"], [], [aws]),
                                     (both, [], [ssh, aws]), (both, [ssh], [aws]), (both, [aws], [ssh]),
                                     (both, [ssh, aws], []), (both, ["Read"], []), (both, ["Read(~/**)"], [])):
            with self.subTest(paths=paths, rules=rules):
                user = {**sandbox({"denyRead": paths}, allowUnsandboxedCommands=False),
                        "permissions": {"defaultMode": "default"}}
                project = {"permissions": {"deny": rules}}
                text = self.run_scan(user, project).stdout
                self.assertIn("`sandbox.filesystem.denyRead`", text)
                self.assertNotIn("For Claude's Read tool, add", text)
                if needed:
                    self.assertEqual(paste_settings(text)["permissions"]["deny"], [rule for rule in (ssh, aws) if rule not in rules])
                for path in paths:
                    rule = f"Read({path}/**)"
                    self.assertEqual(text.count(rule), int(rule in needed))
        user = {**sandbox({"denyRead": both}), "permissions": {"defaultMode": "auto", "deny": [aws]}}
        text = self.run_scan(user).stdout
        self.assertEqual(text.count(ssh), 1)
        self.assertNotIn(aws, text)
        self.assertNotIn(aws, self.run_scan(user, None, "--format", "json").stdout)
