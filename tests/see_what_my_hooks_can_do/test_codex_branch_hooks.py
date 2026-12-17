import json

from tests.support import ConfigCase, ReportRuns, agent_home, finding_items, gap_items, run_home

BASE = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
COMMAND_HOOK = (BASE + '\n[[hooks.PreToolUse]]\nmatcher = "Bash"\n\n[[hooks.PreToolUse.hooks]]\n'
                'type = "command"\ncommand = "./scripts/private-check.sh"\n')
MCP_HOOK = (BASE + '\n[[hooks.PreToolUse]]\nmatcher = "Bash"\n\n[[hooks.PreToolUse.hooks]]\n'
            'type = "mcp_tool"\nserver = "private-server"\ntool = "check"\n'
            '\n[[hooks.Stop]]\n\n[[hooks.Stop.hooks]]\ntype = "prompt"\n')
BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. "
          "Codex's approval of a hook covers its entry in this file, including the command as written, but not the "
          "script that command runs. So when you check out a branch or pull request that changes the script and "
          "leaves the hook's entry as it was, Codex runs the new script under your earlier approval, without asking "
          "you again.")
BRANCH_CHECK = (" Before you check out a branch or pull request you didn't write in an agent session, read its "
                "changes to `.codex/` and to the scripts these hooks run.")
INCIDENTS = ["I13", "I14", "I19", "I33"]
MATCH_UNKNOWN = ("**Not checked: where your hooks come from.** Stay-safe could not tell whether the selected file is "
                 "the project's settings file, so it didn't say whether its hooks come from the checked-out branch.")


class CodexBranchHookTests(ConfigCase, ReportRuns):
    def project(self, text, name="project"):
        folder = self.root / name
        (folder / ".codex").mkdir(parents=True)
        path = folder / ".codex" / "config.toml"
        path.write_text(text, encoding="utf-8")
        return folder, path

    def outputs(self, *args):
        data = self.run_cli("--agent", "codex", *args, "--format", "json")
        markdown = self.run_cli("--agent", "codex", *args)
        sarif = self.run_cli("--agent", "codex", *args, "--format", "sarif")
        self.assertEqual((markdown.returncode, sarif.returncode), (data.returncode, data.returncode))
        return data.stdout, markdown.stdout, sarif.stdout

    def hook_risk(self, data):
        found = [risk for risk in json.loads(data)["risks"] if risk["entry"].endswith(":hooks.PreToolUse")]
        self.assertEqual(len(found), 1, data)
        self.assertEqual(found[0]["rule"], "configured_program")
        return found[0]

    def hook_finding(self, markdown):
        found = [item for item in finding_items(markdown) if "Your `PreToolUse` hooks can start a program" in item]
        self.assertEqual(len(found), 1, markdown)
        return found[0]

    def sarif_text(self, sarif):
        found = [result["message"]["text"] for result in json.loads(sarif)["runs"][0]["results"]
                 if result["ruleId"] == "configured_program"]
        self.assertEqual(len(found), 1, sarif)
        return found[0]

    def assert_no_branch_text(self, data, markdown, sarif):
        risk = self.hook_risk(data)
        self.assertEqual(risk["incidents"], INCIDENTS)
        self.assertNotIn("branch_note", risk)
        for output in (data, markdown, sarif):
            self.assertNotIn("checked out", output)
            self.assertNotIn("I69", output)
        self.assertNotIn(BRANCH_CHECK, markdown)

    def test_my_project_hook_says_its_script_comes_from_the_checked_out_branch(self):
        folder, path = self.project(COMMAND_HOOK)
        data, markdown, sarif = self.outputs("--config", str(path), "--workspace", str(folder))
        risk = self.hook_risk(data)
        self.assertTrue(risk["explanation"].endswith(BRANCH), risk["explanation"])
        self.assertEqual(" " + risk["branch_note"], BRANCH)
        self.assertEqual(risk["incidents"], INCIDENTS + ["I69"])
        finding = self.hook_finding(markdown)
        self.assertIn("you didn't intend." + BRANCH + "\n\n", finding)
        self.assertIn("[I69](", finding)
        self.assertIn("*Check:* Read the command or script in each `[[hooks.PreToolUse.hooks]]` entry before "
                      "deciding which to keep." + BRANCH_CHECK, finding)
        self.assertNotIn("disableAllHooks", markdown)
        self.assertTrue(self.sarif_text(sarif).endswith(BRANCH), sarif)
        for output in (data, markdown, sarif):
            self.assertNotIn("private-", output)
            self.assertNotIn("scripts/", output)

    def test_a_project_hook_selected_without_workspace_gets_no_branch_text(self):
        _, path = self.project(COMMAND_HOOK)
        self.assert_no_branch_text(*self.outputs("--config", str(path)))

    def test_another_projects_codex_config_beside_my_workspace_gets_no_branch_text(self):
        _, other = self.project(COMMAND_HOOK, "other")
        bare = self.root / "bare"
        bare.mkdir()
        mine, _ = self.project(COMMAND_HOOK, "mine")
        for name, workspace in (("my project has no .codex folder", bare), ("my project has the same file", mine)):
            with self.subTest(name):
                self.assert_no_branch_text(*self.outputs("--config", str(other), "--workspace", str(workspace)))

    def test_a_user_config_hook_gets_no_branch_text(self):
        folder, _ = self.project(COMMAND_HOOK)
        user = self.root / "user" / "config.toml"
        user.parent.mkdir()
        user.write_text(COMMAND_HOOK, encoding="utf-8")
        with self.subTest("selected beside a workspace"):
            self.assert_no_branch_text(*self.outputs("--config", str(user), "--workspace", str(folder)))
        with self.subTest("found in the Codex home"):
            home = agent_home(self.root, codex=COMMAND_HOOK)
            runs = [run_home(home, "--agent", "codex", "--workspace", str(folder), *fmt, cwd=folder)
                    for fmt in (("--format", "json"), (), ("--format", "sarif"))]
            self.assertEqual(len({run.returncode for run in runs}), 1)
            self.assert_no_branch_text(*(run.stdout for run in runs))

    def test_a_project_file_whose_hooks_run_no_command_gets_no_branch_text(self):
        folder, path = self.project(MCP_HOOK)
        data, markdown, sarif = self.outputs("--config", str(path), "--workspace", str(folder))
        self.assertEqual([risk["rule"] for risk in json.loads(data)["risks"] if ":hooks." in risk["entry"]], [])
        for output in (data, markdown, sarif):
            self.assertNotIn("checked out", output)
            self.assertNotIn("I69", output)
            self.assertNotIn("private-", output)

    def match_gaps(self, markdown):
        return [item for item in gap_items(markdown) if item.startswith("**Not checked: where your hooks come from.**")]

    def test_a_hook_file_stay_safe_cannot_match_to_my_project_is_listed_under_not_checked(self):
        _, other = self.project(COMMAND_HOOK, "other")
        mine = self.root / "mine"
        mine.mkdir()
        (mine / ".codex").symlink_to(mine / ".codex")
        data, markdown, sarif = self.outputs("--config", str(other), "--workspace", str(mine))
        self.assert_no_branch_text(data, markdown, sarif)
        found = self.match_gaps(markdown)
        self.assertEqual(len(found), 1, gap_items(markdown))
        self.assertTrue(found[0].startswith(MATCH_UNKNOWN), found[0])
        gaps = json.loads(data)["inspection_gaps"]
        self.assertEqual([gap for gap in gaps if "checked-out branch" in gap],
                         ["config-1: Stay-safe could not tell whether the selected file is the project's settings "
                          "file, so it didn't say whether its hooks come from the checked-out branch."])
        self.assertNotIn("private-", data + markdown + sarif)
        with self.subTest("hooks that run no command"):
            _, quiet = self.project(MCP_HOOK, "quiet")
            _, markdown, _ = self.outputs("--config", str(quiet), "--workspace", str(mine))
            self.assertEqual(self.match_gaps(markdown), [])

    def test_a_hook_file_stay_safe_can_match_either_way_gets_no_match_item(self):
        folder, path = self.project(COMMAND_HOOK)
        _, other = self.project(COMMAND_HOOK, "other")
        for name, args in (("my project's file", ("--config", str(path), "--workspace", str(folder))),
                           ("another project's file", ("--config", str(other), "--workspace", str(folder))),
                           ("without a workspace", ("--config", str(path),))):
            with self.subTest(name):
                data, markdown, _ = self.outputs(*args)
                self.assertEqual(self.match_gaps(markdown), [])
                self.assertNotIn("checked-out branch", data)
