import json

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


class ProjectEnvReadBlocks(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.inside = self.home / MARKER / "app"
        self.outside = self.root / MARKER
        for folder in (self.home, self.inside, self.outside):
            (folder / ".claude").mkdir(parents=True)

    def run_scan(self, user, project_settings=None, folder=None, *args):
        folder = folder or self.inside
        for place, value in ((self.home, user), (folder, project_settings)):
            path = place / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(json.dumps(value), encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", *args, cwd=folder)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertNotIn(MARKER, run.stdout)
        return run.stdout.split("stay-safe read", 1)[0]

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

    def test_a_wider_or_unrelated_allow_keeps_the_project_block(self):
        for allow in (["~/"], ["/"], [f"~/{MARKER}"], ["~/other"], ["~/.ssh/*.pub"]):
            with self.subTest(allow=allow):
                opening = self.run_scan(sandbox({"allowRead": allow}), project({"denyRead": ["**/.env"]}))
                self.assertIn(PROJECT, blocked(opening))
                self.assertNotRegex(opening, REOPENED)

    def test_a_user_settings_env_pattern_does_not_count_for_the_project(self):
        opening = self.run_scan(sandbox({"denyRead": ["**/.env", "./**/.env"]}), project({}))
        self.assertIn(NONE, opening)
        self.assertIn(ADD_BOTH, opening)
        opening = self.run_scan(sandbox(), project({"denyRead": ["~/**/.env"]}), self.outside)
        self.assertIn("blocks sandboxed commands from reading `.env` files in your home folder, but not `~/.ssh`, "
                      "`~/.aws` or `.env` files in this project.", opening)
        self.assertIn("To block them too, add `~/.ssh` and `~/.aws` to `sandbox.filesystem.denyRead`, and `**/.env` "
                      "to it in the project's `.claude/settings.json`.", opening)

    def test_without_project_settings_the_line_names_only_the_home_folder(self):
        opening = self.run_scan(sandbox({"denyRead": HOME_DENY}))
        self.assertIn(START + "and `sandbox.filesystem.denyRead` blocks sandboxed commands from reading "
                      + HOME_KINDS + ".", opening)
        self.assertNotIn(PROJECT, opening)
        selected = self.config(json.dumps(sandbox({"denyRead": ["**/.env", *HOME_DENY]})), "selected.json")
        opening = self.run_scan(None, project({"denyRead": ["**/.env"]}), None, "--config", str(selected))
        self.assertIn("`settings-1` turns the Bash sandbox on", opening)
        self.assertNotIn(PROJECT, opening)
