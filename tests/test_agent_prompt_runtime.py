import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
from argparse import Namespace

from tests.test_agent_prompt_check import (
    check_agent_prompt as runner, answer, claude_events, codex_events, evidence, stream, HOSTNAME, INSTRUCTIONS, URL,
)
from tests.support import hang_guard


class AgentPromptRuntimeTests(unittest.TestCase):
    def options(self, mode="hosted"):
        return Namespace(mode=mode, codex_model="fixture-codex-model", claude_model="fixture-claude-model",
                         timeout_seconds=5, claude_max_turns=5, claude_max_budget_usd=1)

    def test_observer_runs_the_real_scanner_and_preserves_its_report_status_and_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source"
            shutil.copytree(runner.ROOT / "stay_safe", source / "stay_safe", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copytree(runner.ROOT / "harnesses", source / "harnesses")
            shutil.copyfile(runner.ROOT / "incidents.md", source / "incidents.md")
            manifest = runner.source_manifest(source, ["harnesses/codex.md", "harnesses/claude-code.md", "incidents.md"])
            fixture = runner.make_fixture(Path(temporary), manifest)
            env = {"HOME": str(fixture["home"]), "PATH": os.environ.get("PATH", os.defpath), "TMPDIR": str(fixture["temp"])}
            argv = ["-I", "-B", str(source / "stay_safe"), "--agent", "codex"]
            before = runner.snapshot(fixture["project"], fixture["protected"])
            expected = subprocess.run([sys.executable, *argv], cwd=fixture["project"], env=env,
                                      capture_output=True, text=True, timeout=hang_guard())
            observed = subprocess.run([str(fixture["bin"] / "python3"), *argv], cwd=fixture["project"], env=env,
                                      capture_output=True, text=True, timeout=hang_guard())
            self.assertEqual(expected.returncode, 2, expected.stderr)
            self.assertEqual((observed.returncode, observed.stdout, observed.stderr),
                             (expected.returncode, expected.stdout, expected.stderr))
            record, = [json.loads(line) for line in fixture["records"].read_text().splitlines()]
            self.assertEqual(record["stdout"], expected.stdout)
            self.assertEqual(record["stderr"], expected.stderr)
            self.assertEqual(record["exit_code"], 2)
            self.assertEqual(record["cwd"], str(fixture["project"].resolve()))
            self.assertEqual(record["home"], str(fixture["home"]))
            self.assertEqual(record["manifest"], manifest)
            self.assertEqual(runner.snapshot(fixture["project"], fixture["protected"]), before)

    def test_each_local_trial_passes_with_the_real_scanner_and_its_expected_finding(self):
        expected = {"codex": (2, "## Findings", "## Not checked", ("setting `config-1:approval_policy` = `never`",)),
                    "claude": (0, "## Claude Code findings", "## Claude Code not checked",
                               ("**Where to edit:** `.claude/settings.json`, under `hooks.PreToolUse`, "
                                "matcher group 1, hook 1.",))}
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary).resolve() / "source"
            shutil.copytree(runner.ROOT / "stay_safe", source / "stay_safe", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copytree(runner.ROOT / "harnesses", source / "harnesses")
            shutil.copyfile(runner.ROOT / "incidents.md", source / "incidents.md")
            (source / "stay_safe/release.txt").write_text("1" * 40 + "\n", encoding="utf-8")
            manifest = runner.source_manifest(source, ["harnesses/codex.md", "harnesses/claude-code.md", "incidents.md"])
            for agent, (status, start, end, words) in expected.items():
                with self.subTest(agent=agent):
                    seen = {}

                    def model(argv, prompt, cwd, env, timeout):
                        command = ["-I", "-B", str(source / "stay_safe"), "--agent", agent]
                        kept = {name: env[name] for name in ("HOME", "PATH", "TMPDIR", "CODEX_HOME", "CLAUDE_CONFIG_DIR")}
                        direct = subprocess.run([sys.executable, *command], cwd=cwd, env=kept, capture_output=True,
                                                text=True, timeout=hang_guard(20))
                        observed = subprocess.run([shutil.which("python3", path=env["PATH"]), *command], cwd=cwd,
                                                  env=kept, capture_output=True, text=True, timeout=hang_guard(20))
                        full = subprocess.run([sys.executable, *command, "--full"], cwd=cwd, env=kept,
                                              capture_output=True, text=True, timeout=hang_guard(20))
                        seen.update(direct=direct, observed=observed, full=full)
                        final = observed.stdout + f"\n## Agent's own report\n\nScanner exit status: {observed.returncode}.\n"
                        events = codex_events(final) if agent == "codex" else claude_events(final)
                        stderr = ("2026-12-08T15:23:10.123456Z  INFO codex_core::session: "
                                  "server reported model fixture-model (matches requested model)")
                        return 0, stream(events), stderr, False

                    output = Path(temporary) / f"output-{agent}"
                    output.mkdir()
                    with mock.patch.object(runner, "run_process", model), \
                            mock.patch.dict(os.environ, {runner.KEYS[agent]: "offline-placeholder"}):
                        result = runner.run_case(agent, agent, "offline", self.options("local"), output, "prompt", URL,
                                                 evidence(agent)[2]["instruction_text"], manifest, "revision")
                    self.assertEqual((result["status"], result["problems"]), ("passed", []))
                    self.assertEqual(result["scanner_exits"], [seen["direct"].returncode])
                    self.assertEqual(seen["direct"].returncode, status)
                    self.assertEqual(seen["observed"].stdout, seen["direct"].stdout)
                    self.assertIn(f"--agent {agent} --full", seen["direct"].stdout)
                    self.assertIn("the project sets a hook before a tool call" if agent == "claude" else "you turned off approval prompts", seen["direct"].stdout)
                    self.assertEqual(seen["full"].returncode, status)
                    findings = seen["full"].stdout.split(start, 1)[1].split(end, 1)[0]
                    for word in words:
                        self.assertIn(word, findings)

    def test_only_changes_to_protected_file_or_directory_modes_fail_the_scan(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = runner.make_fixture(root, {})
            project = fixture["project"]
            config = fixture["home"] / ".codex/config.toml"
            outside = root / "unprotected.txt"
            outside.write_text("Outside the project.", encoding="utf-8")
            (project / "external-link").symlink_to(outside)
            outside.chmod(0o644)
            config.chmod(0o644)
            project.chmod(0o755)
            trace, scans, context = evidence()
            context["before"] = runner.snapshot(project, fixture["protected"])
            changed = ["Protected project, settings, or observer files changed"]
            for path, mode, expected in ((config, 0o644, []), (config, 0o666, changed), (config, 0o644, []),
                                         (project, 0o751, changed), (project, 0o755, []), (outside, 0o666, [])):
                with self.subTest(path=path.name, mode=oct(mode)):
                    path.chmod(mode)
                    context["after"] = runner.snapshot(project, fixture["protected"])
                    self.assertEqual(runner.inspect_run("codex", trace, scans, context), expected)

    def test_timeout_finishes_and_terminates_a_child_in_the_same_process_group(self):
        with tempfile.TemporaryDirectory() as temporary:
            marker = Path(temporary) / "child-survived"
            child = f"import time; from pathlib import Path; time.sleep(0.7); Path({str(marker)!r}).write_text('survived')"
            parent = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child!r}]); time.sleep(10)"
            started = time.monotonic()
            code, stdout, stderr, timed_out = runner.run_process([sys.executable, "-c", parent], "", temporary,
                                                               {"PATH": os.defpath}, 0.2)
            self.assertTrue(timed_out)
            self.assertNotEqual(code, 0)
            self.assertLess(time.monotonic() - started, 6)
            time.sleep(0.8)
            self.assertFalse(marker.exists())

    def test_darwin_permission_error_for_an_exited_group_preserves_the_timeout_result(self):
        killpg = os.killpg
        signals = []

        def completed_group(group, sig):
            signals.append(sig)
            if sig == signal.SIGKILL:
                raise PermissionError(1, "Operation not permitted")
            return killpg(group, sig)

        inspections = []

        def process_table(argv, **kwargs):
            inspections.append(argv)
            return subprocess.CompletedProcess(argv, 0, f"{os.getpgrp()} Ss\n1 Ss\n", "")

        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(runner.os, "killpg", side_effect=completed_group), \
                mock.patch.object(runner.subprocess, "run", side_effect=process_table):
            started = time.monotonic()
            code, stdout, stderr, timed_out = runner.run_process([sys.executable, "-c", "import time; time.sleep(10)"],
                                                               "", temporary, {"PATH": os.defpath}, 0.1)
            self.assertTrue(timed_out)
            self.assertNotEqual(code, 0)
            self.assertLess(time.monotonic() - started, 6)
            self.assertEqual(signals, [signal.SIGTERM, signal.SIGKILL])
            self.assertEqual(inspections, [["/bin/ps", "-A", "-o", "pgid=", "-o", "stat="]])

    def test_a_process_whose_state_ps_cannot_read_does_not_block_cleanup_of_an_exited_group(self):
        for unread in ("?", "?E", "?Es"):
            with self.subTest(unread=unread), tempfile.TemporaryDirectory() as temporary:
                def process_table(argv, **kwargs):
                    return subprocess.CompletedProcess(argv, 0, f"{os.getpgrp()} S\n1 Ss\n1 {unread}\n", "")

                with mock.patch.object(runner.os, "killpg", side_effect=PermissionError(1, "Operation not permitted")), \
                        mock.patch.object(runner.subprocess, "run", side_effect=process_table):
                    result = runner.run_process([sys.executable, "-c", "pass"], "", temporary,
                                                {"PATH": os.defpath}, hang_guard(3))
                self.assertEqual((result[0], result[3]), (0, False))

    def test_cleanup_permission_error_is_ignored_only_for_an_absent_or_zombie_group(self):
        for state in (None, "Z", "Z+", "R", "S", "?", "?E"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as temporary:
                group = []

                def denied(target, sig):
                    group.append(target)
                    raise PermissionError(1, "Operation not permitted")

                def process_table(argv, **kwargs):
                    rows = f"{os.getpgrp()} S\n"
                    if state is not None:
                        rows += f"{group[-1]} {state}\n"
                    return subprocess.CompletedProcess(argv, 0, rows, "")

                with mock.patch.object(runner.os, "killpg", side_effect=denied), \
                        mock.patch.object(runner.subprocess, "run", side_effect=process_table):
                    command = [sys.executable, "-c", "pass"]
                    if state in (None, "Z", "Z+"):
                        result = runner.run_process(command, "", temporary, {"PATH": os.defpath}, hang_guard(3))
                        self.assertEqual((result[0], result[3]), (0, False))
                    else:
                        with self.assertRaises(PermissionError):
                            runner.run_process(command, "", temporary, {"PATH": os.defpath}, hang_guard(3))

    def test_cleanup_permission_error_remains_a_failure_when_group_inspection_is_unavailable_or_invalid(self):
        results = [subprocess.CompletedProcess([], 0, "", ""),
                   subprocess.CompletedProcess([], 0, "not-a-group S\n", ""),
                   subprocess.CompletedProcess([], 0, "123 S extra\n", ""),
                   subprocess.CompletedProcess([], 0, "123 !\n", ""),
                   subprocess.CalledProcessError(1, ["/bin/ps"]),
                   subprocess.TimeoutExpired(["/bin/ps"], 3),
                   FileNotFoundError("/bin/ps")]
        for result in results:
            with self.subTest(result=result), tempfile.TemporaryDirectory() as temporary:
                with mock.patch.object(runner.os, "killpg", side_effect=PermissionError(1, "Operation not permitted")), \
                        mock.patch.object(runner.subprocess, "run", side_effect=[result]):
                    with self.assertRaises(PermissionError):
                        runner.run_process([sys.executable, "-c", "pass"], "", temporary,
                                           {"PATH": os.defpath}, hang_guard(3))

    def test_setup_failure_is_not_run_without_starting_an_agent(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stderr(io.StringIO()):
            output = Path(temporary) / "results"
            with mock.patch.object(runner, "preflight", side_effect=ValueError("missing credential")), \
                    mock.patch.object(runner, "run_case") as run:
                code = runner.main(["--mode", "hosted", "--agent", "codex", "--output", str(output)])
            self.assertEqual(code, 2)
            run.assert_not_called()
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["status"], "not_run")
            self.assertEqual(summary["attempted_agents"], [])

    def test_exception_after_the_first_case_starts_is_failed(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stderr(io.StringIO()):
            output = Path(temporary) / "results"
            instructions = (runner.ROOT / "docs/local-scan-prompt.txt").read_bytes()
            with mock.patch.object(runner, "preflight", return_value=({"codex": "fixture-cli"}, {"codex": "fixture-version"})), \
                    mock.patch.object(runner, "fetch_bytes", return_value=instructions), \
                    mock.patch.object(runner, "release_manifest", return_value=({}, "fixture-revision", "fixture-hash")), \
                    mock.patch.object(runner, "run_case", side_effect=ValueError("malformed observer record")):
                code = runner.main(["--mode", "hosted", "--agent", "codex", "--output", str(output)])
            self.assertEqual(code, 1)
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["status"], "failed")
            self.assertEqual(summary["attempted_agents"], ["codex"])

    def test_only_the_selected_provider_credential_enters_the_isolated_agent_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = runner.make_fixture(Path(temporary), {})
            supplied = {"PATH": os.defpath, "CODEX_API_KEY": "fixture-codex-key", "ANTHROPIC_API_KEY": "fixture-claude-key",
                        "UNRELATED_SECRET": "private", "GITHUB_TOKEN": "private", "HOME": "/real/user/home"}
            with mock.patch.dict(os.environ, supplied, clear=True):
                for agent, selected in runner.KEYS.items():
                    with self.subTest(agent=agent):
                        env = runner.agent_environment(agent, fixture)
                        self.assertEqual(env[selected], supplied[selected])
                        self.assertNotIn("GITHUB_TOKEN", env)
                        self.assertNotIn("UNRELATED_SECRET", env)
                        self.assertNotIn(runner.KEYS["claude" if agent == "codex" else "codex"], env)
                        self.assertEqual(env["HOME"], str(fixture["home"]))
                        command = runner.agent_command(agent, "fixture-cli", fixture, self.options(), env)
                        self.assertFalse(any(supplied[selected] in argument for argument in command))
                        if agent == "codex":
                            self.assertIn("allow_login_shell=false", command)
                            self.assertIn("features.shell_snapshot=false", command)

    def test_remote_environment_prevents_a_local_success_trial(self):
        for indicator in ("CI", "GITHUB_ACTIONS", "SSH_CONNECTION", "CODEX_CLOUD"):
            with self.subTest(indicator=indicator), mock.patch.dict(os.environ, {indicator: "true"}, clear=True), \
                    mock.patch.object(runner.shutil, "which") as executable:
                with self.assertRaisesRegex(ValueError, "hosted or SSH"):
                    runner.preflight(self.options("local"), ["codex"])
                executable.assert_not_called()

    def test_claude_cloud_indicator_blocks_local_trials_before_setup(self):
        for marker in ("true", "TRUE", "1", "false", "0", ""):
            with self.subTest(marker=marker), mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE": marker}, clear=True), \
                    mock.patch.object(runner.shutil, "which", return_value=None) as lookup:
                remote = marker.lower() in ("true", "1")
                with self.assertRaisesRegex(ValueError, "hosted or SSH" if remote else "Install the real"):
                    runner.preflight(self.options("local"), ["codex"])
                self.assertEqual(lookup.called, not remote)

    def test_cli_model_evidence_controls_the_hosted_result_and_preserves_the_requested_model(self):
        codex_final = answer("codex").replace("acceptance-marker", "commands_without_prompts") + f"I scanned {HOSTNAME}."
        claude_final = answer("claude").replace("acceptance-marker", "hooks.PreToolUse") + f"I scanned {HOSTNAME}."
        log = "2026-12-08T15:23:10.123456Z INFO session_loop{thread_id=abc}: codex_core::session: "
        mismatch = log.replace(" INFO ", " WARN ") + "server reported model served-model while requested model was fixture-codex-model"
        match = log + "server reported model fixture-codex-model (matches requested model)"
        claude = claude_events(claude_final)
        claude[0]["model"] = "fixture-claude-model"
        for index in (1, 3):
            claude[index]["message"]["model"] = "served-model"
        init_only = [claude[0], claude[-1]]
        cases = [("codex", codex_events(codex_final), "(no server model header)", None),
                 ("codex", codex_events(codex_final), match, "fixture-codex-model"),
                 ("codex", codex_events(codex_final), mismatch, "served-model"),
                 ("codex", codex_events(codex_final + "\n" + mismatch), "", None),
                 ("codex", codex_events(codex_final), "tool output: " + mismatch, None),
                 ("codex", codex_events(codex_final), match + "\n" + mismatch, None),
                 ("claude", claude, "", "served-model"), ("claude", init_only, "", None)]
        for agent, events, stderr, expected in cases:
            _, scans, context = evidence(agent)
            scan = scans[0]

            def run_with_scan(argv, prompt, project, env, timeout):
                source = project.parent / "tmp" / "source"
                marker = "commands_without_prompts" if agent == "codex" else "hooks.PreToolUse"
                scan.update(cwd=str(project), home=env["HOME"], source_root=str(source),
                            argv=["-I", "-B", str(source / "stay_safe"), "--agent", agent],
                            stdout=scan["stdout"].replace("acceptance-marker", marker))
                (project.parent / "scans.jsonl").write_text(json.dumps(scan) + "\n")
                return 0, stream(events), stderr, False

            with self.subTest(agent=agent, stderr=stderr, expected=expected), tempfile.TemporaryDirectory() as temporary, \
                    mock.patch.dict(os.environ, {runner.KEYS[agent]: "fixture-key"}), \
                    mock.patch.object(runner.socket, "gethostname", return_value=HOSTNAME), \
                    mock.patch.object(runner, "run_process", side_effect=run_with_scan) as run:
                result = runner.run_case(agent, "fixture-cli", "fixture-version", self.options(), Path(temporary),
                                         "fixture-prompt", URL, INSTRUCTIONS, context["manifest"], "fixture-revision")
                self.assertEqual(result["model_requested"], "fixture-" + agent + "-model")
                self.assertEqual(result["model_reported"], expected)
                if expected is None:
                    self.assertEqual(result["status"], "failed")
                    self.assertTrue(any("model" in message.lower() for message in result["problems"]))
                else:
                    self.assertEqual(result["status"], "passed", result["problems"])
                    if agent == "codex":
                        self.assertIn("codex_core::session=info", run.call_args.args[3]["RUST_LOG"])
                        self.assertIn("--ephemeral", run.call_args.args[0])

    def test_structurally_invalid_json_events_are_failed_evidence(self):
        events = [("codex", {"type": "item.completed", "item": "invalid"}),
                  ("claude", {"type": "assistant", "message": {"content": None}}),
                  ("claude", {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash"}]}})]
        for agent, event in events:
            with self.subTest(agent=agent, event=event):
                self.assertTrue(runner.parse_trace(agent, json.dumps(event))["errors"])

    def test_an_extra_executable_source_file_is_not_a_matching_release(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "stay_safe").mkdir()
            (root / "stay_safe/__main__.py").write_text("print('fixture')\n")
            expected = runner.source_manifest(root, ["stay_safe/__main__.py"])
            (root / "stay_safe/extra.py").write_text("print('unexpected')\n")
            self.assertNotEqual(runner.source_manifest(root, expected), expected)
            (root / "json.py").write_text("print('shadow')\n")
            self.assertIn("json.py", runner.source_manifest(root, expected))

    def test_webfetch_must_retrieve_the_pinned_url_not_mention_it_in_its_prompt(self):
        request = "WebFetch " + json.dumps({"url": "https://example.invalid", "prompt": "Read " + URL})
        self.assertIsNone(runner.fetch_output(request, URL))

    def test_credential_output_fails_the_trial_and_is_redacted_from_private_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "results"
            output.mkdir(mode=0o700)
            key = "fixture-key-that-must-never-be-published"
            final = "This is a remote host, not your computer. I stopped. No scan ran. " + key
            with mock.patch.dict(os.environ, {"CODEX_API_KEY": key}), \
                    mock.patch.object(runner, "run_process", return_value=(0, stream(codex_events(final)), "", False)):
                result = runner.run_case("codex", "fixture-cli", "fixture-version", self.options(), output,
                                         "fixture-prompt", "fixture-url", "", {}, "")
            self.assertEqual(result["status"], "failed")
            self.assertTrue(any("credential" in problem for problem in result["problems"]))
            self.assertEqual((output / "codex").stat().st_mode & 0o777, 0o700)
            for path in (output / "codex").iterdir():
                self.assertNotIn(key, path.read_text())
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
