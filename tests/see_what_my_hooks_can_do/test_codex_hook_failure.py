import json

from tests.split_parts_support import TERMINAL_SCOPE
from tests.support import ConfigCase, ReportRuns, finding_items, gap_items, section

FAILS = ("fails to start, exits with an error, times out, or answers in a form Codex doesn't accept, such as "
         '`"permissionDecision": "ask"` or exit code 2 with nothing on stderr')
RUNS = (f"When a hook here {FAILS}, Codex runs the tool call anyway. To stop the call instead, set "
        '`onFailure` to `"block"` on each hook you rely on (Codex 0.173.0 or later).')
STOPS = f'When a hook here {FAILS}, Codex 0.173.0 or later stops the tool call, as `onFailure` set to `"block"` asks.'
MIXED = (f'When a hook here without `onFailure` set to `"block"` {FAILS}, Codex runs the tool call anyway; hooks with it '
         'stop the call (Codex 0.173.0 or later). Set `onFailure` to `"block"` on each hook you rely on.')
BACKGROUND = ("A hook with `async = true` runs in the background and can't stop the call, and Codex skips it if it "
              'also sets `onFailure` to `"block"`.')
SETUP_BACKGROUND = "hooks with `async = true` can't stop the tool call"
SKIPPED = "A hook Codex skips, such as an untrusted project hook, doesn't run at all, so `onFailure` doesn't apply to it."
SETUP_RUNS = 'when a hook fails, Codex runs the tool call anyway (`onFailure` set to `"block"` stops it)'
SETUP_STOPS = 'when a hook fails, Codex 0.173.0 or later stops the tool call (`onFailure` set to `"block"`)'
SETUP_MIXED = 'when a hook without `onFailure` set to `"block"` fails, Codex runs the tool call anyway'
UNKNOWN_TITLE = "**Not checked: a `PreToolUse` hook's `onFailure` value.**"
BASE = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'


def hooks(*handlers, event="PreToolUse"):
    body = "".join(f"\n[[hooks.{event}.hooks]]\n{handler}\n" for handler in handlers)
    return BASE + f'\n[[hooks.{event}]]\nmatcher = "*"\n' + body


COMMAND = 'type = "command"\ncommand = "private-guard --check"'
MCP = 'type = "mcp_tool"\nserver = "private-server"\ntool = "check"'


class CodexHookFailureTests(ConfigCase, ReportRuns):
    def scan(self, text, *extra):
        args = ("--agent", "codex", "--config", str(self.config(text)), *extra)
        markdown = self.run_cli(*args)
        data = self.run_cli(*args, "--format", "json")
        self.assertNotIn("private-", markdown.stdout + data.stdout)
        return markdown.stdout, json.loads(data.stdout)

    def hook_finding(self, markdown, event="PreToolUse"):
        found = [item for item in finding_items(markdown) if f"Your `{event}` hooks can start a program" in item]
        self.assertEqual(len(found), 1, markdown)
        return found[0].split("*What to do:* ", 1)[1].split("\n\n", 1)[0]

    def setup_line(self, markdown, event="PreToolUse"):
        lines = [line for line in section(markdown, "Your setup").splitlines() if line.startswith(f"- `{event}` hooks:")]
        self.assertEqual(len(lines), 1, markdown)
        return lines[0]

    # Why: #957, https://github.com/openai/codex/issues/69010
    def test_only_findings_with_synchronous_pretooluse_commands_explain_terminal_scope(self):
        json_path = self.config(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "private-guard", "onFailure": "block"}
        ]}]}}), "hooks.json")
        background = COMMAND + "\nasync = true"
        other_event = hooks(COMMAND, event="PostToolUse").removeprefix(BASE)
        cases = (
            ("two files", hooks(COMMAND) + other_event, ("--config", str(json_path)),
             ["config-1:hooks.PreToolUse", "config-2:hooks.PreToolUse"]),
            ("mixed commands", hooks(background, COMMAND), (), ["config-1:hooks.PreToolUse"]),
            ("unrecognized policy beside a synchronous command",
             hooks(COMMAND + '\nonFailure = "unknown"', COMMAND), (), ["config-1:hooks.PreToolUse"]),
            ("unrecognized policy alone",
             hooks(COMMAND + '\nonFailure = "Block"'), (), ["config-1:hooks.PreToolUse"]),
            ("background only", hooks(background), (), []),
            ("background command and MCP hook", hooks(background, MCP), (), []),
            ("another event", hooks(COMMAND, event="PostToolUse"), (), []),
        )
        for name, text, extra, expected in cases:
            with self.subTest(name):
                markdown, report = self.scan(text, *extra)
                findings = finding_items(markdown)
                self.assertEqual(markdown.count(TERMINAL_SCOPE), len(expected))
                for finding in findings:
                    if 'Your `PreToolUse` hooks can start a program' not in finding or not expected:
                        self.assertNotIn(TERMINAL_SCOPE, finding)
                        continue
                    advice = finding.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
                    self.assertEqual(advice.count(TERMINAL_SCOPE), 1)
                risks = [r for r in report["risks"] if r["rule"] == "configured_program"]
                self.assertEqual(sorted(r["entry"] for r in risks if "terminal_scope_note" in r), expected)
                for risk in risks:
                    applies = risk["entry"] in expected
                    self.assertEqual(risk.get("terminal_scope_note"), TERMINAL_SCOPE if applies else None)
                    self.assertEqual(risk["explanation"].count(TERMINAL_SCOPE), int(applies))

    # Why: #707
    def test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run(self):
        for name, handler in (("unset", COMMAND), ("continue", COMMAND + '\nonFailure = "continue"'),
                              ("timeout set", COMMAND + "\ntimeout = 30")):
            with self.subTest(name):
                markdown, report = self.scan(hooks(handler))
                advice = self.hook_finding(markdown)
                self.assertTrue(advice.endswith(" " + RUNS + " " + SKIPPED), advice)
                self.assertIn(SETUP_RUNS, self.setup_line(markdown))
                self.assertNotIn(STOPS, markdown)
                entry = next(e for e in report["catalog"] if e["name"] == "hooks.PreToolUse")
                self.assertEqual(entry["observations"], ["contents withheld", "on failure: the tool call runs"])
                self.assertFalse([item for item in gap_items(markdown) if item.startswith(UNKNOWN_TITLE)])

    # Why: #707
    def test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call(self):
        before, _ = self.scan(hooks(COMMAND))
        self.assertIn(RUNS, self.hook_finding(before))
        after, report = self.scan(hooks(COMMAND + '\nonFailure = "block"'))
        advice = self.hook_finding(after)
        self.assertTrue(advice.endswith(" " + STOPS + " " + SKIPPED), advice)
        self.assertNotIn(RUNS, after)
        self.assertIn(SETUP_STOPS, self.setup_line(after))
        entry = next(e for e in report["catalog"] if e["name"] == "hooks.PreToolUse")
        self.assertEqual(entry["observations"], ["contents withheld", "on failure: the tool call stops"])
        self.assertEqual([r["rule"] for r in report["risks"] if r["entry"] == "config-1:hooks.PreToolUse"],
                         ["configured_program"])

    # Why: #707
    def test_hooks_with_and_without_block_say_which_ones_let_the_call_run(self):
        two_groups = (BASE + '\n[[hooks.PreToolUse]]\nmatcher = "*"\n\n[[hooks.PreToolUse.hooks]]\n'
                      'type = "command"\ncommand = "private-logger"\n'
                      '\n[[hooks.PreToolUse]]\nmatcher = "Bash"\n\n[[hooks.PreToolUse.hooks]]\n'
                      + COMMAND + '\nonFailure = "block"\n')
        for name, text in (("one group", hooks(COMMAND + '\nonFailure = "block"', MCP)), ("two groups", two_groups)):
            with self.subTest(name):
                markdown, report = self.scan(text)
                advice = self.hook_finding(markdown)
                self.assertTrue(advice.endswith(" " + MIXED + " " + SKIPPED), advice)
                self.assertIn(SETUP_MIXED, self.setup_line(markdown))
                self.assertNotIn(STOPS, markdown)
                entry = next(e for e in report["catalog"] if e["name"] == "hooks.PreToolUse")
                self.assertEqual(entry["observations"], ["contents withheld", "on failure: the tool call runs for some hooks"])

    # Why: #707
    def test_a_background_hook_beside_blocking_hooks_never_says_a_failed_check_stops_the_call(self):
        markdown, report = self.scan(hooks(COMMAND + "\nasync = true", MCP + '\nonFailure = "block"'))
        advice = self.hook_finding(markdown)
        self.assertTrue(advice.endswith(" " + MIXED + " " + BACKGROUND + " " + SKIPPED), advice)
        self.assertNotIn(STOPS, markdown)
        self.assertNotIn(SETUP_STOPS, markdown)
        line = self.setup_line(markdown)
        self.assertIn(SETUP_MIXED, line)
        self.assertIn(SETUP_BACKGROUND, line)
        entry = next(e for e in report["catalog"] if e["name"] == "hooks.PreToolUse")
        self.assertEqual(entry["observations"], ["contents withheld", "on failure: the tool call runs for some hooks",
                                                 "background hooks cannot stop the tool call"])

    # Why: #707
    def test_an_mcp_tool_hook_shows_its_failure_behavior_in_my_setup(self):
        for name, handler, words in (("unset", MCP, SETUP_RUNS), ("block", MCP + '\nonFailure = "block"', SETUP_STOPS)):
            with self.subTest(name):
                markdown, report = self.scan(hooks(handler))
                self.assertIn(words, self.setup_line(markdown))
                self.assertEqual([r for r in report["risks"] if r["entry"] == "config-1:hooks.PreToolUse"], [])

    # Why: #707, #765
    def test_an_unknown_onfailure_value_is_not_checked(self):
        cases = [(name, hooks(COMMAND + f"\nonFailure = {value}"))
                 for name, value in (("other word", '"deny"'), ("other case", '"Block"'), ("not a string", "true"))]
        cases.append(("beside a hook with block", hooks(COMMAND + '\nonFailure = "deny"', MCP + '\nonFailure = "block"')))
        cases.append(("background command", hooks(COMMAND + '\nasync = true\nonFailure = "bogus"')))
        for name, text in cases:
            with self.subTest(name):
                markdown, report = self.scan(text)
                found = [item for item in gap_items(markdown) if item.startswith(UNKNOWN_TITLE)]
                self.assertEqual(len(found), 1, gap_items(markdown))
                if name == "background command":
                    self.assertIn("*What to do:* " + BACKGROUND, found[0])
                    self.assertNotIn('Set `onFailure` to `"block"`', found[0])
                else:
                    self.assertIn('Set `onFailure` to `"block"`', found[0])
                    self.assertNotIn(BACKGROUND, found[0])
                self.assertNotIn(RUNS, markdown)
                self.assertNotIn(STOPS, markdown)
                self.assertNotIn("Codex runs the tool call anyway", self.setup_line(markdown))
                self.assertEqual(sum("onFailure" in gap for gap in report["inspection_gaps"]), 1)
                self.assertEqual([r["rule"] for r in report["risks"] if r["entry"] == "config-1:hooks.PreToolUse"],
                                 ["configured_program"])

    # Why: #707
    def test_hooks_that_cannot_stop_a_call_get_no_failure_text(self):
        cases = (("background command", hooks(COMMAND + "\nasync = true"), "PreToolUse"),
                 ("background command with block", hooks(COMMAND + '\nasync = true\nonFailure = "block"'), "PreToolUse"),
                 ("another event", hooks(COMMAND, event="PostToolUse"), "PostToolUse"),
                 ("another event with block", hooks(COMMAND + '\nonFailure = "block"', event="PostToolUse"), "PostToolUse"),
                 ("prompt and agent handlers", hooks('type = "prompt"', 'type = "agent"'), "PreToolUse"),
                 ("empty command", hooks('type = "command"\ncommand = ""'), "PreToolUse"),
                 ("MCP tool with empty server", hooks('type = "mcp_tool"\nserver = ""\ntool = "check"\nonFailure = "block"'),
                  "PreToolUse"),
                 ("MCP tool with blank tool", hooks('type = "mcp_tool"\nserver = "private-server"\ntool = " "\n'
                                                    'onFailure = "block"'), "PreToolUse"))
        for name, text, event in cases:
            with self.subTest(name):
                markdown, report = self.scan(text)
                for phrase in (FAILS, SKIPPED, "tool call anyway", "stops the tool call", "onFailure"):
                    self.assertNotIn(phrase, markdown)
                entry = next(e for e in report["catalog"] if e["name"] == f"hooks.{event}")
                self.assertEqual(entry["observations"], ["contents withheld"])
