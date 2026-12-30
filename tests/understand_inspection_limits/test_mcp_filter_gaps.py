import json

from tests.support import ConfigCase, run_home, section


class McpFilterGapTests(ConfigCase):
    def scan(self, text, status, second=None):
        path = self.config('approval_policy="on-request"\nsandbox_mode="read-only"\n' + text)
        args = ["--config", str(path)]
        if second is not None:
            args.extend(["--config", str(self.config(second, "second.toml"))])
        runs = [run_home(self.root, *args, "--format", fmt) for fmt in ("markdown", "json")]
        for run in runs:
            self.assertEqual(run.returncode, status, run.stderr)
            self.assertNotIn("seed", run.stdout + run.stderr)
        return section(runs[0].stdout, "Not checked"), json.loads(runs[1].stdout)["inspection_gaps"]

    # Why: #1818
    def test_an_invalid_tool_list_is_one_general_gap_that_clears_on_rescan(self):
        text = '[mcp_servers.cluster]\ncommand="example"\ndisabled_tools="configuration_view"\n'
        unchecked, gaps = self.scan(text, 2)
        self.assertEqual(gaps, ["config-1: A tool allow/deny list is invalid; tool availability is unknown."])
        self.assertIn("Make `enabled_tools` and `disabled_tools` lists of tool names.", unchecked)
        self.assertNotIn("configuration_view", unchecked)
        unchecked, gaps = self.scan(text.replace('"configuration_view"', '["configuration_view"]'), 0)
        self.assertEqual(gaps, [])
