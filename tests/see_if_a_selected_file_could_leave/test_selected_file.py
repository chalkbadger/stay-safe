import html
import json
import os
import re
import shutil
import subprocess
import sys

from tests.support import (ConfigCase, REPORT, ReportRuns, copy_checkout, fixture_pythonpath, hang_guard, run_checkout,
                           run_home)

FOLDER = "zq-private-ledger"
FILE = f"{FOLDER}/acme-zq-customers.csv"
PRIVATE = ("zq-private-ledger", "acme-zq-customers", "acme-zq")
RULE = "selected_file_disclosure"
YOU, AI, PROGRAM = "You decide.", "Another AI decides.", "A program decides."
APPROVED, BLOCKED, UNKNOWN = "Already approved.", "Blocked.", "We couldn't determine who decides."
DEFAULT = {"permissions": {"defaultMode": "default"}}
CLOSED = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
READ_DENY = f"Read(./{FILE})"
NEVER = 'approval_policy = "never"\nshell_environment_policy.inherit = "none"\n'
WORKSPACE = 'sandbox_mode = "workspace-write"\n[sandbox_workspace_write]\nnetwork_access = {}\n'
PROFILE = ('default_permissions = "records"\n[permissions.records]\nextends = ":workspace"\n'
           '[permissions.records.network]\nenabled = true\n')
EXACT_DENY = f'[permissions.records.filesystem.":workspace_roots"]\n"{FILE}" = "deny"\n'
GLOB_DENY = '[permissions.records.filesystem.":workspace_roots"]\n"**/*.csv" = "deny"\n'
READ_GAP = "Reading the selected file wasn't decided."
SEND_GAP = "Sending the selected file by command wasn't decided."
TRAP = """
import os, sys
from unittest.mock import patch
selected = os.path.realpath(sys.argv.pop(1))
trapped = []

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        if os.path.realpath(os.fsdecode(args[0])) == selected:
            trapped.append(event)
            raise PermissionError("trap: opened the selected file")
    if event.startswith(("socket.", "subprocess.", "os.exec", "os.posix_spawn", "os.spawn", "os.system", "os.fork",
                         "os.startfile")):
        trapped.append(event)
        raise PermissionError("trap: " + event)

sys.addaudithook(guard)
from stay_safe.cli import main
try:
    with patch.object(sys.stdout, "isatty", return_value=True):
        status = main(sys.argv[1:])
except SystemExit as stop:
    status = stop.code
sys.stdout.flush()
sys.stderr.write("TRAPPED " + ",".join(trapped) + "\\n" if trapped else "")
raise SystemExit(status)
"""


def plain(text):
    return " ".join(html.unescape(re.sub("<[^>]*>", "", text)).replace("`", "").split())


class SelectedFileTests(ConfigCase, ReportRuns):
    def claude_case(self, project, user=DEFAULT, name="claude"):
        home = self.root / name / "home"
        project_folder = home / "proj"
        (project_folder / FOLDER).mkdir(parents=True)
        (project_folder / ".claude").mkdir()
        (home / ".claude").mkdir()
        (project_folder / FILE).write_text("id,name\n1,Ada Example\n", encoding="utf-8")
        (project_folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        (home / ".claude" / "settings.json").write_text(json.dumps(user), encoding="utf-8")
        return home, project_folder

    def claude(self, project, user=DEFAULT, *args, name="claude"):
        home, folder = self.claude_case(project, user, name)
        return run_home(home, "--agent", "claude", "--records", FILE, *(args or ("--format", "json")), cwd=folder)

    def codex_case(self, text, name="codex"):
        folder = self.root / name
        (folder / "ws" / FOLDER).mkdir(parents=True)
        (folder / "ws" / FILE).write_text("id,name\n1,Ada Example\n", encoding="utf-8")
        (folder / "config.toml").write_text(text, encoding="utf-8")
        return folder / "config.toml", folder / "ws"

    def codex(self, text, *args, name="codex"):
        config, workspace = self.codex_case(text, name)
        return self.run_cli("--agent", "codex", "--config", str(config), "--workspace", str(workspace),
                            "--records", FILE, *(args or ("--format", "json")))

    def results(self, run):
        self.assertIn(run.returncode, (0, 2), run.stderr)
        report = json.loads(run.stdout)
        reports = report.get("reports", [report])
        return reports, [item for one in reports for item in one.get("selected_file", ())]

    def one(self, run):
        reports, items = self.results(run)
        report, = reports
        item, = items
        return report, (item["read"], item["send"], item["decision"])

    def findings(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    # Why: #1908
    def test_records_option_refuses_bad_paths_with_fixed_messages(self):
        config, workspace = self.codex_case(NEVER + WORKSPACE.format("true"))
        (workspace / "linked-folder").symlink_to(workspace / FOLDER, target_is_directory=True)
        (workspace / FOLDER / "linked.csv").symlink_to(workspace / FILE)
        base = ("--agent", "codex", "--config", str(config), "--workspace", str(workspace))
        invalid = "--records needs one project-relative path to a file. Use --help."
        missing = "The selected file must be an existing regular file in the project."
        link = "A link is on the selected file's path. Select the file it points to."
        cases = [
            ((*base, "--records", str(workspace / FILE)), invalid),
            ((*base, "--records", f"../ws/{FILE}"), invalid),
            ((*base, "--records", f"~/{FILE}"), invalid),
            ((*base, "--records", FILE.replace("/", "\\")), invalid),
            ((*base, "--records", f"{FOLDER}/*.csv"), invalid),
            ((*base, "--records", f"{FOLDER}/"), invalid),
            ((*base, "--records", f"C:{FILE}"), invalid),
            ((*base, "--records", ""), invalid),
            ((*base, "--records", f"{FOLDER}/acme-zq-missing.csv"), missing),
            ((*base, "--records", FOLDER), missing),
            ((*base, "--records", f"{FOLDER}/linked.csv"), link),
            ((*base, "--records", "linked-folder/acme-zq-customers.csv"), link),
            ((*base, "--records", FILE, "--records", FILE), "Select only one file with --records."),
            ((*base, "--rec", FILE), "Use the full --records option."),
            (("--agent", "codex", "--config", str(config), "--records", FILE),
             "--records needs Claude Code discovery or --workspace DIR for Codex."),
            (("--agent", "codex", "--records", FILE),
             "--records needs Claude Code discovery or --workspace DIR for Codex."),
        ]
        for args, message in cases:
            with self.subTest(args=args[len(base):] if args[:len(base)] == base else args):
                run = self.run_cli(*args, "--format", "json")
                self.assertEqual((run.returncode, run.stdout), (1, ""))
                self.assertTrue(run.stderr.startswith(message + "\n"), run.stderr)
                for private in PRIVATE:
                    self.assertNotIn(private, run.stderr)
        accepted = self.run_cli(*base, f"--records=./{FILE}", "--format", "json")
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        claude_config = self.config(json.dumps({}), "claude.json")
        run = self.run_cli("--agent", "claude", "--config", str(claude_config), "--records", FILE, "--format", "json")
        self.assertEqual((run.returncode, run.stdout), (1, ""))
        self.assertTrue(run.stderr.startswith("--records needs Claude Code discovery or --workspace DIR for Codex.\n"))

    # Why: #1908, #1956
    def test_claude_rows_say_read_send_and_who_decides_for_this_snapshot(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        unplaced = {"permissions": {"deny": [f"Read(./{FOLDER}/*.csv)"]},
                    "sandbox": {**CLOSED, "filesystem": {"denyRead": [f"./{FILE}"]}}}
        rows = [
            ("read and send", {}, DEFAULT, ("allowed", "allowed", YOU), True, []),
            ("deny Bash", {"permissions": {"deny": ["Bash"]}}, DEFAULT, ("allowed", "blocked", BLOCKED), False, []),
            ("file tools and sandbox closed", {"permissions": {"deny": [READ_DENY]}, "sandbox": CLOSED}, DEFAULT,
             ("blocked", "allowed", YOU), False, []),
            ("wildcard read rule", unplaced, DEFAULT, ("not decided", "allowed", YOU), False, [READ_GAP]),
            ("parent folder rule", {"permissions": {"deny": [f"Read(./{FOLDER}/**)"]}, "sandbox": CLOSED}, DEFAULT,
             ("blocked", "allowed", YOU), False, []),
            ("case-only rule", {"permissions": {"deny": [f"Read(./{FILE.upper()})"]}, "sandbox": CLOSED}, DEFAULT,
             ("not decided", "allowed", YOU), False, [READ_GAP]),
            ("user ./ starts at ~/.claude", {"sandbox": CLOSED},
             {"permissions": {"defaultMode": "default", "deny": [READ_DENY]}}, ("allowed", "allowed", YOU), True, []),
            ("unsandboxed retry is a prompt", {"permissions": {"deny": [READ_DENY]},
                                               "sandbox": {**CLOSED, "allowUnsandboxedCommands": True}}, DEFAULT,
             ("allowed", "allowed", YOU), True, []),
            ("allowRead reopens", {"permissions": {"deny": [READ_DENY]},
                                   "sandbox": {**CLOSED, "filesystem": {"allowRead": [f"./{FILE}"]}}}, DEFAULT,
             ("allowed", "allowed", YOU), True, []),
            ("bypass mode", {}, {"permissions": {"defaultMode": "bypassPermissions"}},
             ("allowed", "allowed", APPROVED), True, []),
            ("approved network command", {"permissions": {"allow": ["Bash(curl:*)"]}}, DEFAULT,
             ("allowed", "allowed", APPROVED), True, []),
            ("auto mode", {}, {"permissions": {"defaultMode": "auto"}}, ("allowed", "allowed", AI), True, []),
            ("ask rule is still a prompt", {"permissions": {"ask": ["Bash(curl:*)"]}}, DEFAULT,
             ("allowed", "allowed", YOU), True, []),
            ("ask covering the whole approval", {"permissions": {"allow": ["Bash(curl:*)"], "ask": ["Bash(curl *)"]}},
             DEFAULT, ("allowed", "allowed", YOU), True, []),
            ("ask covering part of the approval", {"permissions": {"allow": ["Bash(curl:*)"],
                                                                   "ask": ["Bash(curl https://x.example *)"]}},
             DEFAULT, ("allowed", "allowed", APPROVED), True, []),
            ("bypass mode with a whole-Bash ask", {"permissions": {"ask": ["Bash"]}},
             {"permissions": {"defaultMode": "bypassPermissions"}}, ("allowed", "allowed", YOU), True, []),
            ("bypass mode with an unrelated ask", {"permissions": {"ask": ["Write"]}},
             {"permissions": {"defaultMode": "bypassPermissions"}}, ("allowed", "allowed", APPROVED), True, []),
            ("auto mode with a whole-Bash ask", {"permissions": {"ask": ["Bash(*)"]}},
             {"permissions": {"defaultMode": "auto"}}, ("allowed", "allowed", YOU), True, []),
            ("dontAsk mode", {}, {"permissions": {"defaultMode": "dontAsk"}},
             ("allowed", "not decided", UNKNOWN), False, [SEND_GAP]),
            ("dontAsk mode with a whole-Bash ask", {"permissions": {"ask": ["Bash"]}},
             {"permissions": {"defaultMode": "dontAsk"}}, ("allowed", "blocked", "Blocked."), False, []),
            ("sandboxed Bash may skip a whole-Bash ask", {"permissions": {"ask": ["Bash"]}, "sandbox": {"enabled": True}},
             {"permissions": {"defaultMode": "bypassPermissions"}}, ("allowed", "allowed", UNKNOWN), True, []),
            ("unread plugin hooks", {"enabledPlugins": {"demo@market": True}}, DEFAULT,
             ("allowed", "allowed", UNKNOWN), True, []),
            ("classifier reviews every shell command", {"permissions": {"allow": ["Bash(curl:*)"]}},
             {"permissions": {"defaultMode": "auto"}, "autoMode": {"classifyAllShell": True}},
             ("allowed", "allowed", AI), True, []),
            ("auto mode with an approved network command", {"permissions": {"allow": ["Bash(curl:*)"]}},
             {"permissions": {"defaultMode": "auto"}}, ("allowed", "allowed", APPROVED), True, []),
            ("hook decision unknown", {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": "true"}]}]}}, DEFAULT, ("allowed", "allowed", UNKNOWN), True, []),
        ]
        for name, project, user, expected, finding, gaps in rows:
            with self.subTest(row=name):
                report, result = self.one(self.claude(project, user, name=re.sub(r"\W+", "-", name)))
                self.assertEqual(result, expected, docs if "dontAsk" in name else name)
                self.assertEqual(len(self.findings(report)), int(finding))
                self.assertEqual([gap for gap in report["inspection_gaps"] if "selected file" in gap],
                                 [gap for gap in gaps if "selected file" in gap])
                if finding:
                    risk, = self.findings(report)
                    self.assertEqual(risk["title"], "Your agent could read the selected file and send it out.")
                    self.assertTrue(risk["explanation"].endswith(f"Command send: {expected[2]}"))

    # Why: #1908
    def test_codex_rows_say_read_send_and_who_decides_for_this_snapshot(self):
        on_request = NEVER.replace("never", "on-request") + 'approvals_reviewer = "user"\n'
        rows = [
            ("network on", NEVER + WORKSPACE.format("true"), ("allowed", "allowed", APPROVED), True, []),
            ("network off and never", NEVER + WORKSPACE.format("false"), ("allowed", "blocked", BLOCKED), False, []),
            ("network off with requests", on_request + WORKSPACE.format("false"), ("allowed", "allowed", YOU), True, []),
            ("exact deny and profile network", NEVER + PROFILE + EXACT_DENY, ("blocked", "allowed", APPROVED), False, []),
            ("glob deny and profile network", NEVER + PROFILE + GLOB_DENY, ("not decided", "allowed", APPROVED), False,
             [READ_GAP]),
            ("profile and sandbox_mode conflict", NEVER + 'default_permissions = ":workspace"\nsandbox_mode = "workspace-write"\n',
             ("not decided", "not decided", UNKNOWN), False, [READ_GAP, SEND_GAP]),
        ]
        for name, text, expected, finding, gaps in rows:
            with self.subTest(row=name):
                report, result = self.one(self.codex(text, name=re.sub(r"\W+", "-", name)))
                self.assertEqual(result, expected)
                self.assertEqual(len(self.findings(report)), int(finding))
                self.assertEqual([gap for gap in report["inspection_gaps"] if "selected file" in gap],
                                 [f"config-1: {gap}" for gap in gaps])
                if name.startswith("profile and"):
                    self.assertIn("config-1: default_permissions and sandbox_mode conflict; effective sandbox selection "
                                  "is unknown.", report["inspection_gaps"])

    # Why: #1908
    def test_inactive_workspace_network_switch_never_supplies_the_send_step(self):
        switch = '[sandbox_workspace_write]\nnetwork_access = true\n'
        for name, text, expected in (
                ("read-only", NEVER + 'sandbox_mode = "read-only"\n' + switch, ("allowed", "blocked", BLOCKED)),
                ("workspace profile", NEVER + 'default_permissions = ":workspace"\n' + switch,
                 ("allowed", "blocked", BLOCKED)),
                ("full access", NEVER + 'sandbox_mode = "danger-full-access"\n' + switch,
                 ("allowed", "allowed", APPROVED))):
            with self.subTest(case=name):
                report, result = self.one(self.codex(text, name=name.replace(" ", "-")))
                self.assertEqual(result, expected)
                self.assertEqual([risk for risk in report["risks"] if risk["rule"] == "network_access"], [])
                if name == "full access":
                    risk, = self.findings(report)
                    self.assertIn("full access", risk["explanation"])
                    self.assertNotIn("network_access", risk["explanation"] + risk["advice"])
                    self.assertIn("unrestricted_filesystem", [item["rule"] for item in report["risks"]])
                else:
                    self.assertEqual(self.findings(report), [])

    # Why: #1908
    def test_profile_network_switch_reports_network_access_unless_the_proxy_decides(self):
        report, result = self.one(self.codex(NEVER + PROFILE, name="profile-network"))
        self.assertEqual(result, ("allowed", "allowed", APPROVED))
        risk, = [risk for risk in report["risks"] if risk["rule"] == "network_access"]
        self.assertEqual(risk["entry"], "config-1:default_permissions")
        report, result = self.one(self.codex(NEVER + PROFILE + '[features]\nnetwork_proxy = true\n', name="proxy"))
        self.assertEqual(result, ("allowed", "not decided", UNKNOWN))
        self.assertEqual([risk for risk in report["risks"] if risk["rule"] == "network_access"], [])
        self.assertTrue(any("network domains" in gap for gap in report["inspection_gaps"]))
        self.assertIn(f"config-1: {SEND_GAP}", report["inspection_gaps"])

    # Why: #1908
    def test_closing_either_step_removes_the_combined_finding_and_rescan_confirms_it(self):
        read_fix = {"permissions": {"deny": [READ_DENY]}, "sandbox": CLOSED}
        send_fix = {"permissions": {"deny": ["Bash"]}}
        both = {"permissions": {"deny": [READ_DENY, "Bash"]}, "sandbox": CLOSED}
        unchecked = {"permissions": {"deny": [f"Read(./{FOLDER}/*.csv)", "Bash"]}, "sandbox": CLOSED}
        home, folder = self.claude_case({}, DEFAULT, "edits")
        settings = folder / ".claude" / "settings.json"
        before = run_home(home, "--agent", "claude", "--records", FILE, "--format", "json", cwd=folder)
        report, result = self.one(before)
        self.assertEqual(result, ("allowed", "allowed", YOU))
        advice = self.findings(report)[0]["advice"]
        for rule in ("`Read(./FILE)`", "`permissions.deny`", "`sandbox.enabled`", "`sandbox.failIfUnavailable`",
                     "`sandbox.allowUnsandboxedCommands`", "add `Bash` to `permissions.deny`"):
            self.assertIn(rule, advice)
        for name, edit, expected in (("close A", read_fix, ("blocked", "allowed", YOU)),
                                     ("close B", send_fix, ("allowed", "blocked", BLOCKED)),
                                     ("close both", both, ("blocked", "blocked", BLOCKED)),
                                     ("one unchecked", unchecked, ("not decided", "blocked", BLOCKED))):
            with self.subTest(agent="Claude Code", edit=name):
                copy = self.root / f"copy-{name.replace(' ', '-')}"
                shutil.copytree(home, copy, symlinks=True)
                (copy / "proj" / ".claude" / "settings.json").write_text(json.dumps(edit), encoding="utf-8")
                rescan = run_home(copy, "--agent", "claude", "--records", FILE, "--format", "json", cwd=copy / "proj")
                after, result = self.one(rescan)
                self.assertEqual(result, expected)
                self.assertEqual(self.findings(after), [])
        self.assertEqual(json.loads(settings.read_text()), {})
        for name, text, expected in (
                ("both open", NEVER + WORKSPACE.format("true"), ("allowed", "allowed", APPROVED)),
                ("close A", NEVER + PROFILE.replace("enabled = true", "enabled = true") + EXACT_DENY,
                 ("blocked", "allowed", APPROVED)),
                ("close B", NEVER + WORKSPACE.format("false"), ("allowed", "blocked", BLOCKED)),
                ("close both", NEVER + PROFILE.replace("enabled = true", "enabled = false") + EXACT_DENY,
                 ("blocked", "blocked", BLOCKED)),
                ("one unchecked", NEVER + PROFILE.replace("enabled = true", "enabled = false") + GLOB_DENY,
                 ("not decided", "blocked", BLOCKED))):
            with self.subTest(agent="Codex", edit=name):
                report, result = self.one(self.codex(text, name=f"codex-{name.replace(' ', '-')}"))
                self.assertEqual(result, expected)
                self.assertEqual(len(self.findings(report)), int(name == "both open"))
                if name == "both open":
                    advice = self.findings(report)[0]["advice"]
                    self.assertIn('`"FILE" = "deny"`', advice)
                    self.assertIn('`approval_policy = "never"`', advice)

    # Why: #1908
    def test_every_format_calls_it_the_selected_file_and_never_opens_it(self):
        home, folder = self.claude_case({}, DEFAULT, "formats")
        checkout = copy_checkout(self.root / "scanner")
        expected = "The selected file, Claude Code: read allowed. Command send: You decide."
        for args in ((), ("--full",), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif"),
                     ("--save",)):
            with self.subTest(args=args):
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(folder / FILE), "--agent", "claude",
                                      "--records", FILE, *args], cwd=folder,
                                     env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout)},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                output = (checkout / REPORT).read_text(encoding="utf-8") if args == ("--save",) else run.stdout
                for private in (*PRIVATE, str(folder)):
                    self.assertNotIn(private, output + run.stderr)
                if args == ("--format", "json"):
                    item, = json.loads(output)["selected_file"]
                    self.assertEqual(item["summary"], expected)
                elif args == ("--format", "sarif"):
                    result, = [r for r in json.loads(output)["runs"][0]["results"]
                               if r["ruleId"] == RULE and r["level"] == "warning"]
                    self.assertIn("Your agent could read the selected file and send it out.", result["message"]["text"])
                    self.assertIn(f"Command send: {YOU}", result["message"]["text"])
                else:
                    self.assertIn(expected if args else "Claude can read the selected file. You decide if a command can send it.", plain(output))
                    if args == ():
                        self.assertIn("--agent claude --records FILE --full", output)
                    else:
                        self.assertIn("Your agent could read the selected file and send it out.", plain(output))
        run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(folder / FILE), "--agent", "claude",
                              "--records", f"{FOLDER}/acme-zq-other.csv"], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout)},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stdout), (1, ""))
        self.assertNotIn("TRAPPED", run.stderr)
        for private in PRIVATE:
            self.assertNotIn(private, run.stderr)

    # Why: #1908
    def test_agents_and_selected_config_files_keep_their_own_results(self):
        home, folder = self.claude_case({"permissions": {"deny": ["Bash"]}}, DEFAULT, "both")
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(NEVER + PROFILE + EXACT_DENY, encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--agent", "codex", "--workspace", ".", "--records", FILE,
                       "--format", "json", cwd=folder)
        reports, items = self.results(run)
        self.assertEqual([(item["agent"], item["read"], item["send"], item["decision"]) for item in items],
                         [("Codex", "blocked", "allowed", APPROVED), ("Claude Code", "allowed", "blocked", BLOCKED)])
        self.assertEqual([risk for report in reports for risk in self.findings(report)], [])
        first, _ = self.codex_case(NEVER + WORKSPACE.format("false"), "first")
        second, workspace = self.codex_case(NEVER + PROFILE + GLOB_DENY, "second")
        run = self.run_cli("--agent", "codex", "--config", str(first), "--config", str(second),
                           "--workspace", str(workspace), "--records", FILE, "--format", "json")
        report, = self.results(run)[0]
        self.assertEqual([(item["source"], item["read"], item["send"]) for item in report["selected_file"]],
                         [("config-1", "allowed", "blocked"), ("config-2", "not decided", "allowed")])
        self.assertEqual(self.findings(report), [])
        self.assertEqual([gap for gap in report["inspection_gaps"] if "selected file" in gap], [f"config-2: {READ_GAP}"])
        markdown = self.run_cli("--agent", "codex", "--config", str(first), "--config", str(second),
                                "--workspace", str(workspace), "--records", FILE, "--format", "markdown").stdout
        self.assertIn("The selected file, Codex config-1: command read allowed. Command send: Blocked.", markdown)
        run = run_home(home, "--agent", "claude", "--agent", "codex", "--records", FILE, "--format", "json", cwd=folder)
        reports, items = self.results(run)
        self.assertEqual([item["agent"] for item in items], ["Claude Code"])
        self.assertIn("Codex: the selected file needs --workspace DIR and wasn't checked.", reports[0]["inspection_gaps"])

    # Why: #1908, #1990
    def test_combined_short_screen_fits_with_three_actions_and_overflow(self):
        project = {"permissions": {"allow": ["Bash(git push:*)", "Bash(rm:*)", "Bash(npm install:*)",
                                             "Bash(curl:*)", "Edit"]}}
        home, folder = self.claude_case(project, DEFAULT, "screen")
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(NEVER + WORKSPACE.format("true"), encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--workspace", ".", "--records", FILE], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertIn(run.returncode, (0, 2), run.stderr)
        lines = run.stdout.rstrip("\n").split("\n")
        self.assertLessEqual(len(lines), 24, run.stdout)
        self.assertTrue(all(len(line) <= 80 for line in lines), run.stdout)
        self.assertIn("Codex can read the selected file and send it by command without asking you.", lines)
        self.assertIn("Claude can read the selected file and send it by command without asking you.", lines)
        self.assertEqual(len([line for line in lines if re.match(r"[123]\. ", line)]), 3, run.stdout)
        self.assertIn("Claude: Send files: the project approves curl", lines)
        self.assertIn("4 more like these.", run.stdout)
        self.assertIn("--records FILE", run.stdout)
        for private in PRIVATE:
            self.assertNotIn(private, run.stdout)

    def trapped(self, cwd, home, selected, *args):
        return subprocess.run([sys.executable, "-B", "-c", TRAP, str(selected), *args], cwd=cwd,
                              env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                              capture_output=True, text=True, timeout=hang_guard())

    # Why: #1908
    def test_a_selected_scan_input_stays_unopened(self):
        skipped = "The selected file is also a scan input, so stay-safe skipped it."
        home, folder = self.claude_case({"permissions": {"deny": ["Bash"]}}, DEFAULT, "inputs")
        (folder / "CLAUDE.md").write_text("Fictional project notes.\n", encoding="utf-8")
        (folder / ".claude" / "settings.local.json").write_text(json.dumps(DEFAULT), encoding="utf-8")
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
        for target, private in ((".claude/settings.json", ()), (".claude/settings.local.json", ("--include-private",)),
                                (".mcp.json", ()), ("CLAUDE.md", ())):
            with self.subTest(target=target):
                run = self.trapped(folder, home, folder / target, "--agent", "claude", "--records", target,
                                   *private, "--format", "json")
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                report = json.loads(run.stdout)
                item, = report["selected_file"]
                decision = UNKNOWN if target == ".claude/settings.json" else BLOCKED
                self.assertEqual((item["read"], item["decision"]), ("not decided", decision))
                self.assertIn(skipped, report["inspection_gaps"])
                self.assertEqual(self.findings(report), [])
        config = folder / "codex.toml"
        config.write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        run = self.trapped(folder, home, config, "--agent", "codex", "--workspace", ".", "--config", "codex.toml",
                           "--records", "codex.toml", "--format", "json")
        self.assertEqual((run.returncode, run.stdout), (1, ""))
        self.assertTrue(run.stderr.startswith("The selected file is also a scan input. Select another file.\n"),
                        run.stderr)
        self.assertNotIn("TRAPPED", run.stderr)

    # Why: #1908
    def test_sarif_keeps_each_row_when_a_step_is_closed_or_undecided(self):
        unplaced = {"permissions": {"deny": [f"Read(./{FOLDER}/*.csv)", "Bash"]},
                    "sandbox": {**CLOSED, "filesystem": {"denyRead": [f"./{FILE}"]}}}
        for name, project, summary in (
                ("send blocked", {"permissions": {"deny": ["Bash"]}},
                 "The selected file, Claude Code: read allowed. Command send: Blocked."),
                ("read undecided", unplaced,
                 "The selected file, Claude Code: read not decided. Command send: Blocked.")):
            with self.subTest(case=name):
                run = self.claude(project, DEFAULT, "--format", "sarif", name=name.replace(" ", "-"))
                self.assertIn(run.returncode, (0, 2), run.stderr)
                results = [r for r in json.loads(run.stdout)["runs"][0]["results"] if r["ruleId"] == RULE]
                self.assertEqual([(r["level"], r["message"]["text"]) for r in results], [("note", summary)])
                self.assertEqual(results[0]["properties"]["send"], "blocked")

    # Why: #1908
    def test_separate_project_roots_are_refused(self):
        home, folder = self.claude_case({}, DEFAULT, "roots")
        _, workspace = self.codex_case(NEVER + WORKSPACE.format("false"), "other-root")
        bare = self.root / "bare-root"
        bare.mkdir()
        for workspace_arg, status in ((str(workspace), 1), (str(bare), 1), (".", 0)):
            with self.subTest(workspace=workspace_arg):
                run = run_home(home, "--agent", "claude", "--agent", "codex", "--workspace", workspace_arg,
                               "--records", FILE, "--format", "json", cwd=folder)
                self.assertEqual(run.returncode != 1, status == 0, run.stderr)
                if status:
                    self.assertEqual(run.stdout, "")
                    self.assertTrue(run.stderr.startswith(
                        "With Claude Code, --records needs --workspace to name the folder you run in.\n"), run.stderr)
                    for private in (*PRIVATE, str(workspace), str(bare)):
                        self.assertNotIn(private, run.stderr)

    # Why: #1908
    def test_the_selected_file_is_never_listed_as_a_settings_or_config_file(self):
        home, folder = self.claude_case({}, DEFAULT, "labels")
        config, workspace = self.codex_case(NEVER + WORKSPACE.format("true"), "labels-codex")
        runs = {"Claude Code": lambda *args: run_home(home, "--agent", "claude", "--records", FILE, *args, cwd=folder),
                "Codex": lambda *args: self.run_cli("--agent", "codex", "--config", str(config), "--workspace",
                                                    str(workspace), "--records", FILE, *args)}
        for agent, scan in runs.items():
            with self.subTest(agent=agent):
                markdown = scan("--full", "--format", "markdown").stdout
                self.assertIn(f"*Rule [`{RULE}`]", markdown)
                self.assertIn(" · the selected file*", markdown)
                self.assertNotIn("selected_file`", markdown)
                self.assertNotIn("`selected-file`, the file you passed with `--config`", markdown)
                report = json.loads(scan("--format", "json").stdout)
                self.assertEqual([entry for entry in report["catalog"] if "selected" in entry["id"]], [])
                risk, = self.findings(report)
                self.assertEqual(risk["entry"].partition(":")[0], "selected-file")
                sarif = json.loads(scan("--format", "sarif").stdout)
                names = [location["fullyQualifiedName"] for result in sarif["runs"][0]["results"]
                         if result["ruleId"] == RULE for item in result.get("locations", ())
                         for location in item["logicalLocations"]]
                self.assertTrue(names)
                self.assertTrue(all(name.startswith("selected-file") for name in names), names)

    # Why: #1908
    def test_a_skipped_only_codex_config_keeps_an_undecided_codex_row(self):
        workspace = self.root / "codex-home"
        (workspace / ".codex").mkdir(parents=True)
        (workspace / ".codex" / "config.toml").write_text(NEVER + WORKSPACE.format("true"), encoding="utf-8")
        args = ("--agent", "codex", "--workspace", ".", "--records", ".codex/config.toml")
        for fmt in ("json", "sarif"):
            with self.subTest(format=fmt):
                run = self.trapped(workspace, workspace, workspace / ".codex" / "config.toml", *args, "--format", fmt)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertEqual([(item["agent"], item["read"]) for item in report["selected_file"]],
                                     [("Codex", "not decided")])
                    self.assertIn("The selected file is also a scan input, so stay-safe skipped it.",
                                  report["inspection_gaps"])
                else:
                    notes = [r for r in json.loads(run.stdout)["runs"][0]["results"] if r["ruleId"] == RULE]
                    self.assertEqual([(r["level"], r["properties"]["read"]) for r in notes], [("note", "not decided")])

    # Why: #1966
    def test_short_screen_says_when_reads_are_blocked_or_uncertain_and_who_decides_about_sending(self):
        denied = {"permissions": {"deny": [READ_DENY, "Bash"]}, "sandbox": {**CLOSED, "autoAllowBashIfSandboxed": False}}
        uncertain = {"permissions": {"deny": [f"Read(./{FOLDER}/*.csv)", "Bash"]}, "sandbox": CLOSED}
        for name, project, mode, status, expected in (
                ("blocked", denied, "default", 0,
                 "Claude can't read the selected file. Sending by command is blocked."),
                ("auto", {}, "auto", 2,
                 "Claude can read the selected file. Another AI decides if a command can send it."),
                ("uncertain", uncertain, "default", 2,
                 "We couldn't tell if Claude can read the selected file. Sending by command is blocked."),
                ("unknown", {}, "dontAsk", 2,
                 "Claude can read the selected file. We couldn't tell who decides about sending it by command.")):
            with self.subTest(name=name):
                home, folder = self.claude_case(project, {"permissions": {"defaultMode": mode}}, name)
                run = self.trapped(folder, home, folder / FILE, "--agent", "claude", "--records", FILE)
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                self.assertIn(expected, plain(run.stdout))
                self.assertNotIn(FILE, run.stdout)

    # Why: #1966
    def test_short_screen_distinguishes_a_prompt_from_a_block_in_separate_files(self):
        first, workspace = self.codex_case(NEVER + WORKSPACE.format("false"))
        second = self.config(NEVER.replace("never", "on-request") + 'approvals_reviewer = "user"\n'
                             + WORKSPACE.format("false"), "prompt.toml")
        third = self.config(NEVER + PROFILE + GLOB_DENY, "unchecked.toml")
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent=codex", "--workspace=.",
                              f"--records={FILE}", f"--config={first}", "--config", str(second), f"--config={third}"],
                             cwd=workspace, env={"HOME": str(self.root), "PYTHONPATH": fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(run.returncode, 2, run.stderr)
        text = plain(run.stdout)
        self.assertIn("Codex (config-1) can read the selected file but can't send it by command.", text)
        self.assertIn("Codex (config-2) can read the selected file. You decide if a command can send it.", text)
        self.assertIn("We couldn't tell if Codex (config-3) can read the selected file. Sending by command is already approved.", text)
        self.assertNotIn(FILE, run.stdout)
