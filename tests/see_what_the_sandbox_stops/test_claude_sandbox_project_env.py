import json
import re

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
ADD_HOME = "To block them too, add `~/.ssh`, `~/.aws` and `~/**/.env` to `sandbox.filesystem.denyRead`."
ADD_PROJECT = ("To block them too, add `**/.env` to `sandbox.filesystem.denyRead` in the project's "
               "`.claude/settings.json`.")
ADD_BOTH = ("To block them, add `~/.ssh`, `~/.aws` and `~/**/.env` to `sandbox.filesystem.denyRead`, and `**/.env` "
            "to it in the project's `.claude/settings.json`.")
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
    advice = re.search(
        r"To block them, add (.+?) to `sandbox\.filesystem\.denyRead`, and "
        r"(`[^`]+`) to it in the project's `(\.claude/settings\.json)`\.",
        before.stdout,
    )
    case.assertIsNotNone(advice, before.stdout)
    user_paths, project_paths, project_file = advice.groups()
    for path, paths in ((home / ".claude/settings.json", user_paths), (folder / project_file, project_paths)):
        settings = json.loads(path.read_text(encoding="utf-8"))
        settings.setdefault("sandbox", {})["filesystem"] = {"denyRead": re.findall(r"`([^`]+)`", paths)}
        path.write_text(json.dumps(settings), encoding="utf-8")

    after = scan()
    case.assertIn(after.returncode, (0, 2), after.stderr)
    case.assertIn(ALL.replace("These settings", prefix, 1), after.stdout)
    case.assertNotIn("To block them", after.stdout)
    case.assertNotIn("**Not checked: other `sandbox` settings.**", after.stdout)


class ManagedProjectEnvReadBlocks(ManagedSettingsCase):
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
                    self.assertIn(ADD_HOME, opening)
        opening = self.run_scan(sandbox({"denyRead": ["~/.ssh", "~/.aws"]}), project({"denyRead": ["**/.env"]}))
        self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading `~/.ssh`, "
                      "`~/.aws` and `.env` files in this project, but not `.env` files in your home folder.", opening)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}), project({"denyRead": ["**/.env"]}))
        self.assertIn(ALL, opening)
        self.assertNotIn("To block", opening)
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}), project({}), self.outside)
        self.assertIn(HOME_ONLY, opening)
        self.assertIn(ADD_PROJECT, opening)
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
        self.assertIn("`**/.env` to it in the project's `.claude/settings.json`", opening)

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
        self.assertIn(ADD_BOTH, opening)
        opening = self.run_scan(sandbox(), project({"denyRead": ["~/**/.env"]}), self.outside)
        self.assertIn("blocks sandboxed commands from reading `.env` files in your home folder, but not `~/.ssh`, "
                      "`~/.aws` or `.env` files in this project.", opening)
        self.assertIn("To block them too, add `~/.ssh` and `~/.aws` to `sandbox.filesystem.denyRead`, and `**/.env` "
                      "to it in the project's `.claude/settings.json`.", opening)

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
