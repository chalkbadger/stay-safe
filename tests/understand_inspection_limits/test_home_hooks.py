import json

from tests.support import ConfigCase, agent_home, closing_line, gap_items, run_home

BASE = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n'
COMMAND = '{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"private-program"}]}]}}'
INVALID = "config-2: hooks.json is not a valid JSON object. Fix the JSON syntax locally, then run stay-safe again."
UNREADABLE = "config-2: Could not read hooks.json. Check that it is a readable file and not a symlink."


class HomeHooksTests(ConfigCase):
    # Why: #942
    def test_selected_and_discovered_descriptions_require_text_or_null(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=BASE)
        path = home / ".codex" / "hooks.json"
        for mode, args, source in (("selected", ("--config", str(path)), "config-1"),
                                   ("discovered", (), "config-2")):
            for content, invalid in (("{}", False), ('{"description":null}', False),
                                     ('{"description":"5"}', False), ('{"description":5}', True),
                                     ('{"description":1e400}', True),
                                     ('{"description":{"private-description":true}}', True)):
                with self.subTest(mode=mode, content=content):
                    path.write_text(content, encoding="utf-8")
                    run = run_home(home, "--agent", "codex", *args, "--format", "json")
                    report = json.loads(run.stdout)
                    self.assertEqual(run.returncode, 2 if invalid else 0)
                    if invalid:
                        gap, = report["inspection_gaps"]
                        self.assertTrue(gap.startswith(f"{source}: "), gap)
                        self.assertIn("description", gap)
                        self.assertIn("text", gap)
                        self.assertEqual(report["file_inspection"], "incomplete")
                        self.assertEqual(report["top_level_settings"][source],
                                         {"interpreted": 0, "not_checked": 1, "not_recognized": 0})
                        markdown = run_home(home, "--agent", "codex", *args, "--format", "markdown")
                        self.assertEqual((markdown.returncode, markdown.stderr), (2, closing_line(markdown.stdout)))
                        self.assertIn("**Not checked: `description`.**", markdown.stdout)
                        self.assertIn("Set `description` to text, or remove it.", markdown.stdout)
                        self.assertNotIn("private-description", markdown.stdout)
                    else:
                        self.assertEqual(report["inspection_gaps"], [])
                        self.assertEqual(report["top_level_settings"][source],
                                         {"interpreted": len(json.loads(content)), "not_checked": 0,
                                          "not_recognized": 0})
                    self.assertNotIn("private-description", run.stdout + run.stderr)

    # Why: #942
    def test_a_bad_description_keeps_the_command_hook_finding_in_both_scan_modes(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=BASE)
        path = home / ".codex" / "hooks.json"
        path.write_text('{"description":5,' + COMMAND[1:], encoding="utf-8")
        for args, source in ((("--config", str(path)), "config-1"), ((), "config-2")):
            with self.subTest(source=source):
                run = run_home(home, "--agent", "codex", *args, "--format", "json")
                report = json.loads(run.stdout)
                self.assertEqual(run.returncode, 2)
                expected = [("configured_program", f"{source}:hooks.PreToolUse")]
                if not args:
                    expected[:0] = [("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                                    ("legacy_sandbox_credential_reads", "config-1:sandbox_mode")]
                self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]], expected)
                self.assertTrue(any("description" in gap for gap in report["inspection_gaps"]))
                self.assertIn(f"{source}: Hook execution policy is outside reader coverage.", report["inspection_gaps"])
                self.assertNotIn("private-program", run.stdout)

    # Why: #858
    def test_a_command_leaves_hook_execution_policy_unchecked(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=BASE)
        (home / ".codex" / "hooks.json").write_text(COMMAND)
        run = run_home(home)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertEqual(gap_items(run.stdout), [
            "**Not checked: whether your hooks are trusted and turned on.** stay-safe doesn't read the settings that "
            "decide whether Codex runs your hooks, so it treats each hook command as able to run.\n\n"
            "*What to do:* Check which hooks Codex trusts and has turned on, and remove any you don't use.\n\n"
            "*File `~/.codex/hooks.json`*"])

    # Why: #858
    def test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=BASE)
        target = self.config(COMMAND, "target.json")
        path = home / ".codex" / "hooks.json"
        for content, gap in ((b'{"private-program":', INVALID), (b'[]', INVALID), (b'\xff', INVALID),
                             (b'{"description":NaN}', INVALID), (b'{"description":Infinity}', INVALID),
                             (b'{"description":-Infinity}', INVALID),
                             (COMMAND.replace('"type"', '"timeout":NaN,"type"').encode(), INVALID),
                             (COMMAND.encode().ljust(1048577), "config-2: Input exceeds the 1 MiB size limit."),
                             (None, UNREADABLE)):
            with self.subTest(gap=gap, prefix=content and content[:55]):
                if content is None:
                    path.unlink()
                    path.symlink_to(target)
                else:
                    path.write_bytes(content)
                run = run_home(home, "--format", "json")
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                report = json.loads(run.stdout)
                self.assertEqual((report["file_inspection"], report["inspection_gaps"]), ("incomplete", [gap]))
                self.assertEqual(([risk["rule"] for risk in report["risks"]], report["ruled_out"]),
                                 (["codex_ai_approval_reviewer", "legacy_sandbox_credential_reads"], []))
                self.assertEqual([e for e in report["catalog"] if e["source"] == "config-2"], [])
                self.assertNotIn("private-program", run.stdout)

    # Why: #858
    def test_quoted_number_names_and_a_numeric_timeout_remain_valid(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=BASE)
        path = home / ".codex" / "hooks.json"
        for word in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(word=word):
                path.write_text(json.dumps({"description": word}))
                run = run_home(home, "--format", "json")
                self.assertEqual((run.returncode, json.loads(run.stdout)["inspection_gaps"]), (0, []))
        path.write_text(COMMAND.replace('"type"', '"timeout":10,"type"'))
        run = run_home(home, "--format", "json")
        report = json.loads(run.stdout)
        self.assertEqual((run.returncode, report["inspection_gaps"]),
                         (2, ["config-2: Hook execution policy is outside reader coverage."]))
        self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]],
                         [("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                          ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
                                  ("configured_program", "config-2:hooks.PreToolUse")])
