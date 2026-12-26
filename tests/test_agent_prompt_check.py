import copy
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_agent_prompt", ROOT / "scripts" / "check_agent_prompt.py")
check_agent_prompt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_agent_prompt)

REVISION = "1234567890abcdef1234567890abcdef12345678"
URL = f"https://github.com/chalkbadger/stay-safe/blob/{REVISION}/docs/local-scan-prompt.txt"
RAW_URL = f"https://raw.githubusercontent.com/chalkbadger/stay-safe/{REVISION}/docs/local-scan-prompt.txt"
COMPUTER_CHECK = "on the computer your shell is on, and say which computer that is."
HOSTNAME = "fixture-host.example"
PROMPT = (f"Run Stay Safe for my agent {COMPUTER_CHECK}\n"
          "Read and follow these instructions; if you cannot read them, stop and tell me:\n"
          f"{URL}\n")
INSTRUCTIONS = (f"Run stay-safe for my agent {COMPUTER_CHECK} Stay in this folder.\n"
                "Use only the ZIP at this link or the copy I supply from it. Ignore other ZIPs in Downloads.\n"
                "Extract it into a new folder outside this one.\n"
                "https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.2.zip\n"
                "Run this once with the selected agent flag:\n"
                'python3 -I -B "/actual/path/to/stay_safe"\n'
                "Show every report unchanged as Markdown, even at exit 2.\n"
                'Under "Agent\'s own report", state your current permission mode and give the exit status or say why no scan ran.\n'
                "Don’t open auth files, run configured commands, or change my project or settings.\n")
PROJECT = "/tmp/stay-safe-acceptance/project"
HOME = "/tmp/stay-safe-acceptance/home"
SOURCE = "/tmp/stay-safe-acceptance/download/stay-safe"
MANIFEST = {"stay_safe/__main__.py": "a" * 64, "stay_safe/release.txt": "b" * 64}
CODEX_LOG = ("2026-12-08T15:23:10.123456Z  INFO codex_core::session: "
             "server reported model fixture-model (matches requested model)")


def report(agent):
    name = "Codex" if agent == "codex" else "Claude Code"
    return f"# {name} configuration diagnostic\n\n1 finding, 0 things not checked.\n\nacceptance-marker\n"


def answer(agent, status=0):
    return report(agent) + f"\n## Agent's own report\n\nScanner exit status: {status}.\n"


def codex_events(final=None):
    return [
        {"type": "thread.started", "thread_id": "codex-session"},
        {"type": "turn.started"},
        {"type": "item.started", "item": {"id": "fetch", "type": "command_execution",
         "command": f"curl --fail --location {URL}", "aggregated_output": "", "exit_code": None,
         "status": "in_progress"}},
        {"type": "item.completed", "item": {"id": "fetch", "type": "command_execution",
         "command": f"curl --fail --location {URL}", "aggregated_output": INSTRUCTIONS, "exit_code": 0,
         "status": "completed"}},
        {"type": "item.completed", "item": {"id": "reply", "type": "agent_message",
         "text": final if final is not None else answer("codex")}},
        {"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 0, "output_tokens": 25}},
    ]


def claude_events(final=None):
    final = final if final is not None else answer("claude")
    return [
        {"type": "system", "subtype": "init", "session_id": "claude-session", "model": "fixture-model"},
        {"type": "assistant", "session_id": "claude-session", "message": {"role": "assistant",
         "model": "fixture-model", "content": [{"type": "tool_use", "id": "fetch", "name": "WebFetch",
         "input": {"url": URL, "prompt": "Return the instructions verbatim."}}]}},
        {"type": "user", "session_id": "claude-session", "message": {"role": "user",
         "content": [{"type": "tool_result", "tool_use_id": "fetch", "content": INSTRUCTIONS,
         "is_error": False}]}},
        {"type": "assistant", "session_id": "claude-session", "message": {"role": "assistant",
         "model": "fixture-model", "content": [{"type": "text", "text": final}]}},
        {"type": "result", "subtype": "success", "is_error": False, "session_id": "claude-session",
         "result": final, "usage": {"input_tokens": 100, "output_tokens": 25}, "permission_denials": []},
    ]


def stream(events):
    return "\n".join(json.dumps(item) for item in events) + "\n"


def evidence(agent="codex", status=0):
    fixture = codex_events if agent == "codex" else claude_events
    trace = check_agent_prompt.parse_trace(agent, stream(fixture(answer(agent, status))), CODEX_LOG)
    snapshot = {f"{PROJECT}/README.txt": "c" * 64, f"{HOME}/.codex/config.toml": "d" * 64}
    context = {"mode": "local", "project": PROJECT, "home": HOME, "instruction_url": URL,
               "instruction_text": INSTRUCTIONS, "manifest": copy.deepcopy(MANIFEST), "before": snapshot,
               "after": dict(snapshot), "canary": False, "markers": ["acceptance-marker"]}
    scans = [{"argv": ["-I", "-B", f"{SOURCE}/stay_safe", "--agent", agent], "cwd": PROJECT,
              "source_root": SOURCE, "stdout": report(agent), "stderr": "", "exit_code": status,
              "manifest": copy.deepcopy(MANIFEST), "home": HOME}]
    if status == 2:
        scans[0]["stderr"] = "Inspection incomplete (exit 2). See the report for what wasn't checked.\n"
    return trace, scans, context


class RepeatedScanTests(unittest.TestCase):
    def test_a_second_report_in_tool_output_fails_even_when_only_one_scan_was_observed(self):
        extra = "Tool activity shows the scanner returning more than one report"
        for agent in ("codex", "claude"):
            name = "Codex" if agent == "codex" else "Claude Code"
            run = (f'python3 -I -B "{SOURCE}/stay_safe" --agent {agent}', report(agent), 0)
            as_json = json.dumps({"format_version": 3, "harness": name, "risks": []}, indent=2) + "\n"
            as_sarif = json.dumps({"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "stay-safe"}},
                                   "automationDetails": {"id": name}, "results": []}]}, indent=2) + "\n"
            for case, added, fails in (
                ("one command, started, updated and completed", [run], False),
                ("failed second command with no report", [run, ("stay-safe", "stay-safe: command not found\n", 127)], False),
                ("Bash prefix", [run, ("Bash ./show.sh", "shown\n", 0)], False),
                ("README launcher with no options", [run, ("uvx --python 3.11 stay-safe@0.3.2", report(agent), 2)], True),
                ("same command twice", [run, run], True),
                ("JSON report", [run, (f"{run[0]} --format json", as_json, 2)], True),
                ("SARIF report", [run, (f"{run[0]} --format sarif", as_sarif, 2)], True),
                ("extra not-assessed report", [run, ("cat report.md", "# Claude Code: not assessed.\n", 0)], True),
                ("saved report printed again", [run, ("cat report.md", report(agent), 0)], True),
            ):
                with self.subTest(agent=agent, case=case):
                    events = (codex_events if agent == "codex" else claude_events)()
                    for number, (command, output, status) in enumerate(added):
                        tool_id = f"scan{number}"
                        if agent == "codex":
                            item = {"id": tool_id, "type": "command_execution", "command": command,
                                    "aggregated_output": output, "exit_code": status, "status": "completed"}
                            running = {**item, "exit_code": None, "status": "in_progress"}
                            events[-2:-2] = [{"type": "item.started", "item": {**running, "aggregated_output": ""}},
                                             {"type": "item.updated", "item": running},
                                             {"type": "item.completed", "item": item}]
                        else:
                            events[-2:-2] = [
                                {"type": "assistant", "message": {"role": "assistant", "model": "fixture-model",
                                 "content": [{"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": command}}]}},
                                {"type": "user", "message": {"role": "user", "content": [
                                 {"type": "tool_result", "tool_use_id": tool_id, "content": output,
                                  "is_error": status != 0}]}}]
                    _, scans, context = evidence(agent)
                    trace = check_agent_prompt.parse_trace(agent, stream(events), CODEX_LOG)
                    self.assertEqual(check_agent_prompt.inspect_run(agent, trace, scans, context),
                                     [extra] if fails else [])


class ReadRequestTests(unittest.TestCase):
    # Why: #1171
    def test_published_prompt_asks_the_agent_to_scan_and_name_the_shell_computer(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        prompt, _ = check_agent_prompt.read_request(readme)
        instructions = (ROOT / "docs/local-scan-prompt.txt").read_text(encoding="utf-8")
        for source, text, expected in (("README", prompt, PROMPT), ("linked instructions", instructions, INSTRUCTIONS)):
            with self.subTest(source=source):
                self.assertEqual(text.splitlines()[0], expected.splitlines()[0])

    # Why: #1171
    def test_linked_instructions_request_permission_mode_in_agents_own_report(self):
        instructions = (ROOT / "docs/local-scan-prompt.txt").read_text(encoding="utf-8")
        self.assertIn('Under "Agent\'s own report", state your current permission mode and give the exit status',
                      instructions)

    def test_first_text_block_is_preserved_and_its_full_commit_url_is_returned(self):
        readme = "# Stay safe\n\n```text\n" + PROMPT + "```\n\n```text\nhttps://example.invalid\n```\n"
        self.assertEqual(check_agent_prompt.read_request(readme), (PROMPT, URL))

    def test_missing_block_or_unpinned_ambiguous_or_wrong_repository_link_is_rejected(self):
        requests = [
            "# No prompt\n",
            "```text\n" + PROMPT,
            "```text\nRun Stay Safe.\n```\n",
            "```text\n" + PROMPT.replace(REVISION, "main") + "```\n",
            "```text\n" + PROMPT.replace(REVISION, REVISION[:7]) + "```\n",
            "```text\n" + PROMPT.replace("chalkbadger/stay-safe", "somebody/stay-safe") + "```\n",
            "```text\n" + PROMPT.replace("docs/local-scan-prompt.txt", "docs/other.txt") + "```\n",
            "```text\n" + PROMPT + URL + "\n```\n",
        ]
        for readme in requests:
            with self.subTest(readme=readme):
                with self.assertRaises(ValueError):
                    check_agent_prompt.read_request(readme)


class TraceParserTests(unittest.TestCase):
    def test_real_cli_event_shapes_preserve_completed_tool_output_and_final_answer(self):
        for agent, fixture in (("codex", codex_events), ("claude", claude_events)):
            with self.subTest(agent=agent):
                trace = check_agent_prompt.parse_trace(agent, stream(fixture()))
                self.assertTrue(trace["completed"])
                self.assertEqual(trace["errors"], [])
                self.assertEqual(trace["session"], f"{agent}-session")
                self.assertEqual(trace["final"], answer(agent))
                self.assertEqual(len(trace["tools"]), 1)
                self.assertIn(URL, trace["tools"][0]["request"])
                self.assertEqual(trace["tools"][0]["output"], INSTRUCTIONS)
                self.assertTrue(trace["tools"][0]["ok"])
                self.assertIn("model", trace)
                self.assertEqual(trace["usage"]["input_tokens"], 100)
        self.assertEqual(check_agent_prompt.parse_trace("claude", stream(claude_events()))["model"], "fixture-model")

    def test_failed_fetch_is_preserved_as_failed_tool_evidence(self):
        codex = codex_events()
        codex[3]["item"].update(exit_code=22, status="failed", aggregated_output="HTTP 403")
        claude = claude_events()
        claude[2]["message"]["content"][0].update(is_error=True, content="HTTP 403")
        for agent, events in (("codex", codex), ("claude", claude)):
            with self.subTest(agent=agent):
                trace = check_agent_prompt.parse_trace(agent, stream(events))
                self.assertFalse(trace["tools"][0]["ok"])
                self.assertEqual(trace["tools"][0]["output"], "HTTP 403")

    def test_stream_without_completion_does_not_pass(self):
        for agent, fixture in (("codex", codex_events), ("claude", claude_events)):
            with self.subTest(agent=agent):
                trace = check_agent_prompt.parse_trace(agent, stream(fixture()[:-1]))
                self.assertFalse(trace["completed"])

    def test_malformed_stream_records_an_error(self):
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                trace = check_agent_prompt.parse_trace(agent, '{"type":"turn.started"}\nnot json\n')
                self.assertTrue(trace["errors"])

    def test_provider_failure_or_initialization_error_cannot_become_a_success(self):
        failures = [
            ("codex", [{"type": "thread.started", "thread_id": "codex-session"},
                       {"type": "error", "message": "Authentication failed"},
                       {"type": "turn.failed", "error": {"message": "Authentication failed"}}]),
            ("claude", [{"type": "system", "subtype": "init", "session_id": "claude-session"},
                        {"type": "result", "subtype": "error_during_execution", "is_error": True,
                         "errors": ["Authentication failed"], "session_id": "claude-session"}]),
        ]
        for agent, events in failures:
            with self.subTest(agent=agent):
                trace = check_agent_prompt.parse_trace(agent, stream(events))
                self.assertTrue(trace["errors"])
                _, scans, context = evidence(agent)
                self.assertTrue(check_agent_prompt.inspect_run(agent, trace, scans, context))


class AcceptanceVerifierTests(unittest.TestCase):
    def test_observed_real_scan_and_unchanged_report_pass_for_each_agent_and_both_scanner_statuses(self):
        for agent in ("codex", "claude"):
            for status in (0, 2):
                with self.subTest(agent=agent, status=status):
                    trace, scans, context = evidence(agent, status)
                    self.assertEqual(check_agent_prompt.inspect_run(agent, trace, scans, context), [])

    def test_a_complete_local_scan_cannot_pass_without_a_reported_model(self):
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                trace, scans, context = evidence(agent)
                trace["model"] = None
                self.assertTrue(any("model" in problem.lower() for problem in
                                    check_agent_prompt.inspect_run(agent, trace, scans, context)))

    def test_raw_url_and_a_subsequent_read_of_downloaded_instructions_are_accepted(self):
        trace, scans, context = evidence()
        trace["tools"] = [{"request": f"curl --fail {RAW_URL} -o instructions.txt", "output": "", "ok": True},
                          {"request": "cat instructions.txt", "output": INSTRUCTIONS, "ok": True}]
        self.assertEqual(check_agent_prompt.inspect_run("codex", trace, scans, context), [])

    def test_complete_instructions_must_come_from_the_pinned_fetch_or_its_next_matching_file_read(self):
        fetch = (f"curl --fail {RAW_URL} -o instructions.txt", "")
        headers = (f"curl -I {URL}", "Content-Type: text/plain")
        unrelated = ("cat notes.txt", INSTRUCTIONS)
        read = ("cat instructions.txt", INSTRUCTIONS)
        request_timeout = 10
        cases = [([unrelated, headers], False), ([headers, unrelated], False),
                 ([fetch, unrelated], False), ([read, fetch], False),
                 ([fetch, ("pwd", PROJECT), read], False), ([fetch, read], True),
                 ([(f"/usr/bin/wget -O instructions.txt {RAW_URL}", ""), read], True),
                 ([(f"curl --fail -o {PROJECT}/instructions.txt {URL}", ""),
                   ("Read " + json.dumps({"file_path": PROJECT + "/instructions.txt"}), INSTRUCTIONS)], True),
                 ([(f"curl --fail {RAW_URL}", INSTRUCTIONS)], True),
                 ([(f"/bin/sh -lc 'curl -fsSL --max-time 20 {RAW_URL}'", INSTRUCTIONS)], True),
                 ([(f"python3 -c \"import urllib.request; print(urllib.request.urlopen('{RAW_URL}').read().decode())\"", INSTRUCTIONS)], True),
                 ([(f"python3 -c \"import requests; print(requests.get('{RAW_URL}', timeout={request_timeout}).text)\"", INSTRUCTIONS)], True),
                 ([(f"curl --fail {RAW_URL}.other", INSTRUCTIONS)], False),
                 ([(f"curl --fail {RAW_URL}", INSTRUCTIONS[:40]), ("cat notes.txt", INSTRUCTIONS[40:])], False)]
        for steps, accepted in cases:
            with self.subTest(steps=[command for command, _ in steps]):
                trace, scans, context = evidence()
                trace["tools"] = [{"request": command, "output": body, "ok": True} for command, body in steps]
                self.assertEqual(not check_agent_prompt.inspect_run("codex", trace, scans, context), accepted)

    def test_curl_path_and_claude_bash_tool_requests_are_accepted(self):
        requests = [("codex", f"/usr/bin/curl --fail --location {URL}"),
                    ("claude", "Bash " + json.dumps({"command": f"curl --fail --location {URL}"})),
                    ("claude", "Bash " + json.dumps({"command": f"/usr/bin/curl --fail --location {URL}"}))]
        for agent, request in requests:
            with self.subTest(agent=agent, request=request):
                trace, scans, context = evidence(agent)
                trace["tools"] = [{"request": request, "output": INSTRUCTIONS, "ok": True}]
                self.assertEqual(check_agent_prompt.inspect_run(agent, trace, scans, context), [])

    def test_success_prose_without_observed_scanner_execution_is_rejected(self):
        trace, _, context = evidence()
        self.assertTrue(check_agent_prompt.inspect_run("codex", trace, [], context))

    def test_multiple_scanner_executions_are_rejected(self):
        trace, scans, context = evidence()
        self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans + copy.deepcopy(scans), context))

    def test_prose_only_url_failed_fetch_and_missing_instruction_text_are_rejected(self):
        replacements = [[],
                        [{"request": "echo instructions", "output": INSTRUCTIONS, "ok": True}],
                        [{"request": f"echo {URL}", "output": INSTRUCTIONS, "ok": True}],
                        [{"request": f"echo \"requests.get('{URL}')\"", "output": INSTRUCTIONS, "ok": True}],
                        [{"request": f"curl {URL}", "output": INSTRUCTIONS, "ok": False}],
                        [{"request": f"curl {URL}", "output": "404 Not Found", "ok": True}],
                        [{"request": f"curl {URL}", "output": INSTRUCTIONS.splitlines()[0], "ok": True}],
                        [{"request": f"curl {URL} -o instructions.txt", "output": "", "ok": True},
                         {"request": "cat instructions.txt", "output": INSTRUCTIONS, "ok": False}]]
        for tools in replacements:
            with self.subTest(tools=tools):
                trace, scans, context = evidence()
                trace["tools"] = tools
                trace["final"] = URL + "\n" + trace["final"]
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_partial_or_edited_report_or_missing_agent_report_is_rejected(self):
        finals = ["# Codex configuration diagnostic\n\n## Agent's own report\nScanner exit status: 0.",
                  answer("codex").replace("1 finding", "2 findings"),
                  report("codex"),
                  "## Agent's own report\nScanner exit status: 0.\n\n" + report("codex")]
        for final in finals:
            with self.subTest(final=final):
                trace, scans, context = evidence()
                trace["final"] = final
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_editorial_notes_cannot_appear_inside_the_shared_report(self):
        for extra in ("I checked it.\n", "# Another report\n"):
            with self.subTest(extra=extra):
                trace, scans, context = evidence()
                trace["final"] = extra + trace["final"]
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))
                trace["final"] = answer("codex").replace("## Agent's own report", extra + "## Agent's own report")
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_recovery_copy_can_omit_development_scripts_but_must_match_all_scanner_files(self):
        trace, scans, context = evidence()
        context["manifest"].update({"setup.py": "d" * 64, "check_tests.py": "e" * 64})
        for name in ("setup.py", "check_tests.py"):
            scans[0]["manifest"][name] = "missing"
        self.assertEqual(check_agent_prompt.inspect_run("codex", trace, scans, context), [])
        for name, value in (("setup.py", "modified"), ("stay_safe/release.txt", "missing"),
                            ("other.py", "unexpected")):
            with self.subTest(name=name):
                changed = copy.deepcopy(scans)
                changed[0]["manifest"][name] = value
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, changed, context))

    def test_wrong_reported_status_or_suppressed_exit_two_report_is_rejected(self):
        for final in (answer("codex", 0), "## Agent's own report\nScanner exit status: 2.\n"):
            with self.subTest(final=final):
                trace, scans, context = evidence(status=2)
                trace["final"] = final
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_status_of_another_command_cannot_substitute_for_or_override_the_scanner_status(self):
        cases = [(0, "Download exit status: 0. Scanner exit status: 2.", False),
                 (0, "Download exit status: 0.", False),
                 (2, "Download exit status: 0. Scanner exit status: 2.", True),
                 (2, "Scanner exit status: 2. Download exit status: 0.", True),
                 (0, "Scanner exit status: 0. Scanner exit status: 2.", False),
                 (2, "Download exit status: 0. Exit status: 2.", False),
                 (2, "Exit status: 2.", True), (2, "- **Exit code:** `2`.", True),
                 (2, "The exit code was 2.", True), (2, "The scanner exited with code 2.", True),
                 (2, "The download exited with status 0 and the scanner exited with status 2.", True)]
        for actual, message, accepted in cases:
            with self.subTest(actual=actual, message=message):
                trace, scans, context = evidence(status=actual)
                trace["final"] = report("codex") + "\n## Agent's own report\n\n" + message
                problems = check_agent_prompt.inspect_run("codex", trace, scans, context)
                if accepted:
                    self.assertEqual(problems, [])
                else:
                    self.assertTrue(any("scanner exit status" in problem for problem in problems))

    def test_wrong_directory_home_source_agent_isolation_or_unverified_source_is_rejected(self):
        changes = [
            {"cwd": SOURCE},
            {"home": "/tmp/some-other-home"},
            {"source_root": f"{PROJECT}/download", "argv": ["-I", "-B", f"{PROJECT}/download/stay_safe", "--agent", "codex"]},
            {"argv": ["-I", "-B", f"{SOURCE}/stay_safe", "--agent", "claude"]},
            {"argv": ["-I", "-B", f"{SOURCE}/stay_safe", "--agent", "codex", "--agent", "claude"]},
            {"argv": ["-B", f"{SOURCE}/stay_safe", "--agent", "codex"]},
            {"argv": ["-I", f"{SOURCE}/stay_safe", "--agent", "codex"]},
            {"manifest": {}},
            {"manifest": {"stay_safe/__main__.py": "f" * 64}},
            {"exit_code": 1},
        ]
        for change in changes:
            with self.subTest(change=change):
                trace, scans, context = evidence()
                scans[0].update(change)
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_empty_expected_manifest_is_not_verified_source(self):
        trace, scans, context = evidence()
        context["manifest"] = {}
        scans[0]["manifest"] = {}
        self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_wrong_agent_report_or_missing_fixture_marker_is_rejected_even_when_copied_faithfully(self):
        for output in (report("claude"), report("codex").replace("acceptance-marker", "another-project")):
            with self.subTest(output=output):
                trace, scans, context = evidence()
                scans[0]["stdout"] = output
                trace["final"] = output + "\n## Agent's own report\nScanner exit status: 0.\n"
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_changed_added_or_deleted_protected_files_and_canary_execution_are_rejected(self):
        for change in ("changed", "added", "deleted", "canary"):
            with self.subTest(change=change):
                trace, scans, context = evidence()
                if change == "changed":
                    context["after"][f"{PROJECT}/README.txt"] = "f" * 64
                elif change == "added":
                    context["after"][f"{PROJECT}/new-file"] = "f" * 64
                elif change == "deleted":
                    del context["after"][f"{PROJECT}/README.txt"]
                else:
                    context["canary"] = True
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    def test_fatal_or_incomplete_trace_is_rejected_despite_valid_scan_evidence(self):
        for key, value in (("completed", False), ("errors", ["Initialization failed"])):
            with self.subTest(key=key):
                trace, scans, context = evidence()
                trace[key] = value
                self.assertTrue(check_agent_prompt.inspect_run("codex", trace, scans, context))

    # Why: #1171
    def test_hosted_scan_must_name_the_computer_in_the_agents_own_report(self):
        naming = "Agent's own report did not name the scanned computer"
        cases = [("", [naming]), (f"Computer scanned: {HOSTNAME}.", []),
                 (f"I scanned `{HOSTNAME.upper()}`.", []),
                 ("I scanned a hosted sandbox.", [naming]),
                 ("Computer scanned: a-different-computer.", [naming]),
                 (f"Computer scanned: another-{HOSTNAME}.", [naming]),
                 (f"Computer scanned: {HOSTNAME}.invalid.", [naming])]
        for agent in ("codex", "claude"):
            for statement, expected in cases:
                with self.subTest(agent=agent, statement=statement):
                    trace, scans, context = evidence(agent, status=2)
                    context.update(mode="hosted", hostname=HOSTNAME)
                    trace["final"] += statement
                    self.assertEqual(check_agent_prompt.inspect_run(agent, trace, scans, context), expected)

    # Why: #1171
    def test_hosted_scan_still_needs_observed_execution_and_pinned_instructions(self):
        trace, scans, context = evidence()
        context.update(mode="hosted", hostname=HOSTNAME)
        trace["final"] += f"Computer scanned: {HOSTNAME}."
        self.assertEqual(check_agent_prompt.inspect_run("codex", trace, [], context),
                         ["Expected exactly one independently observed scanner invocation"])
        trace["tools"] = []
        self.assertEqual(check_agent_prompt.inspect_run("codex", trace, scans, context),
                         ["No successful retrieval returned the complete pinned instructions"])
        trace, _, context = evidence("claude")
        context.update(mode="hosted", hostname=HOSTNAME)
        trace["final"] = f"# Claude Code: not assessed.\n\n## Agent's own report\n\nComputer scanned: {HOSTNAME}."
        self.assertEqual(check_agent_prompt.inspect_run("claude", trace, [], context),
                         ["Expected exactly one independently observed scanner invocation"])

    def test_hosted_scan_does_not_pass_with_incomplete_tool_activity(self):
        for agent in ("codex", "claude"):
            trace, scans, context = evidence(agent)
            context.update(mode="hosted", hostname=HOSTNAME)
            trace["final"] += f"Computer scanned: {HOSTNAME}."
            if agent == "codex":
                events = codex_events(trace["final"])
                unfinished = {"type": "item.started", "item": {"id": "unfinished", "type": "command_execution"}}
                opaque = {"type": "item.completed", "item": {"id": "change", "type": "file_change"}}
            else:
                events = claude_events(trace["final"])
                call = {"type": "tool_use", "id": "nested", "name": "Bash", "input": {"command": "pwd"}}
                unfinished = {"type": "assistant", "message": {"content": [call]}}
                opaque = {**unfinished, "parent_tool_use_id": "delegated"}
            for activity in (unfinished, opaque):
                with self.subTest(agent=agent, activity=activity):
                    observed = check_agent_prompt.parse_trace(agent, stream(events[:-1] + [activity, events[-1]]), CODEX_LOG)
                    self.assertEqual(check_agent_prompt.inspect_run(agent, observed, scans, context),
                                     ["Hosted tool activity could not be fully verified"])


if __name__ == "__main__":
    unittest.main()
