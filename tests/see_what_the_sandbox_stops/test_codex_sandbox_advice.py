import json

from stay_safe.report import inspect, render
from tests.split_parts_support import (COMMANDS_KEY, FILE, ORDINARY, SANDBOX_ADMIN, SAVED_STILL, TOP, WHERE, WhatToDoCase, block,
                                       commands, full_access_tools, passed, sandbox, what_to_do)
from tests.support import finding_items, section


NEVER = 'approval_policy = "never"\n'
FULL = 'sandbox_mode = "danger-full-access"'
PROFILE = 'default_permissions = ":danger-full-access"'
PROFILE_LINK = '[profile in Finding 1](#finding-1)'
SERVER = '[mcp_servers.git]\nurl = "https://example.invalid"\ndefault_tools_approval_mode = "prompt"\n'
REVIEWERS = "https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/protocol/src/config_types.rs#L190-L203"
BOTH = '`approval_policy = "on-request"` and `approvals_reviewer = "user"`'
TOOL_EDIT = (f"To receive requests when a tool needs approval, set {BOTH} at the top of the file. "
             "This leaves the filesystem sandbox off.")


class CodexSandboxAdviceTests(WhatToDoCase):
    # Why: #906
    def test_command_edits_switch_ai_review_to_user_and_preserve_sandbox_limits(self):
        for reviewer in ("auto_review", "guardian_subagent"):
            for setting, limit, edit in [
                ('sandbox_mode = "read-only"', 'keep `sandbox_mode = "read-only"`', 'without changing `sandbox_mode`'),
                ('sandbox_mode = "workspace-write"', 'keep `sandbox_mode = "workspace-write"`', 'without changing `sandbox_mode`'),
                ("", '`sandbox_mode = "read-only"`', 'and `sandbox_mode = "read-only"`'),
                (FULL, '`sandbox_mode = "workspace-write"`', 'and `sandbox_mode = "workspace-write"`'),
                ('default_permissions = "work"', 'check that any profile you use blocks writes', 'without changing `sandbox_mode`'),
                (PROFILE, PROFILE_LINK, 'and use the credential-safe profile above'),
            ]:
                with self.subTest(reviewer=reviewer, setting=setting):
                    report = inspect([self.config(f'{NEVER}approvals_reviewer = "{reviewer}"\n{setting}\n')])
                    item = next(item for item in finding_items(render(report, "markdown"))
                                if "Rule `commands_without_prompts`" in item)
                    what, change, check = what_to_do(item).split("\n\n")
                    self.assertIn(f"To receive approval requests for some commands Codex currently blocks, choose {BOTH}", what, REVIEWERS)
                    self.assertIn(limit, what)
                    self.assertIn(ORDINARY, what)
                    self.assertIn(SAVED_STILL, what)
                    self.assertIn(f'Edit {FILE} to set {BOTH} {edit}; show only what you change.', change)
                    if setting == PROFILE:
                        self.assertNotIn("sandbox_mode", item)
                    if setting == 'default_permissions = "work"':
                        self.assertIn("Review `default_permissions` in `config-1` and any profile it names.", check)

    # Why: #906
    def test_full_access_tool_edits_offer_user_review_or_a_restricted_sandbox(self):
        for reviewer in ("auto_review", "guardian_subagent"):
            for setting, key, restriction in [(FULL, "sandbox_mode", "workspace-write"),
                                              (PROFILE, "default_permissions", "credential-safe")]:
                with self.subTest(reviewer=reviewer, setting=setting):
                    report = inspect([self.config(f'{NEVER}approvals_reviewer = "{reviewer}"\n{setting}\n{SERVER}')])
                    item = next(item for item in finding_items(render(report, "markdown"))
                                if "Rule `automatic_tools`" in item)
                    what, change, alternative = what_to_do(item).split("\n\n")
                    self.assertIn(TOOL_EDIT, what, REVIEWERS)
                    self.assertIn(f'Edit {FILE} to set {BOTH} without changing `{key}`; show only what you change.', change)
                    self.assertIn('Keep `approval_policy = "never"` and restrict the sandbox', alternative)
                    self.assertIn(PROFILE_LINK if setting == PROFILE else f'Set `{key} = "{restriction}"`',
                                  alternative)
                    if setting == PROFILE:
                        self.assertNotIn("sandbox_mode", item)
                    risks = json.loads(render(report, "json"))["risks"]
                    results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                    self.assertIn(TOOL_EDIT.replace("`", ""), next(r["explanation"] for r in risks if r["rule"] == "automatic_tools"))
                    self.assertIn(TOOL_EDIT.replace("`", ""), next(r["message"]["text"] for r in results if r["ruleId"] == "automatic_tools"))

    # Why: #906
    def test_advice_uses_the_reviewer_from_the_file_with_the_finding(self):
        for reviewer, control in (("auto_review", ""), ("guardian_subagent", 'approvals_reviewer = "user"\n')):
            ai = f'approvals_reviewer = "{reviewer}"\n'
            for pair in ((control, ai), (ai, control)):
                paths = [self.config(f"{NEVER}{value}{FULL}\n{SERVER}", f"{i}.toml") for i, value in enumerate(pair)]
                report = inspect(paths)
                markdown = finding_items(render(report, "markdown"))
                risks = json.loads(render(report, "json"))["risks"]
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                for i, value in enumerate(pair, 1):
                    source = f"config-{i}"
                    entry = source + ":approval_policy"
                    file = passed(source)
                    with self.subTest(pair=pair, source=source, format="markdown"):
                        for rule, normal in (("commands_without_prompts", commands("danger-full-access", file, file)),
                                             ("automatic_tools", full_access_tools(file))):
                            item = next(item for item in markdown if f"Rule `{rule}` · setting `{entry}`" in item)
                            if value == ai:
                                self.assertIn(BOTH, what_to_do(item).split("\n\n")[0])
                                self.assertIn(f"Edit {file} to set {BOTH}", what_to_do(item).split("\n\n")[1])
                            else:
                                self.assertEqual(what_to_do(item), normal)
                    explanation = next(r["explanation"] for r in risks if r["rule"] == "automatic_tools" and r["entry"] == entry)
                    message = next(r["message"]["text"] for r in results if r["ruleId"] == "automatic_tools"
                                   and r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry)
                    expected = TOOL_EDIT if value == ai else full_access_tools(file).split("\n\n")[0].removeprefix("*What to do:* ")
                    for name, text in (("json", explanation), ("sarif", message)):
                        with self.subTest(pair=pair, source=source, format=name):
                            self.assertTrue(text.endswith(expected.replace("`", "")), text)
                            if value != ai:
                                self.assertNotIn("approvals_reviewer", text)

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
                self.assertIn("**Not checked: your permission profiles.**", report)

        found = self.findings(*self.files(profile, never + 'sandbox_mode="workspace-write"\n'))
        project = passed("config-2")
        self.assertEqual(found[COMMANDS_KEY], commands("workspace-write", project, project, profile="`config-1`"))

    # Why: #1421
    def test_cross_referenced_profile_keeps_the_saved_approval_caveat(self):
        config = self.config('default_permissions = ":danger-full-access"\n'
                             'approval_policy = "never"\nweb_search = "cached"\n')
        markdown = self.run_cli("--config", str(config)).stdout
        finding = next(item for item in finding_items(markdown) if "Rule `commands_without_prompts`" in item)
        advice = what_to_do(finding)
        self.assertIn("Use the [profile in Finding 1](#finding-1).", advice)
        self.assertIn(f"In that profile, {SAVED_STILL}", advice)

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
        self.assertIn("**With these settings, Codex runs most commands without approval.** With "
                      '`sandbox_mode = "danger-full-access"`, ordinary commands can run without asking, including ones '
                      "that delete or change files. For commands without a matching rule, Codex requires approval only if it "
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
                sandbox_step = found[("unrestricted_filesystem", "config-1:sandbox_mode")]
                if approval == "never":
                    self.assertEqual(sandbox_step, sandbox(first, other="config-2"))
                else:
                    self.assertIn("[Finding 3](#finding-3)", sandbox_step)
                    self.assertIn(SANDBOX_ADMIN, sandbox_step)
                    self.assertNotIn("workspace-write", sandbox_step)
                    self.assertIn("Keep full access only if the task needs to change files you cannot limit to specific folders.", sandbox_step)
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
