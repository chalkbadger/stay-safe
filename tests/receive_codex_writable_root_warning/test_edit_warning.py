import json
import os
import shlex
import subprocess
import sys

from tests.support import ConfigCase, ROOT

PLUGIN = ROOT / "plugins" / "stay-safe-codex"
UNCHECKED = "Stay Safe: Edits outside the project aren't being checked in this session."
# The patch grammar and the PreToolUse envelope are from Codex rust-v0.180.0:
# codex-rs/apply-patch/src/parser.rs and codex-rs/hooks/src/events/pre_tool_use.rs.
LOCAL_ONLY = """
import runpy
import sys

def audit(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system"}:
        raise AssertionError(event)

sys.addaudithook(audit)
runpy.run_path(sys.argv[1], run_name="__main__")
"""


class CodexEditWarningCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.home = self.root / "home"
        self.codex_home = self.root / "custom-codex"
        for folder in (self.project, self.home, self.codex_home):
            folder.mkdir()
        self.config = self.codex_home / "config.toml"
        self.config.write_text(
            'sandbox_mode = "workspace-write"\n'
            '[sandbox_workspace_write]\n'
            'writable_roots = ["~/notes", "../other folder", "../project/nested"]\n',
            encoding="utf-8",
        )

    def handler(self):
        config = json.loads((PLUGIN / "hooks" / "hooks.json").read_bytes())
        return next(
            (group for group in config["hooks"].get("PreToolUse", [])
             if group.get("matcher") == "apply_patch"), None,
        )

    def call(self, patch, session="fixture-session", tool="apply_patch", python=None):
        group = self.handler()
        # On the before commit, the plugin emits no reply for an edit.
        if group is None:
            return {}
        hook, = group["hooks"]
        command = shlex.split(hook["command"])
        self.assertEqual(command[:-1], ["python3", "-I", "-B"])
        script = command[-1].replace("${PLUGIN_ROOT}", str(PLUGIN))
        payload = json.dumps({
            "hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(self.project),
            "tool_input": {"command": f"*** Begin Patch\n{patch}\n*** End Patch"},
            "session_id": session, "tool_target_is_remote": False, "permission_mode": "default",
        })
        if python is None:
            python = sys.executable
            if sys.version_info < (3, 11):
                python = os.environ.get("STAY_SAFE_REFERENCE_PYTHON")
                if not python:
                    self.skipTest("Edit warning checks require Python 3.11 or later")
        result = subprocess.run(
            [python, "-I", "-B", "-c", LOCAL_ONLY, script],
            cwd=self.project, env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "CODEX_HOME": str(self.codex_home)},
            input=payload, text=True, encoding="utf-8", capture_output=True, timeout=5,
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        reply = json.loads(result.stdout or "{}")
        self.assertLessEqual(reply.keys(), {"systemMessage"})
        return reply

    # Why: #1046
    def test_patch_operations_show_the_configured_folder_and_how_to_remove_it(self):
        file = "../home/notes/a name.txt"
        for operation in (f"*** Add File: {file}\n+hello",
                          f"*** Update File: {file}\n@@\n-before\n+after",
                          f"*** Delete File: {file}",
                          f"*** Update File: moved.txt\n*** Move to: {file}\n@@\n-before\n+after"):
            with self.subTest(operation=operation):
                reply = self.call(operation, session=operation)
                self.assertEqual(reply.get("systemMessage"),
                                 "Stay Safe: This edit is outside the project. Your settings list "
                                 "~/notes as writable without asking. To have Codex ask first, "
                                 f"remove ~/notes from writable_roots in {self.config}.")
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertFalse((self.home / "notes").exists())

    # Why: #1046
    def test_edits_inside_project_or_outside_listed_folders_stay_quiet(self):
        for path in ("nested/example.txt", "../home/notes-sibling/example.txt", "../elsewhere.txt"):
            with self.subTest(path=path):
                self.assertEqual(self.call(f"*** Add File: {path}\n+sample"), {})
        self.assertEqual(self.call("*** Add File: ../home/notes/file\n+sample", tool="exec_command"), {})

    # Why: #1046
    def test_each_folder_warns_once_per_session(self):
        first = "*** Add File: ../home/notes/one\n+one"
        second = "*** Add File: ../other folder/two\n+two"
        self.assertIn("~/notes", self.call(first).get("systemMessage", ""))
        self.assertEqual(self.call(first.replace("/one", "/three")), {})
        self.assertIn("../other folder", self.call(second).get("systemMessage", ""))
        self.assertIn("~/notes", self.call(first, session="another-session").get("systemMessage", ""))

    # Why: #1046
    def test_invalid_write_settings_report_the_gap_once_per_session(self):
        patch = "*** Add File: ../home/notes/hello\n+hello"
        for value in ('[sandbox_workspace_write\n', '[sandbox_workspace_write]\nwritable_roots = 42'):
            with self.subTest(value=value):
                self.config.write_text(value, encoding="utf-8")
                self.assertEqual(self.call(patch, session=value), {"systemMessage": UNCHECKED})
                self.assertEqual(self.call(patch, session=value), {})

    # Why: #1046
    def test_registered_hook_is_synchronous_and_continues_on_failure(self):
        group = self.handler()
        self.assertIsNotNone(group, "The plugin has no apply_patch warning hook")
        hook, = group["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertFalse(hook.get("async", False))
        self.assertEqual(hook.get("onFailure", "continue"), "continue")
        self.assertGreater(hook["timeout"], 0)
        self.assertLess(hook["timeout"], 8)
