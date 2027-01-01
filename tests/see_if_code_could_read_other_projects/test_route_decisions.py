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

    # Why: #1964, release scenario 2. See harnesses/claude-code.md, Sandbox Bash approval.
    def test_plain_hint_needs_unprompted_reads(self):
        self.assertIn(HINT, self.scan({"sandbox": AUTO}))
        self.assertNotIn("--other-project", self.scan({"permissions": {"defaultMode": "default"}}))

    # Why: #1964
    def test_restricting_one_folder_leaves_other_routes_visible(self):
        sandbox = dict(AUTO)
        settings = {"sandbox": sandbox, "permissions": {"defaultMode": "default"}}
        open_route = "Commands in the sandbox: Already approved."
        for answer in (open_route, "Commands in the sandbox: Blocked."):
            output = " ".join(self.scan(settings, *BOTH).split())
            self.assertIn(f"Other project 1, Claude Code: {answer} {ASK}", output)
            self.assertIn(f"Other project 2, Claude Code: {open_route} {ASK}", output)
            sandbox["filesystem"] = {"denyRead": ["~/work/trading"]}
        self.assertIn(HINT, self.scan(settings))
        full = self.scan(settings, *BOTH[:2], "--full")
        section = full.partition("## What Claude can do without asking you")[2].split("\n## ", 1)[0]
        self.assertNotIn("Read your other projects", section)
        self.assertIn("Read(//FOLDER/**)", full)
        settings["permissions"]["deny"] = ["Read(~/work/trading/**)"]
        sandbox.update(failIfUnavailable=True, allowUnsandboxedCommands=False)
        output = " ".join(self.scan(settings, *BOTH).split())
        self.assertIn("Other project 1, Claude Code: Commands in the sandbox: Blocked. Read tool: Blocked.", output)
        self.assertIn(f"Other project 2, Claude Code: {open_route} Read tool: You decide.", output)

    # Why: #1964, harnesses/claude-code.md permission modes
    def test_dontask_respects_saved_approval_and_denial(self):
        for deny, answer in (([], "Already approved."), (["Bash"], "Blocked.")):
            settings = {"permissions": {"defaultMode": "dontAsk", "allow": ["Bash"], "deny": deny}}
            output = " ".join(self.scan(settings, *BOTH[:2]).split())
            self.assertIn(f"Commands outside the sandbox: {answer} Read tool: Blocked.", output)
