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

    # Why: #1089
    def test_each_bad_filter_pair_names_its_server_once_with_one_shared_repair(self):
        text = """
[mcp_servers.good]
command="example"
enabled_tools=["read"]
[mcp_servers.alpha]
command="example"
args=["seed-argument"]
disabled_tools="seed-deny"
[mcp_servers."beta.dev"]
command="example"
enabled_tools=["seed-allow", 1]
[mcp_servers.both]
command="example"
enabled_tools=false
disabled_tools="seed-both"
"""
        unchecked, gaps = self.scan(text, 2)
        names = ("alpha", "beta.dev", "both")
        with self.subTest(format="json"):
            self.assertCountEqual(gaps, [
                f"config-1: MCP server {name} has an invalid tool list. Tool availability is unknown."
                for name in names
            ])
        with self.subTest(format="markdown"):
            self.assertIn("MCP servers", unchecked)
            for name in names:
                self.assertEqual(unchecked.count(f"`{name}`"), 1)
                self.assertIn(f"- `{name}`", unchecked.splitlines())
            self.assertNotIn("good", unchecked)
            self.assertIn("config-1", unchecked)
            self.assertEqual(unchecked.count("Make `enabled_tools` and `disabled_tools` lists of tool names."), 1)

    # Why: #1089
    def test_grouped_filter_gaps_keep_servers_under_their_own_file(self):
        first = """
[mcp_servers.alpha]
command="example"
enabled_tools="seed-allow"
[mcp_servers."sk-seed-private"]
command="example"
disabled_tools=false
[mcp_servers.gamma]
command="example"
disabled_tools="seed-deny"
"""
        second = """
approval_policy="on-request"
sandbox_mode="read-only"
[mcp_servers.delta]
command="example"
disabled_tools="seed-second"
"""
        unchecked, gaps = self.scan(first, 2, second)
        with self.subTest(format="json"):
            self.assertCountEqual(gaps, [
                "config-1: mcp_servers contains a name that cannot be included in a shareable report.",
                "config-1: MCP server alpha has an invalid tool list. Tool availability is unknown.",
                "config-1: MCP server gamma has an invalid tool list. Tool availability is unknown.",
                "config-1: MCP server table 2 (name withheld) has an invalid tool list. Tool availability is unknown.",
                "config-2: MCP server delta has an invalid tool list. Tool availability is unknown.",
            ])
        with self.subTest(format="markdown"):
            block = next(part for part in unchecked.split("\n---\n") if "enabled_tools" in part)
            _, one, two = block.split("*File ")
            self.assertTrue(one.startswith("`config-1`*"))
            self.assertTrue(two.startswith("`config-2`*"))
            self.assertCountEqual([line for line in one.splitlines() if line.startswith("- ")],
                                  ["- `alpha`", "- `gamma`", "- table 2 (name withheld)"])
            self.assertEqual([line for line in two.splitlines() if line.startswith("- ")], ["- `delta`"])
            self.assertEqual(unchecked.count("Make `enabled_tools` and `disabled_tools` lists of tool names."), 1)

    # Why: #1089
    def test_private_server_uses_table_number_and_filter_gap_clears_on_rescan(self):
        text = """
[mcp_servers.good]
command="example"
disabled_tools=[]
[mcp_servers."sk-seed-private"]
command="example"
enabled_tools="seed-value"
"""
        unchecked, gaps = self.scan(text, 2)
        reference = "MCP server table 2 (name withheld)"
        with self.subTest(format="json"):
            self.assertIn(f"config-1: {reference} has an invalid tool list. Tool availability is unknown.", gaps)
        with self.subTest(format="markdown"):
            self.assertEqual(unchecked.count(reference), 1)
            self.assertIn("Make `enabled_tools` and `disabled_tools` lists of tool names.", unchecked)
        unchecked, gaps = self.scan(text.replace('"seed-value"', '["read"]'), 2)
        self.assertEqual(gaps, ["config-1: mcp_servers contains a name that cannot be included in a shareable report."])
        self.assertNotIn(reference, unchecked)
        self.assertNotIn("enabled_tools", unchecked)

    # Why: #1089
    def test_fixing_the_named_server_clears_the_gap_on_rescan(self):
        text = '[mcp_servers.cluster]\ncommand="example"\ndisabled_tools="configuration_view"\n'
        unchecked, gaps = self.scan(text, 2)
        self.assertIn("MCP server `cluster`", unchecked)
        self.assertIn("MCP server cluster", gaps[0])
        unchecked, gaps = self.scan(text.replace('"configuration_view"', '["configuration_view"]'), 0)
        self.assertEqual(gaps, [])
        self.assertNotIn("cluster", unchecked)
        self.assertNotIn("disabled_tools", unchecked)
