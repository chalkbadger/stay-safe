from tests.nothing_in_my_setup_changes.process_support import setup_with_programs, trapped_run
from tests.support import REPORT, ConfigCase

CODEX = ("Your `PreToolUse` hooks can start a program on your computer.",
         "Your `github` MCP server can start a program on your computer.",
         "Your `notify` setting can start a program on your computer.")
CLAUDE = ("The `files` MCP server in `.mcp.json` starts a program on your computer.",
          "runs a command hook on your computer: on `SessionStart`",
          "can run the command from your user settings to update your status line.")


class StartsNoProgramTests(ConfigCase):
    def test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program(self):
        self.require_no_system_folder()
        home, project, rules, checkout = setup_with_programs(self.root)
        cases = [
            ("Codex scan", ["--agent", "codex"], 2, CODEX),
            ("Claude Code scan", ["--agent", "claude"], 2, CLAUDE),
            ("rules file", ["--rules", str(rules)], 0, ("rules-1:prefix_rule.1",)),
            ("both agents, saved", ["--save"], 2, CODEX + CLAUDE + ("Saved the formatted report. Open it with: ",)),
            ("environment names", ["--check-env"], 0, ("This command received GH_TOKEN.",)),
        ]
        for number, (name, args, status, shown) in enumerate(cases):
            with self.subTest(run=name):
                run, record = trapped_run(checkout, home, project, self.root / f"record-{number}.json", *args,
                                          env={"GH_TOKEN": "fixture-value"})
                self.assertEqual(record, {"started": [], "status": status}, run.stderr)
                for text in shown:
                    self.assertIn(text, run.stdout)
        self.assertTrue((checkout / REPORT).is_file())
