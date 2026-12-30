import json
import os
import re

from stay_safe.claude_report import inspect
from stay_safe.report import render

from tests.paste_support import paste_settings
from tests.managed_settings import ManagedSettingsCase
from tests.support import ConfigCase, run_home

START = "These settings turn the Bash sandbox on, "
HOME_KINDS = "`~/.ssh`, `~/.aws` and `.env` files in your home folder"
HOME_DENY = ["~/.ssh", "~/.aws", "~/**/.env"]
ALL = (START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading `~/.ssh`, `~/.aws`, "
       "`.env` files in your home folder and `.env` files in this project.")
PROJECT_ONLY = (START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading `.env` files in this "
                "project, but not `~/.ssh`, `~/.aws` or `.env` files in your home folder.")
HOME_ONLY = (START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading " + HOME_KINDS
             + ", but not `.env` files in this project.")
NONE = (START + "but `sandbox.filesystem.denyRead` doesn't block sandboxed commands from reading `~/.ssh`, `~/.aws`, "
        "`.env` files in your home folder or `.env` files in this project.")
HOME_RULES = ["Read(~/.ssh/**)", "Read(~/.aws/**)"]
PROJECT_RULE = "`Read(**/.env)` to `permissions.deny` in the project's `.claude/settings.json`"
HOME_ENV = {"denyRead": ["~/**/.env"]}
ADD_BOTH = f"Also add `~/**/.env` to `sandbox.filesystem.denyRead`, and {PROJECT_RULE}."
REOPENED = r"`sandbox\.filesystem\.allowRead` can re-open part of [^\n]*`\.env` files in this project\."
PROJECT = "`.env` files in this project"
MARKER = "private-marker-folder"


def sandbox(filesystem=None):
    table = {"enabled": True, "autoAllowBashIfSandboxed": False}
    if filesystem is not None:
        table["filesystem"] = filesystem
    return {"sandbox": table}


def blocked(opening):
    line = next(line for line in opening.splitlines() if line.startswith(START))
    lead = START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading "
    return line.removeprefix(lead).split(". ", 1)[0].split(", but not", 1)[0] if line.startswith(lead) else ""


def project(filesystem):
    return {"sandbox": {"filesystem": filesystem}}


def follow_read_block_advice(case, scan, home, folder, *, managed=False):
    before = scan()
    case.assertIn(before.returncode, (0, 2), before.stderr)
    prefix = "As configured, these settings" if managed else "These settings"
    case.assertIn(NONE.replace("These settings", prefix, 1), before.stdout)
    case.assertIn(ADD_BOTH if managed else "Also add " + PROJECT_RULE, before.stdout)
    case.assertIn("Merge into `~/.claude/settings.json`", before.stdout)
    user_rules = paste_settings(before.stdout)["permissions"]["deny"]
    case.assertEqual(user_rules, HOME_RULES)
    advice = before.stdout.split("Also add ", 1)[1].split(".\n", 1)[0]
    if managed:
        home_path, project_rule = advice.split(", and ", 1)
        filesystem = {"denyRead": [home_path.split("`")[1]]}
    else:
        project_rule = advice
        filesystem = paste_settings(before.stdout)["sandbox"]["filesystem"]
    case.assertEqual(filesystem, HOME_ENV)
    project_rules = re.findall(r"`(Read\([^`]+\))`", project_rule)
    case.assertEqual(project_rules, ["Read(**/.env)"])
    for path, rules in ((home / ".claude/settings.json", user_rules), (folder / ".claude/settings.json", project_rules)):
        settings = json.loads(path.read_text(encoding="utf-8"))
        settings["permissions"] = {"deny": rules}
        if rules == user_rules:
            settings.setdefault("sandbox", {})["filesystem"] = filesystem
        path.write_text(json.dumps(settings), encoding="utf-8")

    after = scan()
    case.assertIn(after.returncode, (0, 2), after.stderr)
    case.assertIn(prefix + " turn the Bash sandbox on, and `permissions.deny` blocks sandboxed commands from "
                  "reading `~/.ssh`, `~/.aws` and `.env` files in this project", after.stdout)
    case.assertIn("`sandbox.filesystem.denyRead` blocks `.env` files in your home folder", after.stdout)
    case.assertIn(PROJECT, after.stdout)
    case.assertNotIn("but not `.env`", after.stdout)
    case.assertNotIn("To block them", after.stdout)
    case.assertNotIn("**Not checked: other `sandbox` settings.**", after.stdout)


class ManagedProjectEnvReadBlocks(ManagedSettingsCase):
    # Why: #1717
    def test_managed_read_positions_are_checked_in_their_source(self):
        self.write_managed({**sandbox(), "permissions": {"deny": ["Read(~/.ssh/**)", f"Read({MARKER})",
                                                                    f"Read({MARKER}/[ab])"]}})
        self.write_settings({"permissions": {"deny": ["Read(~/.aws/**)"]}}, "user")
        report = self.scan("markdown")
        self.assertIn("As configured, these settings turn the Bash sandbox on, and `permissions.deny` blocks "
                      "sandboxed commands from reading `~/.ssh` and `~/.aws`", report.stdout)
        self.assertNotIn(MARKER, report.stdout)
        gaps = json.loads(self.scan().stdout)["inspection_gaps"]
        self.assertEqual([g for g in gaps if "permissions.deny" in g],
                         ["managed-policy-1: Rule 3 in permissions.deny was not checked."])

    # Why: #1717
    def test_managed_only_permission_rules_exclude_my_user_read_deny(self):
        self.write_managed({**sandbox(), "allowManagedPermissionRulesOnly": True,
                            "permissions": {"deny": ["Read(~/.aws/**)"]}})
        self.write_settings({"permissions": {"deny": ["Read(~/.ssh/**)"]}}, "user")
        text = self.scan("markdown").stdout
        self.assertIn("`permissions.deny` blocks sandboxed commands from reading `~/.aws`, but not `~/.ssh`", text)

    # Why: #1533
    def test_following_the_rendered_deny_read_advice_when_managed_policy_enables_the_sandbox(self):
        self.write_managed(sandbox())
        self.write_settings({}, "user")
        self.write_settings({}, "project")
        follow_read_block_advice(self, lambda: self.scan("markdown"), self.home, self.project, managed=True)


class ProjectEnvReadBlocks(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.inside = self.home / MARKER / "app"
        self.outside = self.root / MARKER
        for folder in (self.home, self.inside, self.outside):
            (folder / ".claude").mkdir(parents=True)

    def run_scan(self, user, project_settings=None, folder=None, *args, **env):
        folder = folder or self.inside
        for place, value in ((self.home, user), (folder, project_settings)):
            path = place / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(json.dumps(value), encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", *args, cwd=folder, **env)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertNotIn(MARKER, run.stdout)
        return run.stdout.split("stay-safe read", 1)[0]

    # Why: #1533
    def test_following_the_rendered_deny_read_advice(self):
        (self.home / ".claude/settings.json").write_text(json.dumps(sandbox()), encoding="utf-8")
        (self.outside / ".claude/settings.json").write_text("{}", encoding="utf-8")
        follow_read_block_advice(
            self, lambda: run_home(self.home, "--agent", "claude", cwd=self.outside), self.home, self.outside,
        )

    # Why: #940
    def test_a_malformed_allow_list_leaves_covered_reads_unconfirmed_across_settings_files(self):
        unsure = (START + "but stay-safe couldn't confirm that `sandbox.filesystem.denyRead` blocks sandboxed "
                  "commands from reading `~/.ssh`, `~/.aws`, `.env` files in your home folder or `.env` files in "
                  "this project.")
        for user_extra, project_extra in (({"allowRead": MARKER}, {}), ({}, {"allowRead": None})):
            with self.subTest(user_extra=user_extra, project_extra=project_extra):
                opening = self.run_scan(sandbox({"denyRead": HOME_DENY, **user_extra}),
                                        project({"denyRead": ["**/.env"], **project_extra}))
                self.assertIn(unsure, opening)
                self.assertEqual(blocked(opening), "")
                opening = self.run_scan(sandbox({"denyRead": ["~/.ssh"], **user_extra}),
                                        project({"denyRead": ["**/.env"], **project_extra}))
                self.assertIn(START + "but `sandbox.filesystem.denyRead` doesn't block sandboxed commands from "
                              "reading `~/.aws` or `.env` files in your home folder. stay-safe couldn't confirm that "
                              "it blocks `~/.ssh` or `.env` files in this project.", opening)
                self.assertEqual(blocked(opening), "")

    # Why: #940
    def test_malformed_and_unplaceable_allow_reads_each_explain_unconfirmed_blocks(self):
        malformed_note = "stay-safe couldn't check `sandbox.filesystem.allowRead` because it needs a list of paths."
        entry_note = ("`sandbox.filesystem.allowRead` has an entry that isn't text, which stay-safe can't place, "
                      "so it may re-open them.")
        user_deny = {"denyRead": HOME_DENY}
        project_deny = {"denyRead": ["**/.env"]}
        for user_allow, project_allow in (({"allowRead": [5]}, {"allowRead": MARKER}),
                                          ({"allowRead": None}, {"allowRead": [5]})):
            with self.subTest(user_allow=user_allow, project_allow=project_allow):
                opening = self.run_scan(sandbox({**user_deny, **user_allow}),
                                        project({**project_deny, **project_allow}))
                self.assertEqual(blocked(opening), "")
                self.assertIn(malformed_note, opening)
                self.assertIn(entry_note, opening)
                opening = self.run_scan(sandbox(user_allow), project(project_allow))
                self.assertIn(NONE, opening)
                self.assertNotIn(malformed_note, opening)
                self.assertNotIn(entry_note, opening)
        opening = self.run_scan(sandbox({**user_deny, "allowRead": [5]}), project(project_deny))
        self.assertIn(entry_note, opening)
        self.assertNotIn(malformed_note, opening)

    # Why: #940
    def test_leaving_allow_read_out_or_using_a_list_preserves_the_read_block_report(self):
        field_gap = "**Not checked: `sandbox.filesystem.allowRead`.**"
        for allow in ({}, {"allowRead": []}, {"allowRead": ["~/.ssh/config"]}):
            with self.subTest(allow=allow):
                user = sandbox({"denyRead": HOME_DENY, **allow})
                project_settings = project({"denyRead": ["**/.env"]})
                opening = self.run_scan(user, project_settings)
                if allow.get("allowRead"):
                    self.assertEqual(blocked(opening), "`~/.aws` and " + PROJECT)
                    self.assertIn("`sandbox.filesystem.allowRead` can re-open part of `~/.ssh` and "
                                  "`.env` files in your home folder.", opening)
                else:
                    self.assertIn(ALL, opening)
                run = run_home(self.home, "--agent", "claude", cwd=self.inside)
                self.assertNotIn(field_gap, run.stdout)

    # Why: #633
    def test_a_project_env_deny_counts_this_projects_env_files(self):
        for deny in (["**/.env"], ["./**/.env"], ["~/**/.env"]):
            with self.subTest(deny=deny):
                opening = self.run_scan(sandbox(), project({"denyRead": deny}))
                if deny == ["~/**/.env"]:
                    self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading "
                                  "`.env` files in your home folder and `.env` files in this project, but not "
                                  "`~/.ssh` or `~/.aws`.", opening)
                else:
                    self.assertIn(PROJECT_ONLY, opening)
                    self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)
                    self.assertEqual(paste_settings(opening)["permissions"]["deny"], HOME_RULES)
        opening = self.run_scan(sandbox({"denyRead": ["~/.ssh", "~/.aws"]}), project({"denyRead": ["**/.env"]}))
        self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading `~/.ssh`, "
                      "`~/.aws` and `.env` files in this project, but not `.env` files in your home folder.", opening)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}), project({"denyRead": ["**/.env"]}))
        self.assertIn(ALL, opening)
        self.assertNotIn("To block", opening)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}), project({}), self.outside)
        self.assertIn(HOME_ONLY, opening)
        self.assertIn("Also add " + PROJECT_RULE, opening)
        opening = self.run_scan(sandbox({"denyRead": ["~/**/.env"]}), project({}))
        self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading `.env` files "
                      "in your home folder and `.env` files in this project, but not `~/.ssh` or `~/.aws`.", opening)
        for deny in (["~/"], ["/"]):
            with self.subTest(deny=deny):
                self.assertIn(ALL, self.run_scan(sandbox({"denyRead": deny}), project({})))

    # Why: #798
    def test_only_the_unpadded_project_deny_counts_as_a_block(self):
        user = sandbox()
        padded = self.run_scan(user, project({"denyRead": ["**/.env "]}))
        self.assertIn(NONE, padded)
        self.assertNotIn("**/.env ", padded)
        self.assertIn(PROJECT_ONLY, self.run_scan(user, project({"denyRead": ["**/.env"]})))

    # Why: #633
    def test_with_the_home_folder_unknown_home_entries_dont_count_for_the_project(self):
        settings = {**sandbox({"denyRead": ["**/.env", "~/**/.env"], "allowRead": ["~/other"]})}
        opening = self.run_scan(None, settings, None, HOME="")
        self.assertNotIn(PROJECT, blocked(opening))
        self.assertRegex(opening, REOPENED)
        opening = self.run_scan(None, sandbox({"denyRead": ["~/**/.env"]}), None, HOME="")
        self.assertNotIn(PROJECT, blocked(opening))
        self.assertEqual(paste_settings(opening)["permissions"]["deny"], ["Read(**/.env)"])
        self.assertIn("Merge into `.claude/settings.json`", opening)

    # Why: #633
    def test_an_allow_entry_that_could_reach_the_project_keeps_its_env_files_uncounted(self):
        for user_allow, project_allow in (([], ["./src"]), ([], ["."]),
                                          ([f"~/{MARKER}/app/src"], []), ([f"~/{MARKER}/*"], [])):
            with self.subTest(user_allow=user_allow, project_allow=project_allow):
                opening = self.run_scan(sandbox({"denyRead": HOME_DENY, "allowRead": user_allow}),
                                        project({"denyRead": ["**/.env"], "allowRead": project_allow}))
                self.assertNotIn(PROJECT, blocked(opening))
                self.assertRegex(opening, REOPENED)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY, "allowRead": ["/opt/keys"]}),
                                project({"denyRead": ["**/.env"]}))
        self.assertIn(START + "but stay-safe couldn't confirm that `sandbox.filesystem.denyRead` blocks sandboxed "
                      "commands from reading `~/.ssh`, `~/.aws`, `.env` files in your home folder or `.env` files in "
                      "this project.", opening)
        self.assertIn("`sandbox.filesystem.allowRead` has an absolute path, which stay-safe can't place, so it may "
                      "re-open them.", opening)

    # Why: #633
    def test_a_wider_or_unrelated_allow_keeps_the_project_block(self):
        for allow in (["~/"], ["/"], [f"~/{MARKER}"], ["~/other"], ["~/.ssh/*.pub"]):
            with self.subTest(allow=allow):
                opening = self.run_scan(sandbox({"allowRead": allow}), project({"denyRead": ["**/.env"]}))
                self.assertIn(PROJECT, blocked(opening))
                self.assertNotRegex(opening, REOPENED)

    # Why: #633
    def test_a_user_settings_env_pattern_does_not_count_for_the_project(self):
        opening = self.run_scan(sandbox({"denyRead": ["**/.env", "./**/.env"]}), project({}))
        self.assertIn(NONE, opening)
        self.assertIn("Also add " + PROJECT_RULE, opening)
        self.assertEqual(paste_settings(opening)["sandbox"]["filesystem"], HOME_ENV)
        self.assertEqual(paste_settings(opening)["permissions"]["deny"], HOME_RULES)
        opening = self.run_scan(sandbox(), project({"denyRead": ["~/**/.env"]}), self.outside)
        self.assertIn("blocks sandboxed commands from reading `.env` files in your home folder, but not `~/.ssh`, "
                      "`~/.aws` or `.env` files in this project.", opening)
        self.assertEqual(paste_settings(opening)["permissions"]["deny"], HOME_RULES)
        self.assertIn("Also add " + PROJECT_RULE, opening)

    # Why: #633
    def test_without_project_settings_the_line_names_only_the_home_folder(self):
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}))
        self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading "
                      + HOME_KINDS + ".", opening)
        self.assertNotIn(PROJECT, opening)
        selected = self.config(json.dumps(sandbox({"denyRead": ["**/.env", *HOME_DENY]})), "selected.json")
        opening = self.run_scan(None, project({"denyRead": ["**/.env"]}), None, "--config", str(selected))
        self.assertIn("`settings-1` turns the Bash sandbox on", opening)
        self.assertNotIn(PROJECT, opening)

    # Why: #633, #1238
    def test_a_wider_allow_over_a_wildcard_env_deny_names_the_macos_version(self):
        note = ("On macOS before Claude Code v2.1.236, a wider `allowRead` entry re-opened what a wildcard `denyRead` "
                "entry matched, so on those versions sandboxed commands can still read ")
        for allow in (["~/"], ["/"], [f"~/{MARKER}"]):
            with self.subTest(allow=allow):
                opening = self.run_scan(sandbox({"allowRead": allow}), project({"denyRead": ["**/.env"]}))
                self.assertIn(PROJECT, blocked(opening))
                self.assertIn(note + PROJECT + ".", opening)
        opening = self.run_scan(sandbox({"denyRead": ["~/**/.env"], "allowRead": ["/"]}), project({}), self.outside)
        self.assertIn(note + "`.env` files in your home folder.", opening)
        user = sandbox({"allowRead": ["/"]})
        user["sandbox"]["credentials"] = {"files": [{"path": "~/**/.env", "mode": "deny"}]}
        opening = self.run_scan(user, project({}), self.outside)
        self.assertIn("On macOS before Claude Code v2.1.236, a wider `allowRead` entry re-opened what a wildcard "
                      "entry in `sandbox.credentials.files` matched, so on those versions sandboxed commands can "
                      "still read `.env` files in your home folder.", opening)
        for allow in ([], ["~/other"]):
            with self.subTest(allow=allow):
                opening = self.run_scan(sandbox({"denyRead": ["~/.ssh"], "allowRead": allow}),
                                        project({"denyRead": ["**/.env"]}))
                self.assertIn(PROJECT, blocked(opening))
                self.assertNotIn("v2.1.236", opening)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}), project({"denyRead": ["**/.env"]}))
        self.assertIn(ALL, opening)
        self.assertNotIn("v2.1.236", opening)

    # Why: #1717
    def test_only_portable_project_read_patterns_cover_nested_env_files(self):
        (self.outside / "CLAUDE.md").write_text("Never read nested/.env.", encoding="utf-8")
        for rule in ("Read(**/.env)", "Read(./**/.env)", "Read(.env)", "Read(./.env)", "Read(//**/.env)",
                     "Read(/.env)", "Read(**/.env.example)", "Read", "Read(../**/.env)"):
            with self.subTest(rule=rule):
                opening = self.run_scan(sandbox(), {"permissions": {"deny": [rule]}}, self.outside)
                covered = rule in ("Read(**/.env)", "Read(./**/.env)")
                self.assertEqual(PROJECT_ONLY.replace("sandbox.filesystem.denyRead", "permissions.deny") in opening,
                                 covered)
                if rule == "Read(//**/.env)":
                    self.assertIn("Linux and WSL2", opening)
                    self.assertIn("first directory", opening)
                report = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.outside)
                self.assertEqual(any(r["rule"] == "unenforced_env_instruction" for r in json.loads(report.stdout)["risks"]),
                                 not covered)
        self.assertIn(NONE, self.run_scan({**sandbox(), "permissions": {"deny": ["Read(**/.env)"]}}, {}))

    # Why: #1717
    def test_relative_env_rules_stay_checked_without_sandbox_credit_in_user_and_selected_files(self):
        (self.inside / "CLAUDE.md").write_text("Never read .env files.", encoding="utf-8")
        for rule in ("Read(.env)", "Read(**/.env)", "Read(./**/.env)"):
            settings = {**sandbox(), "permissions": {"defaultMode": "default", "deny": [rule]}}
            opening = self.run_scan(settings, {})
            self.assertIn(NONE, opening)
            path = self.config(json.dumps(settings), "selected.json")
            for args in ((), ("--config", str(path))):
                with self.subTest(rule=rule, selected=bool(args)):
                    result = run_home(self.home, "--agent", "claude", *args, "--format", "json", cwd=self.inside)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["inspection_gaps"], [])
                    if args:
                        selected = run_home(self.home, "--agent", "claude", *args, cwd=self.inside)
                        self.assertNotIn("blocks sandboxed commands from reading", selected.stdout)
                    else:
                        risk, = [r for r in report["risks"] if r["rule"] == "unenforced_env_instruction"]
                        self.assertIn("a `Read` deny rule covers `.env` files in this project", risk["explanation"])

    # Why: #1717
    def test_later_read_exception_only_affects_the_same_source(self):
        (self.inside / "CLAUDE.md").write_text("Never read .env files.", encoding="utf-8")
        exception = f"Read(!{MARKER}/.env)"
        for deny in ("Read(**/.env)", "Read(./**/.env)"):
            for user, rules, covered in (([], [deny, exception], False), ([], [deny], True),
                                         ([], [exception, deny], True), ([exception], [deny], True)):
                with self.subTest(user=user, rules=rules):
                    opening = self.run_scan({**sandbox(), "permissions": {"deny": user}}, {"permissions": {"deny": rules}})
                    self.assertEqual(PROJECT_ONLY.replace("sandbox.filesystem.denyRead", "permissions.deny") in opening,
                                     covered)
                    result = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.inside)
                    self.assertNotIn(MARKER, result.stdout)
                    report = json.loads(result.stdout)
                    risks = [r for r in report["risks"] if r["rule"] == "unenforced_env_instruction"]
                    if covered:
                        self.assertEqual(risks, [])
                        self.assertNotIn("Read(!", opening)
                    else:
                        risk, = risks
                        self.assertIn("couldn't confirm that it blocks " + PROJECT, opening)
                        self.assertIn("couldn't confirm", risk["explanation"])
                        for text in (opening, risk["advice"]):
                            self.assertIn("Read(!", text)
                            self.assertIn("Remove or narrow", text)
                            self.assertNotIn("`Read(**/.env)` to", text)
                        self.assertFalse([gap for gap in report["inspection_gaps"] if "permissions.deny" in gap])

    # Why: #1717
    def test_project_at_filesystem_root_does_not_get_a_first_component_wildcard_block(self):
        settings = self.config(json.dumps({**sandbox(), "permissions": {"deny": ["Read(**/.env)"]}}), "root.json")
        files = {"settings-1": ".claude/settings.json"}
        os.chdir(self.root.anchor)
        report = inspect([settings], discovered=True, scopes=["project"], discovered_files=files, cloud=True)
        text = render(report, "markdown", files)
        self.assertNotIn("`permissions.deny` blocks sandboxed commands", text)
        self.assertIn("first directory", text)
        self.assertNotIn("Rule 1 in permissions.deny", text)
        self.assertNotIn("`Read(**/.env)`", text)

    # Why: #1717
    def test_wildcard_directory_leaves_project_read_blocks_unconfirmed_with_private_repair(self):
        folder = self.home / f"[{MARKER}]" / "app"
        (folder / ".claude").mkdir(parents=True)
        (folder / "CLAUDE.md").write_text("Never read .env files.", encoding="utf-8")
        for settings, field in (({"permissions": {"deny": ["Read(**/.env)"]}}, "permissions.deny"),
                                (project({"denyRead": ["**/.env"]}), "sandbox.filesystem.denyRead")):
            with self.subTest(field=field):
                opening = self.run_scan(sandbox(), settings, folder)
                self.assertIn("couldn't confirm that it blocks " + PROJECT, opening)
                self.assertIn("wildcard character in the project path", opening)
                markdown = run_home(self.home, "--agent", "claude", cwd=folder).stdout
                self.assertEqual(markdown.count("wildcard character in the project path"), 1)
                self.assertNotIn(MARKER, markdown)
                self.assertIn("Rename", opening)
                self.assertIn("where-wildcards-work-in-sandbox-paths", opening)
                self.assertNotIn("`Read(**/.env)` to", opening)
                result = run_home(self.home, "--agent", "claude", "--format", "json", cwd=folder)
                self.assertNotIn(MARKER, result.stdout)
                risk, = [r for r in json.loads(result.stdout)["risks"] if r["rule"] == "unenforced_env_instruction"]
                self.assertIn("couldn't confirm", risk["explanation"])
                self.assertIn("wildcard", risk["advice"])
                self.assertIn("Rename", risk["advice"])
                self.assertNotIn("`Read(**/.env)` to", risk["advice"])
                control = self.run_scan(sandbox(), settings, self.inside)
                self.assertIn(PROJECT_ONLY.replace("sandbox.filesystem.denyRead", field), control)
                self.assertNotIn("wildcard character in the project path", control)
