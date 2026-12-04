import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, INCOMPLETE, REPORT, agent_home, copy_checkout, run_checkout, run_home


VALUE = "ordinary-synthetic-value"
FORMS = ("mysql -p{}", 'curl -u "alice:{}"', 'curl -H "Authorization: Bearer {}"',
         "_TOKEN={} ./client", "APP_TOKEN={} ./client", "SERVICE_SECRET={} ./client")
LOCATION = "settings-1:permissions.allow."


def settings(commands, **permissions):
    return json.dumps({"permissions": {"defaultMode": "default", "allow": commands, **permissions}})


def bash(command):
    return f"Bash({command})"


def warned(report):
    return [r["entry"] for r in report["risks"] if "may contain a credential" in r["explanation"]]


class ClaudeSavedCredentials(ConfigCase):
    def test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible(self):
        for form in FORMS:
            with self.subTest(form=form):
                pair = [bash(form.format(v)) for v in (VALUE, "${MY_VALUE}")]
                report = inspect([self.config(settings(pair))])
                self.assertEqual(warned(report), [LOCATION + "1"])
                self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "saved_approval"],
                                 [LOCATION + "1", LOCATION + "2"])

    def test_similar_commands_without_a_stored_credential_keep_only_their_approval(self):
        for command in ("ssh -p2222 example.invalid", "mysql -p", 'curl -u alice:"$DB_PASSWORD"',
                        "echo mysql -pplain", "curl -H 'X-Example: Bearer plain'",
                        "git log -p", 'echo "APP_TOKEN=plain"', "mysql -p*"):
            with self.subTest(command=command):
                report = inspect([self.config(settings([bash(command)]))])
                self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]], [("saved_approval", LOCATION + "1")])
                self.assertEqual(warned(report), [])
                self.assertNotIn("secret-free", json.dumps(report).lower())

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

    def test_each_output_locates_the_rule_and_keeps_its_private_contents_out(self):
        path = self.config(settings([bash("git status"), bash(f'curl -u secret-user:{VALUE} --private-flag')]))
        checkout = copy_checkout(self.root / "checkout")
        for fmt in ("plain", "markdown", "json", "sarif", "save"):
            with self.subTest(fmt=fmt):
                if fmt == "plain":
                    output = render(inspect([path]), "plain")
                else:
                    options = ("--save",) if fmt == "save" else ("--format", fmt)
                    run = run_checkout(checkout, "--agent", "claude", "--config", str(path), *options, cwd=checkout)
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                    output = (checkout / REPORT).read_text(encoding="utf-8") if fmt == "save" else run.stdout
                for private in (VALUE, "secret-user", "--private-flag", str(path)):
                    self.assertNotIn(private, output)
                self.assertIn("Rule 2 in permissions.allow may contain a credential", output)
                self.assertIn(LOCATION + "2", output)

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
        self.assertEqual((discovery.returncode, discovery.stderr), (2, INCOMPLETE))
        report = json.loads(discovery.stdout)
        self.assertTrue(any("settings.local.json" in g and "not inspected" in g for g in report["inspection_gaps"]))
        self.assertEqual(warned(report), [LOCATION + "1", "settings-2:permissions.allow.1"])
        selected = scan("--config", ".claude/settings.local.json")
        self.assertEqual((selected.returncode, selected.stderr), (0, ""))
        self.assertEqual(warned(json.loads(selected.stdout)), [LOCATION + "2"])
