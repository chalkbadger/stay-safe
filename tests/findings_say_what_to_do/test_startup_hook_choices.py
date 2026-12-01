import json
import re

from tests.support import ConfigCase, agent_home, run_home


class StartupHookChoicesTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "repo"
        (self.project / ".claude").mkdir(parents=True)
        self.settings = self.project / ".claude" / "settings.json"

    def report(self):
        before = self.settings.read_bytes()
        run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.project)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(self.settings.read_bytes(), before)
        return run.stdout

    def test_removing_either_startup_hook_preserves_the_other_and_can_be_undone(self):
        hooks = [{"type": "command", "command": name} for name in ("true", "pwd")]
        settings = {"hooks": {"SessionStart": [{"hooks": hooks}]}, "permissions": {"allow": ["WebFetch"]}}
        original = json.dumps(settings)
        self.settings.write_text(original)
        before = self.report()
        overview = before.split("## Claude Code findings", 1)[0]
        self.assertIn("success-only placeholder", overview)
        self.assertIn("working directory for Claude", overview)
        actions = ("returns success without printing anything", "prints the working directory")
        for index, action in enumerate(actions):
            with self.subTest(action=action):
                line = next((line for line in before.splitlines() if action in line), "")
                self.assertIn(action, line)
                self.assertIn(f"hook {index + 1} of matcher group 1", line)
                target = re.search(r"hook (\d+) of matcher group (\d+) under `hooks\.(\w+)`", line)
                self.assertIsNotNone(target, line)
                position, group, event = target.groups()
                location = target.group()
                advice = before.split(action, 1)[1].splitlines()
                change = next(line for line in advice if line.startswith("*Change it:*"))
                self.assertIn(location, change)
                self.assertIn("`.claude/settings.json`", change)
                self.assertIn("1 other startup command", change)
                edited = json.loads(original)
                items = edited["hooks"][event][int(group) - 1]["hooks"]
                removed = items.pop(int(position) - 1)
                self.assertEqual(removed, hooks[index])
                self.assertEqual(items, [hooks[1 - index]])
                self.assertEqual(edited["permissions"], settings["permissions"])
                self.settings.write_text(json.dumps(edited))
                after = self.report()
                self.assertNotIn(action, after)
                self.assertIn(actions[1 - index], after)
                self.assertIn("WebFetch allow rule", after)
                items.insert(int(position) - 1, removed)
                self.settings.write_text(json.dumps(edited))
                self.assertEqual(self.report(), before)
        self.assertIn("original position", before)

    def test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation(self):
        hooks = [{"type": "command", "command": "true && private-marker"},
                 {"type": "command", "command": "pwd", "args": ["private-marker"]},
                 {"type": "command", "command": "true", "shell": "powershell"}]
        settings = {"hooks": {"SessionStart": [{"hooks": hooks}]}}
        self.settings.write_text(json.dumps(settings))
        report = self.report()
        self.assertIn("purpose is unknown", report)
        self.assertNotIn("returns success without printing anything", report)
        self.assertNotIn("prints the working directory", report)
        self.assertNotIn("private-marker", report)
        settings["disableAllHooks"] = True
        hooks.append({"type": "command", "command": "true"})
        self.settings.write_text(json.dumps(settings))
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertIn("turned off by disableAllHooks", run.stdout)
        self.assertNotIn("original position", run.stdout)
        self.assertNotIn("returns success without printing anything", run.stdout)
