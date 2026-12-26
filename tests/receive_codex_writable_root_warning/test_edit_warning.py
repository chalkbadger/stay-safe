import json
import shlex
import shutil
import subprocess
import sys

from tests.support import ConfigCase, ROOT, hang_guard

PLUGIN = ROOT / "plugins" / "stay-safe-codex"
UNCHECKED = "Stay Safe: Edits outside the project aren't being checked in this session."
LOCAL_ONLY = """
import runpy
import sys

script, scanner, reader = sys.argv[1:]
if reader != "native":
    sys.modules["tomllib"] = None
if reader == "missing":
    sys.modules["stay_safe"] = None
else:
    sys.path.append(scanner)

def audit(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system"}:
        raise AssertionError(event)

sys.addaudithook(audit)
runpy.run_path(script, run_name="__main__")
"""


class CodexEditWarningCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.home = self.root / "home"
        self.codex_home = self.root / "settings" / "custom-codex"
        for folder in (self.project, self.home, self.codex_home):
            folder.mkdir(parents=True)
        self.scanner = self.root / "installed-scanner"
        package = self.scanner / "stay_safe"
        shutil.copytree(ROOT / "stay_safe" / "_tomli", package / "_tomli", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "stay_safe" / "__init__.py", package / "__init__.py")
        self.config = self.codex_home / "config.toml"
        self.config.write_text(
            'sandbox_mode = "workspace-write"\n'
            '[sandbox_workspace_write]\n'
            'writable_roots = ["~/notes", "../other folder", "../../project/nested"]\n',
            encoding="utf-8",
        )

    def handler(self):
        config = json.loads((PLUGIN / "hooks" / "hooks.json").read_bytes())
        return next(
            (group for group in config["hooks"].get("PreToolUse", [])
             if group.get("matcher") == "apply_patch"), None,
        )

    def call(self, patch, session="fixture-session", tool="apply_patch", reader="native"):
        group = self.handler()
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
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", LOCAL_ONLY, script, str(self.scanner), reader],
            cwd=self.project, env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "CODEX_HOME": str(self.codex_home), "PYTHONPATH": str(self.project)},
            input=payload, text=True, encoding="utf-8", capture_output=True, timeout=hang_guard(5),
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        reply = json.loads(result.stdout or "{}")
        self.assertLessEqual(reply.keys(), {"systemMessage"})
        return reply

    # Why: #1046
    def test_patch_operations_show_the_configured_folder_and_how_to_remove_it(self):
        file = "../home/notes/a name.txt"
        notes = self.home / "notes"
        notes.mkdir()
        target = notes / "a name.txt"
        moved = self.project / "moved.txt"
        cases = (
            (f"*** Add File: {file}\n+hello", None),
            (f"*** Update File: {file}\n@@\n-before\n+after", target),
            (f"*** Delete File: {file}", target),
            (f"*** Update File: moved.txt\n*** Move to: {file}\n@@\n-before\n+after", moved),
        )
        for operation, existing in cases:
            with self.subTest(operation=operation):
                target.unlink(missing_ok=True)
                moved.unlink(missing_ok=True)
                if existing:
                    existing.write_bytes(b"before\n")
                reply = self.call(operation, session=operation)
                self.assertEqual(reply.get("systemMessage"),
                                 "Stay Safe: This edit is outside the project. Your settings list "
                                 "~/notes as writable without asking. To have Codex ask first, "
                                 f"remove ~/notes from writable_roots in {self.config}.")
                for path in (target, moved):
                    if path == existing:
                        self.assertEqual(path.read_bytes(), b"before\n")
                    else:
                        self.assertFalse(path.exists())

    # Why: #1046
    def test_edits_inside_project_or_outside_listed_folders_stay_quiet(self):
        for path in ("nested/example.txt", "../home/notes-sibling/example.txt", "../elsewhere.txt"):
            with self.subTest(path=path):
                self.assertEqual(self.call(f"*** Add File: {path}\n+sample"), {})
        self.assertEqual(self.call("*** Add File: ../home/notes/file\n+sample", tool="exec_command"), {})

    # Why: #1046
    def test_each_folder_warns_once_per_session(self):
        first = "*** Add File: ../home/notes/one\n+one"
        second = "*** Add File: ../settings/other folder/two\n+two"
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
    def test_bundled_reader_warns_without_using_project_modules(self):
        fake = self.project / "stay_safe"
        fake.mkdir()
        (fake / "__init__.py").write_text('raise AssertionError("Project-local import")\n', encoding="utf-8")
        patch = "*** Add File: ../home/notes/hello\n+hello"
        self.assertIn("~/notes", self.call(patch, reader="bundled").get("systemMessage", ""))

    # Why: #1046
    def test_missing_readers_report_the_gap_once_per_session(self):
        patch = "*** Add File: ../home/notes/hello\n+hello"
        self.assertEqual(self.call(patch, reader="missing"), {"systemMessage": UNCHECKED})
        self.assertEqual(self.call(patch, reader="missing"), {})
        self.assertEqual(self.call(patch, session="another-session", reader="missing"), {"systemMessage": UNCHECKED})

    # Why: #1046
    def test_legacy_list_stays_quiet_with_explicit_profile_or_other_sandbox_mode(self):
        patch = "*** Add File: ../home/notes/hello\n+hello"
        roots = '[sandbox_workspace_write]\nwritable_roots = ["~/notes"]\n'
        for setting in ('default_permissions = ":workspace"', 'sandbox_mode = "read-only"',
                        'sandbox_mode = "danger-full-access"'):
            with self.subTest(setting=setting):
                self.config.write_text(setting + "\n" + roots, encoding="utf-8")
                self.assertEqual(self.call(patch), {})
        self.config.write_text('sandbox_mode = "workspace-write"\n' + roots, encoding="utf-8")
        self.assertIn("~/notes", self.call(patch).get("systemMessage", ""))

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
