import json
import subprocess
import sys

from tests.support import without_bold, hang_guard
from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import McpPackageCase
from tests.support import fixture_pythonpath, with_claude_finding_titles

DOCUMENTDB = "awslabs.documentdb-mcp-server"
DOCUMENTDB_SOURCE = "https://github.com/awslabs/mcp/security/advisories/GHSA-j694-4m5j-w8hc"
DATABASE = "@executeautomation/database-server"
DATABASE_SOURCE = "https://github.com/advisories/GHSA-65hm-pwj5-73pw"
MYSQL = "@benborla29/mcp-server-mysql"
MYSQL_SOURCE = "https://github.com/benborla/mcp-server-mysql/issues/"
CHECKED = "2026-12-20"

OFFLINE_SCAN = """
import sys
from stay_safe.cli import main

def guard(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.exec", "os.spawn",
                                               "os.posix_spawn", "os.fork", "os.forkpty"}:
        print(f"Unexpected {event}", file=sys.stderr)
        raise RuntimeError(event)

sys.addaudithook(guard)
raise SystemExit(main(["--agent", "claude", "--format", sys.argv[1]]))
"""


def server(command, package):
    return {"command": command, "args": [package]}


class McpReadOnlyWarningTests(McpPackageCase):
    def reports(self, servers):
        return self.scan_formats(*self.project(servers))

    def scan_formats(self, home, folder):
        self.require_no_system_folder()
        outputs = []
        for report_format in ("markdown", "json"):
            run = subprocess.run([sys.executable, "-B", "-c", OFFLINE_SCAN, report_format], cwd=folder,
                                 env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                                 text=True, capture_output=True, timeout=hang_guard())
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            outputs.append(run.stdout)
        return outputs[0], json.loads(outputs[1])

    def warning(self, markdown, report, name, source):
        warnings = [risk for risk in report["risks"] if risk["entry"].endswith(f":mcpServers.{name}")
                    and source in risk["explanation"]]
        self.assertEqual(len(warnings), 1, f"Expected the warning for {name} to cite {source}")
        risk = warnings[0]
        blocks = [block for block in with_claude_finding_titles(markdown).split("\n\n---\n\n") if source in block and
                  f":mcpServers.{name}`" in block]
        self.assertEqual(len(blocks), 1, f"Expected a Markdown finding for {name} citing {source}")
        return blocks[0], risk["explanation"], risk.get("advice", "")

    # Why: #1040
    def test_affected_exact_pins_show_the_report_and_fix_status_in_both_formats(self):
        markdown, report = self.reports({"documents": server("uvx", "AWSLabs_DocumentDB_MCP_Server==1.0.9"),
                                         "database": server("npx", DATABASE + "@1.1.0"),
                                         "mysql": server("npx", MYSQL + "@2.0.9"),
                                         "mysql-older": server("npx", MYSQL + "@2.0.8")})
        block, explanation, advice = self.warning(markdown, report, "documents", DOCUMENTDB_SOURCE)
        for text in (block, explanation):
            self.assertIn(without_bold("`1.0.9`"), without_bold(text))
            self.assertIn("An aggregation operation can allow database changes in read-only mode.", text)
            self.assertIn("Fixed in `1.0.12`.", text)
            self.assertIn(CHECKED, text)
            self.assertIn("AWSLabs_DocumentDB_MCP_Server", text)
        for text in (block, advice):
            self.assertIn("Pin `1.0.12` or later", text)
        for name, package, version, source, effect in (
            ("database", DATABASE, "1.1.0", DATABASE_SOURCE,
             "A tool intended for read-only queries can allow database changes."),
            ("mysql", MYSQL, "2.0.9", MYSQL_SOURCE + "168",
             "The read-only query path can allow server state changes."),
            ("mysql", MYSQL, "2.0.9", MYSQL_SOURCE + "166",
             "A read-only query can write to the database host filesystem."),
            ("mysql", MYSQL, "2.0.9", MYSQL_SOURCE + "134",
             "The write-operation checks can miss some state-changing queries."),
        ):
            with self.subTest(name=name, source=source):
                block, explanation, _ = self.warning(markdown, report, name, source)
                for text in (block, explanation):
                    self.assertIn(package, text)
                    self.assertIn(f"`{version}`", text)
                    self.assertIn(effect, text)
                    self.assertIn("No fixed release yet.", text)
                    self.assertIn(CHECKED, text)
        block, explanation, _ = self.warning(markdown, report, "mysql-older", MYSQL_SOURCE + "134")
        self.assertIn("`2.0.8`", block)
        self.assertIn("`2.0.8`", explanation)
        older_blocks = [part for part in with_claude_finding_titles(markdown).split("\n\n---\n\n") if ":mcpServers.mysql-older`" in part]
        older_risks = [risk for risk in report["risks"] if risk["entry"].endswith(":mcpServers.mysql-older")]
        for output in ("\n".join(older_blocks), json.dumps(older_risks)):
            for issue in ("166", "168"):
                self.assertNotIn(MYSQL_SOURCE + issue, output)

    # Why: #1040
    def test_nonexact_pins_show_affected_versions_and_runner_selection_in_both_formats(self):
        cases = {"documents-range": ("uvx", DOCUMENTDB + ">=1.0.9,<2", DOCUMENTDB_SOURCE, "<1.0.12"),
                 "documents-bare": ("uvx", DOCUMENTDB, DOCUMENTDB_SOURCE, "<1.0.12"),
                 "database-range": ("npx", DATABASE + "@^1.0.0", DATABASE_SOURCE, "<=1.1.0"),
                 "database-latest": ("npx", DATABASE + "@latest", DATABASE_SOURCE, "<=1.1.0"),
                 "database-bare": ("npx", DATABASE, DATABASE_SOURCE, "<=1.1.0")}
        markdown, report = self.reports({name: server(command, package)
                                         for name, (command, package, *_) in cases.items()})
        for name, (_, _, source, affected) in cases.items():
            with self.subTest(name=name):
                block, explanation, advice = self.warning(markdown, report, name, source)
                for text in (block, explanation):
                    self.assertIn(f"Affected versions: `{affected}`.", text)
                    self.assertIn("The version that runs is the one the runner picks at start.", text)
                    self.assertIn(CHECKED, text)
                    if source == DOCUMENTDB_SOURCE:
                        self.assertIn(DOCUMENTDB, text)
                        self.assertIn("An aggregation operation can allow database changes in read-only mode.", text)
                        self.assertIn("Fixed in `1.0.12`.", text)
                    else:
                        self.assertIn(DATABASE, text)
                        self.assertIn("A tool intended for read-only queries can allow database changes.", text)
                        self.assertIn("No fixed release yet.", text)
                if source == DOCUMENTDB_SOURCE:
                    for text in (block, advice):
                        self.assertIn("Pin `1.0.12` or later", text)

    # Why: #1040
    def test_fixed_later_and_unrelated_packages_keep_their_usual_report(self):
        cases = {"fixed": ("uvx", DOCUMENTDB + "==1.0.12", "pypi:" + DOCUMENTDB + "@1.0.12"),
                 "later": ("uvx", DOCUMENTDB + "==1.0.13", "pypi:" + DOCUMENTDB + "@1.0.13"),
                 "post": ("uvx", DOCUMENTDB + "==1.0.12.post1", "pypi:" + DOCUMENTDB + "@1.0.12.post1"),
                 "fixed-normalized": ("uvx", DOCUMENTDB + "==1.0.12.0", "pypi:" + DOCUMENTDB + "@1.0.12.0"),
                 "newer-database": ("npx", DATABASE + "@1.10.0", "npm:" + DATABASE + "@1.10.0"),
                 "same-name-other-ecosystem": ("npx", DOCUMENTDB + "@1.0.9", "npm:" + DOCUMENTDB + "@1.0.9"),
                 "other": ("npx", "sample-mcp@1.0.0", "npm:sample-mcp@1.0.0")}
        markdown, report = self.reports({name: server(command, package)
                                         for name, (command, package, _) in cases.items()})
        for name, (command, _, tool_id) in cases.items():
            with self.subTest(name=name):
                self.assertIn(f"- MCP server `{name}`: stdio, starts `{command}`, tool ID `{tool_id}`, pin `exact`",
                              markdown)
                self.assertEqual(self.entry(report, name)["tool"]["id"], tool_id)
                self.assertEqual(self.entry(report, name)["tool"]["pin"], "exact")
                self.assertIn(f"Its tool ID is `{tool_id}`, pin `exact`.", self.explanation(report, name))
        for output in (markdown, json.dumps(report)):
            for source in (DOCUMENTDB_SOURCE, DATABASE_SOURCE, MYSQL_SOURCE):
                self.assertNotIn(source, output)

    # Why: #1040
    def test_turned_off_project_and_user_servers_stay_listed_without_findings(self):
        configured = server("uvx", DOCUMENTDB + "==1.0.9")
        home, folder = self.project({"documents-project": configured})
        (home / ".claude" / "settings.json").write_text(json.dumps({
            "permissions": {"defaultMode": "default"}, "enableAllProjectMcpServers": True,
            "disabledMcpjsonServers": ["documents-project"],
        }), encoding="utf-8")
        (home / ".claude.json").write_text(json.dumps({
            "mcpServers": {"documents-user": configured},
            "projects": {str(folder.resolve()): {"disabledMcpServers": ["documents-user"]}},
        }), encoding="utf-8")
        markdown, report = self.scan_formats(home, folder)
        for name, setting in (("documents-project", "disabledMcpjsonServers"),
                              ("documents-user", "disabledMcpServers")):
            with self.subTest(name=name):
                self.assertRegex(markdown, rf"- MCP server `{name}`: [^\n]+{setting}")
                self.assertIn(setting, " ".join(self.entry(report, name)["observations"]))
                self.assertFalse(any(risk["entry"].endswith(f":mcpServers.{name}") for risk in report["risks"]))
        self.assertNotIn(DOCUMENTDB_SOURCE, markdown)
