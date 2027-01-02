import json
from unittest import skipUnless

from tests.claude_launcher_support import NATIVE_PLATFORM, NativeLauncherFixture
from tests.support import ConfigCase, section, SUBAGENT_NOTIFICATION

RULE = "claude_code_release_advisory"
COVERAGE_NOTE = "Unknown version. Skipped GHSA-5j29-h97v-84ch (fixed in 2.1.129)."
ADVISORY = "GHSA-5j29-h97v-84ch"


@skipUnless(NATIVE_PLATFORM, "native Claude Code launcher")
class ClaudeLauncherTests(ConfigCase):
    # Why: #1495, #1142
    def test_switching_the_launcher_to_the_first_fixed_release_clears_the_warning(self):
        fixture = NativeLauncherFixture(self.root)
        old = fixture.executable(fixture.versions / "2.1.128")
        fixture.point_to(old)
        earlier = self.root / "earlier"
        earlier.mkdir()
        (earlier / "claude").touch()
        loop = self.root / "loop"
        loop.mkdir()
        (loop / "claude").symlink_to("claude")
        fixture.path[:0] = [earlier, loop]
        affected, _ = fixture.scan("--format", "json")
        self.assertIn(RULE, [risk["rule"] for risk in json.loads(affected.stdout)["risks"]])
        fixture.executable(fixture.versions / "2.1.129")
        fixture.point_to("../share/claude/versions/2.1.129")
        fixed, _ = fixture.scan()
        self.assertEqual((fixed.returncode, fixed.stderr), (0, ""))
        self.assertTrue(old.is_file())
        self.assertIn("The first executable `claude` on this scan's PATH is a native launcher pointing to `2.1.129`.",
                      fixed.stdout)
        self.assertIn(f"is outside the affected range of [{ADVISORY}]", fixed.stdout)
        self.assertNotIn("Update Claude Code", fixed.stdout)
        self.assertNotIn(COVERAGE_NOTE, fixed.stdout)
        report, _ = fixture.scan("--format", "json")
        fixed_report = json.loads(report.stdout)
        self.assertIn("pointing to `2.1.129`.", fixed_report["launcher_version_status"])
        self.assert_no_finding(fixed_report, RULE)

        fixture.point_to(fixture.executable(fixture.versions / "2.1.99"))
        earlier_release, audit = fixture.scan("--format", "json")
        self.assertEqual((earlier_release.returncode, earlier_release.stderr), (0, ""))
        self.assertEqual(audit, {"started": [], "status": 0})
        warning = self.assert_finding(json.loads(earlier_release.stdout), RULE, "launcher:claude",
                                      configured_evidence=["2.1.99"])
        self.assertIn(f"falls in the affected range of [{ADVISORY}]", warning["explanation"])

        fixture.point_to(fixture.executable(fixture.versions / "2.10.0"))
        later, _ = fixture.scan()
        self.assertEqual(later.returncode, 0, later.stderr)
        self.assertIn("pointing to `2.10.0`.", later.stdout)
        self.assertIn(f"is outside the affected range of [{ADVISORY}]", later.stdout)

    # Why: #1495, #1142
    def test_discovery_reports_one_coverage_note_when_the_native_launcher_version_is_unknown(self):
        fixture = NativeLauncherFixture(self.root)
        old = fixture.executable(fixture.versions / "2.1.128")
        other = fixture.executable(self.root / "2.1.128")
        prerelease = fixture.executable(fixture.versions / "2.1.129-beta.1")
        version_link = fixture.versions / "2.1.127"
        version_link.symlink_to(other)
        shadow = self.root / "shadow"
        shadow.mkdir()
        fixture.executable(shadow / "claude")
        nonexecutable = fixture.versions / "2.1.125"
        nonexecutable.touch()
        cases = (
            ("missing", None, []),
            ("dangling", fixture.versions / "2.1.126", []),
            ("outside the native directory", other, []),
            ("indirect version target", version_link, []),
            ("prerelease", prerelease, []),
            ("non-executable target", nonexecutable, []),
            ("shadowed on PATH", old, [shadow]),
        )
        for name, target, earlier in cases:
            with self.subTest(name=name):
                if target is not None:
                    fixture.point_to(target)
                fixture.path = [*earlier, fixture.launcher.parent]
                run, audit = fixture.scan("--format", "json")
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(audit, {"started": [], "status": 0}, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual(report["launcher_version_note"], COVERAGE_NOTE)
                self.assertEqual(report["inspection_gaps"], [])
                self.assert_no_finding(report, RULE)

        text, audit = fixture.scan()
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertEqual(audit, {"started": [], "status": 0}, text.stderr)
        self.assertEqual(text.stdout.count(COVERAGE_NOTE), 1)
        self.assertIn(f"- {COVERAGE_NOTE}", section(text.stdout, "What the Claude Code report can't see").splitlines())
        self.assertIn("0 findings, 0 things not checked.", text.stdout)
        self.assertNotIn(COVERAGE_NOTE, section(text.stdout, "Claude Code not checked"))

        sarif, audit = fixture.scan("--format", "sarif")
        self.assertEqual((sarif.returncode, sarif.stderr), (0, ""))
        self.assertEqual(audit, {"started": [], "status": 0})
        report, = json.loads(sarif.stdout)["runs"]
        self.assertEqual(report["properties"]["launcherVersionNote"], COVERAGE_NOTE)
        invocation, = report["invocations"]
        self.assertEqual(invocation["toolExecutionNotifications"], [SUBAGENT_NOTIFICATION])
        self.assertTrue(invocation["executionSuccessful"])

    # Why: #1495, #1142
    def test_selected_settings_snapshot_omits_the_launcher_check(self):
        fixture = NativeLauncherFixture(self.root)
        settings = fixture.home / ".claude/settings.json"
        affected = fixture.executable(fixture.versions / "2.1.128")
        fixture.point_to(affected)
        with_launcher, audit = fixture.scan("--config", str(settings))
        self.assertEqual(audit, {"started": [], "status": 0}, with_launcher.stderr)
        fixture.launcher.unlink()
        without_launcher, _ = fixture.scan("--config", str(settings))
        self.assertEqual((with_launcher.returncode, without_launcher.returncode), (0, 0))
        self.assertEqual(with_launcher.stdout, without_launcher.stdout)
        self.assertNotIn(ADVISORY, with_launcher.stdout)
        self.assertNotIn(COVERAGE_NOTE, with_launcher.stdout)

    # Why: #1495
    def test_known_native_release_resolves_only_the_unset_sandbox_approval_gap(self):
        fixture = NativeLauncherFixture(self.root)
        settings = fixture.home / ".claude/settings.json"
        for version, default in (("2.1.100", "true"), ("2.1.323", "true"), ("2.1.324", "false")):
            with self.subTest(version=version):
                fixture.point_to(fixture.executable(fixture.versions / version))
                settings.write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                                "sandbox": {"enabled": True, "allowUnsandboxedCommands": False}}),
                                    encoding="utf-8")
                run, audit = fixture.scan("--format", "json")
                self.assertEqual((run.returncode, run.stderr, audit), (0, "", {"started": [], "status": 0}))
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], [])
                note, = [note for note in report["scope"] if "sandbox.autoAllowBashIfSandboxed" in note]
                self.assertIn(f"defaults to `{default}`", note)
                effects = {"true": "automatically approves eligible sandboxed Bash commands",
                           "false": "regular permission checks"}
                self.assertIn(effects[default], note)
                markdown, _ = fixture.scan()
                self.assertIn(note, markdown.stdout)
                sarif, _ = fixture.scan("--format", "sarif")
                sarif_run, = json.loads(sarif.stdout)["runs"]
                self.assertEqual(sarif_run["properties"]["launcherNotes"], [note])
                self.assertNotIn("Check your Claude Code version", markdown.stdout)
                selected, audit = fixture.scan("--config", str(settings), "--format", "json")
                self.assertEqual((selected.returncode, audit), (0, {"started": [], "status": 2}), selected.stderr)
                self.assertTrue(any("v2.1.324" in gap for gap in json.loads(selected.stdout)["inspection_gaps"]))

        settings.write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                        "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}),
                            encoding="utf-8")
        run, _ = fixture.scan("--format", "json")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(any("sandbox.autoAllowBashIfSandboxed" in note for note in json.loads(run.stdout)["scope"]))

    # Why: #1504, #1791
    def test_one_version_request_names_the_unresolved_mode_and_sandbox_checks(self):
        fixture = NativeLauncherFixture(self.root)
        user = fixture.home / ".claude/settings.json"
        shared = self.root / ".claude/settings.json"
        shared.parent.mkdir()
        for project, mode in ((True, "project bypass"), (False, "startup mode")):
            shared.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}' if project else "{}")
            for sandbox in (True, False):
                user.write_text('{"sandbox":{"enabled":true}}' if sandbox else "{}")
                for fmt in ("markdown", "json", "sarif"):
                    with self.subTest(project=project, sandbox=sandbox, format=fmt):
                        run, audit = fixture.scan("--format", fmt)
                        self.assertEqual((run.returncode, audit), (0, {"started": [], "status": 2 if sandbox else 0}))
                        self.assertNotIn("claude --version", run.stdout)
                        self.assertEqual(run.stdout.count("Check your Claude Code version"), 1)
                        request = run.stdout.split("Check your Claude Code version", 1)[1].split(".", 1)[0]
                        if sandbox and fmt == "markdown":
                            self.assertIn(f"*What to do:* Check your Claude Code version for {mode} and sandboxed "
                                          "Bash approvals.", section(run.stdout, "Claude Code not checked"))
                        self.assertIn(mode, request)
                        self.assertEqual("sandboxed Bash approvals" in request, sandbox)
                        self.assertIn("2.1.257" if project else "2.1.283", run.stdout)
                        self.assertEqual("2.1.324" in run.stdout, sandbox)

    # Why: #1504
    def test_known_release_keeps_sandbox_approval_and_peer_advice_free_of_version_requests(self):
        fixture = NativeLauncherFixture(self.root)
        user = fixture.home / ".claude/settings.json"
        user.write_text(json.dumps({"permissions": {"defaultMode": "auto", "allow": ["Bash(git push:*)"]},
                                    "sandbox": {"enabled": True}}))
        for version, effect in (("2.1.323", "automatically approves eligible sandboxed Bash commands"),
                                ("2.1.324", "uses regular permission checks")):
            with self.subTest(version=version):
                fixture.point_to(fixture.executable(fixture.versions / version))
                run, audit = fixture.scan()
                self.assertEqual(audit, {"started": [], "status": 2})
                self.assertIn("crossSessionInbound", run.stdout)
                self.assertIn(effect, run.stdout)
                self.assertIn("for sandbox.autoAllowBashIfSandboxed overrides", run.stdout)
                self.assertNotIn("before v2.1.324", run.stdout)
                self.assertNotIn("claude --version", run.stdout)
                self.assertNotIn("Check your Claude Code version", run.stdout)

    # Why: #1504
    def test_unread_project_keeps_the_release_default_conditional_and_the_starting_mode_unresolved(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.283"))
        user = fixture.home / ".claude/settings.json"
        project = self.root / ".claude/settings.json"
        project.parent.mkdir()
        for missing in (True, False):
            if missing:
                user.unlink()
            else:
                user.write_text("{}")
            for readable in (False, True):
                project.write_text("{}" if readable else "{bad")
                for fmt in ("markdown", "json", "sarif"):
                    with self.subTest(missing=missing, readable=readable, fmt=fmt):
                        run, audit = fixture.scan("--format", fmt)
                        self.assertEqual(audit, {"started": [], "status": 2 if missing or not readable else 0})
                        self.assertEqual(run.stdout.count("With no mode set by settings or flags, eligible interactive "
                                                         "terminal and VS Code sessions start in auto mode"), 1)
                        self.assertEqual("The starting mode is unknown" in run.stdout, not readable)
                        self.assertEqual("unsandboxed_reads" in run.stdout, readable)
                        self.assertNotIn("Check your Claude Code version", run.stdout)
                        if fmt == "markdown":
                            self.assertIn("Check your other settings files and any permission mode selected at startup.",
                                          run.stdout)
