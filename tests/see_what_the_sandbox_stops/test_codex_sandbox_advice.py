import json

from tests.split_parts_support import (COMMANDS_KEY, FILE, ORDINARY, SAVED_STILL, TOP, WHERE, WhatToDoCase, block,
                                       commands, full_access_tools, passed, sandbox, what_to_do)
from tests.support import finding_items, section


class CodexSandboxAdviceTests(WhatToDoCase):
    # Why: #117
    def test_profile_in_either_file_preserves_approval_and_gap_advice(self):
        profile = 'default_permissions=":read-only"\napproval_policy="on-request"\n'
        never = 'approval_policy="never"\n'
        cases = [(1, (never, profile), "`config-2`"), (2, (profile, never), "`config-1`"),
                 (1, (never, profile + 'sandbox_mode="read-only"\n'), "`config-2`"),
                 (1, (never, 'default_permissions=false\n'), "`config-2`"),
                 (2, (profile, never, profile), "`config-1`, `config-3`"),
                 (1, (never, '[permissions.dev]\n'), None)]
        for index, texts, selector_files in cases:
            with self.subTest(files=texts):
                report = self.run_cli(*self.files(*texts)).stdout
                finding = next(item for item in finding_items(report) if "Rule `commands_without_prompts`" in item)
                advice = what_to_do(finding)
                file = passed(f"config-{index}")
                self.assertEqual(advice, commands(file=file, where=file, profile=selector_files))
                gap = next(item for item in section(report, "Not checked").split("\n\n---\n\n")
                           if "**Not checked: your sandbox setting.**" in item and f"*File `config-{index}`*" in item)
                step = gap.split("*What to do:* ")[1].split("\n\n")[0]
                expected = (f"Review `default_permissions` in {selector_files} and any profile it names." if selector_files else
                            "Check the sandbox setting wherever you run Codex (the app or the command line). "
                            'To set it in a file, add `sandbox_mode = "read-only"` or `"workspace-write"` to your config file.')
                self.assertEqual(step, expected)
                self.assertIn("**Not checked: your permission profiles.** Stay-safe doesn't check permission profiles "
                              "or what commands they allow.", report)

        found = self.findings(*self.files(profile, never + 'sandbox_mode="workspace-write"\n'))
        project = passed("config-2")
        self.assertEqual(found[COMMANDS_KEY], commands("workspace-write", project, project, profile="`config-1`"))

    # Why: #318
    def test_commands_advice_never_loosens_the_configured_sandbox(self):
        for sandbox_mode in ("read-only", "workspace-write", "danger-full-access", None):
            with self.subTest(sandbox_mode=sandbox_mode):
                text = 'approval_policy = "never"\n' + (f'sandbox_mode = "{sandbox_mode}"\n' if sandbox_mode else "")
                found = self.findings("--config", str(self.config(text)))
                self.assertEqual(found[("commands_without_prompts", "config-1:approval_policy")], commands(sandbox_mode))

    # Why: #318
    def test_missing_sandbox_gap_leads_with_read_only_when_prompts_are_off(self):
        for approval, first, second in (("never", "read-only", "workspace-write"),
                                        ("on-request", "workspace-write", "read-only")):
            with self.subTest(approval=approval):
                result = self.run_cli(*self.files(f'approval_policy = "{approval}"\n'))
                self.assertEqual(result.returncode, 2)
                gap = section(result.stdout, "Not checked")
                self.assertIn("**Not checked: your sandbox setting.**", gap)
                self.assertIn(f'add `sandbox_mode = "{first}"` or `"{second}"` to your config file.', gap)

    # Why: #374
    def test_full_access_command_finding_with_on_request_recommends_a_sandbox(self):
        args = ("--config", str(self.config('approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n')))
        found = self.findings(*args)
        self.assertEqual(found[("commands_without_prompts", "config-1:approval_policy")], block(
            'Set `sandbox_mode = "workspace-write"` and keep `approval_policy = "on-request"` (commands can write in '
            f'your workspace and in any extra folders in `writable_roots`, so review that list). {ORDINARY} Stricter: '
            '`sandbox_mode = "read-only"` (commands '
            "can't write files). Either way, commands a saved approval allows still run outside the sandbox.",
            "`sandbox_mode` " + TOP,
            f'Edit {FILE} to set `sandbox_mode = "workspace-write"` without changing `approval_policy`',
            f"Look for `approval_policy` and `sandbox_mode` in {WHERE}."))
        self.assertIn("**With these settings, Codex runs most commands without asking you.** With "
                      '`sandbox_mode = "danger-full-access"`, ordinary commands can run without asking, including ones '
                      "that delete or change files. For commands without a matching rule, Codex asks first only if it "
                      "flags the command as dangerous, such as a forced `rm`.", self.run_cli(*args).stdout)

    # Why: #374
    def test_full_access_tool_finding_offers_a_copyable_approval_edit_and_a_separate_sandbox_option(self):
        file = self.config('approval_policy = "never"\nsandbox_mode = "danger-full-access"\n'
                           '[mcp_servers.git]\nurl = "https://example.invalid"\ndefault_tools_approval_mode = "prompt"\n')
        found = self.findings("--config", str(file))
        self.assertEqual(found[("automatic_tools", "config-1:approval_policy")], full_access_tools())

    # Why: #141
    def test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review(self):
        roots = '[sandbox_workspace_write]\nwritable_roots = ["/outside-project"]\n'
        gap = ("config-1: sandbox_workspace_write.writable_roots lists extra folders commands may write, "
               "some possibly outside the workspace. Their paths are withheld. "
               "No --workspace was supplied to check project .codex. The folders' other effects were not assessed.")
        for approval, key in (("on-request", ("commands_without_prompts", "config-1:approval_policy")), ("never", ("automatic_tools", "config-1:approval_policy"))):
            with self.subTest(approval=approval):
                server = '[mcp_servers.search]\nurl = "https://example.invalid/mcp"\n' if approval == "never" else ""
                before = f'approval_policy = "{approval}"\nsandbox_mode = "danger-full-access"\n' + server + roots
                self.assertIn("`writable_roots`", self.findings("--config", str(self.config(before)))[key])
                after = self.config(before.replace("danger-full-access", "workspace-write"))
                report = json.loads(self.run_cli("--config", str(after), "--format", "json").stdout)
                self.assertNotIn(key, [(r["rule"], r["entry"]) for r in report["risks"]])
                self.assertIn(gap, report["inspection_gaps"])
                self.assertNotIn("outside-project", json.dumps(report))

    # Why: #165
    def test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only(self):
        first = passed("config-1")
        read_only = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
        for approval, key in (("on-request", ("commands_without_prompts", "config-1:approval_policy")),
                              ("never", ("automatic_tools", "config-1:approval_policy"))):
            full = f'approval_policy = "{approval}"\nsandbox_mode = "danger-full-access"\n'
            with self.subTest(approval=approval, files="with read-only"):
                found = self.findings(*self.files(full, read_only))
                self.assertEqual(found[("unrestricted_filesystem", "config-1:sandbox_mode")], sandbox(first, other="config-2"))
                what = found[key]
                self.assertNotIn("workspace-write", what)
                if approval == "never":
                    self.assertEqual(what, full_access_tools(first, other="config-2"))
                else:
                    self.assertEqual(what, block(
                        'Set `sandbox_mode = "read-only"`, as `config-2` does, and keep `approval_policy = "on-request"` '
                        f"(commands can't write files). {ORDINARY} But {SAVED_STILL}",
                        "`sandbox_mode` " + TOP,
                        f'Edit {first} to set `sandbox_mode = "read-only"` without changing `approval_policy`',
                        f"Look for `approval_policy` and `sandbox_mode` in {first}."))
            with self.subTest(approval=approval, files="alone"):
                what = self.findings(*self.files(full))[key]
                if approval == "never":
                    self.assertEqual(what, full_access_tools(first))
                else:
                    self.assertTrue(what.startswith('*What to do:* Set `sandbox_mode = "workspace-write"`'), what)
