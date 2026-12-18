import json
import subprocess

from tests.support import ConfigCase, agent_home, run_home

TRUST = "hasTrustDialogAccepted"


class ClaudeProjectTrustTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "projects" / "workspace"
        self.project.mkdir(parents=True)

    def write_projects(self, projects, directory=None):
        (directory or self.home).joinpath(".claude.json").write_text(
            json.dumps({"projects": projects}), encoding="utf-8")

    def assert_trust(self, folder, marked, count, config=None):
        filename = "$CLAUDE_CONFIG_DIR/.claude.json" if config else "~/.claude.json"
        mark = "a trust mark" if marked else "no trust mark"
        folders = "folder" if count == 1 else "folders"
        expected = [f"`{filename}` records {mark} for this project.",
                    f"`{filename}` records {count} {folders} marked as trusted in total."]
        env = {"CLAUDE_CONFIG_DIR": str(config)} if config else {}
        for format_name in ("markdown", "json"):
            run = run_home(self.home, "--agent", "claude", "--format", format_name, cwd=folder, **env)
            self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
            if format_name == "json":
                report = json.loads(run.stdout)
                observations = [item["observations"] for item in report["catalog"]
                                if item["kind"] == "workspace trust"]
                self.assertEqual(observations, [expected])
                self.assertEqual(report["risks"], [])
            else:
                for line in expected:
                    self.assertIn(f"- {line}\n", run.stdout)

    # Why: #481
    def test_the_report_shows_the_mark_for_the_repository_root_or_the_folder_outside_git(self):
        parent = str(self.project.parent.resolve())
        project = str(self.project.resolve())
        child = self.project / "child"
        child.mkdir()
        self.write_projects({parent: {TRUST: True}, project: {TRUST: True}})
        self.assert_trust(self.project, marked=True, count=2)
        self.assert_trust(child, marked=False, count=2)
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        for current in ({TRUST: True}, {TRUST: False}, {}, None):
            with self.subTest(current=current):
                projects = {parent: {TRUST: True}, str(child.resolve()): {TRUST: True}}
                if current is not None:
                    projects[project] = current
                self.write_projects(projects)
                for folder in (self.project, child):
                    self.assert_trust(folder, marked=current == {TRUST: True},
                                      count=3 if current == {TRUST: True} else 2)

    # Why: #481
    def test_the_custom_account_file_counts_only_absolute_project_keys_and_shows_zero(self):
        config = self.root / "private-config"
        config.mkdir()
        (config / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        project = str(self.project.resolve())
        self.write_projects({project: {TRUST: True}})
        projects = {project: {TRUST: False}, "relative-key": {TRUST: True}}
        self.write_projects(projects, config)
        self.assert_trust(self.project, marked=False, count=0, config=config)
        projects[str((self.root / "not-on-disk").resolve())] = {TRUST: True}
        self.write_projects(projects, config)
        self.assert_trust(self.project, marked=False, count=1, config=config)

    # Why: #923
    def test_the_discovery_report_counts_confirmed_missing_marks_and_explains_them(self):
        checkout = self.project.resolve()
        deleted = checkout.parent / "deleted-project"
        deleted.mkdir()
        deleted.rmdir()
        future = checkout.parent / "future-project"
        for paths, expected in (
                ([checkout], "0 marked paths are missing on this computer."),
                ([checkout, deleted, future], "2 marked paths are missing on this computer.")):
            self.write_projects({str(path): {TRUST: True} for path in paths})
            for format_name in ("markdown", "json"):
                with self.subTest(count=len(paths), format_name=format_name):
                    run = run_home(self.home, "--agent", "claude", "--format", format_name, cwd=checkout)
                    self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
                    observations = run.stdout
                    if format_name == "json":
                        report = json.loads(run.stdout)
                        observations = "\n".join(note for entry in report["catalog"] for note in entry["observations"])
                    self.assertIn(expected, observations)
                    if len(paths) > 1:
                        for text in ("may have been deleted", "before a clone", "trust-6a07b4"):
                            self.assertIn(text, observations)
