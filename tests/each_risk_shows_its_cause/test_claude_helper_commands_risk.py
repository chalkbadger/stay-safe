import json

from tests.support import ConfigCase, agent_home, run_home

USER = {"permissions": {"defaultMode": "default"}}
API = {"apiKeyHelper": "seed-vault-token --id sk-seed"}
API_HEADLINE = "Claude Code can run the command in `apiKeyHelper` to get the credential it sends with model requests."
TRUST = (" Claude Code can use this helper without a trust prompt in `claude -p` or when a parent folder's trust "
         "extends to this folder.")
SUGGEST = {"fileSuggestion": {"type": "command", "command": "~/seed/file-index.sh"}}
SUGGEST_HEADLINE = 'After you trust the workspace, Claude Code can run the command in `fileSuggestion` to suggest files when you type `@`. Trust inherited from a parent folder also counts.'
STATUS = {"statusLine": {"type": "command", "command": "seed-status --token sk-seed", "padding": 1}}
STATUS_HEADLINE = 'After you trust the workspace, Claude Code can run the command in `statusLine` to draw the status line. Trust inherited from a parent folder also counts.'
DISPLAY_COMMANDS = [
    ("fileSuggestion", SUGGEST, SUGGEST_HEADLINE),
    ("statusLine", STATUS, STATUS_HEADLINE),
]
WRAPPER = {"processWrapper": "/seed/corp-launcher --flag"}
SSH = {"sshHostCommands": [{"id": "seed-id", "name": "seed-name", "command": "seed-dev create"}]}
SSH_USER = {**USER, **SSH}
WRAPPER_HEADLINE = (
    'On macOS and Linux, Claude Code 2.1.210 or later can use `processWrapper` when it starts another '
    'Claude Code process, including a background session or a split-pane teammate. If you set '
    '`CLAUDE_CODE_PROCESS_WRAPPER`, Claude Code uses that launcher instead. If that command or this file '
    "were changed, Claude Code could run code you didn't intend."
)
SSH_HEADLINE = (
    'When you select a configured SSH connection to create a machine, Claude Desktop can run the '
    'connection’s `command` on your computer. Desktop connects to the host the command prints. Creating '
    'another machine for the same connection can run the command again. Changing an entry’s command or '
    'the script it calls changes what Desktop can run on your computer.'
)

FINDINGS = [
    (USER, API, "settings-2:apiKeyHelper", API_HEADLINE + TRUST, [
        "If someone changes that command, getting a credential for model requests could run code you didn’t intend. "
        "To stop using the project’s command, remove `apiKeyHelper` from `.claude/settings.json`.",
        TRUST.strip(), "`git log -p -- .claude/`",
    ]),
    (USER, SUGGEST, "settings-2:fileSuggestion", SUGGEST_HEADLINE, [
        "If someone changes that command, typing `@` could run code you didn’t intend. "
        "To stop using the project’s command, remove `fileSuggestion` from `.claude/settings.json`.",
        "`fileSuggestion.command`",
    ]),
    (USER, STATUS, "settings-2:statusLine", STATUS_HEADLINE, [
        "If someone changes that command, updating your status line could run code you didn’t intend. "
        "To stop using the project’s command, remove `statusLine` from `.claude/settings.json`.",
        "`statusLine.command`",
    ]),
    ({**USER, **WRAPPER}, WRAPPER, "settings-1:processWrapper", WRAPPER_HEADLINE, [
        "Remove `processWrapper` from `~/.claude/settings.json`",
        "Claude Code ignores `processWrapper` in `.claude/settings.json`.",
        "read that script before you trust it.",
    ]),
    (SSH_USER, SSH, "settings-1:sshHostCommands", SSH_HEADLINE, [
        "Remove `sshHostCommands` from `~/.claude/settings.json`",
        "Claude Desktop ignores `sshHostCommands` in `.claude/settings.json`.",
        "read that script before you trust it.",
    ]),
]


class ClaudeHelperCommandRiskTests(ConfigCase):
    def workspace(self, name, user):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(user))
        project = root / "repo"
        (project / ".claude").mkdir(parents=True)
        return home, project

    # Why: #351, #163, #1345, #1614
    def test_helper_finding_names_its_file_and_withholds_the_command(self):
        for user, settings, entry, explanation, advice in FINDINGS:
            with self.subTest(entry=entry):
                name, = settings
                home, project = self.workspace(name, user)
                (project / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
                self.assertEqual(run.returncode, 0, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual([(risk["entry"], risk["explanation"]) for risk in report["risks"]],
                                 [(entry, explanation)])
                self.assertEqual({risk["rule"] for risk in report["risks"]}, {"configured_program"})
                markdown = run_home(home, "--agent", "claude", cwd=project).stdout
                for line in advice:
                    self.assertIn(line, markdown)
                self.assertNotIn("seed", (run.stdout + markdown).lower())

    # Why: #163
    def test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper(self):
        home, project = self.workspace("apiKeyHelper", {**USER, "apiKeyHelper": "seed-user"})
        path = project / ".claude" / "settings.json"
        path.write_text(json.dumps({**USER, **API}))
        args = ("--agent", "claude", "--format", "json")
        user, shared = "settings-1:apiKeyHelper", "settings-2:apiKeyHelper"

        def inspect(*extra):
            run = run_home(home, *args, *extra, cwd=project)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertNotIn("seed", run.stdout)
            report = json.loads(run.stdout)
            return ([risk["entry"] for risk in report["risks"]],
                    {e["id"]: e["observations"] for e in report["catalog"] if e["name"] == "apiKeyHelper"})

        findings, catalog = inspect()
        self.assertEqual(findings, [shared])
        self.assertEqual(catalog, {user: ["command withheld", "overridden by settings-2"],
                                   shared: ["command withheld", "project settings"]})
        independent, _ = inspect("--config", str(home / ".claude" / "settings.json"), "--config", str(path))
        self.assertEqual(independent, [user, shared])
        path.write_text("{}")
        self.assertEqual(inspect(), ([user], {user: ["command withheld"]}))

    # Why: #163
    def test_malformed_helper_explains_how_to_fix_it(self):
        home = agent_home(self.root, claude=json.dumps(USER))
        path = home / ".claude" / "settings.json"
        for value, reason in (("  ", "The value is blank. There is no command to check."),
                              ([], "The value is not text. Claude Code expects a command written as text.")):
            with self.subTest(value=value):
                path.write_text(json.dumps({**USER, "apiKeyHelper": value}))
                run = run_home(home, "--agent", "claude")
                self.assertEqual(run.returncode, 2)
                self.assertIn("**Not checked: `apiKeyHelper`.** " + reason, run.stdout)
                self.assertIn("Set `apiKeyHelper` to the command you want Claude Code to run, or remove the setting.",
                              run.stdout)

    # Why: #618, #163, #1614
    def test_project_hook_switch_and_higher_priority_settings(self):
        for name, setting, _ in DISPLAY_COMMANDS:
            with self.subTest(name=name):
                home, project = self.workspace(name, {**USER, **setting})
                settings = project / ".claude" / "settings.json"
                settings.with_name("settings.local.json").write_text(json.dumps({"disableAllHooks": False}), encoding="utf-8")
                settings.write_text(json.dumps({"disableAllHooks": True}), encoding="utf-8")
                report = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=project).stdout)
                entries = {entry["name"]: entry["observations"] for entry in report["catalog"]}
                self.assertEqual(entries[name], ["command withheld", "disableAllHooks is true in settings-2"])
                self.assertEqual(report["risks"], [])
                self.assertEqual(report["inspection_gaps"], [
                    "In the starting folder, .claude/settings.local.json is present and was not inspected. "
                    "It can override settings in the user "
                    "and shared project files.",
                    f"The settings checked set disableAllHooks to true. The {name} command can still run if a "
                    "higher-priority setting changes disableAllHooks to false. Check .claude/settings.local.json, "
                    "any --settings used to start Claude Code, and your organization's managed settings. "
                    "Managed settings can also supply their own command."
                ])
                markdown = run_home(home, "--agent", "claude", cwd=project).stdout
                self.assertIn("`.claude/settings.json` sets `disableAllHooks` to `true`.", markdown)
                self.assertIn(f"**The `{name}` command can still run** if a higher-priority setting changes `disableAllHooks` to `false`.", markdown)
                self.assertIn("Check `.claude/settings.local.json`, any `--settings` used to start Claude Code, and your organization's managed settings.", markdown)
                settings.write_text(json.dumps({"disableAllHooks": False}), encoding="utf-8")
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertEqual([risk["entry"] for risk in json.loads(run.stdout)["risks"]], [f"settings-1:{name}"])

    # Why: #163, #1614
    def test_precedence_fallback_trust_and_independent_files(self):
        for name, setting, headline in DISPLAY_COMMANDS:
            with self.subTest(name=name):
                home, project = self.workspace(name, {**USER, **setting})
                user_file = home / ".claude/settings.json"
                path = project / ".claude/settings.json"
                path.write_text(json.dumps({**USER, **setting}))
                user, shared = f"settings-1:{name}", f"settings-2:{name}"

                def inspect(*extra):
                    run = run_home(home, "--agent", "claude", "--format", "json", *extra, cwd=project)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertNotIn("seed", run.stdout)
                    report = json.loads(run.stdout)
                    return ({r["entry"]: r["explanation"] for r in report["risks"]},
                            {e["id"]: e["observations"] for e in report["catalog"] if e["name"] == name})

                risks, entries = inspect()
                self.assertEqual(risks, {shared: headline})
                self.assertEqual(set(entries), {user, shared})
                self.assertIn("overridden by settings-2", entries[user])
                markdown = run_home(home, "--agent", "claude", cwd=project).stdout
                self.assertIn(f"The project file `.claude/settings.json` also sets `{name}`. "
                              "Its command takes precedence over the one in this file.", markdown)
                self.assertNotIn("seed", markdown)
                risks, _ = inspect("--config", str(user_file), "--config", str(path))
                self.assertEqual(risks, {user: headline, shared: headline})
                path.write_text("{}")
                risks, _ = inspect()
                self.assertEqual(risks, {user: headline})
                path.write_text(json.dumps({name: {}}))
                run = run_home(home, "--agent", "claude", cwd=project)
                self.assertEqual(run.returncode, 2)
                self.assertIn(f'Set `{name}.type` to `"command"`.', run.stdout)
                self.assertIn(f"Then put the command you want to run in `{name}.command`.", run.stdout)

    # Why: #163, #1614, #1965
    def test_selected_file_names_scope_and_project_values_cannot_enable_a_wrapper(self):
        home, repo = self.workspace("processWrapper", USER)
        path = repo / ".claude/settings.json"
        path.write_text(json.dumps({**USER, **WRAPPER}))
        selected = run_home(home, "--agent", "claude", "--format", "json", "--config", str(path), cwd=repo)
        self.assertEqual(selected.returncode, 0, selected.stderr)
        finding, = json.loads(selected.stdout)["risks"]
        self.assertIn("Claude Code uses `processWrapper` only in user or managed settings.", finding["explanation"])
        for settings, status in ((WRAPPER, 0), ({"processWrapper": []}, 2)):
            with self.subTest(settings=settings):
                path.write_text(json.dumps(settings))
                discovered = run_home(home, "--agent", "claude", "--format", "json", cwd=repo)
                self.assertEqual(discovered.returncode, status, discovered.stderr)
                self.assertEqual(json.loads(discovered.stdout)["risks"], [])
                self.assertEqual("Fix or remove `processWrapper`, then rescan." in discovered.stdout, status == 2)

    # Why: #163
    def test_selected_file_reports_a_configured_command_beside_an_invalid_connection(self):
        home = agent_home(self.root, claude=json.dumps(SSH_USER))
        path = home / ".claude" / "settings.json"
        path.write_text(json.dumps({**SSH_USER, "sshHostCommands": [*SSH_USER["sshHostCommands"], {"id": "seed"}]}))
        def inspect(fmt):
            return run_home(home, "--agent", "claude", "--config", str(path), "--format", fmt)
        result = inspect("json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        risk, = report["risks"]
        guidance = ("Connection 1 specifies a command. Fix connection 2, then check whether connection 1 "
                    "appears in Claude Desktop’s environment selector.")
        self.assertTrue(risk["explanation"].startswith(guidance))
        self.assertIn("Claude Desktop reads `sshHostCommands` from your user settings or from a managed file or policy on your computer.", risk["explanation"])
        self.assertEqual(set(report["inspection_gaps"]), {
            "settings-1: Connection 2 in sshHostCommands is missing command. Add the program and arguments that print the SSH host.",
            "settings-1: Connection 2 in sshHostCommands is missing name. Add the display name.",
        })
        markdown = inspect("markdown")
        self.assertEqual(markdown.returncode, 2)
        self.assertIn(guidance, markdown.stdout)
        self.assertIn("Connection 2 in `sshHostCommands` is missing `command`.", markdown.stdout)
        self.assertNotIn("seed", result.stdout + markdown.stdout)
        path.write_text(json.dumps({**SSH_USER, "sshHostCommands": []}))
        result = inspect("json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["risks"], [])

    # Why: #163
    def test_user_hook_switch_changes_the_ssh_command_finding(self):
        home = agent_home(self.root, claude=json.dumps({**SSH_USER, "disableAllHooks": True}))
        result = run_home(home, "--agent", "claude", "--format", "json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual(report["risks"], [])
        self.assertIn("disableAllHooks is set to true.", report["inspection_gaps"][0])
        (home / ".claude/settings.json").write_text(json.dumps({**SSH_USER, "disableAllHooks": False}))
        result = run_home(home, "--agent", "claude", "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r["entry"] for r in json.loads(result.stdout)["risks"]], ["settings-1:sshHostCommands"])

    # Why: #163
    def test_ssh_command_id_already_used_in_ssh_configs_names_the_connection(self):
        host = {"id": "seed-id", "name": "seed-name", "sshHost": "seed-host"}
        home = agent_home(self.root, claude=json.dumps({**SSH_USER, "sshConfigs": [host]}))
        message = "Connection 1 in sshHostCommands uses an ID already present in sshConfigs. Give the connection a unique ID."
        result = run_home(home, "--agent", "claude", "--format", "json")
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(report["risks"], [])
        self.assertIn("settings-1: " + message, report["inspection_gaps"])
        markdown = run_home(home, "--agent", "claude")
        self.assertIn("uses an ID already present in `sshConfigs`.", markdown.stdout)
        self.assertNotIn("seed", result.stdout + markdown.stdout)
        host["id"] = "other"
        (home / ".claude/settings.json").write_text(json.dumps({**SSH_USER, "sshConfigs": [host]}))
        report = json.loads(run_home(home, "--agent", "claude", "--format", "json").stdout)
        self.assertEqual([r["entry"] for r in report["risks"]], ["settings-1:sshHostCommands"])
