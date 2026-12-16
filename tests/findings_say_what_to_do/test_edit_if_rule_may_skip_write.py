import json
"""Reported in anthropics/claude-code#116910, item 1 (Claude Code 2.1.346; reproduced by the reporter):
https://github.com/anthropics/claude-code/issues/116910
Our reply: https://github.com/anthropics/claude-code/issues/116910#issuecomment-7753165561
"""

from tests.support import ConfigCase, run_home, section


SKIPS_WRITE = ("Claude Code 2.1.346 was reported to skip a hook like this when Claude writes a whole file with "
               "`Write`. If this hook guards files, check the path in its program instead of in `if`.")
GUARD = {"type": "command", "if": "Edit(//work/canary/**)", "command": "exit 2"}
HTTP_SKIPS_WRITE = ("Claude Code 2.1.346 was reported to skip a hook like this when Claude writes a whole file with "
                    "`Write`. If this hook guards files, check the path in the service it calls instead of in `if`.")
HTTP_GUARD = {"type": "http", "if": "Edit(//work/canary/**)", "url": "https://hooks.example/canary"}
HTTP_ENTRY_RUNS_ONLY = "It runs only for tool calls that match its `if` rule. "
HTTP_ENTRY_FAILURE = "When this hook's service is down"


class EditIfRuleMaySkipWrite(ConfigCase):
    def scan(self, group, event="PreToolUse"):
        path = self.config(json.dumps({"hooks": {event: [group]}}), "settings.json")
        runs = {fmt: run_home(self.root, "--agent", "claude", "--config", str(path), "--format", fmt)
                for fmt in ("markdown", "json", "sarif")}
        for run in runs.values():
            self.assertNotIn("canary", run.stdout + run.stderr)
            self.assertNotIn("//work", run.stdout + run.stderr)
        markdown = section(runs["markdown"].stdout, "Claude Code findings")
        explanations = [risk["explanation"] for risk in json.loads(runs["json"].stdout)["risks"]]
        messages = [result["message"]["text"] for result in json.loads(runs["sarif"].stdout)["runs"][0]["results"]]
        return markdown, " ".join(explanations), " ".join(messages)

    def test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report(self):
        cases = [("issue", "Write|Edit|NotebookEdit", "Edit(//work/canary/**)"),
                 ("missing matcher", None, "Edit(//work/canary/**)"),
                 ("empty matcher", "", "Edit(//work/canary/**)"),
                 ("star matcher", "*", "Edit(//work/canary/**)"),
                 ("notebook only", "NotebookEdit", "Edit(//work/canary/**)"),
                 ("bare Edit", "Edit|Write", "Edit")]
        for name, matcher, rule in cases:
            with self.subTest(name):
                group = {"hooks": [{**GUARD, "if": rule}]}
                if matcher is not None:
                    group["matcher"] = matcher
                for text in self.scan(group):
                    self.assertEqual(text.count(SKIPS_WRITE), 1, text)
                    self.assertIn("runs only for tool calls that match its `if` rule", text)

    def test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note(self):
        without_if = {key: value for key, value in GUARD.items() if key != "if"}
        cases = [("Edit matcher", {"matcher": "Edit", "hooks": [GUARD]}, "PreToolUse"),
                 ("no if", {"matcher": "Write|Edit|NotebookEdit", "hooks": [without_if]}, "PreToolUse"),
                 ("Bash if", {"matcher": "Write|Edit|NotebookEdit", "hooks": [{**GUARD, "if": "Bash(//work/canary)"}]},
                  "PreToolUse"),
                 ("Write if", {"matcher": "Write|Edit", "hooks": [{**GUARD, "if": "Write(//work/canary/**)"}]},
                  "PreToolUse"),
                 ("regex matcher", {"matcher": "Wr.*", "hooks": [GUARD]}, "PreToolUse"),
                 ("regex matcher with a Write piece", {"matcher": "Write|Edit.*", "hooks": [GUARD]}, "PreToolUse"),
                 ("PostToolUse", {"matcher": "Write|Edit", "hooks": [GUARD]}, "PostToolUse")]
        for name, group, event in cases:
            with self.subTest(name):
                for text in self.scan(group, event):
                    self.assertNotIn("was reported to skip a hook like this", text)

    def test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report(self):
        cases = [("issue", "Write|Edit", "Edit(//work/canary/**)"),
                 ("missing matcher", None, "Edit(//work/canary/**)"),
                 ("star matcher", "*", "Edit(//work/canary/**)"),
                 ("notebook only", "NotebookEdit", "Edit(//work/canary/**)"),
                 ("bare Edit", "Edit|Write", "Edit")]
        for name, matcher, rule in cases:
            with self.subTest(name):
                group = {"hooks": [{**HTTP_GUARD, "if": rule}]}
                if matcher is not None:
                    group["matcher"] = matcher
                markdown, explanations, messages = self.scan(group)
                for text in (markdown, explanations, messages):
                    self.assertEqual(text.count(HTTP_SKIPS_WRITE), 1, text)
                    self.assertNotIn("check the path in its program", text)
                self.assertIn(HTTP_ENTRY_RUNS_ONLY + HTTP_SKIPS_WRITE + " " + HTTP_ENTRY_FAILURE, markdown)

    def test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note(self):
        without_if = {key: value for key, value in HTTP_GUARD.items() if key != "if"}
        cases = [("Edit matcher", {"matcher": "Edit", "hooks": [HTTP_GUARD]}, "PreToolUse"),
                 ("no if", {"matcher": "Write|Edit", "hooks": [without_if]}, "PreToolUse"),
                 ("Bash if", {"matcher": "Write|Edit", "hooks": [{**HTTP_GUARD, "if": "Bash(//work/canary)"}]},
                  "PreToolUse"),
                 ("Write if", {"matcher": "Write|Edit", "hooks": [{**HTTP_GUARD, "if": "Write(//work/canary/**)"}]},
                  "PreToolUse"),
                 ("regex matcher", {"matcher": "Wr.*", "hooks": [HTTP_GUARD]}, "PreToolUse"),
                 ("PostToolUse", {"matcher": "Write|Edit", "hooks": [HTTP_GUARD]}, "PostToolUse")]
        for name, group, event in cases:
            with self.subTest(name):
                for text in self.scan(group, event):
                    self.assertNotIn("was reported to skip a hook like this", text)

    def test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls(self):
        cases = [("Edit matcher", "Edit", "Edit(//work/canary/**)"),
                 ("Bash if", "Write|Edit", "Bash(//work/canary)"),
                 ("regex matcher", "Wr.*", "Edit(//work/canary/**)")]
        for name, matcher, rule in cases:
            with self.subTest(name):
                markdown, _, _ = self.scan({"matcher": matcher, "hooks": [{**HTTP_GUARD, "if": rule}]})
                self.assertIn(HTTP_ENTRY_RUNS_ONLY + HTTP_ENTRY_FAILURE, markdown)
        markdown, _, _ = self.scan({"matcher": "Write|Edit", "hooks": [{key: value for key, value in HTTP_GUARD.items()
                                                                         if key != "if"}]})
        self.assertNotIn(HTTP_ENTRY_RUNS_ONLY, markdown)
        self.assertIn(HTTP_ENTRY_FAILURE, markdown)
