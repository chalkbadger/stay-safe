import json
import shutil

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.paste_support import paste_settings
from tests.sharing_support import GIT_OPTIONS, PUBLISH
from tests.support import ConfigCase, agent_home, run_home, section, without_rule_links

DRAFT = {"autoMode": {
    "environment": [
        "Trusted repo: /Users/me/src/secret-checkout",
        "Source control: github.com/secret-org/secret-repo and fork github.com/secret-fork/secret-repo",
        "Key internal services: secret-ci.example.com",
    ],
    "allow": ["Running secret-allow-command is allowed"],
}}
FIXED = {
    "permissions": {"ask": ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)",
                            *GIT_OPTIONS, *PUBLISH]},
    "autoMode": {
        "environment": ["$defaults", "Key internal services: secret-ci.example.com"],
        "allow": ["$defaults", "Running secret-allow-command is allowed"],
    },
}
SECRETS = ("secret-checkout", "secret-org", "secret-repo", "secret-fork", "secret-ci", "secret-allow-command",
           "secret-block", "secret-unknown")
REPLACES = "replaces Claude Code's built-in list"
UPDATES = "later updates"
BLOCKS = "built-in blocks are gone"
EVERYWHERE = "every project"
NO_EFFECT = "no effect"
PUSHES = "auto_mode_pushes"


def setup_lines(report, name):
    body = section(render(report, "markdown"), "Claude Code setup")
    return [line for line in body.splitlines() if line.startswith(f"- `{name}`:")]


class AutoModeSetup(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def discovered(self, user, project=None, *args):
        shutil.rmtree(self.root / "home", ignore_errors=True)
        home = agent_home(self.root, claude=json.dumps(user))
        if project is not None:
            (self.root / ".claude").mkdir()
            self.config(json.dumps(project), ".claude/settings.json")
        return run_home(home, "--agent", "claude", *args, cwd=self.root)

    def assert_draft_items(self, markdown, opening):
        setup = section(markdown, "Claude Code setup")
        environment, = [line for line in setup.splitlines() if line.startswith("- `autoMode.environment`:")]
        allow, = [line for line in setup.splitlines() if line.startswith("- `autoMode.allow`:")]
        for line in (environment, allow):
            for words in (REPLACES, UPDATES, '`"$defaults"`'):
                self.assertIn(words, line)
            self.assertNotIn(BLOCKS, line)
        for words in (f"{opening} entry 1 (Trusted repo) and entry 2 (Source control) apply in every project",
                      "trusts", "repos and hosts you trust from every project"):
            self.assertIn(words, environment)
        self.assertNotIn("entry 3", environment)
        findings = section(without_rule_links(markdown), "Claude Code findings")
        step, = [line for line in section(markdown, "What to change").splitlines() if "the ask rules below" in line]
        prefix = ["Edit(~/.claude/CLAUDE.md)"] if opening.startswith("In your") else []
        self.assertEqual(paste_settings(markdown)["permissions"]["ask"],
                         prefix + FIXED["permissions"]["ask"] + ["Bash(rm *)", "Bash(claude plugin*)"])
        for words in (f"Rule `{PUSHES}`", f"[What to change step {step.split('.')[0]}](#what-to-change)", "I64"):
            self.assertIn(words, findings)
        self.assertNotIn("autoMode entries", section(markdown, "Claude Code not checked"))

    # Why: #656
    def test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them(self):
        run = self.discovered(DRAFT)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assert_draft_items(run.stdout, "In your user settings,")
        self.assert_draft_items(render(self.selected(DRAFT), "markdown"), "If this file is your user settings,")
        fixed = self.discovered(FIXED)
        for markdown in (fixed.stdout, render(self.selected(FIXED), "markdown")):
            for words in (REPLACES, EVERYWHERE, "Trusted repo", "Source control", f"`{PUSHES}`", "not evaluated"):
                self.assertNotIn(words, markdown)

    # Why: #656
    def test_defaults_beside_another_slot_gives_no_list_or_trust_item(self):
        report = self.selected({"autoMode": {"environment": ["$defaults", "Trusted cloud buckets: s3://secret-block"]}})
        line, = setup_lines(report, "autoMode.environment")
        for words in (REPLACES, UPDATES, EVERYWHERE, "Trusted"):
            self.assertNotIn(words, line)
        self.assertEqual([gap for gap in report["inspection_gaps"] if "autoMode" in gap], [])

    # Why: #656
    def test_deny_lists_without_defaults_say_the_built_in_blocks_are_gone(self):
        for key in ("soft_deny", "hard_deny"):
            with self.subTest(key=key):
                report = self.selected({"autoMode": {key: ["Never touch secret-block"]}})
                line, = setup_lines(report, f"autoMode.{key}")
                for words in (REPLACES, BLOCKS, '`"$defaults"`'):
                    self.assertIn(words, line)
                kept = self.selected({"autoMode": {key: ["$defaults", "Never touch secret-block"]}})
                line, = setup_lines(kept, f"autoMode.{key}")
                self.assertNotIn(BLOCKS, line)
                self.assertNotIn(REPLACES, line)

    # Why: #656
    def test_slot_labels_match_only_at_the_start_of_user_level_environment_entries(self):
        report = self.selected({"autoMode": {"environment": [
            "$defaults", "Organization: secret-org", "  source control: secret-org", "Key internal services: Trusted repo",
            "Trusted repositories: secret-repo", 7, "Trusted Repo - secret-checkout"]}})
        line, = setup_lines(report, "autoMode.environment")
        for words in ("entry 3 (Source control) and entry 7 (Trusted repo)", EVERYWHERE):
            self.assertIn(words, line)
        for words in ("entry 2", "entry 4", "entry 5", "entry 6", REPLACES):
            self.assertNotIn(words, line)

    # Why: #656
    def test_list_notes_state_the_effect_for_user_settings_and_qualify_it_for_a_selected_file(self):
        project = {"autoMode": {"environment": ["Trusted repo: secret-checkout"], "soft_deny": ["Never touch secret-block"]}}
        (self.root / "proj" / ".claude").mkdir(parents=True)
        selected = self.root / "proj" / ".claude" / "settings.json"
        selected.write_text(json.dumps(project), encoding="utf-8")
        chosen = run_home(self.root, "--agent", "claude", "--config", str(selected), cwd=self.root).stdout
        user = self.discovered(project).stdout
        qualifier = "If this file is your user settings or passed with `--settings`, it replaces"
        for name in ("autoMode.environment", "autoMode.soft_deny"):
            with self.subTest(name=name):
                line, = [line for line in section(chosen, "Claude Code setup").splitlines()
                         if line.startswith(f"- `{name}`:")]
                self.assertIn(f'- `{name}`: has no `"$defaults"`. {qualifier}', line)
                line, = [line for line in section(user, "Claude Code setup").splitlines()
                         if line.startswith(f"- `{name}`:")]
                self.assertIn(f'- `{name}`: has no `"$defaults"`, so it replaces', line)
                self.assertNotIn("If this file", line.split("Add")[0])

    # Why: #656
    def test_auto_mode_only_in_project_settings_has_no_effect_and_nothing_else(self):
        project = {"autoMode": {**DRAFT["autoMode"], "soft_deny": ["Never touch secret-block"],
                                "classifyAllShell": True, "secret-unknown": 1}}
        run = self.discovered({"permissions": {"defaultMode": "default"}}, project, "--format", "json")
        report = json.loads(run.stdout)
        notes = {entry["name"]: entry["observations"] for entry in report["catalog"]
                 if entry["name"].startswith("autoMode")}
        self.assertEqual(list(notes), ["autoMode"])
        note, = notes["autoMode"]
        for words in ("ignores", NO_EFFECT):
            self.assertIn(words, note)
        self.assertEqual([gap for gap in report["inspection_gaps"] if "autoMode" in gap], [])
        text = run_home(self.root / "home", "--agent", "claude", cwd=self.root).stdout
        line, = [line for line in section(text, "Claude Code setup").splitlines() if line.startswith("- `autoMode`:")]
        self.assertIn(NO_EFFECT, line)
        for words in (REPLACES, BLOCKS, EVERYWHERE):
            self.assertNotIn(words, text)
        user = self.selected({"autoMode": {"environment": ["Trusted repo: secret-checkout"]}})
        self.assertNotIn(NO_EFFECT, render(user, "markdown"))

    # Why: #656
    def test_entry_text_stays_private_in_every_format(self):
        settings = {**DRAFT, "autoMode": {**DRAFT["autoMode"], "soft_deny": ["Never touch secret-block"],
                                          "hard_deny": "secret-block", "secret-unknown": ["secret-unknown"]}}
        report = self.selected(settings)
        project = self.discovered({}, {"autoMode": DRAFT["autoMode"]}, "--format", "json")
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                for text in (render(report, output), project.stdout):
                    for secret in SECRETS:
                        self.assertNotIn(secret, text)

    # Why: #656
    def test_lists_of_the_wrong_shape_and_unread_keys_are_not_checked(self):
        report = self.selected({"autoMode": {"hard_deny": "secret-block", "secret-unknown": True}})
        gaps = [gap for gap in report["inspection_gaps"] if "autoMode" in gap]
        self.assertTrue(any("autoMode.hard_deny" in gap and "list" in gap for gap in gaps), gaps)
        self.assertTrue(any("were not evaluated" in gap for gap in gaps), gaps)
        self.assertEqual(setup_lines(report, "autoMode.hard_deny"), [])

    # Why: #656
    def test_disabled_auto_mode_stays_not_checked_and_has_no_push_warning(self):
        for disabled in ({"disableAutoMode": "disable"}, {"permissions": {"disableAutoMode": "disable"}}):
            with self.subTest(disabled=disabled):
                report = self.selected({**DRAFT, **disabled})
                self.assertTrue(any("disableAutoMode is set" in gap for gap in report["inspection_gaps"]))
                self.assertEqual([risk for risk in report["risks"] if risk["rule"] == PUSHES], [])
