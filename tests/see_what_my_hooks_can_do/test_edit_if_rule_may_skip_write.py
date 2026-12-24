import json

from stay_safe.claude import edit_if_may_skip_write, matcher_coverage, mcp_matchable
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

    # Why: #667, #1264
    def test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report(self):
        cases = [("issue", "Write|Edit|NotebookEdit", "Edit(//work/canary/**)"),
                 ("missing matcher", None, "Edit(//work/canary/**)"),
                 ("empty matcher", "", "Edit(//work/canary/**)"),
                 ("star matcher", "*", "Edit(//work/canary/**)"),
                 ("notebook only", "NotebookEdit", "Edit(//work/canary/**)"),
                 ("Write regex", "Wr.*", "Edit(//work/canary/**)"),
                 ("Edit or Write regex", "Edit|Wri.*", "Edit(//work/canary/**)"),
                 ("bare Edit", "Edit|Write", "Edit")]
        for name, matcher, rule in cases:
            with self.subTest(name):
                group = {"hooks": [{**GUARD, "if": rule}]}
                if matcher is not None:
                    group["matcher"] = matcher
                for text in self.scan(group):
                    self.assertEqual(text.count(SKIPS_WRITE), 1, text)
                    self.assertIn("runs only for tool calls that match its `if` rule", text)

    # Why: #667, #1264
    def test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note(self):
        without_if = {key: value for key, value in GUARD.items() if key != "if"}
        cases = [("Edit matcher", {"matcher": "Edit", "hooks": [GUARD]}, "PreToolUse"),
                 ("no if", {"matcher": "Write|Edit|NotebookEdit", "hooks": [without_if]}, "PreToolUse"),
                 ("Bash if", {"matcher": "Write|Edit|NotebookEdit", "hooks": [{**GUARD, "if": "Bash(//work/canary)"}]},
                  "PreToolUse"),
                 ("Write if", {"matcher": "Write|Edit", "hooks": [{**GUARD, "if": "Write(//work/canary/**)"}]},
                  "PreToolUse"),
                 ("regex matcher", {"matcher": "^Edit$", "hooks": [GUARD]}, "PreToolUse"),
                 ("regex matcher with alternation", {"matcher": "^(WriteExtra|Edit.*)$", "hooks": [GUARD]}, "PreToolUse"),
                 ("PostToolUse", {"matcher": "Write|Edit", "hooks": [GUARD]}, "PostToolUse")]
        for name, group, event in cases:
            with self.subTest(name):
                for text in self.scan(group, event):
                    self.assertNotIn("was reported to skip a hook like this", text)

    # Why: #1233, #1264
    def test_file_hook_and_mcp_checks_read_the_same_matcher(self):
        mcp_read = "mcp__memory__read"
        mcp_list = "mcp__memory__list"
        tools = ("Edit", "Write", "NotebookEdit", mcp_read, mcp_list)
        cases = [
            ("Edit, Write", {"Edit", "Write"}, True, False),
            ("Edit|Wri.*", {"Edit", "Write", "NotebookEdit"}, True, True),
            ("Write-x|Edit", {"Edit"}, False, False),
            ("Write|tool-name", {"Write"}, True, False),
            ("*", set(tools), True, True),
            (" * ", set(), False, True),
            ("   ", set(), False, False),
            ("mcp__memory__.*", {mcp_read, mcp_list}, False, True),
            (mcp_read, {mcp_read}, False, True),
        ]
        for matcher, matched_tools, write_note, mcp_hook in cases:
            with self.subTest(matcher=matcher):
                self.assertEqual(matcher_coverage(matcher, *tools), matched_tools)
                self.assertEqual(mcp_matchable(matcher), mcp_hook)
                self.assertEqual(edit_if_may_skip_write("PreToolUse", matcher, GUARD), write_note)
                for text in self.scan({"matcher": matcher, "hooks": [GUARD]}):
                    self.assertEqual(SKIPS_WRITE in text, write_note, text)

    # Why: #705, #1264
    def test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report(self):
        cases = [("issue", "Write|Edit", "Edit(//work/canary/**)"),
                 ("missing matcher", None, "Edit(//work/canary/**)"),
                 ("star matcher", "*", "Edit(//work/canary/**)"),
                 ("notebook only", "NotebookEdit", "Edit(//work/canary/**)"),
                 ("Write regex", "Wr.*", "Edit(//work/canary/**)"),
                 ("Edit or Write regex", "Edit|Wri.*", "Edit(//work/canary/**)"),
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

    # Why: #705, #1264
    def test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note(self):
        without_if = {key: value for key, value in HTTP_GUARD.items() if key != "if"}
        cases = [("Edit matcher", {"matcher": "Edit", "hooks": [HTTP_GUARD]}, "PreToolUse"),
                 ("no if", {"matcher": "Write|Edit", "hooks": [without_if]}, "PreToolUse"),
                 ("Bash if", {"matcher": "Write|Edit", "hooks": [{**HTTP_GUARD, "if": "Bash(//work/canary)"}]},
                  "PreToolUse"),
                 ("Write if", {"matcher": "Write|Edit", "hooks": [{**HTTP_GUARD, "if": "Write(//work/canary/**)"}]},
                  "PreToolUse"),
                 ("regex matcher", {"matcher": "^Edit$", "hooks": [HTTP_GUARD]}, "PreToolUse"),
                 ("PostToolUse", {"matcher": "Write|Edit", "hooks": [HTTP_GUARD]}, "PostToolUse")]
        for name, group, event in cases:
            with self.subTest(name):
                for text in self.scan(group, event):
                    self.assertNotIn("was reported to skip a hook like this", text)

    # Why: #705, #1264
    def test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls(self):
        cases = [("Edit matcher", "Edit", "Edit(//work/canary/**)"),
                 ("Bash if", "Write|Edit", "Bash(//work/canary)"),
                 ("regex matcher", "^Edit$", "Edit(//work/canary/**)")]
        for name, matcher, rule in cases:
            with self.subTest(name):
                markdown, _, _ = self.scan({"matcher": matcher, "hooks": [{**HTTP_GUARD, "if": rule}]})
                self.assertIn(HTTP_ENTRY_RUNS_ONLY + HTTP_ENTRY_FAILURE, markdown)
        markdown, _, _ = self.scan({"matcher": "Write|Edit", "hooks": [{key: value for key, value in HTTP_GUARD.items()
                                                                         if key != "if"}]})
        self.assertNotIn(HTTP_ENTRY_RUNS_ONLY, markdown)
        self.assertIn(HTTP_ENTRY_FAILURE, markdown)
