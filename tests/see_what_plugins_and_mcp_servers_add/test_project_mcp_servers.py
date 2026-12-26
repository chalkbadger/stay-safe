import json
import os
import re
import subprocess
import sys
import unittest

from tests.support import (
    REPORT, ConfigCase, agent_home, closing_line, copy_checkout, fixture_pythonpath, full_scope, run_checkout,
    run_home, scan_bytecode_cache, section, hang_guard,
)

USER = {"permissions": {"defaultMode": "default"}}
STDIO = {"command": "npx", "args": ["-y", "./seed-package", "/seed/private/path"],
         "env": {"SEED_KEY": "seed-env-secret"}}
HTTP = {"type": "http", "url": "https://seed-host.example/seed-path",
        "headers": {"Authorization": "Bearer seed-header-secret"}}
ASKS = "An interactive session asks you before starting it."
BYPASS_EXCEPTION = ("An interactive session asks you before starting it, except in bypass mode with "
                    "`skipDangerousModePermissionPrompt` on, as your user settings set it.")
BYPASS_OBSERVATION = ("an interactive session asks first, except in bypass mode with "
                      "skipDangerousModePermissionPrompt on")
WITHOUT_ASKING = ("`claude -p`, the Agent SDK and cloud sessions start the servers in `.mcp.json` without asking, "
                  "approved or not. The SDK loads these servers only when `settingSources` includes project settings.")
UNREAD = ("`.claude/settings.local.json`, managed settings and command-line flags, which can also approve or reject "
          "`.mcp.json` servers.")
UNTIL_TRUST = ("`enableAllProjectMcpServers` in `~/.claude/settings.json` approves it until you trust this folder. Once "
               "you do, `false` in `.claude/settings.json` takes over, and an interactive session asks you before "
               "starting it.")
UNTIL_TRUST_EXCEPT_BYPASS = UNTIL_TRUST.removesuffix(".") + (
    ", except in bypass mode with `skipDangerousModePermissionPrompt` on, as your user settings set it.")
UNTIL_TRUST_UNLESS_UNREAD = UNTIL_TRUST.removesuffix(".") + (
    " unless `.claude/settings.local.json`, which stay-safe didn't read, approves it or selects bypass mode.")
UNTIL_TRUST_NOTE = ("approved by enableAllProjectMcpServers in ~/.claude/settings.json until you trust this folder, "
                    "then asks first")
PROJECT_APPROVAL = ("`enableAllProjectMcpServers` in `.claude/settings.json` approves it, so once you trust this "
                    "folder, an interactive session starts it without asking.")
USER_APPROVAL = ("`enableAllProjectMcpServers` in `~/.claude/settings.json` approves it, so an interactive session "
                 "starts it without asking.")


class ProjectMcpServerTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def project(self, servers, user=None, project=None, name="project"):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({**USER, **(user or {})}))
        folder = root / "work"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps({**USER, **(project or {})}), encoding="utf-8")
        if servers is not None:
            text = servers if isinstance(servers, str) else json.dumps({"mcpServers": servers})
            (folder / ".mcp.json").write_text(text, encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments, **env):
        return run_home(home, "--agent", "claude", *arguments, cwd=folder, **env)

    def report(self, home, folder):
        run = self.scan(home, folder, "--format", "json")
        return run, json.loads(run.stdout)

    def server(self, report, name):
        entry, = [entry for entry in report["catalog"] if entry["name"] == f"mcpServers.{name}"]
        return entry

    def explanations(self, report):
        return {risk["entry"]: risk["explanation"] for risk in report["risks"]}

    # Why: #905
    def test_a_rejected_or_reserved_server_keeps_the_header_command_gap_with_its_reason(self):
        server = {**HTTP, "headersHelper": "seed-helper"}
        home, folder = self.project({"rejected": server, "computer-use": server},
                                    user={"disabledMcpjsonServers": ["rejected"]})
        run, report = self.report(home, folder)
        self.assertIn("rejected by disabledMcpjsonServers", str(self.server(report, "rejected")["observations"]))
        self.assertEqual(run.returncode, 2)
        self.assertEqual(len(report["inspection_gaps"]), 2)
        markdown = self.scan(home, folder).stdout
        for name, reason in (("computer-use", "reserved"), ("rejected", "disabledMcpjsonServers")):
            gap, = [g for g in report["inspection_gaps"] if f"Server {name} sets headersHelper" in g]
            note = report.get("gap_notes", {}).get(gap, "")
            self.assertIn(reason, note)
            self.assertIn(note, markdown)
            self.assertEqual(self.server(report, name)["state_note"], note)
        self.assertIn(WITHOUT_ASKING, markdown)

    # Why: #632
    def test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format(self):
        home, folder = self.project({"files": STDIO, "remote": HTTP})
        shown = self.scan(home, folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertIn("**MCP file `.mcp.json` (`mcp-1`)**", shown.stdout)
        self.assertIn("- MCP server `files`: stdio, starts `npx`", shown.stdout)
        self.assertIn("- MCP server `remote`: http, address withheld", shown.stdout)
        self.assertIn("The `files` MCP server in `.mcp.json` starts `npx` on your computer.", shown.stdout)
        _, report = self.report(home, folder)
        self.assertEqual(self.server(report, "files")["kind"], "MCP server")
        self.assertEqual(self.server(report, "files")["observations"][:2], ["transport: stdio", "program: npx"])
        self.assertEqual(self.server(report, "remote")["observations"][:2], ["transport: http", "address withheld"])
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["mcp-1:mcpServers.files"])
        sarif = json.loads(self.scan(home, folder, "--format", "sarif").stdout)
        results = sarif["runs"][0]["results"]
        self.assertEqual([r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] for r in results],
                         ["mcp-1:mcpServers.files"])
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertIn("MCP server <code>files</code>: stdio, starts <code>npx</code>", page)
        self.assertIn("MCP server <code>remote</code>: http, address withheld", page)
        outputs = [shown.stdout, json.dumps(report), json.dumps(sarif), page, saved.stdout + saved.stderr]
        for output in outputs:
            self.assertNotIn("seed", output)

    # Why: #632
    def test_without_approval_settings_an_interactive_session_asks_and_claude_p_does_not(self):
        home, folder = self.project({"files": STDIO, "remote": HTTP})
        _, report = self.report(home, folder)
        explanation = self.explanations(report)["mcp-1:mcpServers.files"]
        for sentence in (ASKS, WITHOUT_ASKING):
            self.assertIn(sentence, explanation)
        for name in ("files", "remote"):
            self.assertEqual(self.server(report, name)["observations"][2:], ["an interactive session asks first"])

    # Why: #785
    def test_when_my_user_file_skips_the_warning_the_server_prompt_names_flag_bypass(self):
        flag = "--dangerously-skip-permissions"
        condition = f"if you start Claude Code with `{flag}` and enter bypass mode"
        note = condition.replace("`", "")
        cases = (
            ("project plan", {"permissions": {"defaultMode": "plan"}}, False),
            ("older bypass", {"permissions": {"defaultMode": "bypassPermissions"}}, False),
            ("unread local", USER, True),
            ("approval until trust", {"enableAllProjectMcpServers": False}, False),
        )
        for name, project, unread in cases:
            with self.subTest(name=name):
                user = {"skipDangerousModePermissionPrompt": True}
                if name == "approval until trust":
                    user["enableAllProjectMcpServers"] = True
                home, folder = self.project({"files": STDIO}, user=user, project=project, name=name)
                if unread:
                    (folder / ".claude/settings.local.json").write_text("{}", encoding="utf-8")
                run, report = self.report(home, folder)
                markdown = self.scan(home, folder)
                risk, = [risk for risk in report["risks"] if risk["entry"] == "mcp-1:mcpServers.files"]
                self.assertEqual((run.returncode, markdown.returncode), (2, 2) if unread else (0, 0))
                self.assertIn(condition, risk["explanation"])
                self.assertIn(condition, markdown.stdout)
                self.assertNotIn(ASKS, risk["explanation"])
                self.assertNotIn(ASKS, markdown.stdout)
                evidence = next(text for text in risk["configured_evidence"] if "asks first" in text)
                self.assertIn(note, evidence)
                self.assertIn(evidence, self.server(report, "files")["observations"])
                line, = [line for line in markdown.stdout.splitlines() if line.startswith("- MCP server `files`:")]
                self.assertIn(note, line)
                if name == "older bypass":
                    self.assertIn("before v2.1.257", risk["explanation"])
                    self.assertIn("before v2.1.257", evidence)
                    self.assertIn("before v2.1.257", line)
                if unread:
                    self.assertIn("`.claude/settings.local.json`", risk["explanation"])
                    self.assertIn("a settings file stay-safe didn't read", evidence)
                    self.assertIn("a settings file stay-safe didn't read", line)
                if name == "approval until trust":
                    self.assertIn("Once you do", risk["explanation"])
                    self.assertIn("until you trust this folder, then asks first", evidence)

    def test_user_bypass_with_the_skip_setting_qualifies_that_an_interactive_session_asks(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        allow = {"permissions": {"allow": ["Bash(ls *)"]}}
        for skip, expected, absent in ((True, BYPASS_EXCEPTION, ASKS), (False, ASKS, BYPASS_EXCEPTION)):
            with self.subTest(skip=skip):
                home, folder = self.project({"files": STDIO}, user={**bypass, "skipDangerousModePermissionPrompt": skip},
                                            project=allow, name=f"skip-{skip}")
                _, report = self.report(home, folder)
                explanation = self.explanations(report)["mcp-1:mcpServers.files"]
                self.assertIn(expected, explanation)
                self.assertNotIn(absent, explanation)
                markdown = self.scan(home, folder, "--format", "markdown").stdout
                self.assertIn(expected, markdown)
                self.assertNotIn(absent, markdown)

    def test_user_bypass_with_the_skip_setting_qualifies_the_setup_and_rule_lines(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        allow = {"permissions": {"allow": ["Bash(ls *)"]}}
        for skip, observation in ((True, BYPASS_OBSERVATION), (False, "an interactive session asks first")):
            with self.subTest(skip=skip):
                home, folder = self.project({"files": STDIO}, user={**bypass, "skipDangerousModePermissionPrompt": skip},
                                            project=allow, name=f"lines-{skip}")
                _, report = self.report(home, folder)
                self.assertEqual(self.server(report, "files")["observations"][2:], [observation])
                risk, = [risk for risk in report["risks"] if risk["entry"] == "mcp-1:mcpServers.files"]
                self.assertEqual(risk["configured_evidence"][2:], [observation])
                markdown = self.scan(home, folder, "--format", "markdown").stdout
                self.assertIn("- MCP server `files`: stdio, starts `npx`, " + observation + "\n", markdown)
                self.assertIn(f"= `transport: stdio; program: npx; {observation}`", markdown)
                if skip:
                    self.assertEqual(markdown.count("an interactive session asks first"),
                                     markdown.count(BYPASS_OBSERVATION))
                else:
                    self.assertNotIn(BYPASS_OBSERVATION, markdown)

    # Why: #632
    def test_enable_all_approves_after_trust_in_project_settings_and_without_it_in_user_settings(self):
        cases = (("project", {}, {"enableAllProjectMcpServers": True}, PROJECT_APPROVAL),
                 ("user", {"enableAllProjectMcpServers": True}, {}, USER_APPROVAL),
                 ("project false after trust", {"enableAllProjectMcpServers": True},
                  {"enableAllProjectMcpServers": False}, UNTIL_TRUST),
                 ("both true", {"enableAllProjectMcpServers": True}, {"enableAllProjectMcpServers": True}, USER_APPROVAL),
                 ("project list after trust", {"enableAllProjectMcpServers": True},
                  {"enableAllProjectMcpServers": False, "enabledMcpjsonServers": ["files"]}, USER_APPROVAL))
        for label, user, project, sentence in cases:
            with self.subTest(label):
                home, folder = self.project({"files": STDIO}, user, project, name=label.replace(" ", "-"))
                run, report = self.report(home, folder)
                self.assertEqual(run.returncode, 0, report["inspection_gaps"])
                explanation = self.explanations(report)["mcp-1:mcpServers.files"]
                self.assertIn(sentence, explanation)
                self.assertIn(WITHOUT_ASKING, explanation)
                others = {ASKS, PROJECT_APPROVAL, USER_APPROVAL, UNTIL_TRUST} - {sentence}
                self.assertFalse([other for other in others if other in explanation])
                self.assertNotIn("Settings outside reader coverage", json.dumps(report["inspection_gaps"]))

    # Why: #632
    def test_enabled_mcpjson_servers_approves_only_the_named_server(self):
        home, folder = self.project({"files": STDIO, "other": STDIO}, project={"enabledMcpjsonServers": ["files"]})
        _, report = self.report(home, folder)
        explanations = self.explanations(report)
        self.assertIn("`enabledMcpjsonServers` in `.claude/settings.json` approves it, so once you trust this folder, "
                      "an interactive session starts it without asking.", explanations["mcp-1:mcpServers.files"])
        self.assertIn(ASKS, explanations["mcp-1:mcpServers.other"])
        self.assertNotIn("approves it", explanations["mcp-1:mcpServers.other"])

    # Why: #632, #916
    def test_a_rejected_server_has_no_finding_even_when_every_server_is_approved(self):
        packaged = {**STDIO, "args": ["-y", "@scope/server@1.2.0"]}
        for label, user, project, file in (
                ("user", {"disabledMcpjsonServers": ["files"]}, {}, "~/.claude/settings.json"),
                ("project", {}, {"disabledMcpjsonServers": ["files"]}, ".claude/settings.json")):
            with self.subTest(label):
                home, folder = self.project({"files": packaged, "other": STDIO}, user,
                                            {"enableAllProjectMcpServers": True, **project}, name=label)
                _, report = self.report(home, folder)
                self.assertEqual([risk["entry"] for risk in report["risks"]], ["mcp-1:mcpServers.other"])
                notes = self.server(report, "files")["observations"]
                self.assertIn(f"rejected by disabledMcpjsonServers in {file}", notes)
                shown = self.scan(home, folder).stdout
                self.assertIn("- MCP server `other`: stdio, starts `npx`,", shown)
                line, = [line for line in shown.splitlines() if line.startswith("- MCP server `files`:")]
                self.assertEqual(line, "- MCP server `files`: stdio, configured program `npx`, "
                                 "tool ID `npm:@scope/server@1.2.0`, pin `exact`, "
                                 f"rejected by `disabledMcpjsonServers` in `{file}`")

    # Why: #632
    def test_only_an_exact_program_list_word_is_named(self):
        commands = {"npx": "npx", "/usr/bin/npx": None, "Npx": None, "./run.sh": None, "npx -y": None}
        servers = {f"s{number}": {"command": command} for number, command in enumerate(commands, 1)}
        home, folder = self.project(servers)
        _, report = self.report(home, folder)
        for number, (command, shown) in enumerate(commands.items(), 1):
            with self.subTest(command=command):
                notes = self.server(report, f"s{number}")["observations"]
                self.assertEqual(notes[1], f"program: {shown}" if shown else "command withheld")
        self.assertNotIn("/usr/bin", json.dumps(report))
        self.assertNotIn("run.sh", json.dumps(report))

    # Why: #632
    def test_a_server_name_outside_the_shareable_rule_is_withheld(self):
        home, folder = self.project({"seed private name": STDIO})
        run, report = self.report(home, folder)
        self.assertNotIn("seed", run.stdout + self.scan(home, folder).stdout)
        entry, = [entry for entry in report["catalog"] if entry["kind"] == "MCP server"]
        self.assertEqual(entry["name"], "mcpServers.#1")
        self.assertIn("MCP server 1 (name withheld)", self.scan(home, folder).stdout)

    # Why: #632
    def test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked(self):
        cases = {
            "not json": ("{", ".mcp.json should be a regular file holding a JSON object of at most 1 MiB"),
            "list": ("[]", ".mcp.json should be a regular file holding a JSON object of at most 1 MiB"),
            "larger than 1 MiB": (json.dumps({"mcpServers": {"files": STDIO}}) + " " * (1 << 20),
                                  ".mcp.json should be a regular file holding a JSON object of at most 1 MiB"),
            "servers not an object": ('{"mcpServers": []}', "stay-safe listed none of the servers in .mcp.json."),
            "server not an object": ({"files": "seed"}, "Server files should be an object"),
            "unknown type": ({"files": {"type": "seed", "url": "x"}},
                             "Server files should have type stdio, http, sse or ws"),
            "no command": ({"files": {"args": ["seed"]}}, "Server files should have its command written as text"),
            "blank command": ({"files": {"command": " "}}, "Server files should have its command written as text"),
            "header helper": ({"files": {**HTTP, "headersHelper": "seed-helper"}}, "Server files sets headersHelper"),
        }
        for label, (servers, message) in cases.items():
            with self.subTest(label):
                home, folder = self.project(servers, name=label.replace(" ", "-"))
                run, report = self.report(home, folder)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertTrue([gap for gap in report["inspection_gaps"] if gap.startswith(f"mcp-1: {message}")],
                                report["inspection_gaps"])
                self.assertNotIn("seed", run.stdout + self.scan(home, folder).stdout)

    # Why: #632
    def test_a_symlinked_mcp_json_is_not_followed(self):
        home, folder = self.project(None)
        target = self.root / "target.json"
        target.write_text(json.dumps({"mcpServers": {"files": STDIO}}), encoding="utf-8")
        (folder / ".mcp.json").symlink_to(target)
        run, report = self.report(home, folder)
        self.assertEqual(run.returncode, 2)
        self.assertEqual([entry for entry in report["catalog"] if entry["kind"] == "MCP server"], [])
        self.assertIn("mcp-1: .mcp.json should be a regular file holding a JSON object of at most 1 MiB, opened "
                      "without a symbolic link; stay-safe listed none of its servers.", report["inspection_gaps"])

    # Why: #632
    def test_a_project_whose_only_unchecked_input_was_mcp_json_now_exits_0(self):
        home, folder = self.project({"demo": {"command": "demo-server"}})
        run = self.scan(home, folder)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("1 finding, 0 things not checked", run.stdout)
        self.assertNotIn("Not checked: `.mcp.json`", run.stdout)

    # Why: #632
    def test_the_scan_starts_no_process_and_opens_no_connection(self):
        home, folder = self.project({"files": STDIO, "remote": HTTP}, project={"enableAllProjectMcpServers": True})
        script = """
import json
import sys
from stay_safe.cli import main

seen = []
FORBIDDEN = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
             "socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind")

def guard(event, args):
    if event in FORBIDDEN:
        seen.append(event)
        raise RuntimeError(event)

sys.addaudithook(guard)
try:
    main(["--agent", "claude", "--format", "json"])
finally:
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(json.dumps(seen))
"""
        record = self.root / "record.json"
        run = subprocess.run([sys.executable, "-B", "-c", script, str(record)], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(json.loads(record.read_text(encoding="utf-8")), [], run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["mcp-1:mcpServers.files"])

    # Why: #632
    def test_wrong_type_approval_settings_are_not_checked_and_approve_nothing(self):
        home, folder = self.project({"files": STDIO}, project={"enableAllProjectMcpServers": "true",
                                                              "enabledMcpjsonServers": "files",
                                                              "disabledMcpjsonServers": {"files": True}})
        run, report = self.report(home, folder)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        for gap in ("settings-2: enableAllProjectMcpServers should be true or false; stay-safe skipped it.",
                    "settings-2: enabledMcpjsonServers should be a list of server names; stay-safe skipped it.",
                    "settings-2: disabledMcpjsonServers should be a list of server names; stay-safe skipped it."):
            self.assertIn(gap, report["inspection_gaps"])
        self.assertIn(ASKS, self.explanations(report)["mcp-1:mcpServers.files"])
        shown = self.scan(home, folder).stdout
        self.assertIn("**Not checked: `enableAllProjectMcpServers`.** It should be `true` or `false`.", shown)
        self.assertIn("**Not checked: `enabledMcpjsonServers`.** It should be a list of server names.", shown)

    # Why: #632
    def test_the_advice_names_the_user_file_claude_config_dir_selects(self):
        home, folder = self.project({"files": STDIO})
        config = self.root / "config"
        config.mkdir()
        (config / "settings.json").write_text(json.dumps(USER), encoding="utf-8")
        moved = self.scan(home, folder, CLAUDE_CONFIG_DIR=str(config)).stdout
        self.assertIn("add its name to `disabledMcpjsonServers` in `$CLAUDE_CONFIG_DIR/settings.json`", moved)
        self.assertNotIn("~/.claude/settings.json", moved)
        default = self.scan(home, folder).stdout
        self.assertIn("add its name to `disabledMcpjsonServers` in `~/.claude/settings.json`", default)

    # Why: #632, #1344
    def test_shared_sentences_appear_once_in_a_report_with_three_servers(self):
        home, folder = self.project({"files": STDIO, "other": STDIO, "third": STDIO})
        shown = self.scan(home, folder).stdout
        self.assertEqual(shown.count(WITHOUT_ASKING), 1)
        self.assertNotIn(UNREAD, shown)
        self.assertIn("docs/report.md#full-scope)", section(shown, "What the Claude Code report can't see"))
        _, report = self.report(home, folder)
        for scope in (" ".join(report["scope"]), " ".join(full_scope().split())):
            self.assertEqual(scope.count(UNREAD), 1)
        self.assertEqual(sum(WITHOUT_ASKING in risk["explanation"] for risk in report["risks"]), 1)
        remote, where = self.project({"remote": HTTP}, name="remote-only")
        listed = self.scan(remote, where).stdout
        self.assertEqual(listed.count(WITHOUT_ASKING), 1)
        self.assertIn(f"- {WITHOUT_ASKING}\n- MCP server `remote`: http", listed)
        self.assertEqual(self.scan(remote, where, "--format", "json").stdout.count(WITHOUT_ASKING), 1)

    # Why: #645
    def test_three_project_approved_servers_share_the_trust_explanation(self):
        home, folder = self.project({"files": STDIO, "other": STDIO, "third": STDIO},
                                    project={"enableAllProjectMcpServers": True})
        run = self.scan(home, folder)
        for server in ("files", "other", "third"):
            self.assertIn(f"The `{server}` MCP server in `.mcp.json` starts `npx`", run.stdout)
        findings = section(run.stdout, "Claude Code findings")
        first_check = findings.split("*Check:*", 1)[1].split("\n\n", 1)[0]
        self.assertNotIn("once you trust this folder, an interactive session starts it without asking.", run.stdout)
        for phrase in (
            WITHOUT_ASKING,
            "When you trust this folder, an interactive session starts the servers your project approves without asking.",
            "stay-safe could not determine this project's recorded trust mark.",
            "The repository's own approval does not count without exact-folder trust.",
            "An interactive session then asks before connecting unless another approval or exception applies.",
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(run.stdout.count(phrase), 1)
                self.assertIn(phrase, first_check)

    # Why: #1265
    def test_server_checks_link_to_the_shared_startup_conditions_that_apply(self):
        trust = "When you trust this folder, an interactive session starts the servers your project approves without asking."
        recorded_trust = "The repository's own approval does not count without exact-folder trust."
        user_trust = "Without exact-folder trust, the user approval still applies."
        approval = "approved by enabledMcpjsonServers in "
        project_approval = approval + ".claude/settings.json once you trust this folder"
        user_approval = approval + "~/.claude/settings.json"
        user_until_trust = "approved by enableAllProjectMcpServers in ~/.claude/settings.json until you trust this folder, then asks first"
        cases = (
            ("three", {
                "alpha": (1, 1, (), project_approval),
                "beta": (2, 1, (1,), project_approval),
                "parent": (3, 2, (1,), project_approval),
            }, 1, 1),
            ("split", {
                "alpha": (2, 1, (), user_approval),
                "beta": (3, 1, (2,), project_approval),
                "gamma": (4, 1, (2, 3), project_approval),
                "omega": (5, 1, (2,), user_approval),
            }, 2, 3),
            ("single", {"alpha": (1, 1, (), project_approval)}, 1, None),
            ("override", {
                "a": (1, 1, (), user_approval),
                "b": (2, 1, (1,), user_until_trust),
                "c": (3, 1, (1, 2), user_until_trust),
            }, 1, None),
            ("user", {
                "alpha": (1, 1, (), user_approval),
                "beta": (2, 1, (1,), user_approval),
            }, 1, None),
        )
        for label, servers, headless_finding, trust_finding in cases:
            with self.subTest(label):
                user = {"enabledMcpjsonServers": [name for name, case in servers.items() if case[3] == user_approval]}
                project = {"enabledMcpjsonServers": [name for name, case in servers.items() if case[3] == project_approval]}
                if label == "split":
                    project["permissions"] = {"defaultMode": "default", "allow": ["Bash(ls *)"]}
                if label == "override":
                    user["enableAllProjectMcpServers"] = True
                    project["enableAllProjectMcpServers"] = False
                home, folder = self.project({name: STDIO for name, case in servers.items() if case[1] == 1},
                                            user, project, name=label)
                if label == "three":
                    (folder.parent / ".mcp.json").write_text(json.dumps({"mcpServers": {"parent": STDIO}}),
                                                            encoding="utf-8")
                run = self.scan(home, folder)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                findings = dict(re.findall(r"^### Claude Code finding (\d+)\n\n(.*?)(?=^### |\Z)",
                                           section(run.stdout, "Claude Code findings"), re.MULTILINE | re.DOTALL))
                self.assertEqual(run.stdout.count(WITHOUT_ASKING), 1)
                recorded_finding = trust_finding or (1 if label == "single" else None)
                self.assertEqual(run.stdout.count(recorded_trust), int(recorded_finding is not None))
                self.assertEqual(run.stdout.count(user_trust), int(label == "override"))
                if label == "single":
                    self.assertEqual(run.stdout.count(PROJECT_APPROVAL.replace("enableAllProjectMcpServers",
                                                                              "enabledMcpjsonServers")), 1)
                else:
                    self.assertEqual(run.stdout.count(trust), int(trust_finding is not None))
                for name, (number, source, targets, evidence) in servers.items():
                    with self.subTest(server=name):
                        finding = findings[str(number)]
                        check, = re.findall(r"^\*Check:\* (.+)$", finding, re.MULTILINE)
                        self.assertEqual(WITHOUT_ASKING in check, number == headless_finding)
                        self.assertEqual(trust in check, number == trust_finding)
                        self.assertEqual(recorded_trust in check, number == recorded_finding)
                        self.assertEqual(user_trust in check, label == "override" and number == 2)
                        self.assertIn("*What to do:* To stop Claude Code starting this server", finding)
                        self.assertIn(f'`"disabledMcpjsonServers": ["{name}"]`', finding)
                        self.assertIn(f'`mcp-{source}:mcpServers.{name}` = `transport: stdio; program: npx; {evidence}`', finding)
                        self.assertEqual(tuple(int(target) for target in re.findall(r"\]\(#claude-code-finding-(\d+)\)", check)),
                                         targets)
                        links = " and ".join(f"[finding {target}](#claude-code-finding-{target})" for target in targets)
                        sentences = [f"See {links} for when this server starts without asking."] if links else []
                        self.assertEqual(re.findall(r"\bSee \[finding .*?[.!?](?= |$)", check), sentences)

    # Why: #632
    def test_the_shared_sentence_opens_the_first_finding_shown_and_skips_rejected_servers(self):
        home, folder = self.project({"files": STDIO, "db": {"command": "./run.sh"}})
        shown = self.scan(home, folder).stdout
        first = shown.split("### Claude Code finding 1")[1].split("### Claude Code finding 2")[0]
        overview = section(shown, "What Claude can do without asking you")
        name, = re.findall(r"(?m)^1\. \[Start the program for `mcpServers\.(db|files)`\]\(#claude-code-finding-1\)", overview)
        self.assertIn(f"The `{name}` MCP server in `.mcp.json`", first)
        self.assertIn(WITHOUT_ASKING, first)
        self.assertEqual(shown.count(WITHOUT_ASKING), 1)
        for label, user, project, servers in (
                ("rejected stdio", {}, {"disabledMcpjsonServers": ["files"]}, {"files": STDIO}),
                ("rejected remote", {"disabledMcpjsonServers": ["remote"]}, {}, {"remote": HTTP})):
            with self.subTest(label):
                home, folder = self.project(servers, user, project, name=label.replace(" ", "-"))
                for arguments in ((), ("--format", "json")):
                    self.assertNotIn(WITHOUT_ASKING, self.scan(home, folder, *arguments).stdout)

    def test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions(self):
        approve, reject = {"enableAllProjectMcpServers": True}, {"enableAllProjectMcpServers": False}
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}, "skipDangerousModePermissionPrompt": True}
        no_mode = {"permissions": {"allow": ["Bash(ls *)"]}}
        cases = (("user bypass with the skip setting", {**bypass, **approve}, {**no_mode, **reject}, False,
                  UNTIL_TRUST_EXCEPT_BYPASS,
                  UNTIL_TRUST_NOTE + ", except in bypass mode with skipDangerousModePermissionPrompt on"),
                 ("unread local settings", approve, reject, True, UNTIL_TRUST_UNLESS_UNREAD,
                  UNTIL_TRUST_NOTE + " unless a settings file stay-safe didn't read approves it or selects bypass mode"),
                 ("project mode replaces user bypass", {**bypass, **approve}, reject, False, UNTIL_TRUST,
                  UNTIL_TRUST_NOTE),
                 ("every file read", approve, reject, False, UNTIL_TRUST, UNTIL_TRUST_NOTE))
        for label, user, project, local, sentence, note in cases:
            with self.subTest(label):
                home, folder = self.project({"files": STDIO}, user, project, name=label.replace(" ", "-"))
                if local:
                    (folder / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
                _, report = self.report(home, folder)
                explanation = self.explanations(report)["mcp-1:mcpServers.files"]
                self.assertIn(sentence, explanation)
                for other in {UNTIL_TRUST_EXCEPT_BYPASS, UNTIL_TRUST_UNLESS_UNREAD} - {sentence}:
                    self.assertNotIn(other, explanation)
                risk, = [risk for risk in report["risks"] if risk["entry"] == "mcp-1:mcpServers.files"]
                self.assertEqual(risk["configured_evidence"][2:], [note])
                self.assertEqual(self.server(report, "files")["observations"][2:], [note])
                markdown = self.scan(home, folder, "--format", "markdown").stdout
                self.assertIn(sentence, markdown)
                shown = note.replace("enableAllProjectMcpServers in ~/.claude/settings.json",
                                     "`enableAllProjectMcpServers` in `~/.claude/settings.json`")
                self.assertIn("- MCP server `files`: stdio, starts `npx`, " + shown + "\n", markdown)


PARENT_SOURCE = ("Claude Code is reported to start the servers in a `.mcp.json` in any folder above the one it starts "
                 "in, following the resolved path: https://github.com/anthropics/claude-code/issues/118055 "
                 "(reported, not verified by stay-safe).")
PARENT_UNCHECKED = ("**Not checked: `../.mcp.json`.** stay-safe couldn't check whether this file exists. Claude Code "
                    "can start the servers in a `.mcp.json` in any folder above the current one.")


class ParentMcpServerTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.root = self.root.resolve()
        stray = [str(folder) for folder in (self.root, *self.root.parents)
                 if os.path.lexists(folder / ".mcp.json")]
        if stray:
            self.fail(f"A .mcp.json above the test folder would be listed in every report: {stray}")
        (self.root / "user").mkdir()
        self.home = agent_home(self.root / "user", claude=json.dumps(USER))

    def write(self, folder, servers):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")

    def work(self, *parts):
        folder = self.root.joinpath("tree", *parts, "work")
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(USER), encoding="utf-8")
        return folder

    def scan(self, folder, *arguments, home=None):
        return run_home(home or self.home, "--agent", "claude", *arguments, cwd=folder)

    # Why: #874
    def test_duplicate_keeps_both_warnings_and_clears_after_a_rename(self):
        folder = self.work("a")
        self.write(folder, {"example": STDIO})
        self.write(folder.parent, {"example": STDIO})
        shown = self.scan(folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        for path in (".mcp.json", "../.mcp.json"):
            self.assertIn(f"The `example` MCP server in `{path}` starts `npx` on your computer.", shown.stdout)
        self.assertEqual(shown.stdout.count(WITHOUT_ASKING), 1)
        self.assertEqual(shown.stdout.count("  - Duplicate:"), 1)
        self.assertRegex(shown.stdout, r"- MCP server `example`: .*\n  - Duplicate: `\.mcp\.json` "
                         r"\(closest\), `\.\./\.mcp\.json`\.")
        self.assertIn("Claude Code 2.1.348 chose this folder over its parent in a two-file Linux test.", shown.stdout)
        self.write(folder.parent, {"Example": STDIO})
        fixed = self.scan(folder)
        self.assertEqual((fixed.returncode, fixed.stderr), (0, ""))
        self.assertIn("The `Example` MCP server in `../.mcp.json` starts `npx`", fixed.stdout)
        self.assertNotIn("Duplicate:", fixed.stdout)
        self.assertNotIn("2.1.348", fixed.stdout)

    # Why: #874
    def test_duplicate_notes_share_the_test_result_and_keep_private_names_hidden(self):
        folder = self.work("a")
        self.write(folder, {"private one": HTTP, "example": HTTP, "shared secret": HTTP})
        self.write(folder.parent, {"private two": HTTP, "shared secret": HTTP, "example": HTTP})
        shown = self.scan(folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertNotIn("shared secret", shown.stdout)
        self.assertEqual(shown.stdout.count("  - Duplicate:"), 2)
        self.assertRegex(shown.stdout, r"MCP server 3 \(name withheld\): .*\n  - Duplicate: `\.mcp\.json` "
                         r"\(closest\), `\.\./\.mcp\.json` \(server 2\)\.")
        self.assertRegex(shown.stdout, r"MCP server `example`: .*\n  - Duplicate: `\.mcp\.json` "
                         r"\(closest\), `\.\./\.mcp\.json`\.")
        self.assertEqual(shown.stdout.count("2.1.348"), 1)

    # Why: #874
    def test_duplicate_here_and_two_levels_up_shows_proximity_with_or_without_the_parent(self):
        folder = self.work("a")
        self.write(folder, {"example": HTTP})
        self.write(folder.parents[1], {"example": HTTP})
        for parent in (False, True):
            with self.subTest(parent=parent):
                middle = ""
                if parent:
                    self.write(folder.parent, {"example": HTTP})
                    middle = "`../.mcp.json`, "
                shown = self.scan(folder)
                self.assertEqual((shown.returncode, shown.stderr), (0, ""))
                notes = [line for line in shown.stdout.splitlines() if "Duplicate:" in line]
                self.assertEqual(notes, [f"  - Duplicate: `.mcp.json` (closest), {middle}`../../.mcp.json`."])
                self.assertNotIn("2.1.348", shown.stdout)

    # Why: #874
    def test_duplicate_ancestors_show_proximity_and_keep_the_gap_between_them(self):
        folder = self.work("a", "b", "c")
        self.write(folder.parent, {"example": HTTP})
        (folder.parents[1] / ".mcp.json").write_text("{", encoding="utf-8")
        self.write(folder.parents[2], {"example": STDIO})
        self.write(folder.parents[3], {"example": HTTP})
        shown = self.scan(folder)
        self.assertEqual(shown.returncode, 2)
        self.assertIn("../../.mcp.json", section(shown.stdout, "Claude Code not checked"))
        self.assertEqual(shown.stdout.count("  - Duplicate:"), 1)
        self.assertIn("  - Duplicate: `../.mcp.json` (closest), `../../../.mcp.json`, `../../../../.mcp.json`.",
                      shown.stdout)
        self.assertNotIn("2.1.348", shown.stdout)

    def test_a_parent_mcp_json_one_and_three_levels_up_is_listed_by_relative_path_in_every_format(self):
        folder = self.work("a", "b")
        self.write(folder.parent, {"near": STDIO})
        self.write(self.root / "tree", {"far": STDIO})
        shown = self.scan(folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertIn("**MCP file `../.mcp.json` (`mcp-1`)**", shown.stdout)
        self.assertIn("**MCP file `../../../.mcp.json` (`mcp-2`)**", shown.stdout)
        self.assertIn("- MCP server `near`: stdio, starts `npx`, an interactive session asks first", shown.stdout)
        self.assertIn("- MCP server `far`: stdio, starts `npx`, an interactive session asks first", shown.stdout)
        near = "The `near` MCP server in `../.mcp.json` starts `npx` on your computer."
        far = "The `far` MCP server in `../../../.mcp.json` starts `npx` on your computer."
        for sentence in (near, far):
            self.assertIn(sentence, shown.stdout)
        self.assertIn("*Check:* In `../.mcp.json`, this server's `command` and `args` are what it runs. If they name a "
                      f"script, check that file too. {WITHOUT_ASKING}\n", shown.stdout)
        self.assertNotIn("git log", shown.stdout)
        report = json.loads(self.scan(folder, "--format", "json").stdout)
        explanations = {risk["entry"]: risk["explanation"] for risk in report["risks"]}
        self.assertEqual(sorted(explanations), ["mcp-1:mcpServers.near", "mcp-2:mcpServers.far"])
        self.assertIn(near, explanations["mcp-1:mcpServers.near"])
        self.assertIn(far, explanations["mcp-2:mcpServers.far"])
        self.assertEqual(report["inspection_gaps"], [])
        self.assertIn("Discovery also looks for `.mcp.json` in each folder above the current one, following its resolved "
                      "path. It found `../.mcp.json` (`mcp-1`) and `../../../.mcp.json` (`mcp-2`).", report["scope"])
        sarif = json.loads(self.scan(folder, "--format", "sarif").stdout)
        messages = {r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]: r["message"]["text"]
                    for r in sarif["runs"][0]["results"]}
        self.assertIn(near, messages["mcp-1:mcpServers.near"])
        self.assertIn(far, messages["mcp-2:mcpServers.far"])
        for output in (shown.stdout, json.dumps(report), json.dumps(sarif)):
            self.assertNotIn(str(self.root), output)
            self.assertNotIn("seed", output)

    # Why: #900
    def test_a_parent_server_finding_names_its_exact_package_in_markdown_and_json(self):
        folder = self.work()
        self.write(folder.parent, {"near": {"command": "npx", "args": ["-y", "@scope/server@1.2.0"]}})
        title = "The `near` MCP server in `../.mcp.json` starts `npx` on your computer."
        package = "Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`."
        risk, = json.loads(self.scan(folder, "--format", "json").stdout)["risks"]
        self.assertEqual(risk["entry"], "mcp-1:mcpServers.near")
        with self.subTest("JSON"):
            self.assertIn(f"{title} {package}", risk["explanation"])
        with self.subTest("Markdown"):
            markdown = self.scan(folder).stdout
            self.assertIn("[Start the program for `mcpServers.near`](#claude-code-finding-1)", section(markdown, "What Claude can do without asking you"))
            self.assertIn(f"### Claude Code finding 1\n\n**{title}** {package}", section(markdown, "Claude Code findings"))

    def test_the_current_folder_file_comes_first_and_each_parent_file_names_its_own_servers(self):
        folder = self.work("a")
        self.write(folder, {"here": STDIO})
        self.write(folder.parent, {"above": HTTP})
        shown = self.scan(folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        here = shown.stdout.split("**MCP file `.mcp.json` (`mcp-1`)**")[1].split("**MCP file")[0]
        above = shown.stdout.split("**MCP file `../.mcp.json` (`mcp-2`)**")[1].split("**")[0]
        self.assertIn("- MCP server `here`: stdio, starts `npx`", here)
        self.assertNotIn("above", here)
        self.assertIn("- MCP server `above`: http, address withheld", above)
        self.assertEqual(shown.stdout.count(WITHOUT_ASKING), 1)
        self.assertIn("In a git repository, `git log -p -- .mcp.json` shows who changed it.", shown.stdout)
        report = json.loads(self.scan(folder, "--format", "json").stdout)
        self.assertIn("Discovery also looks for `.mcp.json` in each folder above the current one, following its resolved "
                      "path. It found `.mcp.json` (`mcp-1`) and `../.mcp.json` (`mcp-2`).", report["scope"])
        remote, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.above"]
        self.assertEqual((remote["id"], remote["observations"][:2]),
                         ("mcp-2:mcpServers.above", ["transport: http", "address withheld"]))
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["mcp-1:mcpServers.here"])

    def test_deleting_the_parent_file_gives_the_report_of_a_project_without_one(self):
        folder = self.work("a")
        self.write(folder, {"here": STDIO})
        before = [self.scan(folder, *arguments).stdout for arguments in ((), ("--format", "json"))]
        self.write(folder.parent, {"above": STDIO})
        listed = self.scan(folder).stdout
        self.assertIn("The `above` MCP server in `../.mcp.json` starts `npx` on your computer.", listed)
        (folder.parent / ".mcp.json").unlink()
        after = [self.scan(folder, *arguments).stdout for arguments in ((), ("--format", "json"))]
        self.assertEqual(after, before)
        self.assertNotIn("../.mcp.json", after[0])

    def test_the_search_follows_the_resolved_path_of_a_symlinked_start_folder(self):
        real = self.work("real")
        self.write(real.parent, {"resolved": STDIO})
        link = self.root / "tree" / "link"
        self.write(link, {"lexical": STDIO})
        (link / "work").symlink_to(real, target_is_directory=True)
        shown = self.scan(link / "work")
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertIn("The `resolved` MCP server in `../.mcp.json` starts `npx` on your computer.", shown.stdout)
        self.assertNotIn("lexical", shown.stdout)

    def test_a_parent_file_alone_does_not_add_a_claude_code_report_to_a_plain_run(self):
        (self.root / "codex-user").mkdir()
        home = agent_home(self.root / "codex-user", codex='approval_policy = "on-request"\n')
        folder = self.root / "tree" / "plain"
        folder.mkdir(parents=True)
        self.write(folder.parent, {"above": STDIO})
        run = run_home(home, "--format", "json", cwd=folder)
        report = json.loads(run.stdout)
        self.assertEqual(report["harness"], "Codex")
        self.assertNotIn("above", run.stdout)

    def test_an_unreadable_parent_file_and_a_malformed_parent_server_are_named_by_relative_path(self):
        cases = (("not json", "{", "**Not checked: `../.mcp.json`.** stay-safe reads it only as a regular file",
                  "mcp-1: ../.mcp.json should be a regular file holding a JSON object of at most 1 MiB"),
                 ("no command", json.dumps({"mcpServers": {"files": {"args": ["seed"]}}}),
                  "**Not checked: an MCP server in `../.mcp.json`.** Server files should have its command written as text",
                  "mcp-1: Server files should have its command written as text"))
        for label, text, lead, gap in cases:
            with self.subTest(label):
                folder = self.work(label.replace(" ", "-"))
                (folder.parent / ".mcp.json").write_text(text, encoding="utf-8")
                shown = self.scan(folder)
                self.assertEqual((shown.returncode, shown.stderr), (2, closing_line(shown.stdout)))
                self.assertIn(lead, shown.stdout)
                self.assertIn("*File `../.mcp.json`*", shown.stdout)
                report = json.loads(self.scan(folder, "--format", "json").stdout)
                self.assertTrue([item for item in report["inspection_gaps"] if item.startswith(gap)],
                                report["inspection_gaps"])
                self.assertIn("Discovery also looks for `.mcp.json` in each folder above the current one, following "
                              "its resolved path. It found `../.mcp.json` (`mcp-1`).", report["scope"])
                self.assertNotIn("seed", shown.stdout)

    def test_user_bypass_with_the_skip_setting_qualifies_a_parent_server_too(self):
        user = self.root / "bypass-user"
        user.mkdir()
        home = agent_home(user, claude=json.dumps({"permissions": {"defaultMode": "bypassPermissions"},
                                                   "skipDangerousModePermissionPrompt": True}))
        folder = self.root / "tree" / "bypass" / "work"
        folder.mkdir(parents=True)
        self.write(folder.parent, {"files": STDIO})
        report = json.loads(self.scan(folder, "--format", "json", home=home).stdout)
        entry, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.files"]
        self.assertEqual(entry["observations"][2:], [BYPASS_OBSERVATION])
        explanation, = [risk["explanation"] for risk in report["risks"] if risk["entry"] == "mcp-1:mcpServers.files"]
        self.assertIn("The `files` MCP server in `../.mcp.json` starts `npx` on your computer.", explanation)
        self.assertIn(BYPASS_EXCEPTION, explanation)
        unasked = "The servers in `.mcp.json` can start without asking once you trust the folder."
        self.assertEqual([risk["entry"] for risk in report["risks"] if unasked in risk.get("project_reliance", "")],
                         ["settings-1:permissions.defaultMode"])

    def test_a_deleted_current_folder_is_named_under_not_checked(self):
        folder = self.root / "tree" / "gone"
        folder.mkdir(parents=True)
        script = ("import os, sys\nfrom stay_safe.cli import main\nos.chdir(sys.argv[1])\nos.rmdir(sys.argv[1])\n"
                  "sys.exit(main(['--agent', 'claude', '--format', 'json']))\n")
        run = subprocess.run([sys.executable, "-B", "-c", script, str(folder)], cwd=self.root, capture_output=True,
                             text=True, timeout=hang_guard(), env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()})
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("stay-safe couldn't find the current folder, so it didn't check the folders above it for a "
                      ".mcp.json.", json.loads(run.stdout)["inspection_gaps"])

    # Why: #937
    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "needs a POSIX user that file permissions apply to")
    def test_a_parent_folder_that_cannot_be_checked_is_named_under_not_checked(self):
        folder = self.work("private-locked-parent")
        locked = folder.parent
        self.addCleanup(locked.chmod, 0o700)
        script = """
import errno
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
from stay_safe.cli import main

folder, locked, cwd_lookup, *args = sys.argv[1:]
absolute = Path.absolute

def deny_cwd_lookup(path):
    if path == Path("."):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), folder)
    return absolute(path)

os.chdir(folder)
os.chmod(locked, 0)
try:
    lookup = patch.object(Path, "absolute", deny_cwd_lookup) if cwd_lookup == "denied" else nullcontext()
    with lookup:
        code = main(args)
finally:
    os.chmod(locked, 0o700)
sys.exit(code)
"""
        for cwd_lookup in ("native", "denied"):
            with self.subTest(cwd_lookup=cwd_lookup):
                shown, raw = [
                    subprocess.run([sys.executable, "-B", "-c", script, str(folder), str(locked), cwd_lookup,
                                    "--agent", "claude", *arguments],
                                   env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                        "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                                   cwd=self.root, capture_output=True, text=True, timeout=hang_guard())
                    for arguments in ((), ("--format", "json"))
                ]
                self.assertEqual((shown.returncode, shown.stderr), (2, closing_line(shown.stdout)))
                self.assertEqual(raw.returncode, 2, raw.stderr)
                not_checked = section(shown.stdout, "Claude Code not checked")
                gaps = json.loads(raw.stdout)["inspection_gaps"]
                self.assertIn(PARENT_UNCHECKED, not_checked)
                self.assertIn("stay-safe couldn't check whether ../.mcp.json exists. Claude Code can start the servers "
                              "in a .mcp.json in any folder above the current one.", gaps)
                if cwd_lookup == "denied":
                    higher = "stay-safe couldn't check the folders two or more levels up for a .mcp.json."
                    self.assertIn(higher, not_checked)
                    self.assertIn(higher, gaps)
                output = shown.stdout + shown.stderr + raw.stdout + raw.stderr
                self.assertNotIn(str(self.root), output)
                self.assertNotIn(locked.name, output)
