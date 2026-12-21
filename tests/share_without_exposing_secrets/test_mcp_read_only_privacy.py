import html
import re

from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import McpPackageCase
from tests.support import REPORT, copy_checkout, run_checkout


class McpReadOnlyPrivacyTests(McpPackageCase):
    # Why: #1038
    def test_catalog_findings_withhold_other_arguments_names_and_values_in_every_output(self):
        home, folder = self.project({
            "allowed": {"command": "uvx", "args": ["mcp-clickhouse"],
                        "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "false", "SEED_OTHER_KEY": "seed-env-value"}},
            "writes": {"command": "uvx", "args": ["mcp-clickhouse"],
                       "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "true"}},
            "unknown": {"command": "uvx", "args": ["mcp-clickhouse", "--seed-arg", "seed-arg-value"],
                        "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "${SEED_ENV_REFERENCE:-seed-default}"}},
            "unsupported": {"command": "uvx", "args": ["mcp-clickhouse"],
                            "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "seed-unlisted-value"}},
            "structured": {"command": "uvx", "args": ["mcp-clickhouse"],
                           "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": {"seed-object-key": "seed-object-value"}}},
            "unsupported-flag": {"command": "npx", "args": ["@supabase/mcp-server-supabase", "--read-only=seed-inline"]},
            "schema": {"command": "npx", "args": ["@benborla29/mcp-server-mysql"],
                       "env": {"SCHEMA_DDL_PERMISSIONS": "seed-schema:true"}},
        })
        outputs = {}
        for mode in ("markdown", "json", "sarif"):
            run = self.scan(home, folder, "--format", mode)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            outputs[mode] = run.stdout
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        self.assertEqual((saved.returncode, saved.stderr), (0, ""))
        outputs["saved page"] = (checkout / REPORT).read_text(encoding="utf-8")
        for mode, output in outputs.items():
            with self.subTest(output=mode):
                self.assertNotIn("seed", output.lower())
                plain = re.sub(r"</?code>|\x60", "", html.unescape(output))
                self.assertIn("turns on read-only mode with CLICKHOUSE_ALLOW_WRITE_ACCESS.", plain)
                self.assertIn("turns off read-only mode with CLICKHOUSE_ALLOW_WRITE_ACCESS.", plain)
                self.assertNotRegex(plain, r"(?i)CLICKHOUSE_ALLOW_WRITE_ACCESS\s*=?\s*['\"]?(?:true|false|on|off)\b")
                self.assertIn("Can't tell whether this config turns on read-only mode.", output)
        self.assertNotIn("seed", (saved.stdout + saved.stderr).lower())
