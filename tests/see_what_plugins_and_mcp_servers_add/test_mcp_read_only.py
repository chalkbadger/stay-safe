import json

from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import McpPackageCase
from tests.support import copy_checkout, run_checkout, run_home

SUPABASE = "@supabase/mcp-server-supabase"
CLICKHOUSE = "mcp-clickhouse"
MYSQL = "@benborla29/mcp-server-mysql"
MONGO = "mongodb-mcp-server"
SUPABASE_CLI = ("https://github.com/supabase/mcp/blob/33e00c9091d9bb9228b8769f13f3742f874ecd43/"
                "packages/mcp-server-supabase/src/cli.ts#L40-L43")
SUPABASE_HTTP = "https://github.com/supabase/mcp/issues/718"
SUPABASE_OPTIONS = SUPABASE_CLI.replace("#L40-L43", "#L32-L81")
CLICKHOUSE_DEFAULT = ("https://github.com/ClickHouse/mcp-clickhouse/blob/"
                      "df7da491cf31f276824e3920f886c3352278ce69/README.md#L564-L574")
CLICKHOUSE_SETTING = ("https://github.com/ClickHouse/mcp-clickhouse/blob/"
                      "df7da491cf31f276824e3920f886c3352278ce69/mcp_clickhouse/mcp_env.py#L186-L188")
MYSQL_SETTING = ("https://github.com/benborla/mcp-server-mysql/blob/"
                 "b9c714e182422b9f18437242b80cf003adf1c7ea/docs/CONFIGURATION.md#L37-L41")
MYSQL_SCHEMA = MYSQL_SETTING.replace("#L37-L41", "#L49-L58")
MYSQL_DEFAULT = ("https://github.com/benborla/mcp-server-mysql/blob/"
                 "b9c714e182422b9f18437242b80cf003adf1c7ea/README.md#L68-L83")
AWS_MYSQL = ("https://github.com/awslabs/mcp/blob/f953cf538a2eb06395401180a128130253da57c7/"
             "src/mysql-mcp-server/README.md")
MONGO_SETTING = ("https://github.com/mongodb-js/mongodb-mcp-server/blob/"
                 "28dccf50a8accf03b88e0947693c5231ce96e120/README.md#read-only-mode")
DOCUMENTDB_SETTING = ("https://github.com/awslabs/mcp/blob/f953cf538a2eb06395401180a128130253da57c7/"
                      "src/documentdb-mcp-server/README.md#L82")


class McpReadOnlyTests(McpPackageCase):
    # Why: #1042
    def test_github_image_shows_its_configured_read_only_mode_in_markdown_and_json(self):
        image = "ghcr.io/github/github-mcp-server"
        issue = "https://github.com/github/github-mcp-server/issues/3747"
        docs = ("https://github.com/github/github-mcp-server/blob/"
                "4bcdcdf8d7beee98c9448e73e257308280924cc4/README.md")
        cases = {
            "enabled": (["-e", "GITHUB_READ_ONLY=1"], [], {}, "on"),
            "yes": (["--env=GITHUB_READ_ONLY=yes"], [], {}, "ignored"),
            "on": (["--env", "GITHUB_READ_ONLY=on"], [], {}, "ignored"),
            "forwarded": (["-e", "GITHUB_READ_ONLY"], [], {"GITHUB_READ_ONLY": "yes"}, "ignored"),
            "not-forwarded": ([], [], {"GITHUB_READ_ONLY": "1"}, "not_turned_on"),
            "external": (["--env-file", "fixture.env"], [], {}, "unknown"),
            "entrypoint": (["-e", "GITHUB_READ_ONLY=1", "--entrypoint", "/bin/sh"], ["-c", "exit"], {}, "unknown"),
            "flag": (["-e", "GITHUB_READ_ONLY=yes"], ["--read-only"], {}, "on"),
            "docker-filesystem": (["--read-only"], [], {}, "not_turned_on"),
        }
        home, folder = self.project({
            name: {"command": "docker", "args": ["run", "-i", "--rm", *options, image + ":v2.1.0",
                                                  "stdio", *args], "env": env}
            for name, (options, args, env, _) in cases.items()
        })
        markdown = self.scan(home, folder, "--format", "markdown")
        exported = self.scan(home, folder, "--format", "json")
        for run in (markdown, exported):
            self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(exported.stdout)
        expected = {
            "enabled": ("turns on read-only mode with `GITHUB_READ_ONLY`", docs + "#L1685-L1700"),
            "flag": ("turns on read-only mode with `--read-only`", docs + "#L1685-L1691"),
            "not-forwarded": ("doesn't turn it on", docs + "#L1685-L1691"),
            "docker-filesystem": ("doesn't turn it on", docs + "#L1685-L1691"),
            "external": ("Can't tell whether this config turns on read-only mode", docs + "#L1685-L1700"),
            "entrypoint": ("Can't tell whether this config turns on read-only mode", docs + "#L190-L201"),
        }
        for name, (*_, status) in cases.items():
            with self.subTest(server=name):
                entry = self.entry(report, name)
                self.assertEqual(entry["tool"], {
                    "id": f"docker:{image}@v2.1.0", "ecosystem": "docker", "package": image,
                    "version": "v2.1.0", "pin": "range or tag",
                })
                line = next(line for line in markdown.stdout.splitlines() if line.startswith(f"- MCP server `{name}`:"))
                self.assertIn(f"tool ID `docker:{image}@v2.1.0`, pin `range or tag`", line)
                result = entry["read_only"]
                self.assertEqual(result["status"], status)
                message, source = expected.get(name, (
                    "ignores this value of `GITHUB_READ_ONLY`, leaving read-only mode off", issue,
                ))
                self.assertIn(message, result["message"])
                self.assertIn(message, line)
                self.assertEqual(result["source"], source)
                self.assertIn(f"[Source]({source})", line)

    # Why: #1038
    def test_catalog_settings_explain_the_configured_mode_in_markdown_and_json(self):
        cases = {
            "enabled": ({"command": "npx", "args": ["-y", SUPABASE + "@0.8.0", "--read-only"]},
                        "on", "This config turns on read-only mode with `--read-only`.", SUPABASE_CLI),
            "project-enabled": ({"command": "npx", "args": [SUPABASE, "--project-ref", "seed-ref", "--read-only"]},
                                "on", "This config turns on read-only mode with `--read-only`.", SUPABASE_CLI),
            "option-without-value": ({"command": "npx", "args": [SUPABASE, "--project-ref", "--read-only"]},
                                     "unknown", "Can't tell whether this config turns on read-only mode.", SUPABASE_OPTIONS),
            "unset": ({"command": "npx", "args": [SUPABASE, "--access-token=fixture"]},
                      "not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                      "Turn it on with `--read-only`.", SUPABASE_CLI),
            "http": ({"command": "npx", "args": [SUPABASE, "--read-only", "--http"]},
                     "ignored", "`--read-only` doesn't take effect when `--http` is set.", SUPABASE_HTTP),
            "http-unset": ({"command": "npx", "args": [SUPABASE, "--http"]},
                           "not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                           "Remove `--http` and add `--read-only` to turn it on.", SUPABASE_HTTP),
            "http-unlisted-form": ({"command": "npx", "args": [SUPABASE, "--http=true", "--read-only"]},
                                   "unknown", "Can't tell whether this config turns on read-only mode. "
                                   "Stay-safe couldn't determine `--http` from the file.", SUPABASE_HTTP),
            "default": ({"command": "uvx", "args": ["mcp_clickhouse==0.1.0"]},
                        "on", "Read-only mode is on by default.", CLICKHOUSE_DEFAULT),
            "writes": ({"command": "uvx", "args": [CLICKHOUSE], "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "TRUE"}},
                       "not_turned_on", "This config turns off read-only mode with `CLICKHOUSE_ALLOW_WRITE_ACCESS`. "
                       "See the source for the read-only setting.", CLICKHOUSE_SETTING),
            "unknown": ({"command": "uvx", "args": [CLICKHOUSE],
                         "env": {"CLICKHOUSE_ALLOW_WRITE_ACCESS": "${PRIVATE_CHOICE}"}},
                        "unknown", "Can't tell whether this config turns on read-only mode. "
                        "Stay-safe couldn't determine `CLICKHOUSE_ALLOW_WRITE_ACCESS` from the file.", CLICKHOUSE_SETTING),
            "transactions": ({"command": "npx", "args": [MYSQL], "env": {"MYSQL_DISABLE_READ_ONLY_TRANSACTIONS": "true"}},
                             "not_turned_on", "This config turns off read-only transaction enforcement with "
                             "`MYSQL_DISABLE_READ_ONLY_TRANSACTIONS`. See the source to restore it.", MYSQL_SETTING),
            "transaction-default": ({"command": "npx", "args": [MYSQL],
                                     "env": {"MYSQL_DISABLE_READ_ONLY_TRANSACTIONS": "false"}},
                                    "on", "Read-only mode is on by default.", MYSQL_DEFAULT),
            "insert-default": ({"command": "npx", "args": [MYSQL], "env": {"ALLOW_INSERT_OPERATION": "false"}},
                               "on", "Read-only mode is on by default.", MYSQL_DEFAULT),
            "mysql-writes": ({"command": "npx", "args": [MYSQL],
                              "env": {"ALLOW_INSERT_OPERATION": "true", "ALLOW_UPDATE_OPERATION": "true"}},
                             "not_turned_on", "This config weakens read-only protection with "
                             "`ALLOW_INSERT_OPERATION`, `ALLOW_UPDATE_OPERATION`. See the source to restore it.",
                             MYSQL_SETTING),
            "mysql-schema": ({"command": "npx", "args": [MYSQL],
                              "env": {"SCHEMA_INSERT_PERMISSIONS": "seed-schema:true",
                                      "SCHEMA_DELETE_PERMISSIONS": "seed-schema:true"}},
                             "unknown", "Can't tell whether this config turns on read-only mode. "
                             "Stay-safe couldn't determine `SCHEMA_INSERT_PERMISSIONS` from the file.", MYSQL_SCHEMA),
            "args-from-env": ({"command": "uvx", "args": ["awslabs.mysql-mcp-server", "${EXTRA_FLAGS}"]},
                              "unknown", "Can't tell whether this config turns on read-only mode.", AWS_MYSQL),
            "documentdb-writes": ({"command": "uvx", "args": ["awslabs.documentdb-mcp-server", "--allow-write"]},
                                  "not_turned_on", "This config turns off read-only mode with `--allow-write`. "
                                  "Remove `--allow-write` to use the read-only default.", DOCUMENTDB_SETTING),
            "mongo-env": ({"command": "npx", "args": [MONGO], "env": {"MDB_MCP_READ_ONLY": "true"}},
                          "on", "This config turns on read-only mode with `MDB_MCP_READ_ONLY`.", MONGO_SETTING),
            "mongo-flag": ({"command": "npx", "args": [MONGO, "--readOnly"], "env": {"MDB_MCP_READ_ONLY": "false"}},
                           "on", "This config turns on read-only mode with `--readOnly`.", MONGO_SETTING),
            "mongo-unsupported-flag-value": ({"command": "npx", "args": [MONGO, "--readOnly", "False"]},
                                             "unknown", "Can't tell whether this config turns on read-only mode. "
                                             "Stay-safe couldn't determine `--readOnly` from the file.", MONGO_SETTING),
            "mongo-inline-flag-value": ({"command": "npx", "args": [MONGO, "--readOnly=false"]},
                                        "unknown", "Can't tell whether this config turns on read-only mode. "
                                        "Stay-safe couldn't determine `--readOnly` from the file.", MONGO_SETTING),
            "mongo-negated-flag": ({"command": "npx", "args": [MONGO, "--no-readOnly"],
                                   "env": {"MDB_MCP_READ_ONLY": "true"}},
                                  "unknown", "Can't tell whether this config turns on read-only mode. "
                                  "Stay-safe couldn't determine `--readOnly` from the file.", MONGO_SETTING),
            "mongo-past-delimiter": ({"command": "npx", "args": [MONGO, "--", "--readOnly"]},
                                     "not_turned_on", "This server has a read-only mode, and this config doesn't turn "
                                     "it on. Turn it on with `--readOnly`.", MONGO_SETTING),
        }
        for operation in ("INSERT", "UPDATE", "DELETE", "DDL"):
            name = f"SCHEMA_{operation}_PERMISSIONS"
            cases[operation.lower() + "-schema"] = (
                {"command": "npx", "args": [MYSQL], "env": {name: "seed-schema:true"}},
                "unknown", "Can't tell whether this config turns on read-only mode. "
                f"Stay-safe couldn't determine `{name}` from the file.", MYSQL_SCHEMA)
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
                finding, = [risk for risk in report["risks"]
                            if risk["entry"] == entry["id"] and risk["rule"] == "configured_program"]
                self.assertIn(f"{message} [Source]({source}).", finding["explanation"])
                server_line = next(line for line in markdown.stdout.splitlines() if line.startswith(f"- MCP server `{name}`:"))
                self.assertIn(f"{message} [Source]({source}).", server_line)

    # Why: #1038
    def test_an_invalid_bundled_catalog_reports_an_inspection_gap(self):
        home, folder = self.project({"db": {"command": "npx", "args": [SUPABASE, "--read-only"]}})
        checkout = copy_checkout(self.root / "checkout")
        (checkout / "stay_safe/mcp_read_only.json").write_text("{not json", encoding="utf-8")
        run = run_checkout(checkout, "--agent", "claude", "--format", "json", cwd=folder, env={"HOME": str(home)})
        self.assertEqual((run.returncode, run.stderr),
                         (2, "1 thing not checked. See inspection_gaps in the report.\n"))
        report = json.loads(run.stdout)
        self.assertIn("The bundled MCP read-only catalog is invalid. Read-only mode was not checked.",
                      report["inspection_gaps"])
        self.assertNotIn("read_only", self.entry(report, "db"))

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

    # Why: #1818
    def test_codex_http_server_with_stdio_settings_gets_no_read_only_result(self):
        server = 'approval_policy="on-request"\nsandbox_mode="read-only"\n[mcp_servers.db]\nurl="https://mcp.supabase.com/mcp?read_only=true"\n'
        for extra, shown in (("", True), ("args = []\n", False), ('cwd = "/tmp"\n', False)):
            with self.subTest(extra=extra):
                path = str(self.config(server + extra))
                markdown = run_home(self.root, "--config", path, "--format", "markdown").stdout
                self.assertEqual("turns on read-only mode" in markdown, shown)
                entry, = [item for item in json.loads(run_home(self.root, "--config", path, "--format", "json").stdout)["catalog"]
                          if item["name"] == "mcp_servers.db"]
                self.assertEqual("read_only" in entry, shown)
