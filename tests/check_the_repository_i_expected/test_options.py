from tests.expected_repo_support import MATCH, MISMATCH, ExpectedRepoCase
from tests.support import FEEDBACK

INVALID = "--expect-repo needs OWNER/REPO, a GitHub owner and repository name.\n" + FEEDBACK
REFUSED = "--expect-repo checks this checkout. Use it without --config, --rules, --workspace or --startup-summary.\n" + FEEDBACK
ONE = "Name one repository with --expect-repo.\n" + FEEDBACK


class ExpectRepoOptionTests(ExpectedRepoCase):
    def refused(self, *args, message, cwd=None):
        result = self.scan(*args, cwd=cwd, status=1)
        self.assertEqual((result.stdout, result.stderr), ("", message))

    # Why: #1913
    def test_files_rules_and_the_startup_summary_refuse_the_option(self):
        settings = self.northh / ".claude" / "settings.json"
        for args in (("--agent", "claude", "--config", str(settings)), ("--rules", str(settings)),
                     ("--agent", "claude", "--startup-summary"), ("--startup-summary", "--agent", "claude")):
            with self.subTest(args=args[:3]):
                self.refused(*args, "--expect-repo", "north/demo", message=REFUSED)

    # Why: #1913
    def test_a_workspace_in_another_checkout_refuses_the_option(self):
        (self.northh / ".codex").mkdir()
        (self.northh / ".codex" / "config.toml").write_text('approval_policy = "never"\n', encoding="utf-8")
        for agents in (("--agent", "codex"), ()):
            with self.subTest(agents=agents):
                self.refused(*agents, "--workspace", str(self.northh), "--expect-repo", "north/demo", "--format", "json",
                             cwd=self.north, message=REFUSED)

    # Why: #1913
    def test_a_value_that_is_not_owner_and_repository_is_a_usage_error_that_does_not_repeat_it(self):
        for value in ("north", "north/demo/extra", "https://github.com/north/demo", "github.com/north/demo",
                      "north/demo.git", "north/demo/", "north/de mo", "north/", "/demo", "",
                      "north/..", "north/.", "nor_th/demo", "north/demø"):
            with self.subTest(value=value):
                self.refused("--agent", "claude", "--expect-repo", value, message=INVALID)
        self.refused("--agent", "claude", "--expect-repo=-north/demo", message=INVALID)
        self.refused("--agent", "claude", "--expect-repo", "north/demo", "--expect-repo", "north/demo", message=ONE)

    # Why: #1913
    def test_an_equals_sign_or_a_unique_prefix_reaches_the_same_option(self):
        for args in (("--expect-repo=north/demo",), ("--expect", "north/demo"), ("--expect-r=north/demo",)):
            with self.subTest(args=args):
                self.assert_once(self.scan("--agent", "claude", *args, status=3).stdout, MISMATCH)
                self.assert_once(self.scan("--agent", "claude", *args, cwd=self.north, status=0).stdout, MATCH)
        self.assert_once(self.scan("--agent", "claude", "--expect-repo", "north/demo.dot_dash-1", status=3).stdout, MISMATCH)

    # Why: #1913
    def test_the_rescan_commands_keep_the_option_with_a_placeholder(self):
        screen = self.scan("--agent", "claude", "--expect-repo", "north/demo", status=3).stdout
        self.assertIn("See it all: stay-safe --agent claude --expect-repo OWNER/REPO --full", screen.splitlines())
        self.assert_private(screen)
