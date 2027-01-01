import json
import subprocess
import sys

from tests.support import ConfigCase, fixture_pythonpath, hang_guard

HINT = "Commands can read projects beside this one. Check one: --other-project ../NAME"
BOTH = ("--other-project", "../trading", "--other-project=../clients")
AUTO = {"enabled": True, "autoAllowBashIfSandboxed": True}
ASK = "Commands outside the sandbox: You decide. Read tool: You decide."


class RouteDecisions(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root.resolve()
        self.project = self.home / "work" / "interview"
        for folder in ("trading", "clients", "interview"):
            (self.home / "work" / folder).mkdir(parents=True)
        (self.home / ".claude").mkdir()

    def scan(self, settings, *args):
        (self.home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                             env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertIn(run.returncode, (0, 2), run.stderr)
        for value in ("trading", "clients", str(self.home)):
            self.assertNotIn(value, run.stdout)
        return run.stdout

    # Why: #1964
    def test_plain_hint_needs_unprompted_reads(self):
        self.assertIn(HINT, self.scan({"sandbox": AUTO}))
        self.assertNotIn("--other-project", self.scan({"permissions": {"defaultMode": "default"}}))

    # Why: #1964
    def test_restricting_one_folder_leaves_other_routes_visible(self):
        sandbox = dict(AUTO)
        settings = {"sandbox": sandbox, "permissions": {"defaultMode": "default"}}
        heading = "## What Claude can do without asking you"
        approved = self.scan(settings, *BOTH[:2], "--full")
        self.assertIn(heading, approved)
        self.assertIn("[Read your other projects]", approved.split(heading, 1)[1].split("\n## ", 1)[0])
        open_route = "Commands in the sandbox: Already approved."
        for answer in (open_route, "Commands in the sandbox: Blocked."):
            output = self.scan(settings, *BOTH, "--format", "markdown")
            self.assertIn(f"Other project 1, Claude Code: {answer} {ASK}", output)
            self.assertIn(f"Other project 2, Claude Code: {open_route} {ASK}", output)
            sandbox["filesystem"] = {"denyRead": ["~/work/trading"]}
        self.assertIn(HINT, self.scan(settings))
        full = self.scan(settings, *BOTH[:2], "--full")
        mixed = "## What Claude can do and what needs approval"
        self.assertNotIn(heading, full)
        self.assertIn(mixed, full)
        self.assertIn("[Read your other projects]", full.split(mixed, 1)[1].split("\n## ", 1)[0])
        self.assertIn("Read(//FOLDER/**)", full)
        settings["permissions"]["deny"] = ["Read(~/work/trading/**)"]
        sandbox.update(failIfUnavailable=True, allowUnsandboxedCommands=False)
        output = self.scan(settings, *BOTH, "--format", "markdown")
        self.assertIn("Other project 1, Claude Code: Commands in the sandbox: Blocked. Read tool: Blocked.", output)
        self.assertIn(f"Other project 2, Claude Code: {open_route} Read tool: You decide.", output)

    # Why: #1964
    def test_dontask_respects_saved_approval_and_denial(self):
        for deny, answer in (([], "Already approved."), (["Bash"], "Blocked.")):
            settings = {"permissions": {"defaultMode": "dontAsk", "allow": ["Bash"], "deny": deny}}
            output = self.scan(settings, *BOTH[:2], "--format", "markdown")
            self.assertIn(f"Commands outside the sandbox: {answer} Read tool: Blocked.", output)

    # Why: #1964
    def test_a_possibly_skipped_project_deny_keeps_the_warning_and_leaves_decisions_open(self):
        folder = self.project / ".claude"
        folder.mkdir()
        (folder / "settings.json").write_text('{"cleanupPeriodDays":"bad","permissions":{"deny":["Bash","Read"]}}',
                                               encoding="utf-8")
        settings = {"permissions": {"defaultMode": "default", "allow": ["Bash"]}}
        report = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))
        self.assertIn("other_project_reads", [risk["rule"] for risk in report["risks"]])
        self.assertEqual(report["other_projects"][0]["summary"].count("We couldn't determine who decides."), 2)

    # Why: #1964
    def test_codex_snapshots_keep_ordinary_reads_separate_from_an_unresolved_profile(self):
        first, second = self.home / "first.toml", self.home / "second.toml"
        first.write_text('approval_policy="never"\nsandbox_mode="read-only"\n', encoding="utf-8")
        second.write_text('approval_policy="never"\ndefault_permissions="named"\n[permissions.named]\n'
                          'extends=":workspace"\n[permissions.named.filesystem]\n"~/work/trading"="deny"\n',
                          encoding="utf-8")
        args = ("--agent", "codex", "--workspace", ".", "--config", str(first))
        self.assertIn(HINT, self.scan({}, *args))
        selection = (*args, "--config", str(second), *BOTH)
        output = self.scan({}, *selection)
        self.assertIn("Other project 1: Codex config-1 commands can read it without asking you.", output)
        self.assertIn("Codex config-2, project 1: We couldn't determine who decides. Check read rules.", output)
        self.assertLessEqual(len(output.splitlines()), 24, output)
        self.assertLessEqual(max(map(len, output.splitlines())), 80, output)
        data = json.loads(self.scan({}, *selection, "--format", "json"))
        rows = data["other_projects"]
        self.assertEqual([row["source"] for row in rows], ["config-1", "config-1", "config-2", "config-2"])
        self.assertEqual([row["commands"] for row in rows], ["allowed", "allowed", "not decided", "allowed"])
        self.assertEqual([row["decisions"]["Commands"] for row in rows],
                         ["Already approved."] * 2 + ["We couldn't determine who decides."] * 2)

    # Why: #1964
    def test_possible_reopening_keeps_the_sandbox_decision_open(self):
        folder = self.project / ".claude"
        folder.mkdir()
        sandbox = {**AUTO, "filesystem": {"denyRead": ["~/work/trading"]}}
        settings = {"permissions": {"defaultMode": "default"}, "sandbox": sandbox}
        reopen = {"sandbox": {"filesystem": {"allowRead": ["~/work/trading"]}}}
        invalid = {"cleanupPeriodDays": "bad"}
        unknown = "We couldn't determine who decides."
        for fixed in (False, True):
            if fixed:
                sandbox.update(allowUnsandboxedCommands=False, failIfUnavailable=True)
                settings["permissions"]["deny"] = ["Read(~/work/trading/**)"]
            for project, expected in (({**invalid, **reopen}, unknown), (reopen, unknown), (invalid, "Blocked.")):
                with self.subTest(fixed=fixed, project=project):
                    (folder / "settings.json").write_text(json.dumps(project), encoding="utf-8")
                    report = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))
                    if "cleanupPeriodDays" in project:
                        self.assertIn("cleanupPeriodDays", str(report["inspection_gaps"]))
                    row, = report["other_projects"]
                    self.assertEqual(row["decisions"]["Commands in the sandbox"], expected)

    # Why: #1964
    def test_dontask_scoped_approval_is_not_a_whole_command_block(self):
        for allow, expected in (([], "Blocked."), (["Bash(cat *)"], "We couldn't determine who decides.")):
            settings = {"permissions": {"defaultMode": "dontAsk", "allow": allow}}
            report = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))
            row, = report["other_projects"]
            self.assertEqual(row["decisions"]["Commands outside the sandbox"], expected)
            if allow:
                output = " ".join(self.scan(settings, *BOTH[:2]).split())
                self.assertIn("We couldn't determine who decides.", output)
                self.assertIn("Check Bash rule 1 in permissions.allow.", output)

    # Why: #1964
    def test_matching_read_ask_precedes_bypass(self):
        for ask, expected in (([], "Already approved."), (["Read(~/work/trading/**)"], "You decide.")):
            settings = {"permissions": {"defaultMode": "bypassPermissions", "ask": ask}}
            report = json.loads(self.scan(settings, *BOTH, "--format", "json"))
            trading, clients = report["other_projects"]
            self.assertEqual(clients["decisions"]["Read tool"], "Already approved.")
            self.assertEqual(trading["decisions"]["Read tool"], expected)

    # Why: #1964
    def test_plain_claude_sibling_sentences(self):
        sandbox = dict(AUTO)
        settings = {"permissions": {"defaultMode": "default"}, "sandbox": sandbox}
        fallback = "Outside the sandbox they ask first, and so does its Read tool."
        for state, answer in enumerate((f"Claude's commands can read it without asking you. {fallback}",
                                        f"Claude's commands can't read it in the sandbox. {fallback}",
                                        "blocked for Claude's commands and its Read tool.")):
            with self.subTest(state=state):
                if state == 1:
                    sandbox["filesystem"] = {"denyRead": ["~/work/trading"]}
                if state == 2:
                    settings["permissions"]["deny"] = ["Read(~/work/trading/**)"]
                    sandbox.update(allowUnsandboxedCommands=False, failIfUnavailable=True)
                self.assertIn(f"Other project 1: {answer}", " ".join(self.scan(settings, *BOTH).split()))

    # Why: #1964
    def test_auto_drops_blanket_bash_grants_but_keeps_sandbox_approval_separate(self):
        ai, approved = "Another AI decides.", "Already approved."
        for mode, grant, expected in (("auto", [], ai), ("auto", ["Bash"], ai), ("auto", ["Bash(*)"], ai),
                                      ("default", ["Bash(*)"], approved), ("dontAsk", ["Bash"], approved)):
            with self.subTest(mode=mode, grant=grant):
                settings = {"permissions": {"defaultMode": mode, "allow": grant}, "sandbox": {"enabled": False}}
                row, = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))["other_projects"]
                self.assertEqual(row["decisions"]["Commands outside the sandbox"], expected)
        settings = {"permissions": {"defaultMode": "auto", "allow": ["Bash(*)"]},
                    "autoMode": {"classifyAllShell": True}, "sandbox": AUTO}
        row, = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))["other_projects"]
        self.assertEqual(row["decisions"]["Commands in the sandbox"], approved)
        self.assertEqual(row["decisions"]["Commands outside the sandbox"], ai)

    # Why: #1964
    def test_scoped_bash_names_the_rule_without_claiming_a_prompt(self):
        unknown = "We couldn't determine who decides."
        for mode, rule, sandbox in (("default", "Bash(python3 *)", False), ("acceptEdits", "Bash(cat *)", False),
                                    ("default", "Bash(private-example *)", True)):
            for allow, ask, expected in (([], [], "You decide."), ([rule], [rule], "You decide."), ([rule], [], unknown)):
                with self.subTest(mode=mode, rule=rule, allow=allow, ask=ask):
                    settings = {"permissions": {"defaultMode": mode, "allow": ["Read", *allow], "ask": ask},
                                "sandbox": {"enabled": sandbox, "autoAllowBashIfSandboxed": False}}
                    row, = json.loads(self.scan(settings, *BOTH[:2], "--format", "json"))["other_projects"]
                    self.assertEqual(row["decisions"]["Commands outside the sandbox"], expected)
                    if sandbox:
                        self.assertEqual(row["decisions"]["Commands in the sandbox"], expected)
                    check = "Check Bash rule 2 in permissions.allow."
                    self.assertEqual(check in row["summary"], expected == unknown)
                    if expected == unknown:
                        screen = " ".join(self.scan(settings, *BOTH[:2]).split())
                        for text in (screen, row["summary"]):
                            self.assertIn(check, text)
                            self.assertNotIn("private-example", text)
