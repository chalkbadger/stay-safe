import json
import os
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import closing_line, ConfigCase, agent_home, run_home

HOOK = {"SessionStart": [{"hooks": [{"type": "command", "command": "seed-hook-command --token sk-seed"}]}]}
DECIDES = "can approve or change tool calls"
PRE_TOOL_DECIDES = "can block, change or approve tool calls"
EFFECTS = {"Stop": "can block stopping and keep Claude working", "SubagentStop": "can block the subagent from stopping",
           "TeammateIdle": "can keep the teammate working", "TaskCompleted": "can keep the task open",
           "TaskCreated": "can cancel the task"}
NEVER = "never runs: if is set on an event without tool calls"
MCP = "MCP tool hook; server and tool withheld"
UNKNOWN = ("hooks contains an event Claude Code doesn't document; its name was withheld and its hooks were not "
           "evaluated.")
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolBatch",
          "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop", "SessionEnd")


def read_file(*args, **kwargs):
    from stay_safe import claude
    return claude.read_file(*args, **kwargs)


class ClaudeProgramSettingsTests(ConfigCase):
    def read(self, settings, scope=None):
        path = self.config(json.dumps(settings), "settings.json")
        return read_file(path, "settings-1", **({"scope": scope} if scope else {}))

    def hooks(self, entries):
        return {entry["name"]: (entry["observations"],
                                entry["facts"].get("configured_program", entry["facts"].get("network_access")))
                for entry in entries if entry["kind"] == "hook"}

    def test_unreadable_project_folder_is_a_named_gap(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        project = self.root / "repo"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(json.dumps({"hooks": HOOK}), encoding="utf-8")
        original = os.listdir

        def listdir(path):
            if Path(path) == Path(".claude"):
                raise PermissionError(13, "Permission denied")
            return original(path)

        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(project)
        output, errors = StringIO(), StringIO()
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True), \
                patch("stay_safe.cli.os.listdir", listdir), redirect_stdout(output), redirect_stderr(errors):
            status = main(["--agent", "claude", "--format", "json"])
        self.assertEqual((status, errors.getvalue()), (2, closing_line(output.getvalue())))
        report = json.loads(output.getvalue())
        self.assertEqual(report["sources_read"], ["settings-1"])
        self.assertEqual(report["inspection_gaps"],
                         ["The project's .claude folder could not be checked; its settings were not inspected."])
        self.assertEqual(report["risks"], [])
        self.assertNotIn("seed", json.dumps(report))

    def test_discovery_reads_the_project_file_in_the_current_folder_once(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "default"}}')
        project = self.root / "repo"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(json.dumps({"hooks": HOOK}), encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        report = json.loads(run.stdout)
        self.assertEqual((run.returncode, report["sources_read"]), (0, ["settings-1", "settings-2"]))

        run = run_home(home, "--agent", "claude", "--format", "json", cwd=home)
        self.assertEqual(json.loads(run.stdout)["sources_read"], ["settings-1"])
