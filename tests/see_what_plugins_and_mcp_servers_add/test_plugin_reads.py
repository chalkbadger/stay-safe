import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.support import ROOT, ConfigCase, agent_home

SCAN = """
import json
import os
import sys
from unittest.mock import patch

PROCESSES = {"subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty"}
opened, started = [], []

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        opened.append(os.fsdecode(args[0]))
    elif event in PROCESSES:
        started.append(event)
        raise RuntimeError("stay-safe started a process")

sys.addaudithook(guard)
try:
    from stay_safe import claude
    from stay_safe.cli import main
    open_folder = claude.open_folder

    def fixture_root(name, parent=None):
        return open_folder(sys.argv[2] if name == "/" and parent is None else name, parent)

    with patch.object(claude, "open_folder", side_effect=fixture_root):
        main(["--agent", "claude", "--format", "json"])
finally:
    record = json.dumps({"opened": opened, "started": started})
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(record)
"""


class PluginReadTests(ConfigCase):
    # Why: #545
    def test_a_plugin_scan_opens_only_the_five_plugin_files_and_starts_no_process(self):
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
        bytecode_outside_fixture = tempfile.TemporaryDirectory()
        self.addCleanup(bytecode_outside_fixture.cleanup)
        run = subprocess.run([sys.executable, "-B", "-c", SCAN, str(record), str(system_root)], cwd=project,
                             env={"HOME": str(home), "PYTHONPATH": str(ROOT),
                                  "PYTHONPYCACHEPREFIX": bytecode_outside_fixture.name},
                             capture_output=True, text=True, timeout=10)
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
        self.assertEqual(beside, missing_system_folder | {
            "cache", "market", "decoy", "linked", "1.0.0", "hooks", "hooks.json",
            ".claude-plugin", "plugin.json", ".mcp.json", "monitors", "monitors.json", "bin",
        })
