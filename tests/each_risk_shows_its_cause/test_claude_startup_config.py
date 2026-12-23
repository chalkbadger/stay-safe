import json

from tests.support import with_claude_finding_titles
from tests.startup_config import CHROME, IDE, KEYS, REMOTE, StartupConfigCase


class ClaudeStartupConfigCauseTests(StartupConfigCase):
    # Why: #483
    def test_startup_findings_name_the_global_config_and_reach(self):
        config = self.home / ".claude"
        self.write_config(dict.fromkeys(KEYS, True), root=config)
        env = {"CLAUDE_CONFIG_DIR": str(config)}
        report = json.loads(self.scan("json", **env).stdout)
        shown = self.scan("markdown", **env).stdout
        self.assertIn("$CLAUDE_CONFIG_DIR/.claude.json", shown)
        findings = self.findings(report)
        for key, words in (
            (CHROME, ("interactive CLI", "signed-in browser")),
            (IDE, ("external terminal", "running IDE")),
            (REMOTE, ("interactive session", "other devices")),
        ):
            with self.subTest(key=key):
                self.assertIn(key, findings)
                risk = findings[key]
                self.assertEqual(risk["entry"], f"global-config:{key}")
                self.assertEqual(risk["configured_evidence"], ["true"])
                self.assertEqual(risk["incidents"], ["I15", "I21"] if key == CHROME else [])
                for phrase in (key, "$CLAUDE_CONFIG_DIR/.claude.json", *words):
                    self.assertIn(phrase, risk["explanation"])
                    self.assertIn(phrase, shown)
        section = with_claude_finding_titles(shown).split("## Claude Code findings", 1)[1].split("## Claude Code not checked", 1)[0]
        blocks = section.split("\n---\n")
        browser, ide, remote = (next(block for block in blocks if f"records `{key}`" in block) for key in KEYS)
        self.assertIn("Related examples", browser)
        self.assertIn("injected into content", browser)
        self.assertIn("neither involved these startup keys", browser)
        self.assertIn("[I15]", browser)
        self.assertIn("[I21]", browser)
        for finding in (ide, remote):
            self.assertNotIn("[I15]", finding)
            self.assertNotIn("[I21]", finding)
