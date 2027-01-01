from contextlib import redirect_stderr, redirect_stdout
import io
import json
import re

from stay_safe.claude_report import inspect
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import with_claude_finding_titles
from tests.support import ConfigCase, closing_line, REPORT, agent_home, copy_checkout, run_checkout, run_home


VALUE = "ordinary-synthetic-value"
FORMS = ("mysql -p{}", 'curl -u "alice:{}"', 'curl -H "Authorization: Bearer {}"',
         "_TOKEN={} ./client", "APP_TOKEN={} ./client", "env _SECRET={} ./client", "SERVICE_SECRET={} ./client")
LOCATION = "settings-1:permissions.allow."


def settings(commands, **permissions):
    return json.dumps({"permissions": {"defaultMode": "default", "allow": commands, **permissions}})


def bash(command):
    return f"Bash({command})"


def warned(report):
    return [r["entry"] for r in report["risks"] if "may contain a credential" in r["explanation"]]


class ClaudeSavedCredentials(ConfigCase):
    # Why: #430
    def test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible(self):
        for form in FORMS:
            with self.subTest(form=form):
                pair = [bash(form.format(v)) for v in (VALUE, "${MY_VALUE}")]
                report = inspect([self.config(settings(pair))])
                self.assertEqual(warned(report), [LOCATION + "1"])
                self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "saved_approval"],
                                 [LOCATION + "1", LOCATION + "2"])

    # Why: #430
    def test_similar_commands_without_a_stored_credential_keep_only_their_approval(self):
        for command in ("ssh -p2222 example.invalid", "mysql -p", 'curl -u alice:"$DB_PASSWORD"',
                        "echo mysql -pplain", "curl -H 'X-Example: Bearer plain'",
                        "git log -p", "mysql -- -pplain", "git -u reader:plain", "curl -T /a:b", 'echo "APP_TOKEN=plain"', "mysql -p*",
                        "mysql -pplain*", "mysql -pplain*:*", "mysql -ppl:*ain"):
            with self.subTest(command=command):
                report = inspect([self.config(settings([bash(command)]))])
                self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]], [("saved_approval", LOCATION + "1")])
                self.assertEqual(warned(report), [])
                self.assertNotIn("secret-free", json.dumps(report).lower())

    # Why: #430
    def test_warning_tracks_its_original_list_position_even_with_competing_rules(self):
        suspect = bash(FORMS[1].format(VALUE))
        first = self.config(settings([suspect]), "first.json")
        for key in ("ask", "deny"):
            for index, rules in ((2, ["WebFetch", suspect, None]), (3, [None, "WebFetch", suspect])):
                with self.subTest(key=key, index=index):
                    second = self.config(settings(rules, **{key: [suspect]}), "second.json")
                    report = inspect([first, second])
                    self.assertEqual(warned(report), [LOCATION + "1", f"settings-2:permissions.allow.{index}"])
                    self.assertTrue(any(f"permissions.{key}" in g for g in report["inspection_gaps"]))
                    self.assertTrue(any("must be written as text" in g for g in report["inspection_gaps"]))

    # Why: #430
    def test_each_output_locates_the_rule_and_keeps_its_private_contents_out(self):
        path = self.config(settings([bash("git status"), bash(f'curl -u secret-user:{VALUE} --private-flag')]))
        checkout = copy_checkout(self.root / "checkout")
        args = ("--agent", "claude", "--config", str(path))
        for fmt in ("plain", "markdown", "json", "sarif", "save"):
            with self.subTest(fmt=fmt):
                if fmt == "plain":
                    terminal = io.StringIO()
                    with patch.object(terminal, "isatty", return_value=True), redirect_stdout(terminal), redirect_stderr(io.StringIO()):
                        self.assertEqual(main(["--full", *args]), 0)
                    output = terminal.getvalue()
                else:
                    options = ("--save",) if fmt == "save" else ("--format", fmt)
                    run = run_checkout(checkout, *args, *options, cwd=checkout)
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                    output = (checkout / REPORT).read_text(encoding="utf-8") if fmt == "save" else run.stdout
                for private in (VALUE, "secret-user", "--private-flag", str(path)):
                    self.assertNotIn(private, output)
                warning = "Rule 2 in permissions.allow may contain a credential"
                if fmt == "json":
                    rows = [(r["entry"], r["explanation"]) for r in json.loads(output)["risks"]]
                elif fmt == "sarif":
                    rows = [(r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"], r["message"]["text"])
                            for r in json.loads(output)["runs"][0]["results"]]
                else:
                    if fmt == "save":
                        opening = output.split('id="what-claude-can-do-without-asking-you"', 1)[1].split("<h2", 1)[0]
                        titles = dict(re.findall(r'<a href="#claude-code-finding-(\d+)">([^<]*)</a>', opening))
                        visible = re.sub(r"<[^>]*>", "", output)
                        visible = re.sub(r"(?m)^(Claude Code finding (\d+)\n)",
                                         lambda match: match[1] + titles.get(match[2], "") + "\n", visible)
                    else:
                        visible = with_claude_finding_titles(output)
                    detail = visible.split("Claude Code findings", 1)[1].split("Claude Code not checked", 1)[0]
                    blocks = re.split(r"Claude Code finding \d+\n", detail)[1:]
                    rows = [(re.search(r"setting `?(settings-\d+:permissions\.allow\.\d+)", block)[1],
                             block.split("How it has gone wrong", 1)[0]) for block in blocks]
                self.assertEqual([(entry, warning in lead) for entry, lead in rows],
                                 [(LOCATION + "1", False), (LOCATION + "2", True)])
                self.assertFalse(any("may contain a credential" in lead for _, lead in rows[:1]))

    # Why: #430
    def test_discovery_warns_for_files_read_and_selecting_the_local_file_checks_its_approvals(self):
        one = settings([bash(FORMS[0].format(VALUE))])
        home = agent_home(self.root, claude=one)
        folder = self.root / "work/.claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text(one, encoding="utf-8")
        local = folder / "settings.local.json"
        local.write_text(settings([bash("git status"), bash(FORMS[0].format(VALUE))]), encoding="utf-8")

        def scan(*args):
            return run_home(home, "--agent", "claude", *args, "--format", "json", cwd=folder.parent)

        discovery = scan()
        self.assertEqual((discovery.returncode, discovery.stderr), (2, closing_line(discovery.stdout)))
        report = json.loads(discovery.stdout)
        self.assertTrue(any("settings.local.json" in g and "not inspected" in g for g in report["inspection_gaps"]))
        self.assertEqual(warned(report), [LOCATION + "1", "settings-2:permissions.allow.1"])
        selected = scan("--config", ".claude/settings.local.json")
        self.assertEqual((selected.returncode, selected.stderr), (0, ""))
        self.assertEqual(warned(json.loads(selected.stdout)), [LOCATION + "2"])

    # Why: #430, #1345
    def test_a_trailing_colon_wildcard_warns_like_a_space_wildcard(self):
        for form in FORMS:
            for deny in ([], ["Bash"]):
                with self.subTest(form=form, deny=deny):
                    command = form.format(VALUE)
                    rules = [bash(command + ":*"), bash(command + " *"), bash(command)]
                    report = inspect([self.config(settings(rules, deny=deny))])
                    self.assertEqual(warned(report), [LOCATION + "1", LOCATION + "2", LOCATION + "3"])
                    colon, space = (r for r in report["risks"] if r["entry"] in (LOCATION + "1", LOCATION + "2"))
                    self.assertEqual(colon["configured_evidence"], space["configured_evidence"])
                    self.assertEqual(colon["explanation"].replace("Rule 1 ", "Rule 2 "), space["explanation"])
                    self.assertEqual(any("blocks all Bash commands" in r.get("title", "") for r in report["risks"]), bool(deny))
        reference = [bash(FORMS[0].format("${MY_VALUE}") + ":*"), bash("mysql -p:*"), bash("git status:*")]
        self.assertEqual(warned(inspect([self.config(settings(reference))])), [])

    # Why: #430
    def test_every_format_keeps_a_colon_wildcard_value_out_and_never_asks_an_agent_to_show_the_rule(self):
        path = self.config(settings([bash(f"mysql -p{VALUE}:*")], deny=["Bash"]))
        checkout = copy_checkout(self.root / "checkout")
        args = ("--agent", "claude", "--config", str(path))
        for options in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif"), ("--save",)):
            with self.subTest(options=options):
                if options:
                    run = run_checkout(checkout, *args, *options, cwd=checkout)
                    output = (checkout / REPORT).read_text(encoding="utf-8") if options == ("--save",) else run.stdout
                    errors = run.stderr
                else:
                    terminal, problems = io.StringIO(), io.StringIO()
                    with patch.object(terminal, "isatty", return_value=True), redirect_stdout(terminal), redirect_stderr(problems):
                        self.assertEqual(main(["--full", *args]), 0)
                    output, errors = terminal.getvalue(), problems.getvalue()
                self.assertIn("may contain a credential", output)
                self.assertNotIn(VALUE, output + errors)
                self.assertNotIn("Show me rule 1", output)

    # Why: #1880
    def test_login_shapes_distinguish_known_tokens_from_guesses_and_references(self):
        for form in (*FORMS, "PGPASSWORD={} psql", "env DB_PASSWORD={} client", "api_key={} client",
                     "export DB_PASSWORD={}", "AWS_SECRET_ACCESS_KEY={} client", 'curl -H"Authorization: Bearer {}"',
                     "client --password {}", "client --password={}", "client --token {}", "client --token={}",
                     "curl --header='Authorization: Basic {}'", "wget --header 'Authorization: Bearer {}'",
                     "git clone https://reader:{}@example.invalid/repo?view=1", "client postgres://user:{}@db.invalid"):
            with self.subTest(form=form):
                values = (VALUE, "ghp_SyntheticOrchidFern123456789012345678",
                          "$KEY", "${KEY}", "$(read-key)", "`read-key`", "<token>", "YOUR_TOKEN_HERE",
                          "{{password}}", "%KEY%", "REDACTED", "REPLACE_ME", "***", "some?", "", "''")
                rules = [bash(form.format(value)) for value in values]
                rows = inspect([self.config(settings(rules))])["risks"]
                self.assertEqual([r["entry"] for r in rows if "contain" in r["explanation"]],
                                 [LOCATION + "1", LOCATION + "2"])
                self.assertIn("may contain a credential", rows[0]["explanation"])
                self.assertIn("contains a credential", rows[1]["explanation"])

    # Why: #1880
    def test_token_and_login_in_one_approval_warn_once_and_options_need_values(self):
        for command in ("client npm_" + "Orchid" * 6, "client sk-syntheticOrchidFern123456789", "client --key=github_pat_syntheticOrchidFern123456789",
                        "client --token=ghp_SyntheticOrchidFern123456789012345678 --password second"):
            with self.subTest(command=command):
                rows = inspect([self.config(settings([bash(command)]))])["risks"]
                self.assertEqual([(r["entry"], "contains a credential" in r["explanation"]) for r in rows],
                                 [(LOCATION + "1", True)])
        for command in ("client " + "ghp_" + "a" * 11, "client --zone asia-southeast1-b", "client --token=ghp_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
                        "client --token --quiet", "client --password", "client -- --token text",
                        "git clone git@host.invalid:project", "curl https://user@host.invalid",
                        "client --token=*", "echo 'DB_PASSWORD=literal'", "curl -H 'Authorization: Bearer'"):
            with self.subTest(command=command):
                rows = inspect([self.config(settings([bash(command)]))])["risks"]
                self.assertNotIn("contain a credential", json.dumps(rows))
                self.assertNotIn("contains a credential", json.dumps(rows))

    # Why: #1880
    def test_tracking_hint_follows_the_selected_file_without_starting_git(self):
        import subprocess
        from stay_safe.report import render
        from tests.support import hang_guard
        data = settings([bash("client --password=OrchidSynthetic")])
        paths = [self.config(data, name) for name in ("first.json", "second.json")]
        for args in (("init", "-q"), ("add", "second.json")):
            subprocess.run(["git", *args], cwd=self.root, check=True, timeout=hang_guard())
        with patch("subprocess.Popen", side_effect=AssertionError("scan started a process")):
            for selected in (paths, paths[::-1]):
                report = inspect(selected)
                rows = json.loads(render(report, "json"))["risks"]
                self.assertEqual([(r["entry"], "may already be shared" in r["explanation"]) for r in rows],
                                 [(f"settings-{i}:permissions.allow.1", path == paths[1])
                                  for i, path in enumerate(selected, 1)])
                for fmt in ("markdown", "plain", "html", "sarif"):
                    with self.subTest(fmt=fmt):
                        output = render(report, fmt)
                        self.assertIn("Git tracks", output)
                        self.assertIn("may already be shared", output)
                        self.assertNotIn("Orchid", output)

        blob = subprocess.check_output(["git", "rev-parse", ":second.json"], cwd=self.root, timeout=hang_guard()).strip().decode()
        for args in (("add", "-N", "first.json"), ("update-index", "--add", "--cacheinfo", "120000", blob, "first.json")):
            with self.subTest(operation=args[0]):
                subprocess.run(["git", *args], cwd=self.root, check=True, timeout=hang_guard())
                text = render(inspect(paths[:1]), "markdown")
                self.assertIn("may contain a credential", text)
                self.assertNotIn("Git tracks", text)

        third = self.config(data, "third.json")
        subprocess.run(["git", "add", "third.json"], cwd=self.root, check=True, timeout=hang_guard())
        report = inspect([*paths, third])
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                output = render(report, fmt)
                if fmt == "sarif":
                    output = " ".join(row["message"]["text"] for row in json.loads(output)["runs"][0]["results"])
                self.assertEqual(output.count("may already be shared"), 1)
                self.assertEqual(output.count("Revoke logins"), 1)
                self.assertIn("Git: settings-2: 1 rule may contain a credential.", output)
                self.assertIn("Git: settings-3: 1 rule may contain a credential.", output)
                self.assertNotIn("Git: settings-1", output)

    # Why: #1880
    def test_known_login_survives_quoting_and_unsupported_shell_syntax(self):
        token = "sk-ant-api03-" + "OrchidFern" * 3
        commands = ["curl -H 'x-api-key: {}'", "client 'prefix {} suffix'", "curl -d '{{\"other\":\"{}\"}}'",
                    "curl https://example.invalid/path?query={}&n=2", "client && send --key {}",
                    "client -- {}", "client # {}", "echo \\; send {}", "client --token guess | send {}"]
        rules = [bash(command.format(token)) for command in commands]
        rows = inspect([self.config(settings(rules))])["risks"]
        self.assertEqual([r["entry"] for r in rows if "contains a credential" in r["explanation"]],
                         [LOCATION + str(i) for i in range(1, len(rules) + 1)])
        self.assertNotIn("Orchid", json.dumps(rows))

    # Why: #1880
    def test_possible_login_in_headers_json_and_sshpass_requires_a_literal(self):
        for form in ("curl -H 'X-Api-Key: {}'", 'curl --header "X-Auth-Token: {}"', "sshpass -p {} ssh example.invalid",
                     """curl -d '{{"name":"reader","password":"{}"}}'""", """client '{{"token": "{}"}}'"""):
            with self.subTest(form=form):
                empty = "''" if form.startswith("sshpass") else ""
                rules = [bash(form.format(v)) for v in (VALUE, "$TOKEN", "$(cat f)", "YOUR_TOKEN", "***", empty, "<token>")]
                self.assertEqual(warned(inspect([self.config(settings(rules))])), [LOCATION + "1"])
        for separator in (";", "&&", "|", "\n"):
            with self.subTest(separator=separator):
                rule = bash("echo ok " + separator + " TOKEN=" + VALUE + " run")
                self.assertEqual(warned(inspect([self.config(settings([rule]))])), [LOCATION + "1"])
        controls = ["client $TOKEN", "echo $(cat f)", "client --token YOUR_TOKEN", "mysql -p", "client --max-tokens 500",
                    "git show " + "ab34" * 10, "git clone ssh://git@github.com/example/project", "client --password-file x",
                    "ssh -p 2222 host", "sshpass -p", "curl -H 'X-Trace: ordinary'", "client --token $(cat f)"]
        rows = inspect([self.config(settings([bash(c) for c in controls]))])["risks"]
        self.assertEqual([r["entry"] for r in rows if "credential" in r["explanation"]], [])

    # Why: #1974
    def test_embedded_logins_and_mysql_paths_require_literal_values(self):
        for form in ('Bash(DB_PASSWORD={} npm start)', 'Bash(ssh web "DB_PASSWORD={} npm start")',
                     "PowerShell($env:API_KEY='{}'; node app.js)", "PowerShell($env:API_KEY = '{}')",
                     'Bash(curl -d "username=me&password={}" http://localhost:3000/login)',
                     'Bash("C:/Program Files/MySQL/bin/mysql.exe" -u root -p{})',
                     r'Bash("C:\Program Files\MySQL\mysql.exe" -p{})', 'Bash(mysql.exe -p{})',
                     'Bash(tool --api-key {})', 'Bash(tool --api-key={})',
                     """Bash(ssh host "env SERVICE_SECRET='{}' run")""",
                     r'Bash(tool \; send "token={}&other=ok")'):
            with self.subTest(form=form):
                rules = [form.format(v) for v in (VALUE, "$DB_PASSWORD", "<password>", "your-password", "***", "", "%KEY%")]
                self.assertEqual(warned(inspect([self.config(settings(rules))])), [LOCATION + "1"])
        quiet = ["grep password= app.conf", "cat password=reset.md", 'cat "password=reset.md"', "cat ./password=reset.md",
                 'tool --token "$TOKEN"', """curl -d '{"password":""}'""", "echo 'prefix APP_TOKEN=plain'",
                 'echo "DB_PASSWORD=plain"', "ssh.exe -p2222", "notmysql.exe -pplain", "mysql.exe -p plain",
                 "tool -- --api-key=plain", "tool --api-key-file path", "tool -- --api-key plain", "tool --api-key --help"]
        self.assertEqual(warned(inspect([self.config(settings([bash(c) for c in quiet]))])), [])
        expressions = [bash(r'python3 -c "print(\"DB_PASSWORD=\" + secrets.token_hex(16))"'),
                       'PowerShell($env:API_TOKEN = [System.Environment]::GetEnvironmentVariable("API_TOKEN", "User"))',
                       bash('node -e "const token=await auth.signIn()"'), bash('print("ADMIN_API_KEY=", repr(x))'),
                       bash('tool token=([^&]+)'), bash('dbPassword := ""')]
        literals = ["PowerShell($env:API_TOKEN = 'await')", """Bash(ssh web "DB_PASSWORD='auth.signIn()' run")""",
                    """Bash(ssh web "DB_PASSWORD='+' run")""", "PowerShell($env:API_TOKEN = '[System.Environment]::value')"]
        self.assertEqual(warned(inspect([self.config(settings(expressions + literals))])),
                         [LOCATION + str(i) for i in range(7, 11)])

    # Why: #1974
    def test_storage_warning_keeps_both_positions_across_modes_without_granting_powershell(self):
        rules = ["PowerShell(Get-Date)", "PowerShell($env:API_KEY='orchid-value'; node app.js)",
                 'Bash(ssh web "DB_PASSWORD=orchid-value npm start")']
        for mode in ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"):
            with self.subTest(mode=mode):
                report = inspect([self.config(settings(rules, defaultMode=mode, deny=["Bash"]))])
                self.assertCountEqual(warned(report), [LOCATION + "2", LOCATION + "3"])
                self.assertTrue(any("PowerShell" in gap for gap in report["inspection_gaps"]))
                row, = [r for r in report["risks"] if r["entry"] == LOCATION + "2" and r["rule"] == "saved_approval"]
                self.assertIn("tool: PowerShell", row["configured_evidence"])
                self.assertNotIn("decision", row)
                self.assertNotRegex(json.dumps(row), "Bash|skip prompts|without asking|blocked by deny|orchid-value")

    # Why: #1974
    def test_private_rule_text_stays_out_of_each_output_and_errors(self):
        path = self.config(settings(["PowerShell($env:API_KEY='orchid-value'; private-script)",
                                     'Bash(ssh private-host "DB_PASSWORD=fern-value private-command")']))
        checkout = copy_checkout(self.root / "checkout")
        for fmt in ("plain", "markdown", "json", "sarif", "save"):
            with self.subTest(fmt=fmt):
                args = ["--agent", "claude", "--config", str(path)]
                if fmt == "plain":
                    terminal, errors = io.StringIO(), io.StringIO()
                    with patch.object(terminal, "isatty", return_value=True), redirect_stdout(terminal), redirect_stderr(errors):
                        self.assertEqual(main(["--full", *args]), 2)
                    output, extra = terminal.getvalue(), errors.getvalue()
                else:
                    options = ("--save",) if fmt == "save" else ("--format", fmt)
                    run = run_checkout(checkout, *args, *options, cwd=checkout)
                    self.assertEqual(run.returncode, 2)
                    output = (checkout / REPORT).read_text(encoding="utf-8") if fmt == "save" else run.stdout
                    extra = run.stdout + run.stderr
                self.assertNotRegex(output + extra, "orchid|fern-value|private-script|private-host|private-command|DB_PASSWORD|env:API_KEY")
                self.assertNotIn("Commands covered by allow rule 1", output)
                for number in (1, 2):
                    self.assertIn(f"Rule {number} in permissions.allow may contain a credential", output)

    # Why: #1974
    def test_long_malformed_approval_finishes_and_finds_a_later_field(self):
        command = "tool '" + ("_" * 120000) + " " + ("token=?" * 12000) + ("token=&" * 12000) + "password=orchid-value"
        path = self.config(settings([bash(command)]))
        run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", "json")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertNotIn("orchid", run.stdout)
        self.assertEqual(warned(json.loads(run.stdout)), [LOCATION + "1"])

    # Why: #1974
    def test_discovery_keeps_user_project_and_managed_storage_positions(self):
        import sys
        from stay_safe import claude
        from stay_safe.report import render
        rules = ["PowerShell(Get-Date)", "PowerShell($env:API_KEY='orchid-value')",
                 'Bash(ssh web "DB_PASSWORD=fern-value npm start")']
        document = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                          {"permissions": {"allow": rules}})
        paths = [self.config(settings(rules), name) for name in ("user.json", "project.json")]
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            report = inspect(paths, discovered=True, scopes=["user", "project"],
                             discovered_files={"settings-1": "user", "settings-2": "project"})
            managed = inspect([self.config(settings([]), "empty.json")], discovered=True, scopes=["user"],
                              discovered_files={"settings-1": "user"})
        self.assertIn("managed-policy-1: permissions.allow contains PowerShell rules; "
                      "only the peer-message check evaluates what they allow.", managed["inspection_gaps"])
        self.assertCountEqual(warned(managed), ["managed-policy-1:permissions.allow.2", "managed-policy-1:permissions.allow.3"])
        self.assertCountEqual(warned(report), [f"{source}:permissions.allow.{number}"
                                               for source in ("settings-1", "settings-2", "managed-policy-1")
                                               for number in (2, 3)])
        text = render(report, "markdown")
        self.assertIn("managed-settings.json", text)
        self.assertNotRegex(text, "orchid-value|fern-value")

    # Why: #1974
    def test_redirected_and_escaped_passwords_warn_but_a_format_slot_stays_quiet(self):
        commands = ['echo "DB_PASSWORD=blue-harbor-42" > .env', 'tool "password=%s"',
                    r'tool \"Password=blue-harbor-42\"', 'printf "password=%s" "$VALUE" > .env',
                    'printf "password=blue-harbor-42" > .env', 'printf "password=blue-harbor-42"',
                    'echo "DB_PASSWORD=blue-harbor-42"', 'printf "password=%s" "$VALUE"',
                    'echo "DB_PASSWORD=blue-harbor-42 > .env"', "printf 'password=blue-harbor-42 > .env'"]
        self.assertEqual(warned(inspect([self.config(settings([bash(c) for c in commands]))])),
                         [LOCATION + "1", LOCATION + "3", LOCATION + "5"])
