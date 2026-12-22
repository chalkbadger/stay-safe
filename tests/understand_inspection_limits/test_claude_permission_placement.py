import json

from tests.support import ConfigCase, agent_home, closing_line, run_home, section


PLACEMENT = ("Claude Code ignores rules here, so they have no effect. Put rules in "
             "`permissions.allow`, `permissions.ask` or `permissions.deny` as `Tool(pattern)`, "
             "for example `Read(./.env.local)`.")
PERMISSIONS_GAP = "settings-1: permissions contains fields outside reader coverage; their values were withheld."
MARKDOWN_GAP = "Not checked: other `permissions` settings"


class ClaudePermissionPlacementTests(ConfigCase):
    def check_reports(self, permissions, names, gaps=()):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", **permissions}}), "settings.json")
        home = agent_home(self.root)
        args = ("--agent", "claude", "--config", str(path), "--format")
        human = run_home(home, *args, "markdown")
        machine = run_home(home, *args, "json")
        setup = section(human.stdout, "Claude Code setup")
        file_heading = "**Settings file `settings-1`, the file you passed with `--config`**"
        file_setup = setup.split(file_heading, 1)[1]
        self.assertEqual([line for line in file_setup.splitlines() if "Claude Code ignores rules here" in line],
                         [f"- `{name}`: {PLACEMENT}" for name in names])
        report = json.loads(machine.stdout)
        notes = {entry["name"]: (entry["source"], entry["observations"]) for entry in report["catalog"]
                 if any("Claude Code ignores rules here" in note for note in entry["observations"])}
        self.assertEqual(notes, dict.fromkeys(names, ("settings-1", [PLACEMENT])))
        self.assertEqual(MARKDOWN_GAP in human.stdout, PERMISSIONS_GAP in gaps)
        self.assertEqual(report["inspection_gaps"], list(gaps))
        self.assertEqual(report["risks"], [])
        self.assertIn("0 findings,", human.stdout)
        for run in (human, machine):
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)) if gaps else (0, ""))
            self.assertNotIn("private-rule-marker", run.stdout + run.stderr)

    # Why: #1117
    def test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports(self):
        for key, action in (("read", "deny"), ("bash", "deny"), ("custom", "allow"), ("edit", "ask")):
            with self.subTest(key=key, action=action):
                self.check_reports({key: {action: ["private-rule-marker"]}}, [f"permissions.{key}"])

        self.check_reports({"read": {"deny": []}, "bash": {"deny": []}}, ["permissions.bash", "permissions.read"])

    # Why: #1117
    def test_other_unknown_permissions_keep_the_gap_with_or_without_a_placement_note(self):
        for unknown in (True, {"description": "private-rule-marker"}):
            with self.subTest(unknown=unknown):
                self.check_reports({"other": unknown}, [], [PERMISSIONS_GAP])
                self.check_reports({"read": {"deny": ["private-rule-marker"]}, "other": unknown},
                                   ["permissions.read"], [PERMISSIONS_GAP])

    # Why: #1117
    def test_documented_permission_keys_with_rule_objects_keep_the_gap(self):
        for key in ("additionalDirectories", "blockWritesOutsideWorkingDirectories", "denyInsteadOfPrompting"):
            with self.subTest(key=key):
                gaps = [PERMISSIONS_GAP]
                if key == "additionalDirectories":
                    gaps.append("settings-1: `permissions.additionalDirectories` should be a list of text entries; "
                                "stay-safe skipped it.")
                self.check_reports({key: {"deny": ["private-rule-marker"]}}, [], sorted(gaps))

    # Why: #1117
    def test_moving_the_deny_rule_to_permissions_deny_clears_the_note(self):
        self.check_reports({"deny": ["Read(./.env.local)"]}, [], [
            "settings-1: permissions.deny contains rules that can take precedence over allow. "
            "Their matches were not checked."])
