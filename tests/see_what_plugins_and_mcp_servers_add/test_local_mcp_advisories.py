import json
import os
import re
import subprocess
import sys

from pathlib import PureWindowsPath
from unittest.mock import patch

from stay_safe import mcp_advisories
from tests.support import ROOT, ConfigCase, fixture_pythonpath, with_claude_finding_titles, hang_guard

OPTION = "--mcp-advisories"
RULE = "mcp_package_advisory"
BUNDLED = "GHSA-6hqx-gqrx-c5r2"
NPM = "@example/sample-mcp"
PYPI = "Sample_Notes.MCP"
SOURCES = {
    "TEST-2026-001": "https://advisories.example/npm/TEST-2026-001",
    "TEST-2026-002": "https://advisories.example/pypi/TEST-2026-002",
    "TEST-2026-003": "https://advisories.example/npm/TEST-2026-003",
}
SUMMARY = "The server can return stale notes."


def advisory(identifier, affected, fixed):
    return {"id": identifier, "affected": affected, "fixed": fixed, "summary": SUMMARY,
            "source": SOURCES[identifier], "checked": "2026-12-25"}


def catalog():
    return {
        f"npm:{NPM}": {"warnings": [advisory("TEST-2026-001", "<2.0.0", "2.0.0")]},
        "pypi:sample-notes-mcp": {"warnings": [advisory("TEST-2026-002", "==1.1", "1.2")]},
    }


class LocalAdvisoryTests(ConfigCase):
    def configure(self, servers, disabled=()):
        codex = ('approval_policy="on-request"\nsandbox_mode="read-only"\n'
                 'shell_environment_policy.inherit="none"\nfeatures.apps=false\n')
        claude = {}
        for name, (command, argument) in servers.items():
            codex += f"\n[mcp_servers.{name}]\ncommand={json.dumps(command)}\nargs={json.dumps([argument])}\n"
            if name in disabled:
                codex += "enabled=false\n"
            claude[name] = {"command": command, "args": [argument]}
        self.home = self.root / "home"
        (self.home / ".codex").mkdir(parents=True, exist_ok=True)
        (self.home / ".claude").mkdir(exist_ok=True)
        (self.home / ".codex" / "config.toml").write_text(codex, encoding="utf-8")
        (self.home / ".claude" / "settings.json").write_text(json.dumps({
            "permissions": {"defaultMode": "default"}, "disabledMcpjsonServers": list(disabled),
        }), encoding="utf-8")
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": claude}), encoding="utf-8")

    def select(self, data):
        path = self.root / "local-advisories.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    def scan(self, agent, fmt, *options, status=0):
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent", agent, "--format", fmt, *options],
                             cwd=self.root, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                             text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual(run.returncode, status, run.stderr)
        if status:
            self.assertIn("not checked", run.stderr)
        else:
            self.assertEqual(run.stderr, "")
        return run.stdout

    def warnings(self, output):
        return {risk["entry"].rsplit(".", 1)[1]: risk for risk in json.loads(output)["risks"] if risk["rule"] == RULE}

    # Why: #1482
    def test_windows_drive_paths_reach_the_advisory_reader(self):
        for selected in (r"C:\temp\local.json", r"\\?\C:\temp\local.json", r"\\?\z:\local.json"):
            with self.subTest(selected=selected), patch.object(mcp_advisories, "Path", PureWindowsPath), \
                    patch.object(mcp_advisories.chalkbadger_data, "read", return_value=b"{}") as read:
                self.assertEqual(mcp_advisories.load(selected), ({}, ()))
                read.assert_called_once_with(PureWindowsPath(selected))

    # Why: #1482
    def test_native_local_advisory_warning_including_windows_extended_drive_path(self):
        self.configure({"sample": ("npx", f"{NPM}@1.9.0")})
        paths = [self.select(catalog())]
        if sys.platform == "win32":
            self.assertRegex(paths[0], r"^[A-Za-z]:\\")
            paths.append("\\\\?\\" + paths[0])
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
               "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
        env.pop("CODEX_HOME", None)
        for path in paths:
            with self.subTest(path=path):
                run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent", "codex",
                                      "--format", "json", OPTION, path], cwd=self.root, env=env,
                                     capture_output=True, text=True, encoding="utf-8", timeout=hang_guard(15))
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                warning = self.warnings(run.stdout)["sample"]
                self.assertIn(SOURCES["TEST-2026-001"], warning["explanation"])
                self.assertIn("1.9.0", warning["title"])

    # Why: #1143
    def test_local_advisories_follow_enabled_package_pins_and_cite_each_source(self):
        self.require_no_system_folder()
        servers = {
            "npm_exact": ("npx", f"{NPM}@1.9.0"),
            "pypi_exact": ("uvx", f"{PYPI}==1.1.0"),
            "npm_tag": ("npx", f"{NPM}@latest"),
            "pypi_range": ("uvx", f"{PYPI}>=1,<2"),
            "pypi_bare": ("uvx", PYPI),
            "npm_fixed": ("npx", f"{NPM}@2.0.0"),
            "npm_safe_range": ("npx", f"{NPM}@>=2.0.0"),
            "pypi_outside": ("uvx", f"{PYPI}==1.0"),
            "other": ("npx", "@example/other-mcp@1.9.0"),
            "disabled": ("npx", f"{NPM}@1.9.0"),
            "git": ("uvx", "mcp-server-git==2026.11.4"),
        }
        self.configure(servers, disabled=("disabled",))
        path = self.select(catalog())
        advice = {}
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                ordinary = self.scan(agent, "markdown")
                markdown = self.scan(agent, "markdown", OPTION, path)
                if agent == "claude":
                    markdown = with_claude_finding_titles(markdown)
                rendered = self.scan(agent, "json", OPTION, path)
                warnings = self.warnings(rendered)
                self.assertEqual(set(warnings), {"npm_exact", "pypi_exact", "npm_tag", "pypi_range", "pypi_bare"})
                self.assertIn(BUNDLED, ordinary)
                self.assertIn(BUNDLED, markdown)
                self.assertIn(BUNDLED, rendered)
                for identifier in SOURCES:
                    self.assertNotIn(identifier, ordinary)
                for name, risk in warnings.items():
                    npm = name.startswith("npm")
                    identifier = "TEST-2026-001" if npm else "TEST-2026-002"
                    cite = f"[{identifier}]({SOURCES[identifier]})"
                    block, = [block for block in markdown.split("\n\n---\n\n")
                              if re.search(rf":mcp_?[sS]ervers\.{name}`", block) and cite in block]
                    for output in (block, risk["title"] + " " + risk["explanation"]):
                        self.assertIn(cite, output)
                        self.assertIn(SUMMARY, output)
                        if name.endswith("_exact"):
                            self.assertIn("is affected", output)
                            self.assertIn("`1.9.0`" if npm else "`1.1.0`", output)
                        else:
                            self.assertIn("The running version is unknown.", output)
                    self.assertIn(risk["advice"], block)
                    if name.endswith("_exact"):
                        advice.setdefault(name, risk["advice"])
                        self.assertEqual(advice[name], risk["advice"])
        self.assertEqual(set(advice), {"npm_exact", "pypi_exact"})
        for name, step in advice.items():
            npm = name == "npm_exact"
            pin, = re.findall(r"Pin `([^`]+)`", step)
            self.assertEqual(pin, f"{NPM}@2.0.0" if npm else f"{PYPI}==1.2")
            servers[name] = ("npx" if npm else "uvx", pin)
        self.configure(servers, disabled=("disabled",))
        for agent in ("codex", "claude"):
            self.assertEqual(set(self.warnings(self.scan(agent, "json", OPTION, path))),
                             {"npm_tag", "pypi_range", "pypi_bare"})

    # Why: #1143
    def test_local_advisory_accepts_the_catalogs_optional_source_fields(self):
        self.require_no_system_folder()
        self.configure({"npm_exact": ("npx", f"{NPM}@1.9.0")})
        data = catalog()
        row = data[f"npm:{NPM}"]["warnings"][0]
        extra_sources = {key: f"https://advisories.example/{key}"
                         for key in ("version_source", "fix_source", "release_source")}
        row.update(extra_sources)
        selected = self.select(data)
        cite = f"[{row['id']}]({row['source']})"
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                markdown = self.scan(agent, "markdown", OPTION, selected)
                report = self.scan(agent, "json", OPTION, selected)
                warning = self.warnings(report)["npm_exact"]
                self.assertIn(cite, markdown)
                self.assertIn(cite, warning["explanation"])
                for url in extra_sources.values():
                    self.assertNotIn(url, markdown + report)

    # Why: #1143
    def test_local_advisories_cite_two_matching_records_for_one_server(self):
        self.require_no_system_folder()
        self.configure({"npm_exact": ("npx", f"{NPM}@1.9.0")})
        data = catalog()
        data[f"npm:{NPM}"]["warnings"].append(advisory("TEST-2026-003", "<2.1.0", "2.1.0"))
        path = self.select(data)
        expected = [f"[{identifier}]({SOURCES[identifier]})" for identifier in ("TEST-2026-001", "TEST-2026-003")]
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                markdown = self.scan(agent, "markdown", OPTION, path)
                report = json.loads(self.scan(agent, "json", OPTION, path))
                warnings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(len(warnings), 2)
                for cite in expected:
                    matching = [risk for risk in warnings if cite in risk["explanation"]]
                    self.assertEqual(len(matching), 1)
                    self.assertTrue(matching[0]["entry"].endswith(".npm_exact"))
                    self.assertEqual(markdown.count(cite), 1)

    # Why: #1143
    def test_npm_fixed_release_must_pin_an_exact_version(self):
        self.require_no_system_folder()
        self.configure({"npm_exact": ("npx", f"{NPM}@1.9.0")})
        data = catalog()
        data[f"npm:{NPM}"]["warnings"][0]["fixed"] = "2.0"
        path = self.select(data)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                output = self.scan(agent, "json", OPTION, path, status=2)
                report = json.loads(output)
                self.assertIn("Local MCP advisories: unsupported advisory format. "
                              "The local advisory check was incomplete.", report["inspection_gaps"])
                self.assertEqual(self.warnings(output), {})

    # Why: #1143
    def test_local_fix_must_clear_the_entire_affected_boundary(self):
        self.require_no_system_folder()
        cases = (
            ("codex", f"npm:{NPM}", "TEST-2026-001", "npx", f"{NPM}@", (
                ("<2.0.0", "0.5.0", "1.9.0", 2),
                ("<2.0.0", "2.0.0", "1.9.0", 0),
                ("<2.0.0", "2.1.0", "1.9.0", 0),
                ("<=1.9.0", "1.9.0", "1.9.0", 2),
                ("<=1.9.0", "1.10.0", "1.9.0", 0),
                ("==1.9.0", "1.8.0", "1.9.0", 2),
                ("==1.9.0", "1.9.0", "1.9.0", 2),
                ("==1.9.0", "1.10.0", "1.9.0", 0),
            )),
            ("claude", "pypi:sample-notes-mcp", "TEST-2026-002", "uvx", f"{PYPI}==", (
                ("<2.0.0", "0.5", "1.9", 2),
                ("<2.0.0", "2.0", "1.9", 0),
                ("<2.0.0", "2.1", "1.9", 0),
                ("<=1.9.0", "1.9", "1.9", 2),
                ("<=1.9.0", "1.10", "1.9", 0),
                ("==1.9.0", "1.8", "1.9", 2),
                ("==1.9.0", "1.9", "1.9", 2),
                ("==1.9.0", "1.10", "1.9", 0),
            )),
        )
        for agent, package, identifier, runner, pin, boundaries in cases:
            for affected, fixed, old, status in boundaries:
                with self.subTest(agent=agent, affected=affected, fixed=fixed):
                    self.configure({
                        "affected": (runner, pin + old),
                        "at_fix": (runner, pin + fixed),
                        "git": ("uvx", "mcp-server-git==2026.11.4"),
                    })
                    path = self.select({package: {"warnings": [advisory(identifier, affected, fixed)]}})
                    output = self.scan(agent, "json", OPTION, path, status=status)
                    self.assertIn(BUNDLED, output)
                    warnings = self.warnings(output)
                    if status == 2:
                        self.assertIn("Local MCP advisories: unsupported advisory format. "
                                      "The local advisory check was incomplete.", json.loads(output)["inspection_gaps"])
                        self.assertEqual(warnings, {})
                    else:
                        self.assertEqual(set(warnings), {"affected"})
                        self.assertIn(f"Pin `{pin + fixed}`", warnings["affected"]["advice"])
                        self.assertIn(SOURCES[identifier], warnings["affected"]["explanation"])

    # Why: #1143
    def test_unusable_local_advisories_leave_an_inspection_gap_and_keep_other_results(self):
        self.require_no_system_folder()
        self.configure({"git": ("uvx", "mcp-server-git==2026.11.4")})
        missing = str(self.root / "missing-advisories.json")
        invalid = self.root / "invalid-advisories.json"
        invalid.write_text("{", encoding="utf-8")
        unsupported = self.select({"format_version": 5})
        for agent in ("codex", "claude"):
            for path in (missing, str(invalid), unsupported):
                with self.subTest(agent=agent, path=path):
                    markdown = self.scan(agent, "markdown", OPTION, path, status=2)
                    output = self.scan(agent, "json", OPTION, path, status=2)
                    report = json.loads(output)
                    self.assertEqual(report["file_inspection"], "incomplete")
                    self.assertTrue(any("Local MCP advisories:" in gap for gap in report["inspection_gaps"]))
                    self.assertIn("Local MCP advisories:", markdown)
                    self.assertIn(BUNDLED, markdown)
                    self.assertIn(BUNDLED, output)
                    self.assertNotIn(str(self.root), markdown + output)

    # Why: #1143
    def test_untrusted_advisory_text_is_literal_and_unsafe_sources_are_rejected(self):
        self.require_no_system_folder()
        self.configure({"npm_exact": ("npx", f"{NPM}@1.9.0")})
        data = catalog()
        row = data[f"npm:{NPM}"]["warnings"][0]
        row["summary"] = "Before 1.0.12, a [sample](https://unexpected.example) includes <em>literal text</em>."
        path = self.select(data)
        for agent in ("codex", "claude"):
            markdown = self.scan(agent, "markdown", OPTION, path)
            report = self.scan(agent, "json", OPTION, path)
            summary = self.warnings(report)["npm_exact"]["explanation"]
            for output in (markdown, summary):
                self.assertNotIn("[sample](", output)
                self.assertNotIn("https://unexpected.example", output)
                self.assertNotIn("<em>", output)
                self.assertIn("Before 1.0.12,", output)
                self.assertIn("literal text", output)
                self.assertIn(SOURCES[row["id"]], output)
        row["source"] = "file:///private-fixture"
        path = self.select(data)
        for agent in ("codex", "claude"):
            markdown = self.scan(agent, "markdown", OPTION, path, status=2)
            self.assertIn("Local MCP advisories:", markdown)
            self.assertNotIn(row["source"], markdown)

    # Why: #1811
    def test_no_fixed_release_gives_the_local_mitigation_for_both_agents(self):
        self.require_no_system_folder()
        package = "@agent-infra/mcp-server-commands"
        source = "https://pluto.security/blog/cvss-10-in-bytedance/"
        row = {"id": "network-5cc55a", "source": source, "checked": "2026-12-30",
               "summary": "HTTP mode allows unauthenticated commands.",
               "mitigation": "Use stdio or remove the server."}
        notes = dict(row, id="TEST-2026-002", source=SOURCES["TEST-2026-002"], summary=SUMMARY,
                     mitigation="Disable [notes](https://unexpected.example) and <em>restart</em>.")
        path = self.select({f"npm:{package}": {"warnings": [row]}, "pypi:sample-notes-mcp": {"warnings": [notes]}})
        servers = {"pin": ("npx", package + "@1.2.3"), "range": ("npx", package + "@>=9.0.0"),
                   "tag": ("npx", package + "@latest"), "bare": ("npx", package),
                   "notes": ("uvx", PYPI + "==3.0"), "later": ("uvx", PYPI + ">=9"),
                   "off": ("npx", package), "other": ("npx", NPM)}
        self.configure(servers, disabled=("off",))
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                warnings = self.warnings(self.scan(agent, "json", OPTION, path))
                self.assertEqual(set(warnings), servers.keys() - {"off", "other"})
                markdown = self.scan(agent, "markdown", f"{OPTION}={path}")
                for name, risk in warnings.items():
                    expected = notes if name in ("notes", "later") else row
                    cite = f"[{expected['id']}]({expected['source']})"
                    self.assertIn(cite, risk["explanation"])
                    self.assertIn(expected["summary"], risk["explanation"])
                    self.assertIn("no fixed release", risk["title"].lower())
                    if name not in ("pin", "notes"):
                        self.assertIn("The running version is unknown.", risk["explanation"])
                    if expected is row:
                        self.assertEqual(risk["advice"], row["mitigation"])
                    else:
                        self.assertIn("Disable", risk["advice"])
                        self.assertIn("restart", risk["advice"])
                    for output in (risk["advice"], markdown):
                        self.assertNotIn("[notes](", output)
                        self.assertNotIn("https://unexpected.example", output)
                        self.assertNotIn("<em>", output)
                    self.assertIn(risk["advice"], markdown)
                    self.assertIn(cite, markdown)
                    block, = [part for part in markdown.split("\n\n---\n\n")
                              if risk["entry"] in part and cite in part]
                    self.assertIn("No fixed release.", block)
                    self.assertIn(package if expected is row else PYPI, block)
                    self.assertIn(risk["advice"], block.split("*What to do:*", 1)[1].split("\n\n", 1)[0])

    # Why: #1811
    def test_no_fixed_release_requires_a_printable_mitigation_instead_of_version_fields(self):
        self.require_no_system_folder()
        self.configure({"sample": ("npx", NPM)})
        data = catalog()
        rows = data[f"npm:{NPM}"]["warnings"]
        base = {key: value for key, value in rows[0].items() if key not in ("affected", "fixed")}
        for fields in ({}, {"mitigation": " "}, {"mitigation": "Stop.\nRestart."},
                       {"mitigation": "Stop.", "fixed": "2.0.0"}, {"mitigation": "Stop.", "affected": "<2"}):
            with self.subTest(fields=fields):
                rows[0] = {**base, **fields}
                report = self.scan("codex", "json", OPTION, self.select(data), status=2)
                self.assertIn("unsupported advisory format", report)
                self.assertEqual(self.warnings(report), {})

    # Why: #1811
    def test_codex_labels_the_local_advisory_guide_separately_from_setting_sources(self):
        self.require_no_system_folder()
        self.configure({"sample": ("npx", NPM)})
        row = {"id": "TEST-2026-001", "source": SOURCES["TEST-2026-001"], "checked": "2026-12-30",
               "summary": SUMMARY, "mitigation": "Disable notes."}
        path = self.select({f"npm:{NPM}": {"warnings": [row]}})
        markdown = self.scan("codex", "markdown", OPTION, path)
        self.assertRegex(markdown, r"\[Local MCP package advisories\]\([^)]*/docs/usage.md#check-local-mcp-package-advisories\)")
        self.assertEqual(markdown.count("What each Codex setting means"), 1)

    # Why: #1811
    def test_no_fixed_release_shares_startup_details_but_keeps_its_own_result(self):
        self.require_no_system_folder()
        self.configure({"sample": ("npx", f"{NPM}@1.2.3")})
        row = {"id": "TEST-2026-001", "source": SOURCES["TEST-2026-001"], "checked": "2026-12-30",
               "summary": SUMMARY, "mitigation": "Disable notes."}
        path = self.select({f"npm:{NPM}": {"warnings": [row]}})
        for agent, edit in (("codex", "enabled = false"), ("claude", "disabledMcpjsonServers")):
            with self.subTest(agent=agent):
                risks = json.loads(self.scan(agent, "json", OPTION, path))["risks"]
                startup, = [risk for risk in risks if risk["rule"] == "configured_program"]
                warning, = [risk for risk in risks if risk["rule"] == RULE]
                self.assertEqual(warning["entry"], startup["entry"])
                run, = json.loads(self.scan(agent, "sarif", OPTION, path))["runs"]
                result, = [item for item in run["results"] if item["ruleId"] == RULE]
                self.assertIn("configured_program", [item["ruleId"] for item in run["results"]])
                markdown = self.scan(agent, "markdown", OPTION, path)
                self.assertIn(f"{len(risks)} findings,", markdown)
                block, = [part for part in markdown.split("\n\n---\n\n") if row["source"] in part]
                for text in (block, result["message"]["text"]):
                    self.assertIn("no fixed release", text.lower())
                    self.assertIn(row["source"], text)
                    self.assertIn(row["mitigation"], text)
                for text in (edit, "#configured_program)", "#mcp_package_advisory)", NPM):
                    self.assertIn(text, block)
                with self.subTest(field="action"):
                    detail, action = block.split("*What to do:*", 1)
                    self.assertIn(row["source"], detail)
                    self.assertNotIn(row["mitigation"], detail)
                    self.assertIn(row["mitigation"], action.split("\n\n", 1)[0])
                    self.assertNotIn("Keep it if you use", action)
                    self.assertIn("only", action)
                    self.assertIn("mitigat", action)
                    if agent == "claude":
                        self.assertIn("trust", action)
                for text in (warning["title"], result["message"]["text"]):
                    with self.subTest(field=text):
                        self.assertIn(NPM, text)
                        self.assertIn("`sample`", text)

    # Why: #1811
    def test_codex_counts_and_links_startup_with_a_mitigation_under_connected_tools(self):
        self.require_no_system_folder()
        row = {"id": "TEST-2026-001", "source": SOURCES["TEST-2026-001"], "checked": "2026-12-30",
               "summary": SUMMARY, "mitigation": "Disable notes."}
        path = self.select({f"npm:{NPM}": {"warnings": [row]}})
        connected = "**Network access, credentials, and connected tools**"
        tampering = "**Something else has to be tampered with first**"
        for mixed in (False, True):
            servers = {"tools": ("npx", f"{NPM}@1.0.0")}
            if mixed:
                servers["another"] = ("npx", "other-mcp@1.0.0")
            self.configure(servers)
            for agents in ((), ("--agent", "claude")):
                for selected in ((), (OPTION, path)):
                    with self.subTest(mixed=mixed, agents=agents, selected=bool(selected)):
                        output = self.scan("codex", "markdown", *agents, *selected)
                        overview, body = output.split("## Findings (", 1)
                        if selected:
                            self.assertIn("1 is about network access, credentials, or connected tools", overview)
                            if not mixed:
                                self.assertNotIn("tampered with first", overview)
                        else:
                            self.assertNotIn(connected, overview)
                        if mixed and selected:
                            self.assertLess(overview.index(connected), overview.index(tampering))
                            self.assertIn("1 matters only if something else is tampered with first", overview)
                        for name in servers:
                            group = connected if selected and name == "tools" else tampering
                            section = overview.split(group, 1)[1].split("\n\n**", 1)[0]
                            label = f"Start the program for `mcp_servers.{name}`"
                            link = re.search(rf"([0-9]+)\. \[{re.escape(label)}\]\(#finding-\1\)", section)
                            self.assertIsNotNone(link, section)
                            number = link[1]
                            self.assertIn(f"[Finding {number}](#finding-{number}) — Review startup of `mcp_servers.{name}`",
                                          overview)
                            block = body.split(f"### Finding {number}\n", 1)[1].split("\n\n---\n\n", 1)[0]
                            self.assertIn(f"mcp_servers.{name}`", block)
                            self.assertEqual(row["source"] in block, bool(selected) and name == "tools")
