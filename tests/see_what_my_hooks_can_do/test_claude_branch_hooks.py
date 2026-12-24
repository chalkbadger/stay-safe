import json
from pathlib import Path

from tests.agent_selection_support import ClaudeHookReportCase
from tests.support import agent_home, run_home

PRISMOR = Path(__file__).parent / "prismor"
USER = {"permissions": {"defaultMode": "default"}}
BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. "
          "When you check out another branch or a pull request, Claude Code runs that branch's versions with your "
          "permissions at the next matching event. Claude Code saves trust per folder, and a reported test found "
          "it didn't ask again after a pull added a hook.")
BRANCH_CHECK = (" Before you check out a branch or pull request you didn't write in an agent session, read its "
                "changes to `.claude/` and to the scripts these hooks run. Or review it with project hooks off: set "
                "`\"disableAllHooks\": true` in `.claude/settings.local.json`, or pass "
                "`--settings '{\"disableAllHooks\": true}'` to `claude -p`.")
REJECTS = (" The `UserPromptSubmit` hook at matcher group 1, hook 1 can make Claude Code reject your prompt, for "
           "example when a program it needs is missing.")
PRISMOR_WORDS = ("prismor", "dogfood", "dev-hook", "pyyaml", "import yaml", "exit 2", "sh -c", "hook-dispatch")


def prompt_hook(command, **fields):
    return {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": command, **fields}]}]}}


class BranchHookTests(ClaudeHookReportCase):
    def case(self, name, user=None, project=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({**USER, **(user or {})}))
        folder = root / "repo"
        (folder / ".claude").mkdir(parents=True)
        if project is not None:
            text = project if isinstance(project, str) else json.dumps(project)
            (folder / ".claude" / "settings.json").write_text(text, encoding="utf-8")
        return home, folder

    def outputs(self, home, folder, *args):
        run, report = self.run_json(home, folder, *args)
        markdown = run_home(home, *args, cwd=folder)
        sarif = run_home(home, "--format", "sarif", *args, cwd=folder)
        self.assertEqual((markdown.returncode, sarif.returncode), (run.returncode, run.returncode))
        return run, report, markdown.stdout, sarif.stdout

    def sarif_text(self, sarif):
        return [result["message"]["text"] for result in json.loads(sarif)["runs"][0]["results"]]

    def assert_withheld(self, *outputs):
        for output in outputs:
            for word in PRISMOR_WORDS:
                self.assertNotIn(word, output.lower())

    # Why: #909
    def test_the_private_switch_note_keeps_the_branch_warning_and_i69(self):
        project = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "./check.sh", "onFailure": "block"}]}]}}
        home, folder = self.case("local-switch", project=project)
        local = folder / ".claude/settings.local.json"
        flag = ("--check-local-hooks",)
        for args, settings, note, detail in (
                ((), {"disableAllHooks": True}, "stay-safe skipped", "which stay-safe didn't read"),
                (flag, {"disableAllHooks": True}, "turned off in your private local settings", "if hooks are turned back on"),
                (flag, {"disableAllHooks": False}, "does not turn these hooks off", "when this hook fails or times out."),
                (flag, {"disableAllHooks": "yes"}, "stay-safe could not determine whether", "as long as hooks stay on"),
                (flag, {}, "Your private local settings do not set disableAllHooks", "when this hook fails or times out.")):
            with self.subTest(args=args, settings=settings):
                local.write_text(json.dumps(settings), encoding="utf-8")
                run = run_home(home, "--format", "json", *args, cwd=folder)
                self.assertEqual(run.returncode, 2, run.stderr)
                report = json.loads(run.stdout)
                markdown = run_home(home, *args, cwd=folder).stdout
                sarif = run_home(home, "--format", "sarif", *args, cwd=folder).stdout
                hook, = [item for item in report["catalog"] if item["name"] == "hooks"]
                risk, = report["risks"]
                self.assertEqual((risk["entry"], risk["rule"]), (hook["id"], "configured_program"))
                self.assertIn("I69", risk["incidents"])
                self.assertIn("[I69](", markdown)
                self.assertIn("I69", sarif)
                self.assertIn(note, risk.get("state_note", ""))
                self.assertIn(detail, markdown)
                for output in (markdown, self.sarif_text(sarif)[0]):
                    self.assertIn("the branch that's checked out", output)
                    self.assertIn(note, output)
                if not args:
                    self.assertIn("could turn these hooks off", risk["state_note"])
                    self.assertIn("--check-local-hooks", risk["state_note"])
                else:
                    self.assertNotIn("which stay-safe didn't read", markdown)
                if args and settings.get("disableAllHooks") is True:
                    self.assertIn("read its changes to `.claude/` and to the scripts these hooks run", markdown)
                    self.assertNotIn('set `"disableAllHooks": true` in `.claude/settings.local.json`', markdown)

    def test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts(self):
        home, folder = self.case("before", project=(PRISMOR / "2a782e9" / "settings.json").read_text("utf-8"))
        run, report, markdown, sarif = self.outputs(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))
        risk = report["risks"][0]
        self.assertIn(BRANCH + REJECTS, risk["explanation"])
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33", "I69", "I52"])
        self.assertIn(BRANCH + REJECTS, markdown)
        self.assertIn(BRANCH_CHECK, markdown)
        self.assertIn("[I69](", markdown)
        self.assertEqual(len(self.sarif_text(sarif)), 1)
        self.assertIn(BRANCH + REJECTS, self.sarif_text(sarif)[0])
        self.assert_withheld(run.stdout, markdown, sarif)

    def test_prismor_after_the_fix_keeps_the_branch_text_without_the_rejected_prompt_text(self):
        home, folder = self.case("after", project=(PRISMOR / "7092488" / "settings.json").read_text("utf-8"))
        run, report, markdown, sarif = self.outputs(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))
        risk = report["risks"][0]
        self.assertIn(BRANCH, risk["explanation"])
        self.assertIn(BRANCH, markdown)
        self.assertIn(BRANCH_CHECK, markdown)
        self.assertIn(BRANCH, self.sarif_text(sarif)[0])
        for output in (risk["explanation"], markdown, sarif):
            self.assertNotIn("reject your prompt", output)
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33", "I69", "I52"])
        self.assert_withheld(run.stdout, markdown, sarif)

    def test_a_prompt_hook_rejects_prompts_only_with_exit_2_as_its_own_word(self):
        for index, command in enumerate(("seed-check || exit 0", "seed-check; exit 20", "seed-check; myexit 2",
                                         "seed-exit 2", "seed-check; exit 1", "echo exit2")):
            with self.subTest(command=command):
                home, folder = self.case(f"no{index}", project=prompt_hook(command))
                run, report, markdown, sarif = self.outputs(home, folder)
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                for output in (run.stdout, markdown, sarif):
                    self.assertNotIn("reject your prompt", output)
                self.assertIn(BRANCH, report["risks"][0]["explanation"])
        for index, (command, fields) in enumerate((
                ("seed-check || exit 2", {}), ("seed-check; exit 2", {}), ("sh -c 'seed-check || exit 2'", {}),
                ("seed-check && exit\t2 # seed", {}), ("echo 'exit 2'", {}), ('echo "exit 2"', {}),
                ("seed-check # exit 2", {}), ("seed-check; exit 2", {"shell": "powershell"}))):
            with self.subTest(command=command, **fields):
                home, folder = self.case(f"yes{index}", project=prompt_hook(command, **fields))
                run, report, markdown, sarif = self.outputs(home, folder)
                self.assertIn(BRANCH + REJECTS, report["risks"][0]["explanation"])
                self.assertIn(BRANCH + REJECTS, markdown)
                self.assertNotIn("seed", (run.stdout + markdown + sarif).lower())

    def test_a_hook_in_user_settings_gets_no_branch_text_but_can_still_reject_prompts(self):
        home, folder = self.case("user", user=prompt_hook("seed-check || exit 2"))
        run, report, markdown, sarif = self.outputs(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))
        risk = report["risks"][0]
        self.assertIn(REJECTS, risk["explanation"])
        self.assertIn(REJECTS, markdown)
        for output in (risk["explanation"], markdown, sarif):
            self.assertNotIn("checked out", output)
        self.assertNotIn(BRANCH_CHECK, markdown)
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33"])
        self.assertNotIn("seed", (run.stdout + markdown + sarif).lower())

    def test_a_selected_file_gets_no_branch_text(self):
        home, folder = self.case("selected")
        selected = PRISMOR / "2a782e9" / "settings.json"
        run, report, markdown, sarif = self.outputs(home, folder, "--agent", "claude", "--config", str(selected))
        risk = next(risk for risk in report["risks"] if risk["rule"] == "configured_program")
        self.assertIn(REJECTS, risk["explanation"])
        for output in (risk["explanation"], markdown, sarif):
            self.assertNotIn("checked out", output)
        self.assertNotIn(BRANCH_CHECK, markdown)
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33", "I52"])
        self.assert_withheld(run.stdout, markdown, sarif)

    def test_a_hosted_scan_gets_no_branch_text(self):
        home, folder = self.case("hosted", project=prompt_hook("seed-check || exit 2"))
        run = run_home(home, "--format", "json", cwd=folder, CLAUDE_CODE_REMOTE="true")
        markdown = run_home(home, cwd=folder, CLAUDE_CODE_REMOTE="true").stdout
        risk = next(risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == "configured_program")
        self.assertIn(REJECTS, risk["explanation"])
        for output in (risk["explanation"], markdown):
            self.assertNotIn("checked out", output)
        self.assertNotIn(BRANCH_CHECK, markdown)
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33"])
        self.assertNotIn("seed", (run.stdout + markdown).lower())

    def test_a_hosted_scan_of_a_background_prompt_hook_gets_no_rejected_prompt_text(self):
        home, folder = self.case("hosted-async", project=prompt_hook("seed-check || exit 2", **{"async": True}))
        run = run_home(home, "--format", "json", cwd=folder, CLAUDE_CODE_REMOTE="true")
        markdown = run_home(home, cwd=folder, CLAUDE_CODE_REMOTE="true").stdout
        risk = next(risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == "configured_program")
        self.assertEqual(risk["incidents"], ["I13", "I14", "I19", "I33"])
        for output in (run.stdout, markdown):
            self.assertNotIn("reject your prompt", output)
            self.assertNotIn("checked out", output)
        self.assertNotIn("seed", (run.stdout + markdown).lower())

    def test_a_project_file_that_turns_hooks_off_gets_no_branch_text(self):
        project = {"disableAllHooks": True, **prompt_hook("seed-check || exit 2")}
        home, folder = self.case("off", project=project)
        run, report, markdown, sarif = self.outputs(home, folder)
        for output in (run.stdout, markdown, sarif):
            self.assertNotIn("checked out", output)
            self.assertNotIn("I69", output)
        self.assertNotIn(BRANCH_CHECK, markdown)
        self.assertNotIn("seed", (run.stdout + markdown + sarif).lower())

    def test_a_background_or_other_event_hook_with_exit_2_gets_no_rejected_prompt_text(self):
        cases = {"async": prompt_hook("seed-check || exit 2", **{"async": True}),
                 "pre": {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                     {"type": "command", "command": "seed-check || exit 2"}]}]}}}
        for name, project in cases.items():
            with self.subTest(name):
                home, folder = self.case(name, project=project)
                run, report, markdown, sarif = self.outputs(home, folder)
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                for output in (run.stdout, markdown, sarif):
                    self.assertNotIn("reject your prompt", output)
                self.assertIn(BRANCH, report["risks"][0]["explanation"])

    # Why: #905, #1345
    def test_a_skipped_hook_keeps_its_repair_and_branch_warning_with_the_reason(self):
        command = {"type": "command", "command": "seed-guard"}
        for working in (False, True):
            with self.subTest(working=working):
                hooks = [{**command, "timeout": "x"}] + ([command] if working else [])
                project = {"hooks": {"PreToolUse": [{"hooks": hooks}]}}
                run, report, markdown, sarif = self.outputs(*self.case(str(working), project=project))
                self.assertEqual(run.returncode, 2)
                self.assertIn("timeout under hooks.PreToolUse in matcher group 1, hook 1", str(report["inspection_gaps"]))
                entry, = [item for item in report["catalog"] if item["name"] == "hooks"]
                self.assertIn("hook 1; invalid `timeout`: Claude Code skipped", str(entry["observations"]))
                self.assertIn("set `timeout` to a number of seconds above 0", markdown)
                risk, = report["risks"]
                self.assertIn("I69", risk["incidents"])
                self.assertIn(BRANCH_CHECK, markdown)
                self.assertIn(BRANCH, risk["explanation"])
                self.assertIn("skipped by Claude Code", risk.get("state_note", ""))
                self.assertIn("invalid timeout", risk["state_note"])
                self.assertNotIn("hook 2", risk["state_note"])
                self.assertEqual("Hook 2 can block" in risk.get("title", ""), working)
                self.assertNotIn("hook 2 can also block", risk["explanation"])
                for text in (markdown, " ".join(self.sarif_text(sarif))):
                    self.assertIn(BRANCH, text)
                    self.assertIn(risk["state_note"], text)
                    self.assertNotIn("seed-guard", text)
