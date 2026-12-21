import json

from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import McpPackageCase

SUPABASE = "@supabase/mcp-server-supabase"
CLICKHOUSE = "mcp-clickhouse"
MYSQL = "@benborla29/mcp-server-mysql"
MONGO = "mongodb-mcp-server"
SUPABASE_CLI = ("https://github.com/supabase/mcp/blob/33e00c9091d9bb9228b8769f13f3742f874ecd43/"
                "packages/mcp-server-supabase/src/cli.ts#L40-L43")
SUPABASE_HTTP = "https://github.com/supabase/mcp/issues/718"
CLICKHOUSE_DEFAULT = ("https://github.com/ClickHouse/mcp-clickhouse/blob/"
                      "df7da491cf31f276824e3920f886c3352278ce69/README.md#L564-L574")
CLICKHOUSE_SETTING = ("https://github.com/ClickHouse/mcp-clickhouse/blob/"
                      "df7da491cf31f276824e3920f886c3352278ce69/mcp_clickhouse/mcp_env.py#L186-L188")
MYSQL_SETTING = ("https://github.com/benborla/mcp-server-mysql/blob/"
                 "b9c714e182422b9f18437242b80cf003adf1c7ea/docs/CONFIGURATION.md#L37-L41")
MONGO_SETTING = ("https://github.com/mongodb-js/mongodb-mcp-server/blob/"
                 "28dccf50a8accf03b88e0947693c5231ce96e120/README.md#read-only-mode")
DOCUMENTDB_SETTING = ("https://github.com/awslabs/mcp/blob/f953cf538a2eb06395401180a128130253da57c7/"
                      "src/documentdb-mcp-server/README.md#L82")


class McpReadOnlyTests(McpPackageCase):
    # Why: #1038
    def test_catalog_settings_explain_the_configured_mode_in_markdown_and_json(self):
        # The cited sources describe flag presence, defaults and allowed values.
        # Unsupported values and the wording about the file follow #1038.
        cases = {
            "enabled": ({"command": "npx", "args": ["-y", SUPABASE + "@0.8.0", "--read-only"]},
                        "on", "This config turns on read-only mode with `--read-only`.", SUPABASE_CLI),
            "unset": ({"command": "npx", "args": [SUPABASE, "--access-token=fixture"]},
                      "not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                      "Turn it on with `--read-only`.", SUPABASE_CLI),
            "http": ({"command": "npx", "args": [SUPABASE, "--read-only", "--http"]},
                     "ignored", "`--read-only` doesn't take effect when `--http` is set.", SUPABASE_HTTP),
            "http-unset": ({"command": "npx", "args": [SUPABASE, "--http"]},
                           "not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                           "Remove `--http` and add `--read-only` to turn it on.", SUPABASE_HTTP),
            "default": ({"command": "uvx", "args": ["mcp_clickhouse==0.1.0"]},
                        "on", "Read-only mode is on by default.", CLICKHOUSE_DEFAULT),
            "writes": ({"command": "uvx", "args": [CLICKHOUSE], "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "TRUE"}},
                       "not_turned_on", "This config turns off read-only mode with `CLICKHOUSE_ALLOW_WRITE_ACCESS=true`. "
                       "Turn it on with `CLICKHOUSE_ALLOW_WRITE_ACCESS=false`.", CLICKHOUSE_SETTING),
            "unknown": ({"command": "uvx", "args": [CLICKHOUSE],
                         "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "${PRIVATE_CHOICE}"}},
                        "unknown", "Can't tell whether this config turns on read-only mode. "
                        "Stay-safe couldn't determine `CLICKHOUSE_ALLOW_WRITE_ACCESS` from the file.", CLICKHOUSE_SETTING),
            "transactions": ({"command": "npx", "args": [MYSQL], "env": {"MYSQL_DISABLE_READ_ONLY_TRANSACTIONS": "true"}},
                             "not_turned_on", "This config turns off read-only transaction enforcement with "
                             "`MYSQL_DISABLE_READ_ONLY_TRANSACTIONS=true`. Restore it with "
                             "`MYSQL_DISABLE_READ_ONLY_TRANSACTIONS=false`.", MYSQL_SETTING),
            "documentdb-writes": ({"command": "uvx", "args": ["awslabs.documentdb-mcp-server", "--allow-write"]},
                                  "not_turned_on", "This config turns off read-only mode with `--allow-write`. "
                                  "Remove `--allow-write` to use the read-only default.", DOCUMENTDB_SETTING),
            "mongo-env": ({"command": "npx", "args": [MONGO], "env": {"MDB_MCP_READ_ONLY": "true"}},
                          "on", "This config turns on read-only mode with `MDB_MCP_READ_ONLY=true`.", MONGO_SETTING),
            "mongo-flag": ({"command": "npx", "args": [MONGO, "--readOnly"], "env": {"MDB_MCP_READ_ONLY": "false"}},
                           "on", "This config turns on read-only mode with `--readOnly`.", MONGO_SETTING),
            "mongo-unsupported-flag-value": ({"command": "npx", "args": [MONGO, "--readOnly", "false"]},
                                             "unknown", "Can't tell whether this config turns on read-only mode. "
                                             "Stay-safe couldn't determine `--readOnly` from the file.", MONGO_SETTING),
            "mongo-past-delimiter": ({"command": "npx", "args": [MONGO, "--", "--readOnly"]},
                                     "not_turned_on", "This server has a read-only mode, and this config doesn't turn "
                                     "it on. Turn it on with `--readOnly`.", MONGO_SETTING),
        }
        home, folder = self.project({name: server for name, (server, *_) in cases.items()})
        markdown = self.scan(home, folder, "--format", "markdown")
        exported = self.scan(home, folder, "--format", "json")
        for run in (markdown, exported):
            self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(exported.stdout)
        for name, (_, status, message, source) in cases.items():
            with self.subTest(server=name):
                entry = self.entry(report, name)
                self.assertEqual(entry.get("read_only"), {"status": status, "message": message, "source": source})
                self.assertIn(f"{message} [Source]({source})", self.explanation(report, name))
                server_line = next(line for line in markdown.stdout.splitlines() if line.startswith(f"- MCP server `{name}`:"))
                self.assertIn(f"{message} [Source]({source})", server_line)

    # Why: #1038
    def test_servers_without_catalog_settings_keep_their_existing_listing(self):
        home, folder = self.project({
            "other": {"command": "npx", "args": ["unknown-example-mcp", "--read-only"]},
            "warning-only": {"command": "npx", "args": ["@executeautomation/database-server"]},
            "hosted": {"type": "http", "url": "https://example.invalid/mcp?read_only=true"},
        })
        report = self.report(home, folder)
        for name in ("other", "warning-only", "hosted"):
            with self.subTest(server=name):
                self.assertNotIn("read_only", self.entry(report, name))
        self.assertIn("- MCP server `other`: stdio, starts `npx`, tool ID `npm:unknown-example-mcp`, "
                      "pin `none`, an interactive session asks first\n", self.scan(home, folder).stdout)
