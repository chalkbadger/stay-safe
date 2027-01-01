from html import unescape
import re

from stay_safe import claude_report
from stay_safe.report import render
from tests.overview_lists_findings_first.test_who_decides import hook, settings
from tests.support import ConfigCase, agent_home, run_home


RULES = ["Bash(rm *)", "Bash(git push *)", "Bash(curl *)", "WebFetch"]
HOOK = "Check PreToolUse: matcher group 1, hook 1."
LOCAL = "Check .claude/settings.local.json (not read)."


class SharedAnswers(ConfigCase):
    # Why: #1966
    def test_the_same_hook_answer_appears_once_per_selected_snapshot(self):
        data = settings(RULES, hooks=hook("PreToolUse"))
        paths = [self.config(data, name) for name in ("first.json", "second.json")]
        for number in (1, 2):
            report = claude_report.inspect(paths[:number])
            for fmt in ("plain", "markdown", "html"):
                with self.subTest(fmt=fmt, number=number):
                    text = unescape(re.sub("<[^>]*>", "", render(report, fmt))).replace("*", "")
                    self.assertEqual(text.count(HOOK), number)
                    self.assertNotIn("Who decides: As in", text)
                    self.assertEqual(text.count("Who decides: Already approved."), number)

    # Why: #1966
    def test_skipped_local_settings_share_one_note_but_a_hook_still_gets_its_answer(self):
        project = self.root / "project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.local.json").write_text("{}", encoding="utf-8")
        home = agent_home(self.root, claude="{}")
        for hooks in (None, hook("PreToolUse")):
            (home / ".claude/settings.json").write_text(settings(RULES, hooks=hooks), encoding="utf-8")
            for agents in (("--agent", "claude"), ()):
                with self.subTest(agents=agents, hook=bool(hooks)):
                    run = run_home(home, *agents, "--format", "markdown", cwd=project)
                    self.assertEqual(run.returncode, 2, run.stderr)
                    self.assertEqual(run.stdout.count("It can change who decides."), 1)
                    self.assertIn("`.claude/settings.local.json`. It can change who decides.", run.stdout)
                    self.assertNotIn(LOCAL, run.stdout)
                    self.assertEqual(run.stdout.count(HOOK), int(bool(hooks)))
                    self.assertNotIn("Who decides:* As in", run.stdout)

    # Why: #1966
    def test_a_file_that_may_not_load_keeps_the_open_answer_with_the_finding(self):
        home = agent_home(self.root, claude=settings(RULES))
        folder = self.root / "project" / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.local.json").write_text("{}", encoding="utf-8")
        (folder / "settings.json").write_text('{"permissions":{"deny":false}}', encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--full", cwd=folder.parent)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("Claude Code may skip .claude/settings.json", run.stdout.replace("`", ""))
        self.assertNotIn("It can change who decides.", run.stdout)
        findings = run.stdout.split("## Claude Code findings")[1].split("## Claude Code not checked")[0]
        self.assertIn("*Who decides:* We couldn't determine who decides. " + LOCAL, findings)
        self.assertNotIn("*Who decides:* Already approved.", findings)
