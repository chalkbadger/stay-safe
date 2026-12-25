import json
import tempfile
from pathlib import Path

from tests.support import ConfigCase, full_scope, run_home, section


SPEND = ("Nothing in the settings files stay-safe reads limits what Claude Code can spend, and stay-safe can't see "
         "whether your account has a spend limit. You set one in claude.ai "
         "[Settings > Usage](https://claude.ai/settings/usage) on a Pro, Max or Ultra plan, in your organization's "
         "[admin settings](https://claude.ai/admin-settings/usage) on a Team or Enterprise plan, as a "
         "[workspace spend limit](https://platform.claude.com/docs/en/build-with-claude/workspaces#workspace-limits) "
         "in the Claude Console when you pay with an API key, and with your cloud provider's "
         "[budget controls](https://code.claude.com/docs/en/costs#cloud-providers) on Amazon Bedrock, Google Cloud "
         "or Microsoft Foundry. `--max-budget-usd` and `--max-turns` limit only `claude -p` runs. This scan leaves "
         "those flags unchecked.")
HEADING = "What the Claude Code report can't see"
LIMIT_STATES = ("limit is set", "no spend limit", "you have a limit", "has no limit", "limit is on", "limit is off")


class SpendLimitScopeTests(ConfigCase):
    def scan(self, where, text, *formats, **env):
        base = Path(tempfile.mkdtemp(dir=self.root))
        home, project = base / "home", base / "project"
        (home / ".claude").mkdir(parents=True)
        (project / ".claude").mkdir(parents=True)
        selected = []
        if where == "user":
            (home / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        elif where == "project":
            (project / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        else:
            path = base / "settings.json"
            path.write_text(text, encoding="utf-8")
            selected = ["--config", str(path)]
        return [run_home(home, "--agent", "claude", *selected, "--format", output, cwd=project, **env)
                for output in formats]

    # Why: #445, #1344
    def test_every_claude_code_report_says_its_settings_cannot_limit_spending(self):
        cases = {
            "auto mode in user settings": ("user", '{"permissions":{"defaultMode":"auto"}}', {}),
            "empty user settings": ("user", "{}", {}),
            "selected file": ("config", '{"permissions":{"defaultMode":"default"}}', {}),
            "cloud scan": ("project", '{"permissions":{"defaultMode":"default"}}', {"CLAUDE_CODE_REMOTE": "true"}),
        }
        for name, (where, text, env) in cases.items():
            with self.subTest(case=name):
                markdown, data = self.scan(where, text, "markdown", "json", **env)
                limits = section(markdown.stdout, HEADING).splitlines()
                self.assertNotIn("- " + SPEND, limits)
                self.assertIn("docs/report.md#full-scope)", "\n".join(limits))
                self.assertEqual(" ".join(full_scope().split()).count(SPEND), 1)
                self.assertEqual(json.loads(data.stdout)["scope"].count(SPEND), 1)

    # Why: #445
    def test_the_report_does_not_say_whether_a_limit_is_set(self):
        markdown, data = self.scan("user", '{"permissions":{"defaultMode":"auto"}}', "markdown", "json")
        for output in (markdown.stdout, data.stdout):
            with self.subTest(output=output[:20]):
                rest = output.replace(SPEND, "").replace(json.dumps(SPEND)[1:-1], "")
                self.assertNotIn("spend limit", rest.lower())
                self.assertNotIn("budget", rest.lower())
                for state in LIMIT_STATES:
                    self.assertNotIn(state, output.lower())
