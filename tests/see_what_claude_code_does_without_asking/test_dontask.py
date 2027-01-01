import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from stay_safe.short_report import short_lines
from tests.instruction_support import InstructionCase

RULES = ["Bash(git push *)", "Bash(rm *)", "mcp__github__create_issue_comment"]
APPROVED = "Already approved."
UNKNOWN = "We couldn't determine who decides."
DOCS = "https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode"


class DontAsk(InstructionCase):
    # Why: #1956
    def test_saved_rules_keep_their_decisions_when_each_command_is_closed_separately(self):
        for blocked in ([], ["Bash(git push:*)"], ["Bash(rm *)"], ["Bash"]):
            with self.subTest(blocked=blocked):
                report, files = self.scan({"permissions": {"defaultMode": "dontAsk", "allow": RULES, "deny": blocked}})
                answers = [risk["decision"] for risk in report["risks"]]
                self.assertEqual(answers, ["Blocked." if blocked and blocked[0] in ("Bash", "Bash(git push:*)") else APPROVED,
                                           "Blocked." if blocked and blocked[0] in ("Bash", "Bash(rm *)") else APPROVED,
                                           APPROVED], DOCS)
                if not blocked:
                    lines, targets = short_lines([(report, files)])
                    self.assertIn("without asking you", lines[0])
                    self.assertIn("Publish code", "\n".join(lines))
                    self.assertIn("Delete files", "\n".join(lines))
                    self.assertTrue(targets)
                    for fmt in ("plain", "markdown", "html", "json", "sarif"):
                        self.assertIn(APPROVED, render(report, fmt, files))
                        self.assertNotIn("couldn't determine who decides", render(report, fmt, files))

    # Why: #1956
    def test_dontask_ask_overrides_allow_unless_a_hook_or_unread_file_leaves_it_open(self):
        settings = {"permissions": {"defaultMode": "dontAsk", "allow": RULES[:1], "ask": RULES[:1]}}
        hook = {"type": "command", "command": "fictional-hook"}
        for project, expected in (({}, "Blocked."), ({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [hook]}]}},
                                                    UNKNOWN), ({"permissions": {"allow": 42}}, UNKNOWN),
                                  ({"hooks": {"PreToolUse": "unchecked"}}, UNKNOWN),
                                  ({"permissions": {"deny": ["Bash( *)"]}}, UNKNOWN),
                                  ({"enabledPlugins": {"fictional@fixture": True}}, UNKNOWN)):
            with self.subTest(project=project):
                report, _ = self.scan(settings, project)
                grant, = self.found(report, "saved_approval")
                self.assertEqual(grant["decision"], expected, DOCS)

    # Why: #1956
    def test_selected_snapshots_keep_their_own_ask_decision(self):
        paths = [self.config(json.dumps({"permissions": {"defaultMode": mode, "allow": RULES[:1], "ask": RULES[:1] if mode == "dontAsk" else []}}),
                             mode + ".json") for mode in ("default", "dontAsk")]
        self.assertEqual([risk["decision"] for risk in self.found(inspect(paths), "saved_approval")],
                         [APPROVED, "Blocked."], DOCS)

    # Why: #1956
    def test_mcp_ask_takes_precedence_without_promising_a_prompt(self):
        report, files = self.scan({"permissions": {"defaultMode": "dontAsk", "allow": RULES, "ask": RULES}})
        for risk in report["risks"]:
            self.assertEqual(risk["decision"], "Blocked.", DOCS)
        full = render(report, "plain", files)
        self.assertIn("Blocked.", full)
        for phrase in ("asks first", "makes Claude Code ask", "keep Claude Code asking", "could require approval"):
            self.assertNotIn(phrase, full)

    # Why: #1956
    def test_dontask_keeps_the_fourth_approval_in_overflow(self):
        report, files = self.scan({"permissions": {"defaultMode": "dontAsk", "allow": [*RULES, "Bash(python *)"]}})
        lines, targets = short_lines([(report, files)])
        self.assertIn("Your agent can do 4 risky things without asking you:", lines, DOCS)
        self.assertEqual(sum(line.startswith(("1. ", "2. ", "3. ")) for line in lines), 3)
        self.assertIn("1 more like these.", lines)
        self.assertTrue(targets)
