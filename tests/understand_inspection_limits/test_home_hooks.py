import json

from tests.support import ConfigCase, agent_home, closing_line, gap_items, run_home

BASE = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n'
COMMAND = '{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"private-program"}]}]}}'
INVALID = "config-2: hooks.json is not a valid JSON object. Fix the JSON syntax locally, then run stay-safe again."
UNREADABLE = "config-2: Could not read hooks.json. Check that it is a readable file and not a symlink."


class HomeHooksTests(ConfigCase):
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
                self.assertEqual((report["risks"], report["ruled_out"]), ([], []))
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
                         [("configured_program", "config-2:hooks.PreToolUse")])
