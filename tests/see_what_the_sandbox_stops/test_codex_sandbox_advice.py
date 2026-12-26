import json
import re

from stay_safe.report import inspect, render
from tests.split_parts_support import (FILE, ORDINARY, SANDBOX_ADMIN, SAVED_STILL, TOP, WHERE, WhatToDoCase, block,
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


PROFILE_LAYER = "https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L295-L343"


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

    def target_advice(self, paths, target):
        source = f"config-{paths.index(target) + 1}"
        markdown = render(inspect(paths), "markdown")
        steps = {}
        findings = finding_items(markdown)
        for item in findings:
            if f"`{source}:" in item.split("\n")[-1]:
                rule = item.split("Rule `")[1].split("`")[0]
                step = what_to_do(item).replace(source, "target")
                for link, number in re.findall(r"(\[Finding (\d+)\]\(#finding-\2\))", step):
                    linked = findings[int(number) - 1].split("\n")[-1]
                    self.assertIn(f"`{source}:", linked)
                    step = step.replace(link, linked.split("Rule `")[1].split("`")[0])
                steps[rule] = step
        for gap in section(markdown, "Not checked").split("\n\n---\n\n"):
            if "**Not checked: your sandbox setting.**" in gap and f"*File `{source}`*" in gap:
                steps["gap"] = gap.split("*What to do:* ")[1].split("\n\n")[0]
        return steps

    # Why: #605
    def test_unrelated_snapshots_leave_target_findings_and_sandbox_gap_unchanged(self):
        (self.root / "elsewhere").mkdir()
        for policy, mode in (("never", ""), ("never", FULL), ("on-request", FULL)):
            target = self.config(f'approval_policy = "{policy}"\n{mode}\n')
            alone = self.target_advice([target], target)
            self.assertIn(SAVED_STILL, alone["commands_without_prompts"])
            if mode:
                self.assertIn("unrestricted_filesystem", alone)
                if policy == "never":
                    self.assertIn("workspace-write", alone["automatic_tools"])
            else:
                self.assertIn('add `sandbox_mode = "read-only"` or `"workspace-write"`', alone["gap"])
            for setting in ('sandbox_mode="read-only"', 'default_permissions="dev"'):
                for name in ("snapshot.toml", "elsewhere/work.config.toml", ".config.toml", "bad.name.config.toml"):
                    other = self.config(setting, name)
                    for paths in ([target, other], [other, target]):
                        with self.subTest(policy=policy, mode=mode, setting=setting, paths=paths):
                            self.assertEqual(self.target_advice(paths, target), alone, PROFILE_LAYER)

    # Why: #117, #318, #605
    def test_base_and_profile_share_selector_advice_in_both_orders(self):
        profile = 'default_permissions=":read-only"\napproval_policy="on-request"\n'
        for names in (("config.toml", "Work_2-x.config.toml"), ("Work_2-x.config.toml", "config.toml")):
            for selector in (profile, profile + 'sandbox_mode="read-only"\n', 'default_permissions=false\n',
                             'default_permissions="dev"\n', '[permissions.dev]\n'):
                target = self.config(NEVER, names[0])
                other = self.config(selector, names[1])
                for paths in ([target, other], [other, target]):
                    with self.subTest(paths=paths, selector=selector):
                        steps = self.target_advice(paths, target)
                        label = f"`config-{paths.index(other) + 1}`" if "default_permissions" in selector else None
                        expected = commands(file=passed("target"), where=passed("target"), profile=label)
                        self.assertEqual(steps["commands_without_prompts"], expected, PROFILE_LAYER)
                        if label:
                            self.assertEqual(steps["gap"], f"Review `default_permissions` in {label} and any profile it names.")
                        else:
                            self.assertIn('add `sandbox_mode = "read-only"`', steps["gap"])

    # Why: #605
    def test_profiles_share_the_base_but_do_not_layer_on_one_another(self):
        work = self.config(NEVER, "work.config.toml")
        dev = self.config('default_permissions="dev"\n', "dev.config.toml")
        base = self.config(NEVER)
        paths = [work, dev, base]
        self.assertEqual(self.target_advice(paths, work), self.target_advice([work], work), PROFILE_LAYER)
        self.assertIn("in `config-2`", self.target_advice(paths, base)["gap"])
        work.write_text('default_permissions="work"\n', encoding="utf-8")
        self.assertIn("in `config-1`, `config-2`", self.target_advice(paths, base)["gap"])
        base.write_text(NEVER + 'sandbox_mode="workspace-write"\n', encoding="utf-8")
        self.assertEqual(self.target_advice(paths, base)["commands_without_prompts"],
                         commands("workspace-write", passed("target"), passed("target"), profile="`config-1`, `config-2`"))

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

    # Why: #605
    def test_missing_mode_keeps_the_read_only_limit_from_the_paired_file(self):
        base = self.config(NEVER)
        profile = self.config('sandbox_mode = "read-only"\n', "work.config.toml")
        for paths in ([base, profile], [profile, base]):
            label = f"config-{paths.index(profile) + 1}"
            self.assertEqual(self.target_advice(paths, base)["commands_without_prompts"],
                             commands(file=passed("target"), where=passed("target"), other=("read-only", label)), PROFILE_LAYER)

    # Why: #605
    def test_writable_profile_does_not_supply_a_read_only_limit_to_the_base(self):
        file = passed("target")
        for mode in ("workspace-write", "danger-full-access"):
            profile = self.config(f'sandbox_mode = "{mode}"\n', "work.config.toml")
            for setting, rule, expected in (
                ("", "commands_without_prompts", commands(file=file, where=file)),
                (FULL, "unrestricted_filesystem", sandbox(file)),
            ):
                base = self.config(NEVER + setting)
                for paths in ([base, profile], [profile, base]):
                    with self.subTest(mode=mode, rule=rule, first=paths[0].name):
                        self.assertEqual(self.target_advice(paths, base)[rule], expected, PROFILE_LAYER)

    # Why: #165, #605
    def test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only(self):
        first = passed("config-1")
        read_only = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
        for approval, key in (("on-request", ("commands_without_prompts", "config-1:approval_policy")),
                              ("never", ("automatic_tools", "config-1:approval_policy"))):
            full = f'approval_policy = "{approval}"\nsandbox_mode = "danger-full-access"\n'
            with self.subTest(approval=approval, files="with read-only"):
                found = self.findings("--config", str(self.config(full)), "--config", str(self.config(read_only, "work.config.toml")))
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
