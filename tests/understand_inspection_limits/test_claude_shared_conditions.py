import json
import re

from tests.support import ConfigCase, run_home, section


class ClaudeSharedConditions(ConfigCase):
    # Why: #1327, #1615
    def test_each_shared_condition_appears_once_when_findings_depend_on_it(self):
        home, project = self.root / "home", self.root / "project"
        command = {"type": "command", "command": "guard"}
        http = {"type": "http", "url": "https://example.invalid/check", "onFailure": "block"}
        for folder, handlers in ((home, [command, {**command, "onFailure": "block"}]),
                                 (project, [command, http])):
            settings = folder / ".claude" / "settings.json"
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({
                "permissions": {"defaultMode": "auto" if folder == home else "default"},
                "sandbox": {"enabled": True, "allowUnsandboxedCommands": folder == project},
                **({"enableAllProjectMcpServers": True} if folder == project else {}),
                "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": handlers}]},
            }), encoding="utf-8")
        local = project / ".claude" / "settings.local.json"
        local.write_text("{}", encoding="utf-8")
        (project / ".mcp.json").write_text(json.dumps({
            "mcpServers": {name: {"command": "npx"} for name in ("files", "db")},
        }), encoding="utf-8")
        discovered = run_home(home, "--agent", "claude", cwd=project)
        local.unlink()
        older_retry = run_home(home, "--agent", "claude", cwd=project)
        selected = []
        for name, settings in (
                ("auto", {"permissions": {"defaultMode": "auto"}}),
                ("bypass", {"permissions": {"defaultMode": "bypassPermissions"},
                            "sandbox": {"enabled": True, "allowUnsandboxedCommands": True}})):
            path = self.config(json.dumps(settings), name + ".json")
            selected.extend(("--config", str(path)))
        snapshots = run_home(home, "--agent", "claude", *selected, cwd=project)
        trusted = (r"When you trust this folder, an interactive session starts "
                   r"the servers (?:that )?your project approves without asking\.")
        self.assertEqual(len(re.findall(trusted, discovered.stdout)), 1)
        self.assertRegex(section(discovered.stdout, "Claude Code findings"), trusted)
        cases = (
            (discovered, "What the Claude Code report can't see", (
                "Outside Code Mode, Claude Code 2.1.295 or later applies the `PreToolUse` hook failure rules",
                "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing.",
                "which stay-safe didn't read, can turn hooks off with `disableAllHooks`.",
            )),
            (discovered, "Claude Code findings", (
                "`claude -p`, the Agent SDK and cloud sessions start the servers in `.mcp.json` without asking",
                "stay-safe could not determine this project's recorded trust mark. "
                "The repository's own approval does not count without exact-folder trust. "
                "An interactive session then asks before connecting unless another approval or exception applies.",
                "Only managed settings keep a hook running when a project's settings set",
            )),
            (older_retry, "What Claude can do without asking you", (
                "but `.claude/settings.json` turns retries outside the sandbox back on.",
            )),
            (snapshots, "What Claude can do without asking you", (
                "selects auto mode, where a classifier, not you, approves Bash commands.",
                "selects bypassPermissions, where Bash commands run without asking you.",
                "The Bash sandbox is off in",
                "but `sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it.",
            )),
            (snapshots, "What to change", ("Bash rules match the command as written",)),
        )
        for run, placement, conditions in cases:
            self.assertIn(run.returncode, (0, 2), run.stderr)
            for condition in conditions:
                with self.subTest(condition=condition):
                    self.assertEqual(run.stdout.count(condition), 1)
                    self.assertIn(condition, section(run.stdout, placement))
