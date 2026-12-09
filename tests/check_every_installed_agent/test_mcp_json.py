import json
import subprocess
import sys

from tests.support import closing_line, ROOT, ConfigCase, agent_home, run_home

SERVERS = '{"mcpServers":{"demo":{"command":"demo-server"}}}'


class McpJsonTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.project = self.root / "project"
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)

    def test_mcp_json_turns_a_clean_project_scan_into_one_thing_not_checked(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        folder = self.project / ".claude"
        folder.mkdir()
        (folder / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        clean = run_home(home, "--agent", "claude", cwd=self.project)
        self.assertEqual((clean.returncode, clean.stderr), (0, ""))
        self.assertIn("0 findings, 0 things not checked", clean.stdout)

        (self.project / ".mcp.json").write_text(SERVERS, encoding="utf-8")
        run = run_home(home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertIn("0 findings, 1 thing not checked", run.stdout)
        notice = run.stdout.split("## Claude Code not checked")[1].split("## Claude Code setup")[0]
        self.assertIn("**Not checked: `.mcp.json`.** This file can make Claude Code start programs or connect to "
                      "servers. `claude -p` can do that without asking, even in a folder you never trusted.", notice)
        self.assertIn("Open the file and check each `command` and its `args`, `url` and `headersHelper` before "
                      "using Claude Code here.", notice)

    def test_default_run_names_an_mcp_json_only_project_without_opening_the_file(self):
        home = agent_home(self.root)
        (self.project / ".mcp.json").write_text(SERVERS, encoding="utf-8")
        script = """
import os
import sys
from stay_safe.cli import main

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if os.path.basename(os.fsdecode(args[0])) == ".mcp.json":
            raise AssertionError("opened .mcp.json")

sys.addaudithook(guard)
raise SystemExit(main(["--format", "json"]))
"""
        run = subprocess.run([sys.executable, "-B", "-c", script], cwd=self.project,
                             env={"HOME": str(home), "PYTHONPATH": str(ROOT)},
                             capture_output=True, text=True, timeout=10)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        report = json.loads(run.stdout)
        self.assertEqual(report["harness"], "Claude Code")
        self.assertEqual((report["catalog"], report["sources_read"]), ([], []))
        gap, = report["inspection_gaps"]
        self.assertIn(".mcp.json is present and was not inspected.", gap)
        self.assertIn("claude -p can do that without asking", gap)
