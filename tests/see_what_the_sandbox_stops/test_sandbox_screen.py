from stay_safe.report import inspect, render
from stay_safe.short_report import short_lines
from tests.see_what_the_sandbox_stops.test_sandbox_decisions import BASE, SOURCES, UNKNOWN
from tests.support import ConfigCase, section


SESSION = "This session may differ: check /status in Codex."
USER = BASE + 'approvals_reviewer = "user"\n'
NEVER = USER.replace("on-request", "never")


class SandboxScreen(ConfigCase):
    # Why: #1966
    def test_two_rows_keep_the_answer_and_session_check_but_move_read_details_to_full(self):
        for data, answer, detail in (
                (USER, "When Codex wants to leave its sandbox: You decide.", "Ordinary project reads"),
                (USER.replace("user", "auto_review"), "When Codex wants to leave its sandbox: Another AI decides.",
                 "Ordinary project reads"),
                (BASE, f"When Codex wants to leave its sandbox: {UNKNOWN}", "0.180.0"),
                (NEVER, "Codex never asks. Requests to leave its sandbox: Blocked.", "outside writable roots"),
                (USER.replace("workspace-write", "danger-full-access"), "Codex is set to run commands with full access.",
                 "Ordinary project reads"),
                (NEVER.replace("workspace-write", "danger-full-access"),
                 "Codex never asks. Commands are set to run with full access.", "No approval requests"),
                (USER.replace("user", "invalid"), f"Codex sandbox: {UNKNOWN} Fix the config error first.",
                 "Correct the config error first."),
                ('profile = "other"\n' + USER, f"Codex sandbox: {UNKNOWN} Check the profile selector.",
                 "Check the profile selector.")):
            with self.subTest(data=data):
                report = inspect([self.config(data)])
                lines, _ = short_lines([(report, {})])
                self.assertEqual(lines[:2], [answer, SESSION], SOURCES)
                self.assertLessEqual(max(map(len, lines)), 80)
                self.assertNotIn("project reads", "\n".join(lines).lower())
                self.assertNotIn("0.180.0", "\n".join(lines))
                full = section(render(report, "markdown"), "Sandbox decisions")
                self.assertIn(detail, full)
                self.assertIn("Check /status in Codex CLI", full)

    # Why: #1966
    def test_unsupported_policy_names_what_to_check_and_leaves_other_snapshots_separate(self):
        for policy in ("untrusted", "on-failure", "invalid"):
            with self.subTest(policy=policy):
                bad = self.config(USER.replace("on-request", policy))
                good = self.config(USER, "good.toml")
                one = inspect([bad])
                lines, _ = short_lines([(one, {})])
                self.assertEqual(lines[:2], [f"Codex: {UNKNOWN} Check approval_policy.", SESSION])
                self.assertNotIn("You decide.", "\n".join(lines))
                self.assertNotIn("sandbox_decisions", one)
                both = inspect([bad, good])
                lines, _ = short_lines([(both, {})])
                self.assertEqual(lines[:3], [f"config-1: {UNKNOWN} Check approval_policy.",
                                             "config-2: When Codex wants to leave its sandbox: You decide.", SESSION])
                self.assertEqual(set(both["sandbox_decisions"]), {"config-2"})
