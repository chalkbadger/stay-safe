import json

from tests.support import ConfigCase, ReportRuns, gap_items, section

ISSUE = "https://github.com/openai/codex/issues/68473"
PROJECT = "/private/cloned-repo"
ISSUE_CONFIG = f"""approval_policy = "on-request"
sandbox_mode = "workspace-write"

[projects."{PROJECT}"]
trust_level = "untrusted"
"""
TERMS = (".codex/skills", ".agents/skills", "codex-cli 0.167.0", "not verified", 'sandbox_mode = "read-only"',
         "--sandbox read-only")


class UntrustedProjectSkillsTests(ConfigCase, ReportRuns):
    def scan(self, text):
        path = self.config(text)
        runs = {fmt: self.run_cli("--agent", "codex", "--config", str(path), "--format", fmt)
                for fmt in ("markdown", "json", "sarif")}
        for run in runs.values():
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertNotIn("/private/", run.stdout + run.stderr)
            self.assertNotIn("cloned-repo", run.stdout + run.stderr)
        report = json.loads(runs["json"].stdout)
        notices = [note["message"]["text"] for note in
                   json.loads(runs["sarif"].stdout)["runs"][0]["invocations"][0]["toolExecutionNotifications"]]
        return runs["markdown"].stdout, report, notices

    def test_an_untrusted_project_gives_one_item_saying_its_skills_still_load_and_read_only_limits_them(self):
        cases = [("issue config", ISSUE_CONFIG),
                 ("two untrusted projects", ISSUE_CONFIG + '\n[projects."/private/other"]\ntrust_level = "untrusted"\n'),
                 ("beside a trusted project", ISSUE_CONFIG + '\n[projects."/private/mine"]\ntrust_level = "trusted"\n')]
        for name, text in cases:
            with self.subTest(name):
                markdown, report, notices = self.scan(text)
                items = [item for item in gap_items(markdown) if ISSUE in item]
                self.assertEqual(len(items), 1, gap_items(markdown))
                item = items[0]
                self.assertIn(f"]({ISSUE})", item)
                self.assertIn("still load", item)
                for term in TERMS:
                    self.assertIn(f"`{term}`" if term.startswith((".", "sandbox", "--")) else term, item)
                self.assertTrue(item.endswith("*File `config-1`*"), item)
                self.assertEqual(section(markdown, "Not checked").count(ISSUE + ")"), 1)
                for gaps in (report["inspection_gaps"], notices):
                    found = [gap for gap in gaps if ISSUE in gap]
                    self.assertEqual(len(found), 1, gaps)
                    self.assertTrue(found[0].startswith("config-1: "), found[0])
                    self.assertIn("still load", found[0])
                    for term in TERMS:
                        self.assertIn(term, found[0])

    # Why: #887
    def test_read_only_keeps_the_untrusted_skills_warning_without_repeating_the_sandbox_advice(self):
        markdown, report, notices = self.scan(ISSUE_CONFIG.replace("workspace-write", "read-only"))
        item, = [item for item in gap_items(markdown) if ISSUE in item]
        for term in ("still load", ".codex/skills", ".agents/skills", "codex-cli 0.167.0", "not verified"):
            self.assertIn(term, item)
        self.assertNotIn("--sandbox read-only", item)
        self.assertNotIn("sandbox_mode", item)
        self.assertIn("*What to do:* This file already requests a read-only sandbox.", item)
        for gaps in (report["inspection_gaps"], notices):
            warning, = [gap for gap in gaps if ISSUE in gap]
            self.assertEqual(warning, "config-1: projects marks a project untrusted, and Codex is reported to still "
                             f"load its .codex/skills and .agents/skills as instructions ({ISSUE}; reported for "
                             'codex-cli 0.167.0, not verified). sandbox_mode = "read-only" or --sandbox read-only '
                             "limits what those instructions can make commands do.")

    # Why: #907
    def test_conflicting_sandbox_settings_keep_the_command_line_option_for_that_file(self):
        plain = ISSUE_CONFIG.replace("workspace-write", "read-only")
        conflict = self.config('default_permissions = ":workspace"\n' + plain)
        other = self.config(plain, "other.toml")
        run = self.run_cli("--agent", "codex", "--config", str(conflict), "--config", str(other))
        self.assertEqual(run.returncode, 2, run.stderr)
        items = [item for item in gap_items(run.stdout) if ISSUE in item]
        self.assertEqual(len(items), 2)
        for item in items:
            self.assertIn("still load", item)
            self.assertNotIn('sandbox_mode = "read-only"', item)
        first, = [item for item in items if item.endswith("*File `config-1`*")]
        second, = [item for item in items if item.endswith("*File `config-2`*")]
        self.assertIn("already requests a read-only sandbox", second)
        self.assertNotIn("--sandbox read-only", second)
        self.assertIn("`--sandbox read-only`", first)
        self.assertIn("`default_permissions` and `sandbox_mode` conflict", first)
        self.assertNotIn("already requests a read-only sandbox", first)

    # Why: #920, #788
    def test_writable_sandbox_conflicts_change_the_skills_advice_for_that_file(self):
        mode_only = self.config(ISSUE_CONFIG, "mode-only.toml")
        profile_only = self.config(ISSUE_CONFIG.replace('sandbox_mode = "workspace-write"',
                                                        'default_permissions = ":workspace"'), "profile-only.toml")
        cases = (("workspace-write", ":danger-full-access"), ("danger-full-access", ":workspace"),
                 ("read-only", ":danger-full-access"))
        for mode, profile in cases:
            with self.subTest(mode=mode, profile=profile):
                conflict = self.config(f'default_permissions = "{profile}"\n' + ISSUE_CONFIG.replace("workspace-write", mode))
                run = self.run_cli("--agent", "codex", "--config", str(conflict),
                                   "--config", str(mode_only), "--config", str(profile_only))
                self.assertEqual(run.returncode, 2, run.stderr)
                items = [item for item in gap_items(run.stdout) if ISSUE in item]
                self.assertEqual(len(items), 3)
                conflicting, = [item for item in items if item.endswith("*File `config-1`*")]
                for file_number in (2, 3):
                    unconflicted, = [item for item in items if item.endswith(f"*File `config-{file_number}`*")]
                    self.assertIn("still load", unconflicted)
                    self.assertIn('`sandbox_mode = "read-only"`', unconflicted)
                    self.assertIn("`--sandbox read-only`", unconflicted)
                    self.assertNotIn("`default_permissions` and `sandbox_mode` conflict", unconflicted)
                self.assertIn("still load", conflicting)
                self.assertIn("`default_permissions` and `sandbox_mode` conflict", conflicting)
                self.assertIn("`--sandbox read-only`", conflicting)
                self.assertNotIn('sandbox_mode = "read-only"', conflicting)

    def test_a_trusted_project_gives_no_untrusted_skills_item(self):
        markdown, report, notices = self.scan(ISSUE_CONFIG.replace('"untrusted"', '"trusted"'))
        self.assertNotIn("68473", markdown)
        self.assertFalse([gap for gap in report["inspection_gaps"] + notices if "68473" in gap])
        self.assertIn("**Not checked: project settings.** Projects marked as trusted in your file: 1.", markdown)
