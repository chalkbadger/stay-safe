import json
import re
import subprocess
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, fixture_pythonpath, hang_guard, run_home


SOURCE = "harnesses/claude-code.md, permissions.ask and permissions.deny coverage and saved shell prompts"
PSQL = "Bash(psql *)"
DATABASE = "postgresql://fixture-role:fixture-password@fixture-database.invalid/fixture"
PRIVATE = ("--secret-option", DATABASE, "fixture-role", "fixture-password", "fixture-database.invalid")
PAIR = re.compile(r"(?im)^[^\n]*(?:psql[^\n]*DATABASE_URL|DATABASE_URL[^\n]*psql)")


class DatabaseClient(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def settings(self, name, *, allow=(), ask=(), deny=(), database=False):
        settings = {"permissions": {"defaultMode": "default", "allow": list(allow),
                                    "ask": list(ask), "deny": list(deny)}}
        if database:
            settings["env"] = {"DATABASE_URL": DATABASE}
        return self.config(json.dumps(settings), name)

    def scan(self, *args, expected_status=0):
        result = run_home(self.home, *args, cwd=self.project, STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual(result.returncode, expected_status, result.stderr)
        self.assertFalse(any(value in result.stdout or value in result.stderr for value in PRIVATE),
                         "Report exposed private database connection details")
        return result.stdout

    def selected(self, *files, output="markdown", expected_status=0):
        args = [arg for path in files for arg in ("--config", str(path))]
        return self.scan("--agent", "claude", *args, "--format", output, expected_status=expected_status)

    # Why: #1915
    def test_the_full_report_joins_only_evidence_from_one_settings_context(self):
        allow = self.settings("allow.json", allow=[PSQL])
        env = self.settings("env.json", database=True)
        narrow = self.settings("narrow.json", allow=["Bash(psql --help)"], database=True)
        for files in ((allow,), (env,), (allow, env), (env, allow), (narrow,)):
            with self.subTest(files=[file.name for file in files]):
                report = self.selected(*files)
                self.assertNotRegex(report, PAIR)
                if env in files or narrow in files:
                    self.assertIn("DATABASE_URL", report)

        both = self.settings("both.json", allow=[PSQL], database=True)
        report = self.selected(both)
        self.assertRegex(report, PAIR)
        self.assertIn("Already approved.", report)
        self.assertRegex(report, r"(?i)(whether|permissions)[^.\n]*(changes|write)[^.\n]*unknown")
        self.assertIn("permissions.ask", report)
        self.assertIn(PSQL, report)

    # Why: #1915
    def test_changing_the_rule_changes_who_decides_and_keeps_credential_evidence(self):
        path = self.settings("settings.json", allow=[PSQL], database=True)
        suggestion = self.selected(path)
        with self.subTest(field="suggestion"):
            self.assertIn(PSQL, suggestion)
            self.assertIn("permissions.ask", suggestion)
        for field, decision in (("ask", "You decide."), ("deny", "Blocked.")):
            with self.subTest(field=field):
                settings = json.loads(path.read_text(encoding="utf-8"))
                settings["permissions"][field] = [PSQL]
                path.write_text(json.dumps(settings), encoding="utf-8")
                report = self.selected(path)
                self.assertRegex(report, PAIR)
                self.assertIn(decision, report)
                self.assertIn(decision, next(line for line in report.splitlines() if PAIR.search(line)), SOURCE)
                self.assertNotIn("Already approved.", report)
                self.assertIn("plain text", report)
                settings["permissions"][field] = []
                path.write_text(json.dumps(settings), encoding="utf-8")

    # Why: #1915
    def test_default_screen_names_the_pair_and_shareable_formats_keep_it_private(self):
        path = self.settings("settings.json", allow=[PSQL], database=True)
        agent_home(self.root, claude=path.read_text(encoding="utf-8"))
        for output in ("markdown", "json", "sarif"):
            with self.subTest(output=output):
                report = self.selected(path, output=output)
                if output == "json":
                    report = "\n".join(json.dumps(risk) for risk in json.loads(report)["risks"])
                elif output == "sarif":
                    report = "\n".join(json.dumps(result) for run in json.loads(report)["runs"]
                                       for result in run["results"])
                self.assertRegex(report, PAIR)
                self.assertIn("Already approved.", report)

        with self.subTest(output="html"):
            html = render(inspect([path]), "html")
            self.assertFalse(any(value in html for value in PRIVATE))
            self.assertRegex(html, PAIR)
            self.assertIn("Already approved.", html)

        first = self.screen("--agent", "claude")
        self.assertNotIn("can't tell how risky", first)

    def screen(self, *args):
        trap = """
import runpy, sys
def guard(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.exec", "os.system", "os.posix_spawn"):
        raise AssertionError(event)
sys.addaudithook(guard)
runpy.run_module("stay_safe", run_name="__main__")
"""
        first = subprocess.run(
            [sys.executable, "-B", "-c", trap, *args, "--include-private"],
            cwd=self.project, env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "PYTHONPATH": fixture_pythonpath(), "STAY_SAFE_TEST_NO_NETWORK": "1"},
            capture_output=True, text=True, timeout=hang_guard(),
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertFalse(any(value in first.stdout or value in first.stderr for value in PRIVATE))
        first = first.stdout
        approved = bool(re.search(r"(?m)^\d+\. (Claude: )?Run psql ", first))
        detail = "could use the database login in your settings" if approved else "DATABASE_URL"
        self.assertRegex(first, "Run psql[^\n]*" + detail)
        self.assertLessEqual(len(first.splitlines()), 24)
        self.assertTrue(all(len(line) <= 80 for line in first.splitlines()))
        for word in ("psql", detail):
            self.assertEqual(first.count(word), 1, first)
        return first

    # Why: #1915
    def test_combined_screen_keeps_the_pair_in_three_actions_with_overflow(self):
        path = self.settings("settings.json", allow=[PSQL, "Bash(npm install *)", "Bash(git push *)",
                                                    "Bash(curl *)"], database=True)
        agent_home(self.root, claude=path.read_text(encoding="utf-8"), codex=('approval_policy="on-request"\nsandbox_mode="read-only"\n'
                   'shell_environment_policy={inherit="none"}'))
        screen = self.screen()
        self.assertIn("Claude:", screen)
        self.assertEqual(len(re.findall(r"^\d+\. ", screen, re.M)), 3, screen)
        self.assertIn("1 more like these", screen)

    # Why: #1915
    def test_discovered_user_and_project_sources_and_unread_local_settings(self):
        agent_home(self.root, claude=json.dumps({"env": {"DATABASE_URL": DATABASE}}))
        folder = self.project / ".claude"
        folder.mkdir()
        (folder / "settings.json").write_text(json.dumps({"permissions": {"allow": [PSQL]}}), encoding="utf-8")
        for unread in (False, True):
            with self.subTest(unread=unread):
                if unread:
                    (folder / "settings.local.json").write_text("{", encoding="utf-8")
                report = self.scan("--agent", "claude", "--include-private", expected_status=2 if unread else 0)
                self.assertIn("plain text", report)
                self.assertIn("~/.claude/settings.json", report)
                self.assertIn(".claude/settings.json", report.replace("~/.claude/settings.json", ""))
                self.assertRegex(report, PAIR)
                self.assertIn("We couldn't determine who decides." if unread else "Already approved.", report)
                if unread:
                    self.assertNotIn("Already approved.", report)
                    self.assertIn("settings.local.json", report)

    # Why: #1915
    def test_wildcards_and_competing_rules_leave_an_independent_runner(self):
        agent_home(self.root, claude="{}")
        for rule, ask, deny, answer in (
            ("Bash(psql:*)", [], [], "Already approved."),
            ("Bash(psql*)", [], [], "Already approved."),
            (PSQL, [PSQL], [], "You decide."),
            (PSQL, [], [PSQL], "Blocked."),
            (PSQL, [PSQL], [PSQL], "Blocked."),
            (PSQL, [], ["Bash(psql --secret-option *)"], "We couldn't determine who decides."),
        ):
            with self.subTest(rule=rule, answer=answer):
                path = self.settings("settings.json", allow=[rule, "Bash(python *)"], ask=ask, deny=deny, database=True)
                report = self.selected(path, expected_status=2 if "--secret-option" in str(deny) else 0)
                self.assertIn("plain text", report)
                self.assertRegex(report, PAIR)
                self.assertIn(answer, next(line for line in report.splitlines() if PAIR.search(line)), SOURCE)
                self.assertIn("python", report)
                if ask or deny == [PSQL]:
                    (self.home / ".claude/settings.json").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
                    screen = self.screen("--agent", "claude")
                    self.assertIn("Run any code", screen)
                    self.assertIn("python", screen)
                    self.assertIn(answer, screen)
                    self.assertNotRegex(screen, r"(?m)^\d+\. Run psql")

    # Why: #1915
    def test_scrub_leaves_storage_visible_without_claiming_inheritance(self):
        path = self.config(json.dumps({"permissions": {"allow": [PSQL]},
                                       "env": {"DATABASE_URL": DATABASE, "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}}))
        report = self.selected(path)
        self.assertIn("plain text", report)
        self.assertIn("only when it recognizes", report)
        self.assertNotRegex(report, PAIR)

    # Why: #1915
    def test_a_project_override_changes_which_address_commands_could_receive(self):
        agent_home(self.root, claude=self.settings("user.json", allow=[PSQL], database=True).read_text(encoding="utf-8"))
        folder = self.project / ".claude"
        folder.mkdir()
        for env, paired in (({"DATABASE_URL": ""}, False), ({"DATABASE_URL": "second-private-address"}, True),
                            ({"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1"}, False)):
            with self.subTest(names=list(env), paired=paired):
                (folder / "settings.json").write_text(json.dumps({"env": env}), encoding="utf-8")
                report = self.scan("--agent", "claude", "--include-private")
                self.assertNotIn("second-private-address", report)
                self.assertIn("plain text", report)
                self.assertEqual(len(PAIR.findall(report)), int(paired))
                if paired:
                    self.assertIn("Already approved.", next(line for line in report.splitlines() if PAIR.search(line)))
                else:
                    self.assertNotIn("gets `DATABASE_URL` from", report)

    # Why: #1915
    def test_moving_the_approval_to_ask_keeps_the_direct_decision(self):
        path = self.settings("moved.json", ask=[PSQL], database=True)
        report = self.selected(path)
        self.assertRegex(report, PAIR)
        self.assertIn("You decide.", report)
        self.assertIn("plain text", report)

    # Why: #1915
    def test_non_enabling_scrub_values_keep_the_address_available(self):
        for value in ("false", "true", 0):
            with self.subTest(value=value):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [PSQL]},
                                               "env": {"DATABASE_URL": DATABASE, claude.ENV_SCRUB: value}}))
                report = self.selected(path)
                self.assertIn("gets `DATABASE_URL` from `env`", report)
                self.assertRegex(report, PAIR)
                self.assertIn("Already approved.", report)

    # Why: #1915
    def test_unread_local_file_leaves_the_same_credential_evidence_with_or_without_psql(self):
        agent_home(self.root, claude="{}")
        folder = self.project / ".claude"
        folder.mkdir()
        (folder / "settings.local.json").write_text("{", encoding="utf-8")
        for allow in ([], [PSQL]):
            with self.subTest(allow=allow):
                user = self.settings("user.json", allow=allow, database=True)
                (self.home / ".claude/settings.json").write_text(user.read_text(encoding="utf-8"), encoding="utf-8")
                report = self.scan("--agent", "claude", "--include-private", expected_status=2)
                self.assertIn("settings.local.json", report)
                self.assertIn("gets `DATABASE_URL` from `env`", report)
                if allow:
                    self.assertIn("We couldn't determine who decides.", report)
                    self.assertNotIn("Already approved.", report)

    # Why: #1915
    def test_managed_client_rule_points_to_the_administrator(self):
        user = self.settings("user.json", database=True)
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", {"permissions": {"allow": [PSQL]}})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            report = inspect([user], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        self.assertIn("managed-policy-1:permissions.allow.1", [r["entry"] for r in report["risks"]])
        grant, = [r for r in report["risks"] if r["entry"] == "managed-policy-1:permissions.allow.1"]
        for text in (grant["advice"], render(report, "markdown")):
            self.assertIn("Ask your administrator to add `Bash(psql *)` to `permissions.ask`", text)
            self.assertIn("managed-settings.json", text)
            self.assertNotIn("ask Claude Code", text)

    # Why: #1915
    def test_direct_client_limit_leaves_the_wider_prefix_approval_visible(self):
        for field, answer in (("ask", "You decide."), ("deny", "Blocked.")):
            with self.subTest(field=field):
                path = self.settings("prefix.json", allow=["Bash(psql*)"], database=True, **{field: [PSQL]})
                risks = json.loads(self.selected(path, output="json"))["risks"]
                approval = next(item for item in risks if item["entry"] == "settings-1:permissions.allow.1")
                credential = next(item for item in risks if item["entry"] == "settings-1:env")
                self.assertEqual(approval["decision"], "Already approved.", SOURCE)
                self.assertIn("Direct `psql`", credential["explanation"])
                self.assertIn(answer, credential["explanation"], SOURCE)

    # Why: #1915, #1927, #1956
    def test_dontask_resolves_direct_client_rules_while_plan_stays_open(self):
        docs = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"
        agent_home(self.root, claude="{}")
        path = self.home / ".claude/settings.json"
        unknown = "We couldn't determine who decides."
        for mode in ("dontAsk", "plan"):
            for rules in ({"allow": [PSQL]}, {"ask": [PSQL]}, {"allow": [PSQL], "deny": [PSQL]}):
                path.write_text(json.dumps({"permissions": {"defaultMode": mode, **rules},
                                            "env": {"DATABASE_URL": DATABASE}}), encoding="utf-8")
                approved = "allow" in rules and "deny" not in rules and mode == "dontAsk"
                expected = unknown if mode == "plan" else "Already approved." if approved else "Blocked."
                with self.subTest(mode=mode, rules=rules, output="selected"):
                    report = self.selected(path)
                    self.assertIn(expected, next(line for line in report.splitlines() if PAIR.search(line)), docs)
                    self.assertEqual("Already approved." in report, approved)
                with self.subTest(mode=mode, rules=rules, output="short"):
                    screen = self.screen("--agent", "claude")
                    pair = next(line for line in screen.splitlines() if "Run psql" in line)
                    if approved:
                        self.assertIn("without asking you", screen, docs)
                        self.assertRegex(pair, r"^\d+\. Run psql")
                    else:
                        self.assertIn(expected, pair, docs)
                        self.assertNotRegex(screen, r"(?m)^\d+\. Run psql")
