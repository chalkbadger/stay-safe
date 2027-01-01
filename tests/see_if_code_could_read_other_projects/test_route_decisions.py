import json
import subprocess
import sys

from tests.support import ConfigCase, fixture_pythonpath, hang_guard

HINT = "Commands can read projects beside this one without asking.\nCheck a folder with --other-project ../NAME."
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
            output = " ".join(self.scan(settings, *BOTH).split())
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
        output = " ".join(self.scan(settings, *BOTH).split())
        self.assertIn("Other project 1, Claude Code: Commands in the sandbox: Blocked. Read tool: Blocked.", output)
        self.assertIn(f"Other project 2, Claude Code: {open_route} Read tool: You decide.", output)

    # Why: #1964
    def test_dontask_respects_saved_approval_and_denial(self):
        for deny, answer in (([], "Already approved."), (["Bash"], "Blocked.")):
            settings = {"permissions": {"defaultMode": "dontAsk", "allow": ["Bash"], "deny": deny}}
            output = " ".join(self.scan(settings, *BOTH[:2]).split())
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
        self.assertLessEqual(len(output.splitlines()), 24, output)
        self.assertLessEqual(max(map(len, output.splitlines())), 80, output)
        data = json.loads(self.scan({}, *selection, "--format", "json"))
        rows = data["other_projects"]
        self.assertEqual([row["source"] for row in rows], ["config-1", "config-1", "config-2", "config-2"])
        self.assertEqual([row["commands"] for row in rows], ["allowed", "allowed", "not decided", "allowed"])
        self.assertEqual([row["decisions"]["Commands"] for row in rows],
                         ["Already approved."] * 2 + ["We couldn't determine who decides."] * 2)
