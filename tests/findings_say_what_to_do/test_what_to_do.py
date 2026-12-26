import re

from stay_safe.report import inspect, render
from tests.support import NOTE_LABEL, ROOT, section
from tests.split_parts_support import (
    BACKING, COMMANDS_KEY, CONFIRMED, ORDINARY, SANDBOX_ADMIN, SAVED_STILL, TOP, EXPECTED, FILE, NOTE, NOT_SETTINGS, PLACEHOLDERS, RULES,
    WHAT_TO_DO_SETTINGS as SETTINGS, USER_READ_ONLY, USER_WORKSPACE, WhatToDoCase, block, commands, environment,
    full_access_tools, group_prompt, notify, options, passed, program_server, sandbox, saved)


class WhatToDoTests(WhatToDoCase):
    def test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it(self):
        found = self.findings(*self.explicit())
        self.assertEqual(set(found), set(EXPECTED))
        for key, expected in EXPECTED.items():
            with self.subTest(rule=key[0], entry=key[1]):
                self.assertEqual(found[key], expected)

    # Why: #139
    def test_app_template_findings_cover_apps_the_file_does_not_name(self):
        text = ('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                '[apps._default]\ndefault_tools_approval_mode = "approve"\ndestructive_enabled = true\n')
        args = self.files(text)
        found = self.findings(*args)
        self.assertEqual(found[("automatic_tools", "config-1:apps._default")], block(
            'To request approval by default, set `default_tools_approval_mode = "prompt"` under `[apps._default]`. '
            "Named apps that inherit this setting also change. Individual tools can still have their own approval settings.",
            "under `[apps._default]`",
            f'Edit {FILE} to set `default_tools_approval_mode = "prompt"` under `[apps._default]`'))
        self.assertEqual(found[("destructive_tools", "config-1:apps._default")], block(
            "If you use unnamed apps only to read data, set `destructive_enabled = false` (tools marked as not destructive stay on; tools marked destructive, or "
            "not marked, turn off). Stricter: `enabled = false` (apps your config doesn't name turn off; apps you "
            "name stay on).",
            "under `[apps._default]`",
            f"Edit {FILE} to set `destructive_enabled = false` under `[apps._default]`"))
        markdown = self.run_cli(*args).stdout
        self.assertIn("**Codex can use tools of apps this file doesn't name without asking by default.** "
                      'The setting is `default_tools_approval_mode = "approve"` under `[apps._default]`.', markdown)
        self.assertIn("**Apps your config doesn't name have tools that can change or delete data turned on, set in "
                      "`apps._default`.** A mistaken operation could change or delete data in the connected service.",
                      markdown)
        self.assertNotIn("`_default` app", markdown)

    # Why: #30
    def test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy(self):
        never = 'approval_policy = "never"\n'
        on_request = 'approval_policy = "on-request"\n'
        for policies in ((never,), (on_request,), ("",), (never, on_request)):
            with self.subTest(policies=policies):
                paths = [self.config(text, f"policy-{index}.toml") for index, text in enumerate(policies)]
                markdown = render(inspect(paths), "markdown")
                self.assertEqual(section(markdown, "Findings").split("\n\n", 1)[0].split(),
                                 NOTE.format(placeholders=PLACEHOLDERS).split())
                self.assertEqual(markdown.count(NOTE_LABEL), 1)
        clean = self.run_cli("--config", str(self.config("{}", "hooks.json"))).stdout
        self.assertNotIn(NOTE_LABEL, clean)

    def test_advice_never_loosens_a_sandbox_another_inspected_file_sets(self):
        first, second = passed("config-1"), passed("config-2")
        commands_1 = ("commands_without_prompts", "config-1:approval_policy")
        never = 'approval_policy = "never"\n'
        cases = [
            ((USER_READ_ONLY, never),
             {COMMANDS_KEY: commands(file=second, where=second, other=("read-only", "config-1"))}),
            ((USER_WORKSPACE, never), {COMMANDS_KEY: commands(file=second, where=second)}),
            ((USER_READ_ONLY, never + 'sandbox_mode = "workspace-write"\n'),
             {COMMANDS_KEY: commands("workspace-write", second, second)}),
            ((USER_READ_ONLY, never + 'sandbox_mode = "danger-full-access"\n'),
             {COMMANDS_KEY: commands(file=second, where=second, other=("read-only", "config-1")),
              ("unrestricted_filesystem", "config-2:sandbox_mode"): sandbox(second, other="config-1")}),
            ((USER_WORKSPACE, 'approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n'),
             {("unrestricted_filesystem", "config-2:sandbox_mode"):
              "*What to do:* Use the sandbox change in [Finding 4](#finding-4). Keep full access only if the task "
              "needs to change files you cannot limit to specific folders. " + SANDBOX_ADMIN,
              COMMANDS_KEY: block('Set `sandbox_mode = "workspace-write"` and keep `approval_policy = "on-request"` '
                                  "(commands can write in your workspace and in any extra folders in `writable_roots`, "
                                  f"so review that list). {ORDINARY} Stricter: "
                                  '`sandbox_mode = "read-only"` (commands can\'t write files). Either way, ' + SAVED_STILL,
                                  "`sandbox_mode` " + TOP,
                                  f'Edit {second} to set `sandbox_mode = "workspace-write"` without changing `approval_policy`',
                                  f"Look for `approval_policy` and `sandbox_mode` in {second}.")}),
            ((never, USER_READ_ONLY), {commands_1: commands(file=first, where=first, other=("read-only", "config-2"))}),
            ((never, USER_WORKSPACE, USER_READ_ONLY),
             {commands_1: commands(file=first, where=first, other=("read-only", "config-3"))}),
            ((never + 'sandbox_mode="danger-full-access"\n', 'default_permissions="dev"\nsandbox_mode="read-only"\n'),
             {commands_1: commands("danger-full-access", first, first, profile="`config-2`"),
              ("unrestricted_filesystem", "config-1:sandbox_mode"): sandbox(first, other="config-2")}),
        ]
        for texts, expected in cases:
            with self.subTest(files=texts):
                found = self.findings(*self.files(*texts))
                for key, text in expected.items():
                    self.assertEqual(found[key], text, key)

    def test_a_selected_permission_profile_gets_no_sandbox_mode_advice(self):
        for mode in (None, "read-only", "danger-full-access"):
            with self.subTest(sandbox_mode=mode):
                text = 'approval_policy = "never"\ndefault_permissions = "work"\n'
                if mode:
                    text += f'sandbox_mode="{mode}"\n'
                found = self.findings("--config", str(self.config(text)))
                self.assertEqual(found[("commands_without_prompts", "config-1:approval_policy")],
                                 commands(mode, profile="`config-1`"))
        found = self.findings("--config", str(self.config('approval_policy = "never"\nsandbox_mode = "read-only"\n'
                                                          '[permissions.work]\n', "definitions.toml")))
        self.assertEqual(found[("commands_without_prompts", "config-1:approval_policy")], commands("read-only"))
        found = self.findings("--config", str(self.config('approval_policy = "never"\n[permissions.work]\n',
                                                          "definitions-only.toml")))
        self.assertEqual(found[("commands_without_prompts", "config-1:approval_policy")], commands())

    def test_every_setting_an_option_names_rests_on_a_confirmed_meaning(self):
        text = (ROOT / "harnesses/codex.md").read_text(encoding="utf-8")
        rows = {}
        for line in text.splitlines():
            if line.startswith("| `"):
                setting, value, _, _, status = [part.strip() for part in line.strip("|").split("|")]
                rows[(setting.strip("`"), value.strip("`"))] = status
        self.assertRegex(text, r"(?m)^\[requirement-constraints\]: https://github\.com/openai/codex/blob/"
                               r"def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements\.rs#L2492-L2588$")
        for setting in re.findall(r"\[`(allowed_[a-z_]+)`\]\[requirement-constraints\]", text):
            rows[(setting, "configured list")] = "documented in source"
        found = dict(self.findings(*self.explicit()))
        variants = [('approval_policy = "never"\napprovals_reviewer = "auto_review"\nsandbox_mode = "danger-full-access"\n',),
                    ('approval_policy = "never"\nsandbox_mode = "read-only"\n',),
                    ('approval_policy = "never"\nsandbox_mode = "workspace-write"\n',),
                    ('approval_policy = "never"\ndefault_permissions = "work"\n',),
                    (USER_READ_ONLY, 'approval_policy = "never"\nsandbox_mode = "danger-full-access"\n')]
        for index, texts in enumerate(variants):
            for key, what in self.findings(*self.files(*texts)).items():
                found[(key[0], f"{key[1]}#{index}")] = what
        named = 0
        for (rule, entry), what in found.items():
            keys = re.findall(r'"(?:[^"\\]|\\.)*"|[^."]+', entry.split(":", 1)[1].split("#")[0])
            shape = (keys[0], len(keys))
            for option in options(what):
                for code in re.findall(r"`([^`]+)`", option):
                    if (code in NOT_SETTINGS or code.startswith("[") or re.fullmatch(r"(config|rules)-\d+", code)
                            or rule == "saved_approval"):
                        continue
                    with self.subTest(rule=rule, entry=entry, setting=code):
                        self.assertIn(code, SETTINGS.get(shape, {}))
                        for row in BACKING[SETTINGS[shape][code]]:
                            self.assertIn(rows.get(row), CONFIRMED, row)
                        named += 1
        self.assertGreater(named, 30)

    def test_files_found_automatically_are_named_where_codex_keeps_them(self):
        config = ('approval_policy = "never"\nsandbox_mode = "danger-full-access"\n'
                  'notify = ["seed-notify-program"]\n[mcp_servers.github]\ncommand = "seed-github-command"\n')
        self.require_no_system_folder()
        for variable, base in (("HOME", "~/.codex"), ("CODEX_HOME", "$CODEX_HOME")):
            with self.subTest(variable=variable):
                home = self.root / variable
                codex = home / ".codex" if variable == "HOME" else home
                (codex / "rules").mkdir(parents=True)
                (codex / "config.toml").write_text(config, encoding="utf-8")
                (codex / "rules" / "default.rules").write_text(RULES, encoding="utf-8")
                markdown = self.run_cli(env={"HOME": str(home), variable: str(home)}).stdout
                self.assertEqual(section(markdown, "Findings").split("\n\n", 1)[0].split(),
                                 NOTE.format(placeholders="").split())
                found = self.findings(env={"HOME": str(home), variable: str(home)})
                file, rules = f"`{base}/config.toml`", f"`{base}/rules/default.rules`"
                self.assertEqual(found, {
                    ("commands_without_prompts", "config-1:approval_policy"):
                        commands("danger-full-access", file, file),
                    ("unrestricted_filesystem", "config-1:sandbox_mode"): sandbox(file),
                    ("automatic_tools", "config-1:approval_policy"): full_access_tools(file),
                    ("configured_program", "config-1:notify"): notify(file, file),
                    ("configured_program", "config-1:mcp_servers.github"): program_server("github", file, file),
                    ("self_described_tools", "config-1:mcp_servers.github"):
                        group_prompt("mcp_servers.github", file),
                    ("environment_inheritance", "config-1:shell_environment_policy"): environment(file),
                    ("saved_approval", "rules-1:prefix_rule.1"): saved(1, rules),
                })
