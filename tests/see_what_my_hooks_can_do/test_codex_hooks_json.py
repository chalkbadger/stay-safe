import json

from tests.codex_hook_support import BRANCH, BRANCH_CHECK, INCIDENTS, CodexHookOutputs, system_scan
from tests.support import ConfigCase, ReportRuns, closing_line, gap_items, run_home

COMMAND = {"type": "command", "command": "./scripts/private-check.sh"}
HOOKS = {"description": "private-description",
         "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [COMMAND]}],
                   "Stop": [{"hooks": [{"type": "prompt", "prompt": "private-prompt"}]}]}}
POLICY_GAP = "config-1: Hook execution policy is outside reader coverage."
SCRIPT_GAP = "Project launch check for `config-1`: `hooks.PreToolUse` group 1, hook 1: script folder unknown."
JSON_GAP = ("config-1: Selected hooks file is not a valid JSON object. "
            "Fix the JSON syntax locally, then run stay-safe again.")
JSON_ITEM = ("**Not checked: your hooks file.** The selected file isn't a valid JSON object. "
             "Parser details are left out of this report.\n\n"
             "*What to do:* Fix the JSON syntax locally, then run stay-safe again.")
FILE_FIELDS_GAP = "config-1: hooks.json contains fields outside reader coverage; their values were withheld."
EVENT_FIELDS_GAP = "config-1: hooks contains fields outside reader coverage; their values were withheld."


class CodexHooksJsonTests(CodexHookOutputs, ConfigCase, ReportRuns):
    def hooks_file(self, content, folder="project", inside=".codex"):
        parent = self.root / folder / inside
        parent.mkdir(parents=True, exist_ok=True)
        path = parent / "hooks.json"
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return self.root / folder, path

    # Why: #858, #1345
    def test_a_home_hook_shows_its_event_and_hides_its_command_without_branch_text(self):
        self.require_no_system_folder()
        for override in (False, True):
            folder, path = self.hooks_file(HOOKS, "override" if override else "default")
            home = self.root if override else folder
            env = {"CODEX_HOME": str(path.parent)} if override else {}
            label = "$CODEX_HOME" if override else "~/.codex"
            for args in ((), ("--workspace", str(folder))):
                with self.subTest(override=override, args=args):
                    runs = [run_home(home, *args, "--format", fmt, **env) for fmt in ("json", "markdown", "sarif")]
                    self.assertEqual([run.returncode for run in runs], [2, 2, 2])
                    data, markdown, sarif = (run.stdout for run in runs)
                    self.assertEqual(self.hook_risk(data)["entry"], "config-2:hooks.PreToolUse")
                    self.hook_finding(markdown)
                    self.assertIn(f"`{label}/hooks.json`", markdown)
                    self.assertIn("can start a program on your computer", self.sarif_text(sarif))
                    self.assertEqual([r["locations"] for r in json.loads(sarif)["runs"][0]["results"]
                                      if r["ruleId"] == "configured_program"],
                                     [[{"logicalLocations": [{"fullyQualifiedName": "config-2:hooks.PreToolUse"}]}]])
                    self.assert_no_branch_text(data, markdown, sarif)
                    for run in runs:
                        self.assertNotIn("private-", run.stdout + run.stderr)
                        self.assertNotIn("scripts/", run.stdout + run.stderr)

    # Why: #908, #1345
    def test_a_system_hook_shows_its_event_and_source_without_the_command_or_branch_warning(self):
        project, _ = self.hooks_file(HOOKS)
        _, path = self.hooks_file(HOOKS, "system", inside="")
        runs = [system_scan(path.parent, "--workspace", str(project), "--format", fmt,
                            env={"HOME": str(self.root)}) for fmt in ("json", "markdown", "sarif")]
        for status, out, err in runs:
            self.assertEqual((status, err), (2, closing_line(out)))
            self.assertNotIn("private-", out + err)
            self.assertNotIn("scripts/", out + err)
        data, markdown, sarif = (out for _, out, _ in runs)
        self.assertIn('setting `config-2:hooks.PreToolUse` = `contents withheld;',
                      self.hook_finding(markdown))
        self.assertIn('**Config file `/etc/codex/hooks.json`** (`config-2`)', markdown)
        self.assertIn("can start a program on your computer", self.sarif_text(sarif))
        self.assert_no_branch_text(data, markdown, sarif)

    # Why: #1345, #1466
    def test_a_selected_hooks_json_lists_its_command_hook_as_a_program_without_branch_text(self):
        _, path = self.hooks_file(HOOKS)
        data, markdown, sarif = self.outputs("--config", str(path))
        report = json.loads(data)
        self.assertEqual({entry["name"]: entry["observations"] for entry in report["catalog"]},
                         {"hooks.PreToolUse": ["contents withheld", "on failure: the tool call runs"],
                          "hooks.Stop": ["contents withheld"]})
        self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                         [("configured_program", "config-1:hooks.PreToolUse")])
        self.assertEqual(report["inspection_gaps"], [POLICY_GAP, SCRIPT_GAP])
        self.assertIn("can start a program on your computer", self.sarif_text(sarif))
        self.hook_finding(markdown)
        self.assert_no_branch_text(data, markdown, sarif)
        for output in (data, markdown, sarif):
            self.assertNotIn("TOML", output)
            self.assertNotIn("private-", output)
            self.assertNotIn("scripts/", output)

    # Why: #1345
    def test_my_project_hooks_json_says_its_script_comes_from_the_checked_out_branch(self):
        folder, path = self.hooks_file(HOOKS)
        data, markdown, sarif = self.outputs("--config", str(path), "--workspace", str(folder))
        risk = self.hook_risk(data)
        self.assertIn(BRANCH, risk["explanation"])
        self.assertEqual(" " + risk["branch_note"], BRANCH)
        self.assertEqual(risk["incidents"], INCIDENTS + ["I69"])
        finding = self.hook_finding(markdown)
        self.assertIn("you didn't intend." + BRANCH + "\n\n", finding)
        self.assertIn("[I69](", finding)
        self.assertIn("*Check:* Read the command or script in each of these hooks before deciding which to keep."
                      + BRANCH_CHECK, finding)
        self.assertIn(BRANCH, self.sarif_text(sarif))
        for output in (data, markdown, sarif):
            self.assertNotIn("private-", output)
            self.assertNotIn("scripts/", output)

    def test_another_folders_hooks_json_beside_my_workspace_gets_no_branch_text(self):
        _, other = self.hooks_file(HOOKS, "other")
        bare = self.root / "bare"
        bare.mkdir()
        mine, _ = self.hooks_file(HOOKS, "mine")
        _, top = self.hooks_file(HOOKS, "mine", inside="")
        cases = (("another project, my project has no .codex folder", other, bare),
                 ("another project, my project has the same file", other, mine),
                 ("a hooks.json at my project's top, outside .codex", top, mine))
        for name, path, workspace in cases:
            with self.subTest(name):
                self.assert_no_branch_text(*self.outputs("--config", str(path), "--workspace", str(workspace)))

    def test_a_hooks_json_that_is_not_a_json_object_is_not_checked(self):
        for name, content in (("invalid JSON", '{"hooks": {"PreToolUse": [}'),
                              ("TOML", '[[hooks.PreToolUse]]\nmatcher = "Bash"\n'),
                              ("a list", "[]")):
            with self.subTest(name):
                folder, path = self.hooks_file(content)
                data, markdown, sarif = self.outputs("--config", str(path), "--workspace", str(folder))
                report = json.loads(data)
                self.assertEqual((report["risks"], report["inspection_gaps"]), ([], [JSON_GAP]))
                self.assertEqual(len(gap_items(markdown)), 1, markdown)
                self.assertTrue(gap_items(markdown)[0].startswith(JSON_ITEM), markdown)
                for output in (data, markdown, sarif):
                    self.assertNotIn("TOML", output)
                    self.assertNotIn("checked out", output)

    # Why: #866
    def test_a_non_object_hooks_value_in_hooks_json_calls_for_a_json_object(self):
        folder, path = self.hooks_file({"hooks": []})
        data, markdown, sarif = self.outputs("--config", str(path), "--workspace", str(folder))
        item, = [item for item in gap_items(markdown) if "`hooks`" in item]
        self.assertIn("*What to do:* Write `hooks` as a JSON object", item)
        self.assertIn(POLICY_GAP, json.loads(data)["inspection_gaps"])
        for output in (data, markdown, sarif):
            self.assertIn("JSON object", output)
            for wrong in ("[section]", "TOML", "must be a table"):
                self.assertNotIn(wrong, output)

    # Why: #1466
    def test_fields_stay_safe_does_not_read_in_a_hooks_json_are_not_checked(self):
        content = {**HOOKS, "version": 1, "hooks": {**HOOKS["hooks"], "state": {"private-key": {"enabled": True}}}}
        folder, path = self.hooks_file(content)
        data, markdown, _ = self.outputs("--config", str(path), "--workspace", str(folder))
        self.assertEqual(sorted(json.loads(data)["inspection_gaps"]),
                         sorted([POLICY_GAP, FILE_FIELDS_GAP, EVENT_FIELDS_GAP, SCRIPT_GAP]))
        titles = [item.split("\n\n", 1)[0] for item in gap_items(markdown)]
        self.assertIn("**Not checked: some `hooks.json` settings.** Some fields in `hooks.json` aren't ones "
                      "stay-safe reads, so it can't tell what they change. Their values are left out of this report.",
                      titles)
        self.assertIn("**Not checked: some `hooks` settings.** Some fields in `hooks` aren't ones stay-safe reads, "
                      "so it can't tell what they change. Their values are left out of this report.", titles)
        self.assertNotIn("private-", data + markdown)
