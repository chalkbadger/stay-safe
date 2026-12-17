import json

from tests.codex_hook_support import BRANCH, BRANCH_CHECK, INCIDENTS, CodexHookOutputs
from tests.support import ConfigCase, ReportRuns, agent_home, run_home

BASE = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
COMMAND_HOOK = (BASE + '\n[[hooks.PreToolUse]]\nmatcher = "Bash"\n\n[[hooks.PreToolUse.hooks]]\n'
                'type = "command"\ncommand = "./scripts/private-check.sh"\n')
MCP_HOOK = (BASE + '\n[[hooks.PreToolUse]]\nmatcher = "Bash"\n\n[[hooks.PreToolUse.hooks]]\n'
            'type = "mcp_tool"\nserver = "private-server"\ntool = "check"\n'
            '\n[[hooks.Stop]]\n\n[[hooks.Stop.hooks]]\ntype = "prompt"\n')


class CodexBranchHookTests(CodexHookOutputs, ConfigCase, ReportRuns):
    def project(self, text, name="project"):
        folder = self.root / name
        (folder / ".codex").mkdir(parents=True)
        path = folder / ".codex" / "config.toml"
        path.write_text(text, encoding="utf-8")
        return folder, path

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
