import json
import tempfile
from pathlib import Path

from tests.support import ConfigCase, run_home, section


REMOVE = "If you don’t want this program reviewing those calls, remove hook 1 from the first group under `hooks.PreToolUse`."
LIMIT = ("Only managed settings keep a hook running when a project's settings set `\"disableAllHooks\": true` or your "
         "organization sets `allowManagedHooksOnly`.")
PROJECT_ONE = ("If you rely on this hook, keep it and move it to your user settings or to managed settings. Hooks there "
               "still run in this project, and this repository can't change them. Anyone else using this repository "
               "then needs their own copy. " + LIMIT)
USER_ONE = "If you rely on this hook, keep it. " + LIMIT
PROJECT_MANY = "Keep the hooks you rely on and move them to your user settings or to managed settings."
MOVE = "to your user settings or to managed settings"


def guard_settings(groups=1):
    hook = {"type": "command", "command": "private-guard --policy private-policy hook", "onFailure": "block"}
    return {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [hook]} for _ in range(groups)],
                      "PostToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "private-guard hook"}]}]},
            "permissions": {"defaultMode": "default"}}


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
        finding = section(run.stdout, "Claude Code findings")
        return finding.split("*What to do:*", 1)[1].split("\n\n", 1)[0].strip()

    def test_a_project_hook_can_be_kept_and_moved_out_of_the_project(self):
        run = self.place("project", guard_settings())
        self.assertEqual(self.advice(run), REMOVE + " " + PROJECT_ONE)
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_a_user_hook_can_be_kept_without_being_moved(self):
        run = self.place("user", guard_settings())
        self.assertEqual(self.advice(run), REMOVE + " " + USER_ONE)
        self.assertNotIn(MOVE, run.stdout)
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_a_selected_file_gets_no_claim_about_where_it_lives(self):
        run = self.place("config", guard_settings())
        self.assertEqual(self.advice(run), REMOVE)
        self.assertNotIn("If you rely on", run.stdout)
        self.assertNotIn(LIMIT, run.stdout)

    def test_several_project_hooks_are_moved_together(self):
        run = self.place("project", guard_settings(groups=2))
        advice = self.advice(run)
        self.assertIn(PROJECT_MANY, advice)
        self.assertEqual(run.stdout.count(MOVE), 1)
        self.assertEqual(advice.count(LIMIT), 1)
        self.assertNotIn("private-", run.stdout + run.stderr)

    def test_a_hosted_session_keeps_only_the_removal_sentence(self):
        run = self.place("project", guard_settings(), CLAUDE_CODE_REMOTE="true")
        self.assertIn("standalone hosted session", run.stdout)
        self.assertEqual(self.advice(run), REMOVE)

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
                        results[where, bool(env)] = (run.returncode, run.stdout.split("\n", 1)[0])
            self.assertEqual(len(set(results.values())), 1, (output, results))
