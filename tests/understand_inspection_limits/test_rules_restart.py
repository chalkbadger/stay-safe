import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, closing_line


RESTART = "Restart Codex after editing the rules file."


class RestartTests(ConfigCase, ReportRuns):
    # Why: #1677
    def test_literal_prompt_and_forbidden_rules_get_one_restart_note_without_an_approval(self):
        folder = self.root / ".codex" / "rules"
        folder.mkdir(parents=True)
        for decision in ("prompt", "forbidden"):
            rule = f'prefix_rule(\n pattern=["private-command"],\n decision="{decision}",\n)\n'
            path = self.config(rule * 2 + "unsupported()\n", folder / "default.rules")
            for args in ((), ("--rules", str(path)), (f"--rules={path}",)):
                run = self.run_cli("--agent", "codex", *args, "--format", "json", env={"HOME": str(self.root)})
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                report = json.loads(run.stdout)
                self.assertEqual(sum(RESTART in g for g in report["inspection_gaps"]), 1)
                self.assertNotIn("private-command", run.stdout)
                self.assertNotIn("saved_approval", [r["rule"] for r in report["risks"]])
            report = inspect([], rules_path=path)
            self.assertEqual(len(report["inspection_gaps"]), 1)
            for fmt in ("markdown", "plain", "html", "sarif"):
                output = render(report, fmt)
                self.assertEqual(output.count(RESTART), 1)
                self.assertNotIn("private-command", output)

    # Why: #1677
    def test_comments_allow_rules_and_unsupported_patterns_get_no_restart_note(self):
        text = ('# prefix_rule(pattern=["a"], decision="prompt")\n'
                'prefix_rule(pattern=["git"], decision="allow")\n'
                'prefix_rule(pattern=variable, decision="forbidden")\n')
        report = inspect([], rules_path=self.config(text, "other.rules"))
        self.assertEqual(report["inspection_gaps"], ["rules-1: Rules contain lines that are not inspected."])
        self.assertNotIn(RESTART, render(report))
