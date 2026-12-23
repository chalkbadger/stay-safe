import json
import tempfile
from pathlib import Path

from tests.support import ConfigCase, plugin_home, run_home, section


REMOVE = "If you don’t want this program reviewing those calls, remove hook 1 from the first group under `hooks.PreToolUse`."
LIMIT = ("Only managed settings keep a hook running when a project's settings set `\"disableAllHooks\": true` or your "
         "organization sets `allowManagedHooksOnly`.")
COPY = "Others using this repository need their own copy of a hook you move."
PROJECT_ONE = "If you rely on this hook, move it to your user or managed settings, where this repository can't change it."
USER_ONE = "If you rely on this hook, keep it."
PROJECT_MANY = "Move the hooks you rely on to your user or managed settings, where this repository can't change them."
MOVE = "to your user or managed settings"
CONFIG_ONE = "If you rely on this hook, keep it in your user or managed settings, where a repository can't change it."
CONFIG_MANY = "Keep the hooks you rely on in your user or managed settings, where a repository can't change them."


def guard_settings(groups=1, permission_requests=0):
    hook = {"type": "command", "command": "private-guard --policy private-policy hook", "onFailure": "block"}
    other = {"type": "command", "command": "private-guard hook"}
    hooks = {"PreToolUse": [{"matcher": "*", "hooks": [hook]} for _ in range(groups)],
             "PostToolUse": [{"matcher": "*", "hooks": [other]}]}
    if permission_requests:
        hooks["PermissionRequest"] = [{"matcher": "*", "hooks": [other]} for _ in range(permission_requests)]
    return {"hooks": hooks, "permissions": {"defaultMode": "default"}}


class KeepAPreToolHook(ConfigCase):
    def place(self, where, settings, *args, **env):
        base = Path(tempfile.mkdtemp(dir=self.root))
        home, project = base / "home", base / "project"
        (home / ".claude").mkdir(parents=True)
        (project / ".claude").mkdir(parents=True)
        user = {"permissions": {"defaultMode": "default"}}
        text = json.dumps(settings)
        if where == "user":
            (home / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        else:
            (home / ".claude" / "settings.json").write_text(json.dumps(user), encoding="utf-8")
        if where == "project":
            (project / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        selected = []
        if where == "config":
            path = base / "settings.json"
            path.write_text(text, encoding="utf-8")
            selected = ["--config", str(path)]
        return run_home(home, "--agent", "claude", *selected, *args, cwd=project, **env)

    def advice(self, run):
        return self.line(run, "*What to do:*")

    def check(self, run):
        return self.line(run, "*Check:*")

    def line(self, run, label):
        finding = section(run.stdout, "Claude Code findings")
        return finding.split(label, 1)[1].split("\n\n", 1)[0].strip()

    def test_a_project_hook_can_be_kept_and_moved_out_of_the_project(self):
        run = self.place("project", guard_settings())
        self.assertEqual(self.advice(run), PROJECT_ONE + " " + REMOVE)
        self.assertTrue(self.check(run).endswith(" " + COPY + " " + LIMIT), self.check(run))
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_a_user_hook_can_be_kept_without_being_moved(self):
        run = self.place("user", guard_settings())
        self.assertEqual(self.advice(run), USER_ONE + " " + REMOVE)
        self.assertTrue(self.check(run).endswith(" " + LIMIT), self.check(run))
        self.assertNotIn(COPY, run.stdout)
        self.assertNotIn(MOVE, run.stdout)
        self.assertNotIn("private-", run.stdout + run.stderr)

    # Why: #652
    def test_a_selected_file_says_where_to_keep_the_hook_and_how_to_remove_it(self):
        run = self.place("config", guard_settings())
        self.assertEqual(self.advice(run), CONFIG_ONE + " " + REMOVE)
        self.assertTrue(self.check(run).endswith(" " + LIMIT), self.check(run))
        self.assertEqual(run.stdout.count(LIMIT), 1)
        self.assertNotIn(COPY, run.stdout)
        self.assertNotIn("this repository", run.stdout)
        self.assertNotIn("private-", run.stdout + run.stderr)

    # Why: #652
    def test_several_hooks_in_selected_files_share_the_keep_advice_and_one_limit(self):
        many = self.place("config", guard_settings(groups=2))
        self.assertTrue(self.advice(many).startswith(CONFIG_MANY + " If you don’t want a program"), self.advice(many))
        mixed = self.place("config", guard_settings(permission_requests=1))
        self.assertTrue(self.advice(mixed).startswith(
            "If you rely on the `PreToolUse` hook, keep it in your user or managed settings, where a repository can't "
            "change it. If you don’t want a program"), self.advice(mixed))
        base = Path(tempfile.mkdtemp(dir=self.root))
        paths = []
        for name in ("first.json", "second.json"):
            paths += ["--config", str(base / name)]
            (base / name).write_text(json.dumps(guard_settings()), encoding="utf-8")
        both = run_home(base, "--agent", "claude", *paths, cwd=base)
        findings = section(both.stdout, "Claude Code findings")
        self.assertEqual(findings.count(CONFIG_ONE + " " + REMOVE), 2)
        self.assertEqual(both.stdout.count(LIMIT), 1)
        for run in (many, mixed, both):
            self.assertNotIn("private-", run.stdout + run.stderr)

    def test_several_project_hooks_are_moved_together(self):
        run = self.place("project", guard_settings(groups=2))
        advice = self.advice(run)
        self.assertTrue(advice.startswith(PROJECT_MANY + " If you don’t want a program reviewing those calls"), advice)
        self.assertEqual(run.stdout.count(MOVE), 2)
        self.assertEqual(run.stdout.count(LIMIT), 1)
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_several_user_hooks_are_kept_where_they_are(self):
        run = self.place("user", guard_settings(groups=2))
        advice = self.advice(run)
        self.assertTrue(advice.startswith("Keep the hooks you rely on. If you don’t want a program"), advice)
        self.assertNotIn(MOVE, run.stdout)
        self.assertNotIn(COPY, run.stdout)
        self.assertEqual(run.stdout.count(LIMIT), 1)

    def test_a_permission_request_hook_alone_gets_no_keep_advice(self):
        settings = {"hooks": {"PermissionRequest": [{"matcher": "*", "hooks": [
            {"type": "command", "command": "private-guard hook"}]}]}, "permissions": {"defaultMode": "default"}}
        for where in ("project", "user"):
            with self.subTest(where=where):
                run = self.place(where, settings)
                self.assertIn("remove hook 1 from the first group under `hooks.PermissionRequest`", run.stdout)
                self.assertNotIn("you rely on", run.stdout)
                self.assertNotIn(COPY, run.stdout)
                self.assertNotIn(LIMIT, run.stdout)

    # Why: #652
    def test_the_managed_settings_limit_is_stated_once_per_report(self):
        base = Path(tempfile.mkdtemp(dir=self.root))
        home, project = base / "home", base / "project"
        for folder in (home, project):
            (folder / ".claude").mkdir(parents=True)
            (folder / ".claude" / "settings.json").write_text(json.dumps(guard_settings()), encoding="utf-8")
        run = run_home(home, "--agent", "claude", cwd=project)
        findings = section(run.stdout, "Claude Code findings")
        self.assertEqual(findings.count("### Claude Code finding "), 2)
        self.assertEqual(findings.count(USER_ONE + " " + REMOVE), 1)
        self.assertEqual(findings.count(PROJECT_ONE + " " + REMOVE), 1)
        self.assertEqual(run.stdout.count(LIMIT), 1)
        self.assertEqual(run.stdout.count(COPY), 1)
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_beside_a_permission_request_hook_the_advice_counts_and_names_only_pretool_hooks(self):
        for groups, expected in ((1, "If you rely on the `PreToolUse` hook, move it " + MOVE +
                                  ", where this repository can't change it."),
                                 (2, "Move the `PreToolUse` hooks you rely on " + MOVE +
                                  ", where this repository can't change them.")):
            with self.subTest(groups=groups):
                run = self.place("project", guard_settings(groups=groups, permission_requests=1))
                advice = self.advice(run)
                self.assertTrue(advice.startswith(expected + " If you don’t want a program"), advice)
                self.assertEqual(run.stdout.count(LIMIT), 1)
                self.assertNotIn("private-", run.stdout + run.stderr)

    # Why: #652
    def test_a_selected_file_in_a_hosted_session_keeps_only_the_removal_sentence(self):
        for groups in (1, 2):
            with self.subTest(groups=groups):
                run = self.place("config", guard_settings(groups=groups), CLAUDE_CODE_REMOTE="true")
                self.assertNotIn("you rely on", run.stdout)
                self.assertNotIn(LIMIT, run.stdout)
                self.assertIn("If you don’t want", self.advice(run))
                self.assertNotIn("private-", run.stdout + run.stderr)
        self.assertEqual(self.advice(self.place("config", guard_settings(), CLAUDE_CODE_REMOTE="true")), REMOVE)

    # Why: #652
    def test_a_hosted_session_keeps_only_the_removal_sentence(self):
        run = self.place("project", guard_settings(), CLAUDE_CODE_REMOTE="true")
        self.assertIn("standalone hosted session", run.stdout)
        self.assertEqual(self.advice(run), REMOVE)
        self.assertNotIn(LIMIT, run.stdout)

    # Why: #652
    def test_the_placement_changes_no_count_status_or_withheld_command_in_any_format(self):
        for output in ("markdown", "json", "sarif"):
            results = {}
            for where, env in (("project", {}), ("user", {}), ("config", {}), ("project", {"CLAUDE_CODE_REMOTE": "true"})):
                with self.subTest(output=output, where=where):
                    run = self.place(where, guard_settings(), "--format", output, **env)
                    self.assertNotIn("private-", run.stdout + run.stderr)
                    if output == "json":
                        results[where, bool(env)] = (run.returncode, len(json.loads(run.stdout)["risks"]))
                    elif output == "sarif":
                        results[where, bool(env)] = (run.returncode, len(json.loads(run.stdout)["runs"][0]["results"]))
                    else:
                        findings = section(run.stdout, "Claude Code findings")
                        results[where, bool(env)] = (run.returncode, findings.count("### Claude Code finding "))
            self.assertEqual(len(set(results.values())), 1, (output, results))
            self.assertEqual(next(iter(results.values()))[1], 1, (output, results))

    # Why: #652
    def test_a_plugin_hook_leaves_the_limit_for_my_own_hook(self):
        plugin_hook = {"PreToolUse": [{"hooks": [{"type": "command", "command": "seed-command ./seed-script.sh"}]}]}
        base = Path(tempfile.mkdtemp(dir=self.root))
        home, folder = plugin_home(base, guard_settings(), plugin_hook), base / "repo"
        folder.mkdir()
        run = run_home(home, "--agent", "claude", cwd=folder)
        findings = section(run.stdout, "Claude Code findings")
        self.assertEqual(findings.count("### Claude Code finding "), 2)
        self.assertEqual(findings.count(USER_ONE + " " + REMOVE), 1)
        self.assertEqual(run.stdout.count(LIMIT), 1)
        self.assertNotIn("private-", run.stdout + run.stderr)
