import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from tests.support import (ConfigCase, REPORT, ReportRuns, copy_checkout, fixture_pythonpath, hang_guard, run_home)

TRADING, CLIENTS, OLD, PROJECT = "zq-trading", "zq-clients", "zq-trading-old", "zq-interview"
PRIVATE = (TRADING, CLIENTS, OLD, "zq-wallet", "zq-records", "Ada Example")
RULE = "other_project_reads"
TITLE = "Code you run in this project could read your other projects."
OPEN, SHUT = ("allowed", "allowed"), ("blocked", "blocked")
UND = "not decided"
DEFAULT = {"permissions": {"defaultMode": "default"}}
CLOSED = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
DENY_TRADING = "Read(//<zq-trading>/**)"
DENY_CLIENTS = "Read(//<zq-clients>/**)"
NEVER = 'approval_policy = "never"\n'
CLAUDE_BOTH = ("To block both routes, add `Read(//FOLDER/**)` to `permissions.deny`, with FOLDER the other project's "
               "absolute path, and set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
               "`sandbox.allowUnsandboxedCommands` to `false`.")
CLAUDE_FILES = ("To block file tools, add `Read(//FOLDER/**)` to `permissions.deny`, with FOLDER the other project's "
                "absolute path.")
CLAUDE_COMMANDS = ("To block commands, add `//FOLDER` to `sandbox.filesystem.denyRead`, with FOLDER the other "
                   "project's absolute path, and set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
                   "`sandbox.allowUnsandboxedCommands` to `false`.")
CODEX_ADVICE = "Run this project where commands can't read your other projects, such as under a separate account."
TRAP = """
import os, sys
from unittest.mock import patch
folders = [os.path.realpath(path) for path in sys.argv.pop(1).split(os.pathsep)]
trapped = []

def inside(value):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return False
    path = os.path.realpath(os.fsdecode(value))
    names = os.fsdecode(value).replace("\\\\", "/").split("/")
    return any(path == folder or path.startswith(folder + os.sep) or os.path.basename(folder) in names
               for folder in folders)

def guard(event, args):
    if event in ("open", "os.listdir", "os.scandir", "glob.glob", "os.chdir") and args and inside(args[0]):
        trapped.append(event)
        raise PermissionError("trap: " + event)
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


def gap(number, route):
    return f"Reading other project {number} {'by command' if route == 'c' else 'with file tools'} wasn't decided."


class OtherProjectTests(ConfigCase, ReportRuns):
    def layout(self, name):
        home = Path(os.path.realpath(self.root)) / name / "home"
        work = home / "work"
        interview = work / PROJECT
        (interview / ".claude").mkdir(parents=True)
        (home / ".claude").mkdir()
        for folder in (TRADING, CLIENTS, OLD, "zq-unrelated"):
            (work / folder).mkdir()
        (work / TRADING / "zq-wallet-marker.txt").write_text("INERT DUMMY WALLET MARKER\n", encoding="utf-8")
        (work / CLIENTS / "zq-records.csv").write_text("id,name\n1,Ada Example\n", encoding="utf-8")
        (work / "zq-linked").symlink_to(work / "zq-unrelated", target_is_directory=True)
        (work / "zq-file").write_text("", encoding="utf-8")
        return home, interview

    def fill(self, home, value):
        text = json.dumps(value) if not isinstance(value, str) else value
        for name in (TRADING, CLIENTS, OLD):
            text = text.replace(f"<{name}>", str(home / "work" / name).lstrip("/"))
        return text.replace("<work>", str(home / "work").lstrip("/"))

    def settings(self, home, interview, project, user=DEFAULT):
        project_text = project if isinstance(project, str) else self.fill(home, project)
        (interview / ".claude" / "settings.json").write_text(project_text, encoding="utf-8")
        (home / ".claude" / "settings.json").write_text(self.fill(home, user), encoding="utf-8")

    def claude(self, project, user=DEFAULT, selected=(TRADING, CLIENTS), name="claude", args=("--format", "json")):
        home, interview = self.layout(name)
        self.settings(home, interview, project, user)
        return self.scan_claude(home, interview, selected, args)

    def scan_claude(self, home, interview, selected=(TRADING, CLIENTS), args=("--format", "json")):
        others = [part for folder in selected for part in ("--other-project", f"../{folder}")]
        return run_home(home, "--agent", "claude", *others, *args, cwd=interview)

    def codex(self, text, selected=(TRADING, CLIENTS), name="codex", args=("--format", "json")):
        home, interview = self.layout(name)
        config = home / "config.toml"
        config.write_text(self.fill(home, text), encoding="utf-8")
        others = [part for folder in selected for part in ("--other-project", f"../{folder}")]
        return self.run_cli("--agent", "codex", "--config", str(config), "--workspace", str(interview), *others,
                            *args, env={"HOME": str(home)})

    def results(self, run):
        self.assertIn(run.returncode, (0, 2), run.stderr)
        report = json.loads(run.stdout)
        reports = report.get("reports", [report])
        return reports, [item for one in reports for item in one.get("other_projects", ())]

    def claude_rows(self, run):
        reports, items = self.results(run)
        report, = reports
        self.assertEqual([item["project"] for item in items], list(range(1, len(items) + 1)))
        return report, [(item["commands"], item["file_tools"]) for item in items]

    def findings(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def own_gaps(self, report):
        return [item for item in report["inspection_gaps"] if "other project" in item]

    # Why: #1909
    def test_other_project_option_refuses_bad_folders_with_fixed_messages(self):
        home, interview = self.layout("errors")
        self.settings(home, interview, {})
        invalid = "--other-project needs one folder beside the project, as ../NAME. Use --help."
        missing = "Each other project must be an existing folder beside the project."
        link = "A selected other project is a link. Select the folder it points to."
        needs = "--other-project needs Claude Code discovery or --workspace DIR for Codex."
        cases = [(value, invalid) for value in (
            TRADING, f"../{TRADING}/", f"../{TRADING}/sub", str(home / "work" / TRADING), f"~/work/{TRADING}",
            "../zq-*", "../.", "../..", "..", "../", f" ../{TRADING}", f"..\\{TRADING}", "../C:zq", f"../{PROJECT}")]
        cases += [("../zq-missing", missing), ("../zq-file", missing), ("../zq-linked", link)]
        for value, message in cases:
            with self.subTest(value=value):
                run = run_home(home, "--agent", "claude", "--other-project", value, "--format", "json", cwd=interview)
                self.assertEqual((run.returncode, run.stdout), (1, ""))
                self.assertTrue(run.stderr.startswith(message + "\n"), run.stderr)
                for private in (TRADING, "zq-missing", "zq-file", "zq-linked", "zq-unrelated", PROJECT):
                    self.assertNotIn(private, run.stderr)
        config = home / "config.toml"
        config.write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        for args, message in (
                (("--other-project", f"../{TRADING}", f"--other-project=../{TRADING}"), "Select each other project once."),
                (("--other-proj", f"../{TRADING}"), "Use the full --other-project option."),
                (("--other-project", f"../{TRADING}", "--other-proj", f"../{CLIENTS}"),
                 "Use the full --other-project option."),
                (("--agent", "codex", "--config", str(config), "--other-project", f"../{TRADING}"), needs),
                (("--agent", "codex", "--other-project", f"../{TRADING}"), needs)):
            with self.subTest(args=args):
                full = args if args[0] == "--agent" else ("--agent", "claude", *args)
                run = run_home(home, *full, "--format", "json", cwd=interview)
                self.assertEqual((run.returncode, run.stdout), (1, ""))
                self.assertTrue(run.stderr.startswith(message + "\n"), run.stderr)
                self.assertNotIn(TRADING, run.stderr)
        accepted = run_home(home, "--agent", "claude", f"--other-project=../{TRADING}", "--format", "json",
                            cwd=interview)
        self.assertIn(accepted.returncode, (0, 2), accepted.stderr)
        self.assertEqual(len(json.loads(accepted.stdout)["other_projects"]), 1)
        beside_workspace = self.run_cli("--agent", "codex", "--config", str(config), "--workspace", str(interview),
                                        "--other-project", f"../{TRADING}", "--format", "json")
        self.assertIn(beside_workspace.returncode, (0, 2), beside_workspace.stderr)

    # Why: #1909
    def test_claude_reports_command_and_file_tool_reads_for_each_selected_project(self):
        both = {"permissions": {"deny": [DENY_TRADING, DENY_CLIENTS]}, "sandbox": CLOSED}
        rows = [
            ("broad reads", {}, DEFAULT, (TRADING, CLIENTS), [OPEN, OPEN], []),
            ("trading only", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED}, DEFAULT, (TRADING, CLIENTS),
             [SHUT, OPEN], []),
            ("clients only", {"permissions": {"deny": [DENY_CLIENTS]}, "sandbox": CLOSED}, DEFAULT, (TRADING, CLIENTS),
             [OPEN, SHUT], []),
            ("both", both, DEFAULT, (TRADING, CLIENTS), [SHUT, SHUT], []),
            ("file tools only", {"permissions": {"deny": [DENY_TRADING, DENY_CLIENTS]}}, DEFAULT, (TRADING, CLIENTS),
             [("allowed", "blocked"), ("allowed", "blocked")], []),
            ("commands only", {"sandbox": {**CLOSED, "filesystem": {"denyRead": ["//<zq-trading>", "/<zq-clients>/"]}}},
             DEFAULT, (TRADING, CLIENTS), [("blocked", "allowed"), ("blocked", "allowed")], []),
            ("ask rule is a prompt", {"permissions": {"ask": [DENY_TRADING]}, "sandbox": CLOSED}, DEFAULT, (TRADING,),
             [OPEN], []),
            ("additional directory is a prompt", {"permissions": {"additionalDirectories": ["../" + TRADING]}}, DEFAULT,
             (TRADING,), [OPEN], []),
            ("outside-folder switch not counted", {"permissions": {"blockReadsOutsideWorkingDirectories": True}},
             DEFAULT, (TRADING, CLIENTS), [("allowed", UND), ("allowed", UND)], [gap(1, "f"), gap(2, "f")]),
            ("outside-folder switch with the sandbox on", {"permissions": {
                "blockReadsOutsideWorkingDirectories": True}, "sandbox": CLOSED}, {"permissions": {
                    "defaultMode": "default", "blockReadsOutsideWorkingDirectories": False}}, (TRADING,), [(UND, UND)],
             [gap(1, "c"), gap(1, "f")]),
            ("rule for one file inside", {"permissions": {"deny": ["Read(//<zq-trading>/zq-wallet-marker.txt)"]},
                                          "sandbox": CLOSED}, DEFAULT, (TRADING, CLIENTS), [(UND, UND), OPEN],
             [gap(1, "c"), gap(1, "f")]),
            ("one-file rule without sandbox keeps commands", {"permissions": {"deny": [
                "Read(//<zq-trading>/zq-wallet-marker.txt)"]}}, DEFAULT, (TRADING,), [("allowed", UND)], [gap(1, "f")]),
            ("folder without /**", {"permissions": {"deny": ["Read(//<zq-trading>)"]}, "sandbox": CLOSED}, DEFAULT,
             (TRADING,), [(UND, UND)], [gap(1, "c"), gap(1, "f")]),
            ("wildcard rule", {"permissions": {"deny": ["Read(//<work>/*/**)"]}, "sandbox": CLOSED}, DEFAULT,
             (TRADING,), [(UND, UND)], [gap(1, "c"), gap(1, "f")]),
            ("ancestor rule", {"permissions": {"deny": ["Read(//<work>/**)"]}, "sandbox": CLOSED}, DEFAULT,
             (TRADING, CLIENTS), [SHUT, SHUT], []),
            ("home spellings", {"permissions": {"deny": [f"Read(~/work/{TRADING}/**)"]},
                                "sandbox": {**CLOSED, "filesystem": {"denyRead": [f"~/work/{CLIENTS}"]}}}, DEFAULT,
             (TRADING, CLIENTS), [SHUT, ("blocked", "allowed")], []),
            ("lookalike prefix, rule for the shorter name", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED},
             DEFAULT, (TRADING, OLD), [SHUT, OPEN], []),
            ("lookalike prefix, rule for the longer name", {"permissions": {"deny": ["Read(//<zq-trading-old>/**)"]},
                                                            "sandbox": CLOSED}, DEFAULT, (TRADING, OLD), [OPEN, SHUT], []),
            ("project-root slash is not the sibling", {"permissions": {"deny": [f"Read(/{TRADING}/**)"]},
                                                       "sandbox": CLOSED}, DEFAULT, (TRADING,), [OPEN], []),
            ("user ./ starts at ~/.claude", {"sandbox": CLOSED},
             {"permissions": {"defaultMode": "default", "deny": [f"Read(./{TRADING}/**)"]}}, (TRADING,), [OPEN], []),
            ("unsandboxed retry is a prompt", {"permissions": {"deny": [DENY_TRADING]},
                                               "sandbox": {**CLOSED, "allowUnsandboxedCommands": True}}, DEFAULT,
             (TRADING,), [("allowed", "blocked")], []),
            ("allowRead on the deny's own path is not decided", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": {
                **CLOSED, "filesystem": {"allowRead": ["//<zq-trading>"]}}}, DEFAULT, (TRADING,),
             [(UND, "blocked")], [gap(1, "c")]),
            ("narrower allowRead under an ancestor deny reopens", {"permissions": {"deny": ["Read(//<work>/**)"]},
                                                                  "sandbox": {**CLOSED, "filesystem": {
                                                                      "allowRead": ["//<zq-trading>"]}}},
             DEFAULT, (TRADING, CLIENTS), [("allowed", "blocked"), SHUT], []),
            ("wider allowRead keeps a narrower deny", {"sandbox": {**CLOSED, "filesystem": {
                "denyRead": ["//<zq-trading>"], "allowRead": ["//<work>"]}}}, DEFAULT, (TRADING, CLIENTS),
             [("blocked", "allowed"), OPEN], []),
            ("project filesystem.disabled is ignored", {"sandbox": {**CLOSED, "filesystem": {
                "denyRead": ["//<zq-trading>"], "disabled": True}}}, DEFAULT, (TRADING,), [("blocked", "allowed")],
             []),
            ("user filesystem.disabled opens commands", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED},
             {"permissions": {"defaultMode": "default"}, "sandbox": {"filesystem": {"disabled": True}}}, (TRADING,),
             [("allowed", "blocked")], []),
            ("narrower allowRead inside a covered folder", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": {
                **CLOSED, "filesystem": {"allowRead": ["//<zq-trading>/zq-public"]}}}, DEFAULT, (TRADING,),
             [("allowed", "blocked")], []),
            ("write limit is not a read block", {"sandbox": {**CLOSED, "filesystem": {"denyWrite": ["//<zq-trading>"]}}},
             DEFAULT, (TRADING,), [OPEN], []),
            ("whole Bash deny", {"permissions": {"deny": ["Bash"]}}, DEFAULT, (TRADING,), [("blocked", "allowed")], []),
            ("dontAsk mode", {}, {"permissions": {"defaultMode": "dontAsk"}}, (TRADING,), [SHUT], []),
            ("plan mode", {}, {"permissions": {"defaultMode": "plan"}}, (TRADING,), [(UND, UND)],
             [gap(1, "c"), gap(1, "f")]),
            ("unknown mode", {}, {"permissions": {"defaultMode": "zq-unknown"}}, (TRADING,), [(UND, UND)],
             [gap(1, "c"), gap(1, "f")]),
            ("unreadable settings", "{not json", DEFAULT, (TRADING, CLIENTS), [(UND, UND), (UND, UND)],
             [gap(1, "c"), gap(1, "f"), gap(2, "c"), gap(2, "f")]),
        ]
        for name, project, user, selected, expected, gaps in rows:
            with self.subTest(row=name):
                report, result = self.claude_rows(self.claude(project, user, selected, re.sub(r"\W+", "-", name)))
                self.assertEqual(result, expected)
                self.assertEqual(self.own_gaps(report), gaps)
                self.assertEqual(len(self.findings(report)), int("allowed" in str(expected)))

    # Why: #1909
    def test_finding_names_each_open_route_its_setting_and_only_the_advice_still_needed(self):
        rows = [
            ("broad", {}, (TRADING, CLIENTS),
             "Commands can read other projects 1 and 2 with your account's access: `sandbox.enabled` isn't `true`. "
             "File tools can read other projects 1 and 2: no `permissions.deny` rule covers them.", CLAUDE_BOTH),
            ("one closed", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED}, (TRADING, CLIENTS),
             "Commands can read other project 2 with your account's access: `sandbox.filesystem.denyRead` doesn't "
             "cover it. File tools can read other project 2: no `permissions.deny` rule covers it.", CLAUDE_BOTH),
            ("file tools open", {"sandbox": {**CLOSED, "filesystem": {"denyRead": ["//<zq-trading>"]}}}, (TRADING,),
             "File tools can read other project 1: no `permissions.deny` rule covers it.", CLAUDE_FILES),
            ("commands open", {"permissions": {"deny": [DENY_TRADING]}, "sandbox": {
                **CLOSED, "allowUnsandboxedCommands": True}}, (TRADING,),
             "Commands can read other project 1 with your account's access: `sandbox.allowUnsandboxedCommands` "
             "isn't `false`.", CLAUDE_COMMANDS),
        ]
        for name, project, selected, explanation, advice in rows:
            with self.subTest(row=name):
                report, _ = self.claude_rows(self.claude(project, DEFAULT, selected, name.replace(" ", "-")))
                risk, = self.findings(report)
                self.assertEqual((risk["title"], risk["explanation"], risk["advice"]), (TITLE, explanation, advice))
        report, = self.results(self.codex(NEVER + 'sandbox_mode = "workspace-write"\n'))[0]
        risk, = self.findings(report)
        self.assertEqual((risk["title"], risk["explanation"], risk["advice"]), (
            TITLE, "Commands can read other projects 1 and 2 with your account's access: `sandbox_mode` lets them read "
                   "outside this project.", CODEX_ADVICE))
        report, = self.results(self.codex(NEVER + 'default_permissions = ":workspace"\n', name="profile"))[0]
        risk, = self.findings(report)
        self.assertIn("`default_permissions` lets them read outside this project.", risk["explanation"])

    # Why: #1909
    def test_codex_reports_command_reads_and_never_a_folder_block(self):
        profile = 'default_permissions = "p"\n[permissions.p]\nextends = ":workspace"\n[permissions.p.filesystem]\n'
        rows = [
            ("read-only", NEVER + 'sandbox_mode = "read-only"\n', ["allowed", "allowed"], []),
            ("workspace-write", NEVER + 'sandbox_mode = "workspace-write"\n', ["allowed", "allowed"], []),
            ("full access", NEVER + 'sandbox_mode = "danger-full-access"\n', ["allowed", "allowed"], []),
            ("profile with no entries", NEVER + 'default_permissions = ":workspace"\n', ["allowed", "allowed"], []),
            ("absolute deny on one project", NEVER + profile + '"/<zq-trading>" = "deny"\n', [UND, "allowed"],
             [gap(1, "c")]),
            ("deny on a lookalike", NEVER + profile + '"/<zq-trading-old>" = "deny"\n', ["allowed", "allowed"], []),
            ("home deny on the parent", NEVER + profile + '"~/work" = "none"\n', [UND, UND], [gap(1, "c"), gap(2, "c")]),
            ("wildcard deny", NEVER + profile + '"/**/*.csv" = "deny"\n', [UND, UND], [gap(1, "c"), gap(2, "c")]),
            ("profile and sandbox_mode conflict", NEVER + 'default_permissions = ":workspace"\n'
                                                          'sandbox_mode = "workspace-write"\n', [UND, UND],
             [gap(1, "c"), gap(2, "c")]),
        ]
        for name, text, expected, gaps in rows:
            with self.subTest(row=name):
                reports, items = self.results(self.codex(text, name=re.sub(r"\W+", "-", name)))
                report, = reports
                self.assertEqual([item["commands"] for item in items], expected)
                self.assertTrue(all("file_tools" not in item for item in items))
                self.assertEqual(self.own_gaps(report), [f"config-1: {text}" for text in gaps])
                self.assertEqual(len(self.findings(report)), int("allowed" in expected))
                if name.startswith("profile and"):
                    self.assertIn("config-1: default_permissions and sandbox_mode conflict; effective sandbox selection "
                                  "is unknown.", report["inspection_gaps"])

    # Why: #1909
    def test_applying_the_advice_one_project_and_route_at_a_time_changes_only_that_target(self):
        home, interview = self.layout("advice")
        self.settings(home, interview, {})
        before, rows = self.claude_rows(self.scan_claude(home, interview))
        self.assertEqual(rows, [OPEN, OPEN])
        rule = re.search(r"`(Read\(//FOLDER/\*\*\))`", self.findings(before)[0]["advice"])[1]
        switches = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}

        def rescan(name, settings):
            copy = Path(os.path.realpath(self.root)) / "copies" / name
            shutil.copytree(home, copy, symlinks=True)
            (copy / "work" / PROJECT / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
            return self.claude_rows(self.scan_claude(copy, copy / "work" / PROJECT))

        def folder_rule(name, copy_name):
            return rule.replace("FOLDER", str(Path(os.path.realpath(self.root)) / "copies" / copy_name / "work" / name).lstrip("/"))

        for order in ((TRADING, CLIENTS), (CLIENTS, TRADING)):
            first, second = order
            label = "-".join(order)
            report, rows = rescan(f"{label}-1", {"permissions": {"deny": [folder_rule(first, f"{label}-1")]},
                                                  "sandbox": switches})
            with self.subTest(order=order, step="first project"):
                self.assertEqual(rows, [SHUT, OPEN] if first == TRADING else [OPEN, SHUT])
                risk, = self.findings(report)
                other = 2 if first == TRADING else 1
                self.assertIn(f"Commands can read other project {other} ", risk["explanation"])
                self.assertNotIn(f"project {3 - other}", risk["explanation"])
                self.assertEqual(risk["advice"], CLAUDE_BOTH)
            report, rows = rescan(f"{label}-2", {"permissions": {"deny": [folder_rule(first, f"{label}-2"),
                                                                           folder_rule(second, f"{label}-2")]},
                                                  "sandbox": switches})
            with self.subTest(order=order, step="both projects"):
                self.assertEqual((rows, self.findings(report), self.own_gaps(report)), ([SHUT, SHUT], [], []))
        report, rows = rescan("files-first", {"permissions": {"deny": [folder_rule(TRADING, "files-first")]}})
        with self.subTest(step="file tools first"):
            self.assertEqual(rows, [("allowed", "blocked"), OPEN])
            self.assertEqual(self.findings(report)[0]["advice"], CLAUDE_BOTH)
        trading = "//" + str(Path(os.path.realpath(self.root)) / "copies" / "commands-first" / "work" / TRADING).lstrip("/")
        report, rows = rescan("commands-first", {"sandbox": {**switches, "filesystem": {"denyRead": [trading]}}})
        with self.subTest(step="commands first"):
            self.assertEqual(rows, [("blocked", "allowed"), OPEN])
        unchecked = {"permissions": {"deny": [folder_rule(TRADING, "unchecked"), "Read(//<x>/*/**)".replace(
            "<x>", str(Path(os.path.realpath(self.root)) / "copies" / "unchecked" / "work").lstrip("/"))]}, "sandbox": switches}
        report, rows = rescan("unchecked", unchecked)
        with self.subTest(step="one left unchecked"):
            self.assertEqual(rows, [SHUT, (UND, UND)])
            self.assertEqual(self.findings(report), [])
            self.assertEqual(self.own_gaps(report), [gap(2, "c"), gap(2, "f")])
        self.assertEqual(json.loads((interview / ".claude" / "settings.json").read_text()), {})

    # Why: #1909
    def test_agents_and_selected_config_files_keep_their_own_answers(self):
        home, interview = self.layout("agents")
        self.settings(home, interview, {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED})
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--agent", "codex", "--workspace", ".", "--other-project",
                       f"../{TRADING}", "--format", "json", cwd=interview)
        reports, items = self.results(run)
        self.assertEqual([(item["agent"], item["commands"], item.get("file_tools")) for item in items],
                         [("Codex", "allowed", None), ("Claude Code", "blocked", "blocked")])
        self.assertEqual([len(self.findings(report)) for report in reports], [1, 0])
        run = run_home(home, "--agent", "claude", "--agent", "codex", "--other-project", f"../{TRADING}",
                       "--format", "json", cwd=interview)
        reports, items = self.results(run)
        self.assertEqual([item["agent"] for item in items], ["Claude Code"])
        self.assertIn("Codex: other projects need --workspace DIR and weren't checked.", reports[0]["inspection_gaps"])
        first, second = self.root / "first.toml", self.root / "second.toml"
        first.write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        second.write_text(self.fill(home, NEVER + 'default_permissions = "p"\n[permissions.p]\nextends = ":workspace"\n'
                                    '[permissions.p.filesystem]\n"/<zq-trading>" = "deny"\n'), encoding="utf-8")
        args = ("--agent", "codex", "--config", str(first), "--config", str(second), "--workspace", str(interview),
                "--other-project", f"../{TRADING}")
        report, = self.results(self.run_cli(*args, "--format", "json"))[0]
        self.assertEqual([(item["source"], item["commands"]) for item in report["other_projects"]],
                         [("config-1", "allowed"), ("config-2", UND)])
        self.assertEqual(self.own_gaps(report), [f"config-2: {gap(1, 'c')}"])
        self.assertIn("Other project 1, Codex config-1: Commands: Already approved.",
                      self.run_cli(*args, "--format", "markdown").stdout)

    # Why: #1909
    def test_without_the_option_nothing_changes_and_with_it_other_findings_and_gaps_stay(self):
        home, interview = self.layout("same")
        self.settings(home, interview, {"permissions": {"allow": ["Bash(curl:*)"]}})
        plain_run = run_home(home, "--agent", "claude", "--format", "json", cwd=interview)
        selected = self.scan_claude(home, interview)
        before, after = json.loads(plain_run.stdout), json.loads(selected.stdout)
        self.assertNotIn("other_projects", before)
        self.assertEqual([risk for risk in after["risks"] if risk["rule"] != RULE], before["risks"])
        self.assertEqual([item for item in after["inspection_gaps"] if "other project" not in item],
                         before["inspection_gaps"])
        self.assertEqual(len(self.findings(after)), 1)

    # Why: #1909
    def test_every_format_numbers_the_projects_and_never_opens_or_lists_them(self):
        home, interview = self.layout("formats")
        self.settings(home, interview, {"permissions": {"deny": [DENY_TRADING]}})
        checkout = copy_checkout(self.root / "scanner")
        folders = os.pathsep.join(str(home / "work" / name) for name in (TRADING, CLIENTS))
        expected = ["Other project 1, Claude Code: Commands outside the sandbox: You decide. Read tool: Blocked.",
                    "Other project 2, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide."]
        for args in ((), ("--full",), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif"),
                     ("--save",)):
            with self.subTest(args=args):
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, folders, "--agent", "claude",
                                      "--other-project", f"../{TRADING}", "--other-project", f"../{CLIENTS}", *args],
                                     cwd=interview, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout)},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                output = (checkout / REPORT).read_text(encoding="utf-8") if args == ("--save",) else run.stdout
                for private in (*PRIVATE, str(home / "work")):
                    self.assertNotIn(private, output + run.stderr)
                if args == ("--format", "json"):
                    self.assertEqual([item["summary"] for item in json.loads(output)["other_projects"]], expected)
                elif args == ("--format", "sarif"):
                    results = [r for r in json.loads(output)["runs"][0]["results"] if r["ruleId"] == RULE]
                    result, = [r for r in results if r["level"] == "warning"]
                    self.assertIn(TITLE, result["message"]["text"])
                    self.assertIn("File tools can read other project 2", result["message"]["text"])
                    self.assertEqual([r["message"]["text"] for r in results if r["level"] == "note"], expected)
                else:
                    for line in expected:
                        self.assertIn(line, plain(output))
                    if args == ():
                        self.assertIn("--agent claude --other-project ../N1 --other-project ../N2 --full",
                                      re.sub(r" [\\`]\n +", " ", output))
                    else:
                        self.assertIn(TITLE, plain(output))

    # Why: #1909
    def test_combined_short_screen_fits_with_three_actions_and_overflow(self):
        home, interview = self.layout("screen")
        self.settings(home, interview, {"permissions": {"allow": ["Bash(git push:*)", "Bash(rm:*)",
                                                                   "Bash(npm install:*)", "Bash(curl:*)", "Edit"]}})
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(
            NEVER + 'sandbox_mode = "workspace-write"\n[sandbox_workspace_write]\nnetwork_access = true\n',
            encoding="utf-8")
        def screen(*args):
            run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=interview,
                                 env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath()},
                                 capture_output=True, text=True, timeout=hang_guard())
            self.assertIn(run.returncode, (0, 2), run.stderr)
            lines = run.stdout.rstrip("\n").split("\n")
            self.assertLessEqual(len(lines), 24, run.stdout)
            self.assertTrue(all(len(line) <= 80 for line in lines), run.stdout)
            for private in PRIVATE:
                self.assertNotIn(private, run.stdout)
            return run.stdout, lines

        output, lines = screen("--workspace", ".", "--other-project", f"../{TRADING}")
        self.assertIn("Other project 1: Codex commands can read it without asking you.", lines)
        self.assertIn("Other project 1, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide.", " ".join(output.split()))
        self.assertEqual(len([line for line in lines if re.match(r"[123]\. ", line)]), 3, output)
        self.assertTrue(any(re.fullmatch(r"\d+ more like these\.( .*)?", line) for line in lines), output)
        self.assertIn("--workspace DIR --other-project ../NAME --full", output)
        output, lines = screen("--workspace", ".", "--other-project", f"../{TRADING}", "--other-project",
                               f"../{CLIENTS}")
        for line in ("Other project 1: Codex commands can read it without asking you.", "Other project 2: Codex commands can read it without asking you.",
                     "Other project 1, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide.",
                     "Other project 2, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide."):
            self.assertIn(line, " ".join(output.split()))
        self.assertEqual(len([line for line in lines if re.match(r"[123]\. ", line)]), 3, output)
        self.assertTrue(any(re.fullmatch(r"\d+ more like these\.( .*)?", line) for line in lines), output)
        self.assertIn("python3 -m stay_safe --workspace DIR --other-project ../N1 --other-project ../N2 --full",
                      re.sub(r" [\\`]\n +", " ", output))
        shutil.rmtree(home / ".codex")
        output, lines = screen("--other-project", f"../{TRADING}", "--other-project",
                               f"../{CLIENTS}")
        for line in ("Other project 1, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide.",
                     "Other project 2, Claude Code: Commands outside the sandbox: You decide. Read tool: You decide."):
            self.assertIn(line, " ".join(output.split()))
        self.assertEqual(len([line for line in lines if re.match(r"[123]\. ", line)]), 3, output)
        self.assertIn("--other-project ../N1 --other-project ../N2 --full", output)

    # Why: #1909
    def test_scan_inputs_inside_a_selected_folder_stop_before_anything_there_is_opened(self):
        home, interview = self.layout("inputs")
        self.settings(home, interview, {})
        trading = home / "work" / TRADING
        (trading / ".claude").mkdir()
        (trading / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        (trading / "config.toml").write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        (trading / "default.rules").write_text("", encoding="utf-8")
        (home / "work" / "zq-linked-trading").symlink_to(trading, target_is_directory=True)
        checkout = copy_checkout(self.root / "scanner")
        message = "A file the scan would read is inside a selected other project. Keep scan inputs outside it."
        selected = ("--other-project", f"../{TRADING}")
        cases = [
            ("config inside", ("--agent", "codex", "--config", str(trading / "config.toml"), "--workspace", ".",
                               *selected), {}),
            ("relative config inside", ("--agent", "codex", "--config", f"../{TRADING}/config.toml", "--workspace", ".",
                                        *selected), {}),
            ("config through a link", ("--agent", "codex", "--config", "../zq-linked-trading/config.toml",
                                       "--workspace", ".", *selected), {}),
            ("rules inside", ("--agent", "codex", "--rules", str(trading / "default.rules"), "--workspace", ".",
                              *selected), {}),
            ("workspace at the folder", ("--workspace", f"../{TRADING}", *selected), {}),
            ("Claude settings folder inside", ("--agent", "claude", *selected),
             {"CLAUDE_CONFIG_DIR": str(trading / ".claude")}),
            ("Codex home inside", ("--agent", "codex", "--workspace", ".", *selected), {"CODEX_HOME": str(trading)}),
            ("home at the folder", ("--agent", "claude", *selected), {"HOME": str(trading)}),
        ]
        for name, args, env in cases:
            with self.subTest(case=name):
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(trading), *args, "--format", "json"],
                                     cwd=interview, env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout),
                                                         **env},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual((run.returncode, run.stdout), (1, ""))
                self.assertTrue(run.stderr.startswith(message + "\n"), run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                for private in PRIVATE:
                    self.assertNotIn(private, run.stderr)
        (home / "work" / OLD / "config.toml").write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        lookalike = self.run_cli("--agent", "codex", "--config", str(home / "work" / OLD / "config.toml"),
                                 "--workspace", str(interview), *selected, "--format", "json")
        self.assertIn(lookalike.returncode, (0, 2), lookalike.stderr)

    # Why: #1909
    def test_command_advice_follows_the_allowance_that_reopens_the_folder_and_rescan_closes_it(self):
        home, interview = self.layout("reopen")
        for name, deny, allow in (("folder under an ancestor deny", "Read(//<work>/**)", "//<zq-trading>"),
                                  ("narrower path", DENY_TRADING, "//<zq-trading>/zq-public")):
            with self.subTest(allowance=name):
                settings = {"permissions": {"deny": [deny]}, "sandbox": {**CLOSED, "filesystem": {
                    "allowRead": [allow]}}}
                self.settings(home, interview, settings)
                report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
                self.assertEqual(rows, [("allowed", "blocked")])
                risk, = self.findings(report)
                self.assertEqual(risk["explanation"], "Commands can read other project 1 with your account's access: "
                                                      "`sandbox.filesystem.allowRead` reopens it.")
                self.assertEqual(risk["advice"], "To block commands, remove or narrow the "
                                                 "`sandbox.filesystem.allowRead` entry that reopens the other project.")
                del settings["sandbox"]["filesystem"]
                self.settings(home, interview, settings)
                report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
                self.assertEqual((rows, self.findings(report)), ([SHUT], []))

    # Why: #1909
    def test_codex_snapshots_that_cannot_be_read_still_get_a_not_decided_row(self):
        home, interview = self.layout("unread")
        rules, broken, valid = home / "default.rules", home / "broken.toml", home / "valid.toml"
        rules.write_text("", encoding="utf-8")
        broken.write_text("sandbox_mode = [\n", encoding="utf-8")
        valid.write_text(NEVER + 'sandbox_mode = "read-only"\n', encoding="utf-8")
        selected = ("--workspace", str(interview), "--other-project", f"../{TRADING}", "--format", "json")
        cases = [
            ("rules only", ("--rules", str(rules)), [(None, UND)], [gap(1, "c")]),
            ("malformed config", ("--config", str(broken)), [(None, UND)], [f"config-1: {gap(1, 'c')}"]),
            ("malformed then valid", ("--config", str(broken), "--config", str(valid)),
             [("config-1", UND), ("config-2", "allowed")], [f"config-1: {gap(1, 'c')}"]),
        ]
        for name, files, expected, gaps in cases:
            with self.subTest(case=name):
                report, = self.results(self.run_cli("--agent", "codex", *files, *selected, env={"HOME": str(home)}))[0]
                self.assertEqual([(item.get("source"), item["commands"]) for item in report["other_projects"]],
                                 expected)
                self.assertEqual(self.own_gaps(report), gaps)

    # Why: #1909
    def test_a_project_import_into_a_selected_folder_is_skipped_without_opening_it(self):
        home, interview = self.layout("imports")
        self.settings(home, interview, {})
        (home / "work" / TRADING / "zq-notes.md").write_text("INERT NOTES\n", encoding="utf-8")
        (interview / "CLAUDE.md").write_text(f"See @../{TRADING}/zq-notes.md\n", encoding="utf-8")
        checkout = copy_checkout(self.root / "scanner")
        run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(home / "work" / TRADING), "--agent", "claude",
                              "--other-project", f"../{TRADING}", "--format", "json"], cwd=interview,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout)},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertNotIn("TRAPPED", run.stderr)
        report = json.loads(run.stdout)
        self.assertIn("A scan input is inside a selected other project, so stay-safe skipped it.",
                      report["inspection_gaps"])
        self.assertEqual(report["file_inspection"], "incomplete")
        for private in (*PRIVATE, "zq-notes"):
            self.assertNotIn(private, run.stdout + run.stderr)

    # Why: #1909
    def test_user_filesystem_switch_advice_restores_command_protection_on_rescan(self):
        home, interview = self.layout("disabled")
        user = {"permissions": {"defaultMode": "default"}, "sandbox": {"filesystem": {"disabled": True}}}
        self.settings(home, interview, {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED}, user)
        report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
        self.assertEqual(rows, [("allowed", "blocked")])
        risk, = self.findings(report)
        self.assertEqual(risk["explanation"], "Commands can read other project 1 with your account's access: "
                                              "`sandbox.filesystem.disabled` is `true`.")
        self.assertEqual(risk["advice"], "To block commands, remove `sandbox.filesystem.disabled` from your user or "
                                         "managed settings.")
        self.settings(home, interview, {"permissions": {"deny": [DENY_TRADING]}, "sandbox": CLOSED})
        report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
        self.assertEqual((rows, self.findings(report)), ([SHUT], []))
        self.settings(home, interview, {"sandbox": CLOSED}, user)
        report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
        risk, = self.findings(report)
        self.assertIn("Commands can read other project 1 with your account's access: `sandbox.filesystem.disabled` is "
                      "`true` and `sandbox.filesystem.denyRead` doesn't cover it.", risk["explanation"])
        self.assertIn("To block commands, remove `sandbox.filesystem.disabled` from your user or managed settings and "
                      "add `//FOLDER` to `sandbox.filesystem.denyRead`, with FOLDER the other project's absolute path.",
                      risk["advice"])
        self.settings(home, interview, {"sandbox": {**CLOSED, "filesystem": {"denyRead": ["//<zq-trading>"]}}})
        report, rows = self.claude_rows(self.scan_claude(home, interview, (TRADING,)))
        self.assertEqual(rows, [("blocked", "allowed")])
