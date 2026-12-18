import json
import os
import shutil
import subprocess
import sys
import unittest

from tests.support import ConfigCase, closing_line, agent_home, run_home, tree_state, fixture_pythonpath


GIT_PATH = os.pathsep.join((os.path.dirname(shutil.which("git")), os.defpath))
LOCAL = ".claude/settings.local.json"
TRACKED = "Git tracks this file"
ELIGIBLE = "git add ."
IGNORED = "Git ignores this untracked file"
UNKNOWN = "could not check"


@unittest.skipIf(os.name == "nt", "repository discovery uses the starting folder on Windows")
class GitStatusTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.repo = self.home / "private-repository"
        self.repo.mkdir()
        self.git(self.repo, "init", "-q")
        self.local(self.repo)

    def local(self, folder):
        (folder / ".claude").mkdir()
        (folder / LOCAL).write_text("PRIVATE-CONTENTS\n")

    def git(self, folder, *args, check=True):
        return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", *args],
                              cwd=folder, env={"HOME": str(self.home), "PATH": GIT_PATH, "GIT_CONFIG_NOSYSTEM": "1"},
                              capture_output=True, check=check, timeout=10).returncode

    def gaps(self, cwd):
        run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=cwd, GIT_CONFIG_NOSYSTEM="1")
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertNotIn("PRIVATE-", run.stdout)
        self.assertNotIn(str(self.home), run.stdout)
        result = json.loads(run.stdout)
        self.assertEqual(result["risks"], [])
        return result["inspection_gaps"]

    def compare(self, folder, gap, status):
        self.assertIn("was not inspected", gap)
        self.assertEqual(self.git(folder, "ls-files", "--error-unmatch", "--", LOCAL, check=False), int(status != TRACKED))
        if status != TRACKED:
            self.assertEqual(self.git(folder, "check-ignore", "-q", "--", LOCAL, check=False), int(status != IGNORED))
        self.assertIn(status, gap)
        if status == TRACKED:
            self.assertIn("keep your copy", gap)
        elif status == ELIGIBLE:
            self.assertIn("before staging", gap)
        else:
            self.assertIn("No change", gap)
            self.assertNotIn("git add ..", gap)

    # Why: #80
    def test_ignore_before_staging_and_ignore_after_staging(self):
        ignore = self.repo / ".gitignore"
        for text, status in (("", ELIGIBLE), (LOCAL, IGNORED), ("", ELIGIBLE)):
            ignore.write_text(text + "\n")
            self.compare(self.repo, self.gaps(self.repo)[0], status)
        self.git(self.repo, "add", "--", LOCAL)
        ignore.write_text(LOCAL + "\n")
        self.compare(self.repo, self.gaps(self.repo)[0], TRACKED)

    # Why: #909
    def test_checking_the_hook_switch_keeps_the_git_status_of_the_private_file(self):
        (self.repo / LOCAL).write_text('{"disableAllHooks": false}', encoding="utf-8")
        (self.repo / ".gitignore").write_text(LOCAL + "\n", encoding="utf-8")
        for status in (IGNORED, TRACKED):
            with self.subTest(status=status):
                for format_name in ("json", "markdown"):
                    run = run_home(self.home, "--check-local-hooks", "--format", format_name,
                                   cwd=self.repo, GIT_CONFIG_NOSYSTEM="1")
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertIn(status, run.stdout)
                    self.assertIn("Other settings were not checked", run.stdout)
            if status == IGNORED:
                self.git(self.repo, "add", "-f", "--", LOCAL)

    # Why: #80
    def test_global_repository_and_nearer_rules_follow_git(self):
        global_dir = self.home / ".config/git"
        global_dir.mkdir(parents=True)
        (global_dir / "ignore").write_text("settings.local.json\n# PRIVATE-PATTERN\n")
        self.compare(self.repo, self.gaps(self.repo)[0], IGNORED)
        info = self.repo / ".git/info/exclude"
        info.write_text("!settings.local.json\n")
        self.compare(self.repo, self.gaps(self.repo)[0], ELIGIBLE)
        (self.repo / ".gitignore").write_text("/.claude/*.json\n")
        self.compare(self.repo, self.gaps(self.repo)[0], IGNORED)
        (self.repo / ".claude/.gitignore").write_text("!settings.local.json\n")
        self.compare(self.repo, self.gaps(self.repo)[0], ELIGIBLE)
        (self.repo / ".gitignore").write_text("/.claude/\n")
        self.compare(self.repo, self.gaps(self.repo)[0], IGNORED)

    # Why: #80
    def test_separate_starting_folder_and_repository_root(self):
        sub = self.repo / "private-subfolder"
        sub.mkdir()
        self.local(sub)
        self.git(self.repo, "add", "--", LOCAL)
        (sub / ".gitignore").write_text(LOCAL + "\n")
        gaps = self.gaps(sub)
        self.assertEqual(len(gaps), 2)
        self.compare(sub, next(g for g in gaps if "starting folder" in g), IGNORED)
        self.compare(self.repo, next(g for g in gaps if "repository root" in g), TRACKED)

    # Why: #80
    def test_linked_and_main_checkouts_have_separate_indexes(self):
        self.git(self.repo, "commit", "--allow-empty", "-qm", "fixture")
        wt = self.home / "private-worktree"
        self.git(self.repo, "worktree", "add", "--detach", str(wt))
        self.local(wt)
        self.git(wt, "add", "--", LOCAL)
        gaps = self.gaps(wt)
        self.assertEqual(len(gaps), 2)
        self.compare(wt, next(g for g in gaps if "starting folder" in g), TRACKED)
        self.compare(self.repo, next(g for g in gaps if "main checkout" in g), ELIGIBLE)

    # Why: #80
    def test_unknown_index_and_ignore_information_give_read_only_checks(self):
        (self.repo / ".gitignore").symlink_to(self.repo / LOCAL)
        gap, = self.gaps(self.repo)
        self.assertIn("Git does not track this file", gap)
        self.assertIn(UNKNOWN, gap)
        self.assertIn("git -c core.fsmonitor=false check-ignore -q -- .claude/settings.local.json from the starting folder", gap)
        (self.repo / ".git/index").write_bytes(b"invalid")
        gap, = self.gaps(self.repo)
        self.assertIn("was not inspected", gap)
        self.assertIn(UNKNOWN, gap)
        self.assertIn("git -c core.fsmonitor=false ls-files --error-unmatch -- .claude/settings.local.json from the starting folder", gap)
        self.assertNotIn("Git does not track", gap)

    # Why: #80
    def test_recommended_rule_wins_over_an_existing_nearer_negation(self):
        self.git(self.repo, "config", "--global", "core.excludesFile", "~/.gitignore_global")
        (self.home / ".gitignore_global").write_text("settings.local.json\n")
        self.compare(self.repo, self.gaps(self.repo)[0], IGNORED)
        nearer = self.repo / ".claude/.gitignore"
        nearer.write_text("!settings.local.json\n")
        gap, = self.gaps(self.repo)
        self.compare(self.repo, gap, ELIGIBLE)
        self.assertIn("/settings.local.json at the end of .claude/.gitignore", gap)
        nearer.write_text(nearer.read_text() + "/settings.local.json\n")
        self.compare(self.repo, self.gaps(self.repo)[0], IGNORED)

    # Why: #80
    def test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged(self):
        self.git(self.repo, "config", "core.excludesFile", str(self.repo / LOCAL))
        before = tree_state(self.repo)
        script = """
import os
import sys
from stay_safe.cli import main
def guard(event, args):
    if event in ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn"):
        raise AssertionError("ran a program")
    if event == "open" and isinstance(args[0], (str, bytes)) and os.path.basename(os.fsdecode(args[0])) == "settings.local.json":
        raise AssertionError("opened local settings")
sys.addaudithook(guard)
raise SystemExit(main(sys.argv[1:]))
"""
        for kind in ("markdown", "json", "sarif"):
            with self.subTest(kind=kind):
                result = subprocess.run([sys.executable, "-B", "-c", script, "--agent", "claude", "--format", kind],
                                        cwd=self.repo, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                                            "GIT_CONFIG_NOSYSTEM": "1"}, capture_output=True,
                                        text=True, timeout=10)
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
                self.assertIn("Git does not track this file", result.stdout)
                self.assertIn("git -c core.fsmonitor=false check-ignore", result.stdout)
                self.assertNotIn(str(self.home), result.stdout)
                self.assertNotIn("PRIVATE-CONTENTS", result.stdout)
        self.assertEqual(tree_state(self.repo), before)

    # Why: #80
    def test_leading_globstar_covers_root_and_nested_files_until_a_nearer_rule_wins(self):
        sub = self.repo / "nested"
        sub.mkdir()
        self.local(sub)
        global_dir = self.home / ".config/git"
        global_dir.mkdir(parents=True)
        pattern = "**/.claude/settings.local.json\n"
        for ignore in (self.repo / ".gitignore", global_dir / "ignore"):
            with self.subTest(rule_source=ignore.name):
                ignore.write_text(pattern)
                gaps = self.gaps(sub)
                self.compare(sub, next(g for g in gaps if "starting folder" in g), IGNORED)
                self.compare(self.repo, next(g for g in gaps if "repository root" in g), IGNORED)
                nearer = sub / ".claude/.gitignore"
                nearer.write_text("!settings.local.json\n")
                self.compare(sub, next(g for g in self.gaps(sub) if "starting folder" in g), ELIGIBLE)
                nearer.unlink()
                ignore.unlink()

    # Why: #80
    def test_absent_skip_worktree_ignore_file_leaves_the_ignore_result_unknown(self):
        rule = self.repo / ".gitignore"
        rule.write_text(LOCAL + "\n")
        self.git(self.repo, "add", "--", ".gitignore")
        self.git(self.repo, "update-index", "--skip-worktree", ".gitignore")
        rule.unlink()
        self.assertEqual(self.git(self.repo, "check-ignore", "-q", "--", LOCAL), 0)
        gap, = self.gaps(self.repo)
        self.assertIn("Git does not track this file", gap)
        self.assertIn("git -c core.fsmonitor=false check-ignore", gap)
        self.git(self.repo, "update-index", "--no-skip-worktree", ".gitignore")
        self.compare(self.repo, self.gaps(self.repo)[0], ELIGIBLE)

    # Why: #80
    def test_malformed_unrelated_git_setting_withholds_both_assurances_until_repaired(self):
        config = self.repo / ".git/config"
        original = config.read_text()
        for rule, status in (("", ELIGIBLE), (LOCAL + "\n", IGNORED)):
            (self.repo / ".gitignore").write_text(rule)
            config.write_text(original + '[user]\n name = "missing closing quote\n')
            self.assertEqual(self.git(self.repo, "check-ignore", "-q", "--", LOCAL, check=False), 128)
            gap, = self.gaps(self.repo)
            self.assertIn("Git configuration", gap)
            self.assertIn("git -c core.fsmonitor=false ls-files", gap)
            self.assertNotIn("Git ignores", gap)
            self.assertNotIn(ELIGIBLE, gap)
            config.write_text(original)
            self.compare(self.repo, self.gaps(self.repo)[0], status)

    # Why: #80
    def test_worktree_config_and_invalid_core_options_do_not_promise_the_wrong_git_status(self):
        self.git(self.repo, "config", "core.repositoryformatversion", "1")
        self.git(self.repo, "config", "--file", ".git/config.worktree", "core.excludesFile", "~/.gitignore_global")
        (self.home / ".gitignore_global").write_text("settings.local.json\n")
        config = self.repo / ".git/config"
        original = config.read_text()
        for value, expected, code in (("true", IGNORED, 0), ("false", ELIGIBLE, 1),
                                      ("2", None, 0), ("mistyped", None, 128)):
            with self.subTest(value=value):
                config.write_text(original + f"[extensions]\nworktreeConfig={value}\n")
                self.assertEqual(self.git(self.repo, "check-ignore", "-q", "--", LOCAL, check=False), code)
                gap, = self.gaps(self.repo)
                if expected:
                    self.compare(self.repo, gap, expected)
                else:
                    self.assertIn("could not check the Git configuration", gap)
                    self.assertNotIn(ELIGIBLE, gap)
                    self.assertNotIn(IGNORED, gap)
        for section, key, value in (("core", "filemode", "mistyped"), ("index", "version", "one"),
                                    ("core", "abbrev", "0"), ("advice", "statusHints", "mistyped")):
            with self.subTest(section=section, key=key):
                config.write_text(original + f"[{section}]\n{key}={value}\n")
                self.assertEqual(self.git(self.repo, "check-ignore", "-q", "--", LOCAL, check=False), 128)
                self.assertIn("could not check the Git configuration", self.gaps(self.repo)[0])
                config.write_text(original)
                self.compare(self.repo, self.gaps(self.repo)[0], ELIGIBLE)

    # Why: #80
    def test_printed_status_checks_run_with_the_configured_filesystem_monitor_disabled(self):
        self.git(self.repo, "config", "core.fsmonitor", "PRIVATE-nonexistent-monitor")
        (self.repo / ".gitignore").write_text(LOCAL + "\n")
        gap, = self.gaps(self.repo)
        commands = [item.split(" from the starting folder.", 1)[0].split() for item in gap.split("Run ")[1:]]
        self.assertEqual(len(commands), 2)
        before = tree_state(self.repo)
        for command, code in zip(commands, (1, 0)):
            self.assertEqual(command[:3], ["git", "-c", "core.fsmonitor=false"])
            result = subprocess.run(command, cwd=self.repo, env={"HOME": str(self.home), "PATH": GIT_PATH,
                                                                  "GIT_CONFIG_NOSYSTEM": "1"}, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertNotIn("PRIVATE-", result.stderr)
        self.assertEqual(tree_state(self.repo), before)
