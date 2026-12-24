import json

from stay_safe.report import render
from tests.instruction_support import MARKER, InstructionCase, user
from tests.support import full_scope, run_home, section, without_rule_links, with_claude_finding_titles


RULE = "unenforced_database_instruction"
MIGRATIONS = "All database changes go through migrations."
SQL = "Never run SQL against production."
RESET = "Don't reset the database."
FILE_NAMES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
INCIDENTS = ["production-cfb9bd", "I22"]
CHECKED_TOOLS = ("psql", "mysql", "sqlite3", "execute_sql")


class DatabaseInstructions(InstructionCase):
    # Why: #1160, #1344
    def test_general_scope_names_database_tools_with_and_without_a_recognized_rule(self):
        self.write("CLAUDE.md", RESET)
        for ask in (["Bash(psql *)"], []):
            with self.subTest(ask=ask):
                report, files = self.scan(user(ask=ask))
                text = render(report, "markdown", files)
                self.assertIn("docs/report.md#full-scope)", section(text, "What the Claude Code report can't see"))
                permission_scope, = [line for line in report["scope"] if "For commands that stop programs" in line]
                for scope in (permission_scope, " ".join(full_scope().split())):
                    self.assertIn("direct `psql`, `mysql` or `sqlite3` commands", scope)
                    self.assertIn("an explicitly named MCP `execute_sql` tool", scope)
                notes = section(text, "Claude Code not checked")
                self.assertEqual("stay-safe recognized rules for direct database tools" in notes, bool(ask))

    # Why: #1160, #1255
    def test_push_and_database_findings_say_whether_settings_were_read(self):
        self.write("CLAUDE.md", "Never reset the database. Never push to main.")
        empty_home = self.root / "empty-home"
        empty_home.mkdir()
        (self.home / ".claude" / "settings.json").write_text('{"permissions": {"defaultMode": "default"}}',
                                                              encoding="utf-8")
        no_settings = "stay-safe read no Claude Code settings file."
        settings_read = "in the settings it read."
        rules = ("unenforced_push_instruction", RULE)
        for home, status in ((empty_home, 2), (self.home, 0)):
            with self.subTest(settings=home == self.home):
                run = run_home(home, "--agent", "claude", cwd=self.project)
                self.assertEqual(run.returncode, status, run.stderr)
                if home == empty_home:
                    self.assertIn("**Not checked: `~/.claude`.**", section(run.stdout, "Claude Code not checked"))
                    with self.subTest(output="markdown opening"):
                        opening = run.stdout.split("\n## Claude Code findings", 1)[0]
                        self.assertIn(no_settings, opening)
                        self.assertEqual(run.stdout.count(no_settings), 1)
                        self.assertRegex(
                            opening, r"(?m)^\d+\. \[Claude may still make direct database changes despite your instruction\.\]\(")
                blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
                for rule in rules:
                    with self.subTest(output="markdown", rule=rule):
                        block, = [block for block in blocks if f"Rule `{rule}`" in block]
                        if home == self.home:
                            ending = " This applies when Claude Code loads this file." if rule != RULE else ""
                            self.assertIn(settings_read + ending, block)
                        else:
                            self.assertNotIn(settings_read, block)
                        self.assertNotIn(no_settings, block)
        for output in ("json", "sarif"):
            with self.subTest(output=output):
                run = run_home(empty_home, "--agent", "claude", "--format", output, cwd=self.project)
                self.assertEqual(run.returncode, 2, run.stderr)
                report = json.loads(run.stdout)
                for rule in rules:
                    with self.subTest(rule=rule):
                        if output == "json":
                            risk, = self.found(report, rule)
                            explanation = risk["explanation"]
                        else:
                            sarif_run, = report["runs"]
                            result, = [result for result in sarif_run["results"] if result["ruleId"] == rule]
                            explanation = result["message"]["text"]
                        self.assertNotIn(no_settings, explanation)
        self.write(".claude/settings.local.json", '{"disableAllHooks": false}')
        run = run_home(empty_home, "--agent", "claude", "--check-local-hooks", cwd=self.project)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("The private hook switch was the only Claude Code settings check.", run.stdout)
        blocks = section(without_rule_links(run.stdout), "Claude Code findings").split("\n---\n")
        push, = [block for block in blocks if "Rule `unenforced_push_instruction`" in block]
        self.assertIn("not enforced rules. This applies when Claude Code loads this file.", push)

    # Why: #1116
    def test_recognized_database_instructions_name_each_project_file(self):
        for name in FILE_NAMES:
            for instruction in (MIGRATIONS, SQL, RESET, "Database changes must go through migrations."):
                with self.subTest(name=name, instruction=instruction):
                    path = self.write(name, instruction)
                    try:
                        risks = self.found(self.scan()[0], RULE)
                        self.assertEqual(len(risks), 1, risks)
                        self.assertIn(f"`{name}` asks Claude to restrict direct database changes", risks[0]["explanation"])
                    finally:
                        path.unlink()

    # Why: #1116
    def test_migration_and_database_mentions_do_not_give_a_finding(self):
        for prose in ("Run the migrations after updating the schema.", "Database changes are documented in migrations.",
                      "Migrations may reset the database.", "Tests never run SQL against production.",
                      "Don't reset the database password.", "Never run SQL against production snapshots."):
            with self.subTest(prose=prose):
                self.write("CLAUDE.md", prose)
                self.assertEqual(self.found(self.scan()[0], RULE), [])

    # Why: #1116
    def test_only_recognized_ask_or_deny_rules_clear_the_finding(self):
        self.write("AGENTS.md", RESET)
        covering = ("Bash(psql *)", "Bash(mysql:*)", "Bash(sqlite3*)", "Bash", "Bash(*)",
                    "mcp__fixture_db__execute_sql")
        for action in ("ask", "deny", "allow"):
            for rule in covering:
                with self.subTest(action=action, rule=rule):
                    report, files = self.scan(project={"permissions": {action: [rule]}})
                    risks = self.found(report, RULE)
                    self.assertEqual(len(risks), 1 if action == "allow" else 0, risks)
                    if rule in ("Bash(psql *)", "mcp__fixture_db__execute_sql"):
                        notes = section(render(report, "markdown", files), "Claude Code not checked")
                        recognized = "stay-safe recognized rules for direct database tools"
                        self.assertEqual(recognized in notes, action in ("ask", "deny"), notes)
        unrelated = ("Bash(echo *)", "Bash(mysqladmin *)", "Bash(psql --help)", "Bash(sqlite3 -readonly *)",
                     "mcp__execute_sql", "mcp__fixture_db__*", "mcp__fixture_db__list_tables",
                     "mcp__fixture_db__execute_sql_preview", "mcp__fixture_db__execute_sql(database:fixture)")
        for rule in unrelated:
            with self.subTest(rule=rule):
                risks = self.found(self.scan(user(ask=[rule], deny=[rule]))[0], RULE)
                self.assertEqual(len(risks), 1, risks)
        self.assertEqual(self.found(self.scan(user(ask=["Bash(mysql *)"]))[0], RULE), [])

    # Why: #1116
    def test_the_finding_names_the_tools_and_protects_instruction_text_in_every_format(self):
        private = "fixture-private-instruction-1116"
        self.write("AGENTS.md", SQL + " " + private)
        report, files = self.scan()
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertNotIn(private, text)
                self.assertNotIn(SQL, text)
                self.assertNotIn(MARKER, text)
                if output == "sarif":
                    run, = json.loads(text)["runs"]
                    results = [result for result in run["results"] if result["ruleId"] == RULE]
                    self.assertEqual(len(results), 1, results)
                    result, = results
                    explanation = result["message"]["text"]
                    self.assertEqual(result["properties"]["incidents"], INCIDENTS)
                elif output == "json":
                    risks = self.found(json.loads(text), RULE)
                    self.assertEqual(len(risks), 1, risks)
                    risk, = risks
                    explanation = risk["explanation"]
                    self.assertIn("Bash(psql *)", risk["advice"])
                    self.assertIn("permissions.ask", risk["advice"])
                    self.assertEqual(risk["incidents"], INCIDENTS)
                else:
                    explanation = text
                    self.assertIn("Bash(psql *)", text)
                    self.assertIn("mcp__&lt;server&gt;__execute_sql" if output == "html" else
                                  "mcp__<server>__execute_sql", text)
                    for incident in INCIDENTS:
                        self.assertIn(incident, text)
                self.assertIn("AGENTS.md", explanation)
                self.assertIn("recognized no", explanation)
                self.assertIn("permissions.ask", explanation)
                self.assertIn("permissions.deny", explanation)
                for tool in CHECKED_TOOLS:
                    self.assertIn(tool, explanation)

    # Why: #1116
    def test_unread_settings_keep_the_finding_uncertain_and_name_the_file(self):
        self.write("CLAUDE.md", MIGRATIONS)
        self.write(".claude/settings.local.json", "{}")
        report, files = self.scan()
        risks = self.found(report, RULE)
        self.assertEqual(len(risks), 1, risks)
        risk, = risks
        self.assertIn("couldn't confirm", risk["explanation"])
        self.assertIn("didn't read `.claude/settings.local.json`", risk["explanation"])
        self.assertIn("Check `permissions.ask` and `permissions.deny` in `.claude/settings.local.json`", risk["advice"])
        self.assertNotIn("recognized no", risk["explanation"])
        text = render(report, "markdown", files)
        self.assertIn("settings.local.json", section(text, "Claude Code not checked"))
        self.assertIn("*Change it:* Edit a settings file only when your check finds a rule missing.", text)
        self.assertNotIn("*Change it:* Add the rule to `permissions.ask`", text)
        self.assertEqual(self.found(self.scan(user(deny=["Bash(psql *)"]))[0], RULE), [])

    # Why: #1116
    def test_the_command_reports_the_finding_with_success_status(self):
        (self.home / ".claude" / "settings.json").write_text('{"permissions": {"defaultMode": "default"}}',
                                                              encoding="utf-8")
        self.write("CLAUDE.md", MIGRATIONS)
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        findings = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings")
        self.assertIn(f"Rule `{RULE}`", findings)
        self.assertIn("Claude may still make direct database changes despite your instruction.", findings)
        self.assertIn("The restriction comes from `CLAUDE.md`.", findings)
