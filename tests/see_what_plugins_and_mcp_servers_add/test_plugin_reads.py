import json
import os
import subprocess
import sys
from pathlib import Path

from tests.support import ROOT, ConfigCase, agent_home, scan_bytecode_cache, hang_guard
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import PluginHookCase

SCAN = """
import json
import os
import sys
from unittest.mock import patch

PROCESSES = {"subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty"}
opened, started = [], []

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if os.fsdecode(args[0]) == ".claude":
            assert args[2] & ~getattr(os, "O_CLOEXEC", 0) == os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        opened.append(os.fsdecode(args[0]))
    elif event in PROCESSES or event.startswith("socket."):
        started.append(event)
        raise RuntimeError("stay-safe started a process or used a socket")

sys.addaudithook(guard)
try:
    from stay_safe import claude
    from stay_safe.cli import main
    open_folder = claude.open_folder

    def fixture_root(name, parent=None):
        return open_folder(sys.argv[2] if name == "/" and parent is None else name, parent)

    with patch.object(claude, "open_folder", side_effect=fixture_root):
        raise SystemExit(main(["--agent", "claude", "--format", "json"]))
finally:
    record = json.dumps({"opened": opened, "started": started})
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(record)
"""


class PluginReadTests(ConfigCase):
    # Why: #545, #1466
    def test_a_plugin_scan_reads_its_configuration_and_referenced_hook_script_without_starting_a_process(self):
        enabled = {"decoy@market": True, "linked@market": True}
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default"},
                                                        "enabledPlugins": enabled}))
        plugins = home / ".claude" / "plugins"
        install = plugins / "cache" / "market" / "decoy" / "1.0.0"
        outside = self.root / "outside"
        for folder in (install / "hooks", install / ".claude-plugin", install / "scripts", install / "monitors", install / "bin",
                       outside / "hooks"):
            folder.mkdir(parents=True)
        hooks = {"hooks": {"SessionStart": [{"hooks": [{"type": "command",
                                                        "command": "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh"}]}]}}
        (install / "hooks" / "hooks.json").write_text(json.dumps(hooks), encoding="utf-8")
        (install / ".claude-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
        for decoy in ("scripts/run.sh", "scripts/decoy.sh", "hooks/extra.json", ".mcp.json", "monitors/monitors.json",
                      "monitors/extra.json", "bin/decoy-program"):
            (install / decoy).write_text("seed", encoding="utf-8")
        (plugins / "cache" / "market" / "unused.json").write_text("{}", encoding="utf-8")
        (outside / "hooks" / "hooks.json").write_text(json.dumps(hooks), encoding="utf-8")
        linked = plugins / "cache" / "market" / "linked"
        linked.symlink_to(outside)
        records = {"decoy@market": [{"scope": "user", "installPath": str(install)}],
                   "linked@market": [{"scope": "user", "installPath": str(linked)}]}
        (plugins / "installed_plugins.json").write_text(json.dumps({"plugins": records}), encoding="utf-8")
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text("{}", encoding="utf-8")

        record = self.root / "record.json"
        system_root = self.root / "system-root"
        system_root.mkdir()
        run = subprocess.run([sys.executable, "-B", "-c", SCAN, str(record), str(system_root)], cwd=project,
                             env={"HOME": str(home), "PYTHONPATH": str(ROOT),
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertTrue(record.exists(), run.stderr)
        seen = json.loads(record.read_text(encoding="utf-8"))
        self.assertEqual(seen["started"], [])
        beside = {path for path in seen["opened"] if "/" not in path}
        opened = [Path(os.path.realpath(os.path.join(project, path))) for path in seen["opened"] if "/" in path]
        opened = [path for path in opened if not path.is_dir()]
        self.assertEqual(len(json.loads(run.stdout)["risks"]), 1)
        real = Path(os.path.realpath(self.root))
        under_test = {path.relative_to(real).as_posix() for path in opened if real in path.parents}
        self.assertEqual(under_test, {
            "home/.claude/settings.json",
            "home/.claude.json",
            "project/.claude/settings.json",
            "home/.claude/plugins/installed_plugins.json",
        })
        missing_system_folder = {"darwin": {"Library"}, "linux": {"etc"}}.get(sys.platform, set())
        project_folders = {".claude"} if os.name != "nt" else set()
        self.assertEqual(beside, missing_system_folder | project_folders | {
            "cache", "market", "decoy", "linked", "1.0.0", "hooks", "hooks.json",
            ".claude-plugin", "plugin.json", ".mcp.json", "monitors", "monitors.json", "bin", "run.sh",
        })


class ManifestFileReadTests(PluginHookCase):
    # Why: #1445
    def test_manifest_reads_the_nested_json_and_never_opens_rejected_targets_or_starts_a_process(self):
        nested = "fixture-dir/nested/selected.json"
        rejected = ["../parent-escape.json", str(self.root / "absolute-escape.json"), "./file-link.json",
                    "./directory-link/through-link.json", "C:drive-escape.json", "https://example.invalid/remote.json",
                    "//example.invalid/share/unc-escape.json", "./bundle.dxt", "./directory.json"]
        unread = ["missing.json", "invalid.json", "oversized.json", "not-object.json", "invalid-wrapper.json"]
        references = [f"./{nested}", *rejected, *unread]
        if hasattr(os, "mkfifo"):
            references.append("pipe.json")
        home, folder, install = self.case("manifest-files", manifest={"mcpServers": references})
        payload = '{"mcpServers":{"selected":{"command":"inert-command"}}}'
        (install / nested).parent.mkdir(parents=True)
        (install / nested).write_text(payload, encoding="utf-8")
        for path in (install.parent / "parent-escape.json", self.root / "absolute-escape.json",
                     install / "file-target.json", install / "not-declared.json", install / "bundle.dxt"):
            path.write_text(payload, encoding="utf-8")
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "through-link.json").write_text(payload, encoding="utf-8")
        (install / "file-link.json").symlink_to(install / "file-target.json")
        (install / "directory-link").symlink_to(outside, target_is_directory=True)
        (install / "directory.json").mkdir()
        (install / "invalid.json").write_text("{", encoding="utf-8")
        (install / "oversized.json").write_text(payload + " " * (1024 * 1024), encoding="utf-8")
        (install / "not-object.json").write_text("[]", encoding="utf-8")
        (install / "invalid-wrapper.json").write_text('{"mcpServers":[]}', encoding="utf-8")
        if hasattr(os, "mkfifo"):
            os.mkfifo(install / "pipe.json")

        record, system_root = self.root / "record.json", self.root / "system-root"
        system_root.mkdir()
        run = subprocess.run([sys.executable, "-B", "-c", SCAN, str(record), str(system_root)], cwd=folder,
                             env={**{key: os.environ[key] for key in ("SYSTEMROOT", "PATH") if key in os.environ},
                                  "HOME": str(home), "USERPROFILE": str(home), "PYTHONPATH": str(ROOT),
                                  "PYTHONIOENCODING": "utf-8",
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertTrue(record.exists(), run.stderr)
        seen = json.loads(record.read_text(encoding="utf-8"))
        self.assertEqual(seen["started"], [])
        opened = {Path(path).name for path in seen["opened"]}
        self.assertTrue({"selected.json", "invalid.json", "oversized.json", "not-object.json", "invalid-wrapper.json"}
                        <= opened, opened.intersection({"selected.json", *unread}))
        self.assertEqual(opened.intersection({"parent-escape.json", "absolute-escape.json", "file-target.json",
                                             "through-link.json", "remote.json", "drive-escape.json", "unc-escape.json",
                                             "bundle.dxt", "pipe.json", "file-link.json", "not-declared.json"}), set())
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["plugin-1-mcp-file-1:mcpServers.selected"])
        self.assertEqual([gap.partition(": ")[0] for gap in report["inspection_gaps"] if gap.startswith("plugin-")],
                         ["plugin-1-mcp-manifest"])
