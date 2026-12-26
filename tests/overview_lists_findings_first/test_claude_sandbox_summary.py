import json
import subprocess
import sys

from tests.support import ConfigCase, run_home, fixture_pythonpath, section, hang_guard

WINDOWS = ("Claude Code's sandbox runs on macOS, Linux and WSL2, not on native Windows, where "
           "`sandbox.failIfUnavailable` set to `true` stops Claude Code from starting. To get the sandbox, run "
           "Claude Code in WSL2.")
AS_PLATFORM = "import sys; import stay_safe.cli as cli; sys.platform = sys.argv.pop(1); sys.exit(cli.main())"
OFF = {"sandbox": {"enabled": False}, "permissions": {"defaultMode": "default"}}
SANDBOX_STEP = "`sandbox.enabled` and `sandbox.failIfUnavailable` to `true`"
SANDBOX_PARAGRAPH = ("the Bash sandbox off. If a command runs, this sandbox won't limit which files it can change. "
                     "To enable the Bash sandbox, set `sandbox.enabled` to `true`.")


class SandboxSummary(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)

    def run_scan(self, user, project=None, *args, **scan_env):
        for folder, value in ((self.home, user), (self.project, project)):
            path = folder / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(value, encoding="utf-8")
        return run_home(self.home, "--agent", "claude", *args, cwd=self.project, **scan_env)

    def on(self, platform, *settings, output="markdown"):
        args = []
        for number, content in enumerate(settings, 1):
            args += ["--config", str(self.config(json.dumps(content), f"{platform}-{number}.json"))]
        return subprocess.run([sys.executable, "-B", "-c", AS_PLATFORM, platform, "--agent", "claude", *args,
                               "--format", output], cwd=self.project,
                              env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                              text=True, capture_output=True, timeout=hang_guard())

    def opening(self, run):
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return run.stdout.split("stay-safe read", 1)[0]

    def discovery_conditions(self, user, project):
        run = self.run_scan(json.dumps(user), json.dumps(project), "--format", "markdown",
                            STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(run.returncode, 2, run.stderr)
        opening = section(run.stdout, "What Claude can do without asking you")
        return opening.split("\n\n", 1)[0]

    # Why: #1521
    def test_discovery_names_the_project_sandbox_and_user_mode(self):
        conditions = self.discovery_conditions({"permissions": {"defaultMode": "auto"}},
                                               {"sandbox": {"enabled": True}})
        self.assertTrue(conditions.startswith(
            "`~/.claude/settings.json` selects auto mode, where a classifier, not you, approves Bash commands. "),
            conditions)
        self.assertTrue(conditions.endswith(
            "The Bash sandbox is on in `.claude/settings.json`, but "
            "`sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it."), conditions)

    # Why: #1521
    def test_discovery_qualifies_the_project_sandbox_when_its_file_may_not_load(self):
        conditions = self.discovery_conditions({"permissions": {"defaultMode": "auto"}},
                                               {"sandbox": {"enabled": True, "network": {"httpProxyPort": None}}})
        self.assertTrue(conditions.startswith(
            "`~/.claude/settings.json` selects auto mode, where a classifier, not you, approves Bash commands. "),
            conditions)
        self.assertTrue(conditions.endswith(
            "If Claude Code loads these settings, the Bash sandbox is on in `.claude/settings.json`, but "
            "`sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it."), conditions)

    # Why: #1521
    def test_discovery_names_the_user_sandbox_when_enabled_there(self):
        conditions = self.discovery_conditions(
            {"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": True}}, {})
        self.assertTrue(conditions.endswith(
            "The Bash sandbox is on in `~/.claude/settings.json`, but "
            "`sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it."), conditions)

    # Why: #588, #1282, #1317
    def test_opening_gives_the_sandbox_step_or_the_sandbox_off_paragraph(self):
        for user, project, has_step, has_paragraph in (
            ("{}", None, True, False),
            ('{"sandbox":{"enabled":false}}', "{}", True, False),
            ('{"sandbox":{"enabled":true}}', '{"sandbox":{"enabled":false}}', True, False),
            ('{"permissions":{"defaultMode":"default"}}', None, False, True),
            ('{"permissions":{"defaultMode":"acceptEdits"}}', None, False, True),
        ):
            with self.subTest(user=user, project=project):
                run = self.run_scan(user, project)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                opening = run.stdout.split("stay-safe read", 1)[0]
                expected = "0 things not checked." if "permissions" in json.loads(user) else "1 thing not checked."
                self.assertIn(expected, opening)
                self.assertEqual(SANDBOX_STEP in opening, has_step, opening)
                self.assertEqual("leave " + SANDBOX_PARAGRAPH in opening, has_paragraph, opening)

    # Why: #1282
    def test_discovery_gives_one_sandbox_edit_in_the_opening(self):
        for mode, status in (("bypassPermissions", 0), ("auto", 2)):
            with self.subTest(mode=mode):
                run = self.run_scan(json.dumps({"permissions": {"defaultMode": mode}}), None, "--format", "markdown")
                self.assertEqual(run.returncode, status, run.stderr)
                opening = self.opening(run)
                self.assertIn(f"{SANDBOX_STEP} and `sandbox.allowUnsandboxedCommands` to `false` "
                              "in `~/.claude/settings.json`", section(run.stdout, "What to change"))
                self.assertEqual(opening.count(SANDBOX_STEP), 1)
                self.assertEqual(opening.count("`sandbox.enabled`"), 1)
                self.assertNotIn("leave " + SANDBOX_PARAGRAPH, opening)

    # Why: #1282, #1317
    def test_discovery_gives_the_project_sandbox_edit_once_when_it_overrides_the_user_setting(self):
        run = self.run_scan('{"permissions":{"defaultMode":"auto"},"sandbox":{"enabled":true}}',
                            '{"sandbox":{"enabled":false}}',
                            "--format", "markdown")
        self.assertIn(f"{SANDBOX_STEP} and `sandbox.allowUnsandboxedCommands` to `false` "
                      "in `.claude/settings.json`", section(run.stdout, "What to change"))
        self.assertEqual(self.opening(run).count("`sandbox.enabled`"), 1)

    # Why: #1328
    def test_explicit_sandbox_off_keeps_the_short_sentence_with_a_sandbox_step(self):
        for mode, status in (("auto", 2), ("bypassPermissions", 0)):
            mode_settings = {"permissions": {"defaultMode": mode}}
            settings = json.dumps({**mode_settings, "sandbox": {"enabled": False}})
            selected = self.config(settings, "sandbox-off.json")
            for scope, expected in (
                ("selected", "The Bash sandbox is off."),
                ("project", "The Bash sandbox is off in `.claude/settings.json`."),
                ("user", "The Bash sandbox is off in `~/.claude/settings.json`."),
            ):
                with self.subTest(mode=mode, scope=scope):
                    if scope == "selected":
                        run = self.run_scan(None, None, "--config", str(selected), "--format", "markdown")
                    elif scope == "project":
                        run = self.run_scan(json.dumps(mode_settings), '{"sandbox":{"enabled":false}}',
                                            "--format", "markdown")
                    else:
                        run = self.run_scan(settings, "{}", "--format", "markdown")
                    self.assertEqual(run.returncode, status, run.stderr)
                    self.assertIn(SANDBOX_STEP, section(run.stdout, "What to change"))
                    context = section(run.stdout, "What Claude can do without asking you").split("\n\n", 1)[0]
                    self.assertIn(expected, context)
                    self.assertEqual(context.count("The Bash sandbox is off"), 1)
        with self.subTest(mode="auto", scope="user", sandbox="omitted"):
            run = self.run_scan('{"permissions":{"defaultMode":"auto"}}', None, "--format", "markdown")
            self.assertEqual(run.returncode, 2, run.stderr)
            context = section(run.stdout, "What Claude can do without asking you").split("\n\n", 1)[0]
            self.assertIn("The Bash sandbox is off.", context)
            self.assertEqual(context.count("The Bash sandbox is off"), 1)

    # Why: #1329
    def test_discovery_names_both_files_that_turn_the_sandbox_off(self):
        for mode, status in (("bypassPermissions", 0), ("auto", 2)):
            with self.subTest(mode=mode):
                user = json.dumps({"permissions": {"defaultMode": mode}, "sandbox": {"enabled": False}})
                run = self.run_scan(user, '{"sandbox":{"enabled":false}}', "--format", "markdown")
                self.assertEqual(run.returncode, status, run.stderr)
                context = section(run.stdout, "What Claude can do without asking you").split("\n\n", 1)[0]
                changes = section(run.stdout, "What to change")
                sandbox_steps = [line for line in changes.splitlines() if SANDBOX_STEP in line]
                self.assertEqual(len(sandbox_steps), 1, changes)
                self.assertIn("`sandbox.allowUnsandboxedCommands` to `false` in `.claude/settings.json`,", sandbox_steps[0])
                self.assertIn("The Bash sandbox is off in `~/.claude/settings.json` and `.claude/settings.json`.", context)
                self.assertEqual(context.count("The Bash sandbox is off"), 1, context)

    # Why: #1282
    def test_selected_files_keep_the_sandbox_paragraph_for_the_file_without_an_edit(self):
        auto = self.config(json.dumps({**OFF, "permissions": {"defaultMode": "auto"}}), "auto.json")
        quiet = self.config(json.dumps(OFF), "default.json")
        run = self.run_scan(None, None, "--config", str(auto), "--config", str(quiet), "--format", "markdown")
        opening = self.opening(run)
        changes = section(run.stdout, "What to change")
        self.assertRegex(changes, r"`sandbox\.enabled` and [^\n]+ in `<settings-1>`")
        self.assertNotIn("in `<settings-2>`", changes.split("\n\n", 1)[0])
        self.assertNotIn("`settings-1` leaves " + SANDBOX_PARAGRAPH, opening)
        self.assertIn("`settings-2` leaves " + SANDBOX_PARAGRAPH, opening)

    # Why: #792, #1317
    def test_project_sandbox_reports_off_without_user_settings(self):
        run = self.run_scan(None, '{"sandbox":{"enabled":false}}')
        self.assertIn(f"{SANDBOX_STEP} and `sandbox.allowUnsandboxedCommands` to `false` "
                      "in `.claude/settings.json`", self.opening(run))
        self.assertNotIn(SANDBOX_PARAGRAPH, self.opening(run))

    # Why: #588
    def test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off(self):
        for user, project in (("{}", '{"sandbox":{"enabled":true}}'), ("{}", '{"sandbox":{"enabled":null}}'),
                              ("{}", "{broken"), (None, "{}"), ("{broken", "{}"), (None, None)):
            with self.subTest(user=user, project=project):
                run = self.run_scan(user, project)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn("leave the Bash sandbox off", run.stdout)

        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        run = self.run_scan("{}", "{}")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertNotIn("leave the Bash sandbox off", run.stdout)

    # Why: #588, #1282
    def test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off(self):
        for permissions, has_step in (({}, True), (OFF["permissions"], False)):
            with self.subTest(permissions=permissions):
                on = self.config(json.dumps({"sandbox": {"enabled": True}, "permissions": permissions}), "first.json")
                off = self.config(json.dumps({"sandbox": {"enabled": False}, "permissions": permissions}), "second.json")
                omitted = self.config(json.dumps({"permissions": permissions}), "third.json")
                run = self.run_scan(None, None, "--config", str(on), "--config", str(off), "--config", str(omitted))
                opening = self.opening(run)
                self.assertEqual("in `<settings-2>`, and list credential paths" in opening, has_step)
                self.assertEqual("`settings-2` leaves " + SANDBOX_PARAGRAPH in opening, not has_step)
                self.assertNotIn("`settings-1` leaves", opening)
                self.assertNotIn("`settings-3` leaves", opening)

    def test_on_native_windows_without_the_reads_finding_the_opening_says_the_sandbox_needs_wsl2_once(self):
        for settings in ((OFF,), (OFF, OFF)):
            with self.subTest(files=len(settings)):
                run = self.on("win32", *settings)
                data = self.on("win32", *settings, output="json")
                self.assertEqual(data.returncode, run.returncode, data.stderr)
                self.assert_no_finding(json.loads(data.stdout), "unsandboxed_reads")
                opening = self.opening(run)
                self.assertIn("leaves the Bash sandbox off", opening)
                self.assertIn(f"To enable the Bash sandbox, set `sandbox.enabled` to `true`. {WINDOWS}", opening)
                self.assertEqual(run.stdout.count("WSL2"), 2, run.stdout)

    def test_on_native_windows_with_the_reads_finding_the_opening_leaves_out_the_windows_note(self):
        run = self.on("win32", {"sandbox": {"enabled": False}})
        self.assertIn("`unsandboxed_reads`", run.stdout)
        opening = self.opening(run)
        self.assertIn("In WSL2, set " + SANDBOX_STEP, opening)
        self.assertNotIn("leaves " + SANDBOX_PARAGRAPH, opening)
        self.assertNotIn(WINDOWS, opening)
        self.assertEqual(run.stdout.count(WINDOWS), 1, run.stdout)

    def test_on_macos_and_linux_the_opening_leaves_out_the_windows_note(self):
        for platform in ("darwin", "linux"):
            with self.subTest(platform=platform):
                run = self.on(platform, OFF)
                opening = self.opening(run)
                self.assertTrue(opening.rstrip().endswith("To enable the Bash sandbox, set `sandbox.enabled` to `true`."),
                                opening)
                self.assertNotIn("WSL2", run.stdout)
                self.assertNotIn("native Windows", run.stdout)
