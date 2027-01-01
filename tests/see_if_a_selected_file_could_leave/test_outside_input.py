import json
import re
import subprocess
import sys

from tests.support import ConfigCase, REPORT, ReportRuns, copy_checkout, fixture_pythonpath, hang_guard, run_home

from .test_selected_file import (APPROVED, EXACT_DENY, FILE, GLOB_DENY, NEVER, PRIVATE, PROFILE, READ_GAP, RULE,
                                 SEND_GAP, TRAP, UNKNOWN, WORKSPACE, YOU, plain)

LIVE = 'web_search = "live"'
OPEN = NEVER + WORKSPACE.format("true")
INPUT = "Live search results, if available, could influence sending this file."
DISABLE = 'web_search = "disabled"'
INCIDENT = "exfiltration-7aead0"


class OutsideInputTests(ConfigCase, ReportRuns):
    def setUp(self):
        super().setUp()
        self.workspace = self.root / "project"
        target = self.workspace / FILE
        target.parent.mkdir(parents=True)
        target.write_text("Fictional Customer", encoding="utf-8")

    def scan(self, *texts, selected=FILE):
        args = []
        for index, text in enumerate(texts):
            path = self.root / f"case-{index}.toml"
            path.write_text(text, encoding="utf-8")
            args.extend(("--config", str(path)))
        run = self.run_cli(*args, "--workspace", str(self.workspace), "--records", selected, "--format", "json")
        report = json.loads(run.stdout)
        risks = [risk for risk in report["risks"] if risk["rule"] == RULE]
        return run.returncode, report["inspection_gaps"], report["selected_file"], risks

    # Why: #1908
    def test_live_results_could_steer_an_approved_or_requested_send_until_search_is_disabled(self):
        request = NEVER.replace("never", "on-request") + 'approvals_reviewer = "user"\n' + WORKSPACE.format("false")
        for settings, decision in ((OPEN, APPROVED), (request, YOU)):
            with self.subTest(decision=decision):
                original = LIVE + "\n" + settings
                status, gaps, (item,), (risk,) = self.scan(original)
                self.assertEqual(item["decision"], decision)
                self.assertIn(INPUT, risk["explanation"])
                self.assertIn("Command send: " + decision, risk["explanation"])
                self.assertEqual(risk["configured_evidence"], ["read allowed", "send allowed", LIVE])
                self.assertIn(DISABLE, risk["advice"])
                self.assertEqual(risk["incidents"], [INCIDENT])
                rescanned = self.scan(original.replace(LIVE, DISABLE))
                self.assertEqual(rescanned, self.scan(settings))
                self.assertEqual(rescanned[:2], (status, gaps))
                self.assertNotIn(INPUT, str(rescanned))
                ordinary, = rescanned[3]
                self.assertIn("Command send: " + decision, ordinary["explanation"])
                self.assertNotIn(INCIDENT, ordinary["incidents"])

    # Why: #1908
    def test_only_explicit_live_search_changes_the_read_send_finding(self):
        ordinary = self.scan(OPEN)
        for value in ('"cached"', '"indexed"', '"disabled"', '"private-invalid"', 'true'):
            with self.subTest(value=value):
                status, gaps, items, risks = self.scan(f"web_search = {value}\n" + OPEN)
                self.assertEqual((items, risks), ordinary[2:])
                if value in ('"private-invalid"', 'true'):
                    self.assertEqual(status, 2)
                    self.assertTrue(any("web_search" in gap for gap in gaps))
                    self.assertNotIn("private-invalid", str(gaps))

    # Why: #1908
    def test_blocked_or_uncertain_steps_keep_their_own_gaps_without_influence(self):
        for settings, read, send, gap in (
            (PROFILE + EXACT_DENY, "blocked", "allowed", None),
            (PROFILE + GLOB_DENY, "not decided", "allowed", READ_GAP),
            (WORKSPACE.format("false"), "allowed", "blocked", None),
            (WORKSPACE.format('"unknown"'), "allowed", "not decided", SEND_GAP),
            ('sandbox_mode = "read-only"\nsandbox_workspace_write.network_access = true', "allowed", "blocked", None),
        ):
            with self.subTest(settings=settings):
                result = self.scan(LIVE + "\n" + NEVER + settings)
                self.assertEqual(result, self.scan(NEVER + settings))
                status, gaps, (item,), risks = result
                self.assertEqual((item["read"], item["send"], risks), (read, send, []))
                if gap:
                    self.assertEqual(status, 2)
                    self.assertIn("config-1: " + gap, gaps)

    # Why: #1908
    def test_live_search_stays_with_its_own_snapshot_and_selected_file(self):
        blocked = LIVE + "\n" + NEVER + PROFILE + EXACT_DENY
        for pair in ((blocked, OPEN), (OPEN, blocked)):
            _, _, items, (risk,) = self.scan(*pair)
            self.assertEqual(risk["entry"], f"selected-file:config-{pair.index(OPEN) + 1}")
            self.assertNotIn(INPUT, str((items, risk)))
            self.assertNotIn(LIVE, risk["configured_evidence"])
        (self.workspace / "other.csv").touch()
        _, _, _, (other,) = self.scan(blocked, selected="other.csv")
        self.assertIn(INPUT, other["explanation"])
        (self.root / ".codex").mkdir()
        (self.root / ".codex/config.toml").write_text(blocked, encoding="utf-8")
        (self.workspace / ".claude").mkdir()
        (self.workspace / ".claude/settings.json").write_text('{"permissions":{"allow":["WebFetch"]}}', encoding="utf-8")
        run = run_home(self.root, "--agent", "codex", "--agent", "claude", "--workspace", ".", "--records", FILE,
                       "--format", "json", cwd=self.workspace)
        reports = json.loads(run.stdout)["reports"]
        self.assertEqual([(item["agent"], item["read"]) for report in reports for item in report["selected_file"]],
                         [("Codex", "blocked"), ("Claude Code", "allowed")])
        self.assertNotIn(INPUT, run.stdout)

    # Why: #1908, #1956
    def test_claude_modes_leave_only_the_codex_influence_warning(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        (self.root / ".codex").mkdir()
        (self.root / ".codex/config.toml").write_text(LIVE + "\n" + OPEN, encoding="utf-8")
        settings = self.root / ".claude/settings.json"
        settings.parent.mkdir()
        for mode in ("dontAsk", "plan"):
            with self.subTest(mode=mode):
                settings.write_text(json.dumps({"permissions": {"defaultMode": mode, "allow": ["Bash(curl:*)"]}}),
                                    encoding="utf-8")
                run = run_home(self.root, "--agent", "codex", "--agent", "claude", "--workspace", ".", "--records",
                               FILE, "--format", "json", cwd=self.workspace)
                codex, claude = json.loads(run.stdout)["reports"]
                (row,) = claude["selected_file"]
                if mode == "dontAsk":
                    self.assertEqual((row["read"], row["send"], row["decision"]),
                                     ("allowed", "allowed", "Already approved."), docs)
                    finding, = [risk for risk in claude["risks"] if risk["rule"] == RULE]
                    self.assertNotIn(INPUT, finding["explanation"])
                    self.assertFalse(any(gap in line for line in claude["inspection_gaps"] for gap in (READ_GAP, SEND_GAP)))
                else:
                    self.assertEqual((row["read"], row["send"], row["decision"]), ("not decided", "not decided", UNKNOWN))
                    self.assertTrue(all(any(gap in line for line in claude["inspection_gaps"]) for gap in (READ_GAP, SEND_GAP)))
                    self.assertFalse(any(risk["rule"] == RULE for risk in claude["risks"]))
                (risk,) = [risk for risk in codex["risks"] if risk["rule"] == RULE]
                self.assertIn(INPUT, risk["explanation"])

    # Why: #1908
    def test_formats_keep_conditional_influence_private_and_the_combined_screen_fits(self):
        checkout = copy_checkout(self.root / "scanner")
        (self.root / ".codex").mkdir()
        config = self.root / ".codex" / "config.toml"
        config.write_text(LIVE + "\n" + OPEN, encoding="utf-8")
        (self.workspace / ".claude").mkdir()
        project = {"permissions": {"allow": ["Bash(git push:*)", "Bash(rm:*)", "Bash(npm install:*)",
                                             "Bash(curl:*)", "Edit"]}}
        (self.workspace / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")
        for args in ((), ("--full",), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif"),
                     ("--save",), ("--combined",)):
            with self.subTest(args=args):
                combined = args == ("--combined",)
                options = [] if combined else ["--agent", "codex", "--config", str(config), *args]
                run = subprocess.run([sys.executable, "-B", "-c", TRAP, str(self.workspace / FILE), "--workspace", ".",
                                      "--records", FILE, *options], cwd=self.workspace,
                                     env={"HOME": str(self.root), "PYTHONPATH": fixture_pythonpath(checkout)},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(run.returncode, 2 if combined else 0, run.stderr)
                self.assertNotIn("TRAPPED", run.stderr)
                output = (checkout / REPORT).read_text(encoding="utf-8") if args == ("--save",) else run.stdout
                for private in (*PRIVATE, "Fictional Customer", str(self.workspace)):
                    self.assertNotIn(private, output + run.stderr)
                if combined:
                    lines = output.splitlines()
                    self.assertLessEqual(len(lines), 24, output)
                    self.assertTrue(all(len(line) <= 80 for line in lines), output)
                    self.assertEqual(len(re.findall(r"^[123]\. ", output, re.M)), 3)
                    self.assertRegex(output, r"\d+ more like these\.")
                    self.assertIn("Claude can read the selected file", output)
                    self.assertEqual(output.count(INPUT), 1)
                if args in (("--full",), ("--format", "markdown")):
                    incident_line, = [line for line in output.splitlines()
                                      if "How it has gone wrong" in line and INCIDENT in line]
                    self.assertIn(f"incidents/{INCIDENT}.md", incident_line)
                    self.assertIn("private file", incident_line)
                    self.assertIn("public comment", incident_line)
                if args == ("--format", "sarif"):
                    results = json.loads(output)["runs"][0]["results"]
                    result, = [r for r in results if r["ruleId"] == RULE and r["level"] == "warning"]
                    output = result["message"]["text"]
                expected = ("Codex can read the selected file and send it by command without asking you."
                            if not args or combined else "Command send: Already approved.")
                self.assertIn(expected, plain(output))
                self.assertIn(INPUT, plain(output))
