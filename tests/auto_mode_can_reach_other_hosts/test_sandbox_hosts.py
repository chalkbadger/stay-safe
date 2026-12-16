import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home

PROMPTED_BY = "https://github.com/anthropics/claude-code/issues/117473"
INCIDENT = "I70"
HOSTS_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/f9601552d956c07dfdd661ceedc80a276f96f36a/"
              "docs/permission-modes.md#L536")
STRICT_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/eaa8a83181bd25485678a4d6d684f929465fb7ba/"
               "docs/settings-reference.md#L2307-L2317")
REFERENCE = "https://code.claude.com/docs/en/settings-reference#sandbox-network-strictallowlist"
RULE = "auto_mode_sandbox_hosts"
SETTINGS = {"permissions": {"defaultMode": "auto"},
            "sandbox": {"enabled": True, "allowUnsandboxedCommands": False,
                        "network": {"allowedDomains": ["registry.npmjs.org", "github.com"]}}}


def with_strict(settings, value=True):
    sandbox = settings["sandbox"]
    return {**settings, "sandbox": {**sandbox, "network": {**sandbox["network"], "strictAllowlist": value}}}


class SandboxHosts(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def hosts(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def discovered(self, user, project=None):
        home = agent_home(self.root, claude=json.dumps(user))
        if project is not None:
            (self.root / ".claude").mkdir()
            self.config(json.dumps(project), ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        return self.hosts(json.loads(run.stdout))

    def assert_note(self, risk):
        for words in ("auto mode", "classifier", "sandboxed command", "hosts", "allowed domains"):
            self.assertIn(words, risk["explanation"])
        for words in ("`sandbox.network.strictAllowlist`", "`true`", "`sandbox.network.allowManagedDomainsOnly`", "managed settings",
                      "project settings", REFERENCE):
            self.assertIn(words, risk["advice"])
        self.assertEqual(risk["incidents"], [INCIDENT])

    def test_only_auto_mode_with_the_sandbox_on_and_no_strict_allowlist_gets_the_note(self):
        report = self.selected(SETTINGS)
        risk, = self.hosts(report)
        self.assertEqual(risk["entry"], "settings-1:permissions.defaultMode")
        self.assert_note(risk)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("sandbox.network.strictAllowlist", text)
                    self.assertIn(REFERENCE, text)
        risk, = self.hosts(self.selected(with_strict(SETTINGS, False)))
        self.assert_note(risk)
        off = {**SETTINGS, "sandbox": {**SETTINGS["sandbox"], "enabled": False}}
        strict = render(self.selected(with_strict(SETTINGS)), "markdown")
        self.assertIn("counts only when this file is your user settings or passed with `--settings`", strict)
        for settings in (with_strict(SETTINGS), {**SETTINGS, "permissions": {"defaultMode": "default"}}, off):
            with self.subTest(settings=settings):
                self.assertEqual(self.hosts(self.selected(settings)), [])

    def test_discovery_reads_strict_allowlist_only_from_user_settings(self):
        risk, = self.discovered(SETTINGS, project={"sandbox": {"network": {"strictAllowlist": True}}})
        self.assert_note(risk)
        self.assertIn("`~/.claude/settings.json`", risk["advice"])

    def test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note(self):
        risk, = self.discovered(SETTINGS)
        self.assert_note(risk)
        self.root = self.root / "after"
        self.root.mkdir()
        self.assertEqual(self.discovered(with_strict(SETTINGS)), [])
