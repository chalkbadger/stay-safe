import json

from tests.support import ConfigCase, agent_home, run_home, section

USER = "`~/.claude/settings.json`"
EXPLANATION = ("claude.ai subscription", "continues it on its own", "up to three times", "How it has gone wrong", "I73")
WORDS = ("claude.ai subscription", "usage limit", "continues it on its own", "up to three times",
         '`"autoContinueAtUsageLimit": false`', "[I73](")
REMINDER = ('On a claude.ai subscription, an open interactive session can resume your task automatically '
            'after a usage limit resets unless you set `"autoContinueAtUsageLimit": false`.')
SPENDING = "Check Claude Code spending: claude.ai/settings/usage or where you pay."


class AutoContinue(ConfigCase):
    def scan(self, user, project=None, format_name="markdown"):
        folder = self.root / f"case-{len(list(self.root.iterdir()))}"
        folder.mkdir()
        home = agent_home(folder, claude=json.dumps(user))
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", format_name, cwd=folder)
        return json.loads(run.stdout) if format_name == "json" else run.stdout

    def user_setup(self, report):
        for group in section(report, "Claude Code setup").split("\n\n"):
            heading, *lines = group.splitlines()
            if USER in heading:
                return lines
        raise AssertionError("The setup section has no group for the user settings file.")

    def markdown_lines(self, report):
        return [line for line in self.user_setup(report) if "autoContinueAtUsageLimit" in line and "I73" in line]

    def json_entries(self, report):
        return [entry for entry in report["catalog"] if "I73" in entry.get("incidents", [])]

    def assert_shown(self, user, project=None):
        line, = self.markdown_lines(self.scan(user, project))
        for words in WORDS:
            self.assertIn(words, line)
        self.assertIn("(reported, not verified)", line)
        self.assert_json_shown(self.scan(user, project, "json"))

    def assert_json_shown(self, report):
        entry, = self.json_entries(report)
        self.assertEqual((entry["source"], entry["name"], entry["kind"]),
                         ("settings-1", "autoContinueAtUsageLimit", "setting"))
        text = " ".join(entry["observations"])
        for words in ("claude.ai subscription", "up to three times", '"autoContinueAtUsageLimit": false'):
            self.assertIn(words, text)
        self.assertIn("I73", report["incident_links"])
        self.assertIn("incidents.md#i73-", report["incident_links"]["I73"])

    def assert_hidden(self, user, project=None):
        markdown = self.scan(user, project)
        report = self.scan(user, project, "json")
        observations = " ".join(note for entry in report["catalog"] for note in entry["observations"])
        setup = section(markdown, "Claude Code setup")
        for words in EXPLANATION:
            self.assertNotIn(words, setup)
            self.assertNotIn(words, observations)
        self.assertEqual(self.json_entries(report), [])
        self.assertNotIn("I73", report["incident_links"])
        return markdown

    # Why: #731
    def test_a_user_file_that_leaves_the_key_out_shows_the_line_when_the_project_does_not_set_it(self):
        for project in (None, {}):
            with self.subTest(project=project):
                self.assert_shown({}, project)

    # Why: #731, #1935
    def test_a_project_read_allowance_moves_default_continuation_advice_out_of_setup(self):
        project = {"permissions": {"allow": ["Read"]}}
        report = self.scan({}, project)
        findings = section(report, "Claude Code findings")
        self.assertIn("setting `settings-2:permissions.allow.1` = `tool: Read;", findings)
        self.assertIn(REMINDER, findings.split("\n\n")[-1])
        self.assert_moved(report, REMINDER, SPENDING, "on (default)")
        for detail in (REMINDER, "v2.1.234 or later", "up to three times", "asks for permissions as usual",
                       "(unapproved workflow resumed) (reported, not verified)"):
            self.assertEqual(report.count(detail), 1, detail)
        value_lines = [line for line in self.user_setup(report) if line.startswith("- Continue after a usage limit")]
        self.assertEqual(value_lines, ["- Continue after a usage limit: on (default)."])
        data = self.scan({}, project, "json")
        self.assert_json_shown(data)
        entry, = self.json_entries(data)
        self.assertEqual(entry["observations"][0], "true (default)")

    # Why: #731
    def test_a_user_file_that_sets_true_shows_the_line_even_when_the_project_sets_the_key(self):
        for project in (None, {"autoContinueAtUsageLimit": False}, {"autoContinueAtUsageLimit": True}):
            with self.subTest(project=project):
                self.assert_shown({"autoContinueAtUsageLimit": True}, project)

    # Why: #731
    def test_a_user_file_that_sets_false_shows_no_line(self):
        for project in (None, {}):
            with self.subTest(project=project):
                self.assert_hidden({"autoContinueAtUsageLimit": False}, project)

    # Why: #731
    def test_a_value_other_than_true_or_false_stays_not_checked_and_shows_no_line(self):
        for user, project in (({"autoContinueAtUsageLimit": "yes"}, None), ({"autoContinueAtUsageLimit": "false"}, None),
                              ({"autoContinueAtUsageLimit": 1}, {}), ({}, {"autoContinueAtUsageLimit": "yes"})):
            with self.subTest(user=user, project=project):
                markdown = self.assert_hidden(user, project)
                gaps = section(markdown, "Claude Code not checked")
                self.assertIn("**Not checked: other settings.**", gaps)
                self.assertIn("autoContinueAtUsageLimit", gaps)
                self.assertNotIn("autoContinueAtUsageLimit", section(markdown, "Claude Code setup"))

    # Why: #731
    def test_a_project_file_that_sets_the_key_turns_the_line_off_when_the_user_file_leaves_it_out(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assert_hidden({}, {"autoContinueAtUsageLimit": value})

    # Why: #731
    def test_the_line_is_never_counted_as_a_finding(self):
        base = {"permissions": {"defaultMode": "default"}}
        on, off = (self.scan({**base, **extra}, None, "json")
                   for extra in ({}, {"autoContinueAtUsageLimit": False}))
        self.assertEqual(len(on["risks"]), len(off["risks"]))
        self.assertFalse(any("I73" in risk["incidents"] for risk in on["risks"]))
        self.assertFalse(any(risk["entry"].endswith("autoContinueAtUsageLimit") for risk in on["risks"]))
        shown, hidden = (self.scan({**base, **extra}) for extra in ({}, {"autoContinueAtUsageLimit": False}))
        self.assertEqual(len(self.markdown_lines(shown)), 1)
        self.assertEqual(shown.splitlines()[2].split(",")[0], hidden.splitlines()[2].split(",")[0])
        self.assertNotIn("I73", section(shown, "Claude Code findings"))

    # Why: #1935
    def test_full_report_puts_the_reset_and_opt_out_after_spending_or_allowance_findings(self):
        allowance = {"allow": ["Edit", "Bash(npm test)"]}
        for mode in (None, "default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"):
            with self.subTest(mode=mode):
                permissions = {**allowance, "defaultMode": mode} if mode else allowance
                report = self.scan({"permissions": permissions})
                self.assertEqual(report.count(REMINDER), 1)
                self.assert_moved(report, REMINDER, SPENDING, "on (default)")
        auto = {"permissions": {"defaultMode": "auto"}, "autoContinueAtUsageLimit": True}
        report = self.scan(auto, {"autoContinueAtUsageLimit": False})
        self.assertIn(f"{SPENDING} {REMINDER}", report)
        self.assert_moved(report, REMINDER, SPENDING, "on")

    def assert_moved(self, report, reminder, spending, value):
        self.assertEqual(report.count('`"autoContinueAtUsageLimit": false`'), 1)
        self.assertEqual(report.count("[I73]("), 1)
        self.assertIn(f"- Continue after a usage limit: {value}.", self.user_setup(report))
        self.assertNotIn("continues it on its own", report)
        line, = [line for line in report.splitlines() if reminder in line]
        if spending in report:
            self.assertIn(f"{spending} {reminder}", line)
        else:
            self.assertIn(f"\n\n{line}\n\n## Claude Code not checked", report)
        for words in ("v2.1.234 or later", "up to three times", "asks for permissions as usual",
                      "[I73](", "incidents.md#i73-", "(reported, not verified)"):
            self.assertIn(words, line)

    # Why: #1935
    def test_no_reminder_without_advice_or_a_positive_continuation_result(self):
        for mode in ("default", "auto"):
            user = {"permissions": {"defaultMode": mode, "allow": ["Bash(npm test)"]}}
            for value in (False, "yes"):
                self.assertNotIn("resume your task", self.scan({**user, "autoContinueAtUsageLimit": value}))
            self.assertNotIn("resume your task", self.scan(user, {"autoContinueAtUsageLimit": True}))
        self.assertNotIn("resume your task", self.scan({"permissions": {"defaultMode": "default"}}))
