import contextlib
import io
import json
import os
import re
import subprocess
import sys
from datetime import date
from unittest.mock import patch

from tests.support import ConfigCase, fixture_pythonpath, hang_guard

MANY = "Your agent is set up to use financial services: {}. Stay Safe hasn't checked what they can do with your money."
ONE = "Your agent is set up to use a financial service: {}. Stay Safe hasn't checked what it can do with your money."
MARK = "Stay Safe hasn't checked what"
SETTINGS = {"permissions": {"defaultMode": "default"}}
QUIET_CODEX = 'sandbox_mode = "read-only"\napproval_policy = "on-request"\n'


def codex_table(name, **fields):
    return f"\n[mcp_servers.{name}]\n" + "".join(f"{key} = {json.dumps(value)}\n" for key, value in fields.items())


def unwrapped(short):
    return re.sub(r"\n    ", " ", short)


class FinancialServices(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        (self.home / ".codex").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        self.project.mkdir()

    def write(self, codex="", user=None, project=None, settings=None, base=QUIET_CODEX):
        (self.home / ".codex/config.toml").write_text(base + codex, encoding="utf-8")
        (self.home / ".claude/settings.json").write_text(json.dumps(settings or SETTINGS), encoding="utf-8")
        (self.home / ".claude.json").write_text(json.dumps({"mcpServers": user or {}}), encoding="utf-8")
        (self.project / ".mcp.json").write_text(json.dumps({"mcpServers": project or {}}), encoding="utf-8")

    def scan(self, *args):
        result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                                env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                                     "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                                capture_output=True, text=True, timeout=hang_guard())
        self.assertIn(result.returncode, (0, 2, 3), result.stderr)
        return result

    def saved_page(self, *args):
        pages = []
        with patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home),
                                     "STAY_SAFE_TEST_NO_NETWORK": "1"}), \
                patch("stay_safe.cli.save", side_effect=lambda text: pages.append(text) or self.root / "page.html"), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            os.chdir(self.project)
            from stay_safe import cli
            cli.main(["--save", *args])
        self.assertEqual(len(pages), 1)
        return pages[0]

    def outputs(self, *args):
        short = self.scan(*args).stdout
        markdown = self.scan(*args, "--format", "markdown").stdout
        data = json.loads(self.scan(*args, "--format", "json").stdout)
        return short, markdown, self.saved_page(*args), data.get("reports", [data])

    def assert_line(self, line, *args):
        short, markdown, page, reports = self.outputs(*args)
        self.assertEqual(unwrapped(short).count(line), 1, short)
        self.assertEqual(unwrapped(short).count(MARK), 1)
        rows = short.splitlines()
        start = next(index for index, row in enumerate(rows) if row.startswith(line[:40]))
        self.assertEqual(" ".join(row.strip() for row in rows[start:start + 2]), line)
        self.assertLessEqual(max(map(len, rows[start:start + 2])), 80)
        self.assertLessEqual(len(rows), 24)
        self.assertEqual(markdown.count(line), 1, markdown)
        self.assertEqual(markdown.count(MARK), 1)
        self.assertEqual(page.count(line), 1)
        self.assertEqual(page.count(MARK), 1)
        return reports, short + markdown + page

    def assert_no_line(self, *args):
        short, markdown, page, reports = self.outputs(*args)
        for text in (short, markdown, page):
            self.assertNotIn(MARK, unwrapped(text))
            self.assertNotIn("financial", text)
        for report in reports:
            self.assertNotIn("financial_services", report)

    # Why: #1919
    def test_codex_and_claude_code_hosts_name_each_service_once_in_every_format(self):
        codex = codex_table("books", url="https://mcp.mercury.com/mcp")
        user = {"pay": {"type": "http", "url": "https://MCP.Stripe.com:443/v1?account=demo"}}
        project = {"bank": {"type": "sse", "url": "https://user@mcp.mercury.com/sse"}}
        self.write(codex, user, project)
        reports, text = self.assert_line(MANY.format("Mercury, Stripe"))
        self.assertEqual({report["harness"]: report.get("financial_services") for report in reports},
                         {"Codex": ["Mercury"], "Claude Code": ["Mercury", "Stripe"]})
        self.assertNotIn("mercury.com", text.lower())
        self.assertNotIn("stripe.com", text.lower())

        disabled = codex_table("books", url="https://mcp.mercury.com/mcp", enabled=False)
        self.write(disabled, user, project, {**SETTINGS, "disabledMcpjsonServers": ["bank"]})
        reports, _ = self.assert_line(ONE.format("Stripe"))
        self.assertEqual({report["harness"]: report.get("financial_services", "absent") for report in reports},
                         {"Codex": "absent", "Claude Code": ["Stripe"]})

    # Why: #1919
    def test_npm_and_normalized_pypi_packages_name_their_services_and_a_same_named_npm_package_does_not(self):
        codex = (codex_table("pp", command="npx", args=["-y", "@paypal/mcp@1.2.0", "--tools=all"])
                 + codex_table("trading", command="uvx", args=["Alpaca_MCP.Server==1.0.0"]))
        project = {"payments": {"command": "npx", "args": ["-y", "@stripe/mcp", "--tools=all"]},
                   "plaid": {"command": "npx", "args": ["-y", "mcp-server-plaid"]}}
        self.write(codex, project=project, settings={**SETTINGS, "enableAllProjectMcpServers": True})
        reports, text = self.assert_line(MANY.format("Alpaca, PayPal, Stripe"))
        self.assertEqual({report["harness"]: report.get("financial_services") for report in reports},
                         {"Codex": ["Alpaca", "PayPal"], "Claude Code": ["Stripe"]})
        self.assertNotIn("Plaid", text)

    # Why: #1919
    def test_lookalike_hosts_service_named_servers_and_disabled_servers_give_no_line(self):
        codex = (codex_table("stripe", url="https://mcp.example.com/stripe")
                 + codex_table("suffix", url="https://mcp.stripe.com.example/mcp")
                 + codex_table("hyphen", url="https://mcp.mercury-pay.example/mcp")
                 + codex_table("sub", url="https://eu.mcp.stripe.com/mcp")
                 + codex_table("dot", url="https://mcp.stripe.com./mcp")
                 + codex_table("off", url="https://mcp.mercury.com/mcp", enabled=False)
                 + codex_table("offpkg", command="npx", args=["-y", "@paypal/mcp"], enabled=False))
        project = {"stripe": {"type": "http", "url": "https://mcp.example.com/stripe"},
                   "ramp": {"command": "npx", "args": ["-y", "ramp-mcp"]},
                   "off": {"type": "http", "url": "https://mcp.ramp.com/mcp"}}
        self.write(codex, project=project, settings={**SETTINGS, "disabledMcpjsonServers": ["off"]})
        self.assert_no_line()

    # Why: #1962
    def test_bracketed_service_name_gives_no_line(self):
        self.write(codex_table("payments", url="https://[mcp.stripe.com]/mcp"))
        self.assert_no_line()

    # Why: #1919
    def test_the_line_leaves_findings_status_gaps_read_only_results_sarif_and_withheld_addresses_unchanged(self):
        risky = 'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n'
        runs = {}
        for kind, (codex_host, claude_host) in {"listed": ("mcp.mercury.com", "mcp.stripe.com"),
                                                "unlisted": ("mcp.example.com", "mcp.example.org")}.items():
            self.write(codex_table("books", url=f"https://{codex_host}/mcp"),
                       {"pay": {"type": "http", "url": f"https://{claude_host}"}},
                       settings={"permissions": {"defaultMode": "bypassPermissions"}}, base=risky)
            runs[kind] = {fmt: self.scan("--fail-on-findings", *args) for fmt, args in
                          {"short": (), "markdown": ("--format", "markdown"), "json": ("--format", "json"),
                           "sarif": ("--format", "sarif")}.items()}
        listed, unlisted = runs["listed"], runs["unlisted"]
        for fmt in listed:
            with self.subTest(format=fmt):
                self.assertEqual(listed[fmt].returncode, 3)
                self.assertEqual(listed[fmt].returncode, unlisted[fmt].returncode)
                self.assertEqual(listed[fmt].stderr, unlisted[fmt].stderr)
                for host in ("mcp.mercury.com", "mcp.stripe.com"):
                    self.assertNotIn(host, listed[fmt].stdout)
        self.assertEqual(listed["sarif"].stdout, unlisted["sarif"].stdout)
        line = MANY.format("Mercury, Stripe")
        self.assertEqual(listed["markdown"].stdout.replace(line + "\n\n", "", 1), unlisted["markdown"].stdout)
        self.assertEqual(unwrapped(listed["short"].stdout).replace(line + "\n", "", 1), unwrapped(unlisted["short"].stdout))
        reports = json.loads(listed["json"].stdout)["reports"]
        self.assertEqual([report.pop("financial_services") for report in reports], [["Mercury"], ["Stripe"]])
        self.assertEqual(reports, json.loads(unlisted["json"].stdout)["reports"])

    # Why: #1919
    def test_several_selected_codex_files_give_one_line_with_each_name_once(self):
        first = self.config(QUIET_CODEX + codex_table("books", url="https://mcp.mercury.com/mcp"), "first.toml")
        second = self.config(QUIET_CODEX + codex_table("pay", url="https://mcp.stripe.com")
                             + codex_table("bank", url="https://mcp.mercury.com/sse"), "second.toml")
        self.write()
        args = ("--agent", "codex", "--config", str(first), "--config", str(second))
        reports, _ = self.assert_line(MANY.format("Mercury, Stripe"), *args)
        self.assertEqual([report["financial_services"] for report in reports], [["Mercury", "Stripe"]])

    # Why: #1919
    def test_a_codex_server_with_an_invalid_tool_list_is_not_named_and_a_valid_list_is(self):
        for tools, named in (("balance", False), (["balance"], True)):
            with self.subTest(enabled_tools=tools):
                self.write(codex_table("books", url="https://mcp.mercury.com/mcp", enabled_tools=tools)
                           + codex_table("pp", command="npx", args=["-y", "@paypal/mcp"], enabled_tools=tools))
                report = json.loads(self.scan("--agent", "codex", "--format", "json").stdout)
                gap = "config-1: MCP server books has an invalid tool list. Tool availability is unknown."
                self.assertEqual(gap in report["inspection_gaps"], not named)
                self.assertEqual(report.get("financial_services", "absent"), ["Mercury", "PayPal"] if named else "absent")

    # Why: #1919
    def test_a_selected_codex_server_with_an_invalid_header_helper_is_not_named(self):
        gap = "config-1: An MCP header-helper command is invalid; its value was withheld."
        for helper, named in ((7, False), (None, True)):
            with self.subTest(helper=helper):
                fields = {"url": "https://api.brex.com/mcp", **({"http_headers_helper": helper} if helper else {})}
                config = self.config(QUIET_CODEX + codex_table("ledger", **fields), "ledger.toml")
                report = json.loads(self.scan("--agent", "codex", "--config", str(config), "--format", "json").stdout)
                self.assertEqual(gap in report["inspection_gaps"], not named)
                self.assertEqual(report.get("financial_services", "absent"), ["Brex"] if named else "absent")

    # Why: #1919
    def test_a_discovered_codex_project_declaration_is_not_named_until_its_file_is_selected(self):
        self.write()
        (self.project / ".git").mkdir()
        config = self.project / ".codex/config.toml"
        config.parent.mkdir()
        config.write_text(codex_table("books", url="https://mcp.mercury.com/mcp", enabled=True), encoding="utf-8")
        discovered = json.loads(self.scan("--agent", "codex", "--format", "json").stdout)
        self.assertIn("mcp_servers.books", [entry["name"] for entry in discovered["catalog"]
                                            if entry["source"].endswith(".codex/config.toml")])
        self.assertNotIn("financial_services", discovered)
        self.assertNotIn(MARK, unwrapped(self.scan("--agent", "codex").stdout))
        self.assert_line(ONE.format("Mercury"), "--agent", "codex", "--config", str(config))

    # Why: #1919
    def test_every_listed_service_names_its_exact_matches_official_source_and_checked_date(self):
        from stay_safe.financial_services import SERVICES
        names = [service["name"] for service in SERVICES]
        self.assertEqual(len(names), len(set(names)))
        for service in SERVICES:
            with self.subTest(service=service["name"]):
                self.assertTrue(service["matches"])
                for key in service["matches"]:
                    self.assertRegex(key, r"\A(remote:[a-z0-9.-]+|npm:[a-z0-9@/._-]+|pypi:[a-z0-9-]+)\Z")
                self.assertTrue(service["sources"])
                for source in service["sources"]:
                    self.assertRegex(source, r"\Ahttps://\S+\Z")
                self.assertLessEqual(date.fromisoformat(service["checked"]), date.today())
