import json
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render

from tests.support import ConfigCase, agent_home, items, run_home, section


AGENT_ADVICE = "Add `Agent` to `permissions.ask`"
WORKFLOW_ADVICE = "Add `Workflow` to `permissions.ask`"
DISABLE_ADVICE = "Set `disableWorkflows` to `true`"
DISABLE_CONFIGURED = "The scan found `disableWorkflows: true`"


class SubagentsAndWorkflowsTests(ConfigCase):
    def selected(self, **fields):
        return {"permissions": {"defaultMode": "auto", **fields.pop("permissions", {})}, **fields}

    def notes(self, home, args, count, cwd=None, invalid_workflow_source=None):
        markdown = run_home(home, "--agent", "claude", *args, "--format", "markdown", cwd=cwd)
        encoded = run_home(home, "--agent", "claude", *args, "--format", "json", cwd=cwd)
        for result, heading in ((markdown, "Claude Code not checked"), (encoded, "inspection_gaps")):
            with self.subTest(output=heading):
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(f"See {heading} in the report.", result.stderr)
                self.assertEqual(result.stdout.count("can use your allowance quickly"), count)
        blocks = items(section(markdown.stdout, "Claude Code not checked"))
        gaps = json.loads(encoded.stdout)["inspection_gaps"]
        if invalid_workflow_source:
            message = "disableWorkflows has an invalid boolean; its behavior is unknown."
            self.assertIn(f"{invalid_workflow_source}: {message}", gaps)
            self.assertTrue(any(message in block and f"*File `{invalid_workflow_source}`*" in block for block in blocks))
        rendered = [item for item in blocks if "Not checked: auto mode" in item]
        decoded = [gap for gap in gaps if "permissions.defaultMode is auto." in gap]
        self.assertEqual((len(rendered), len(decoded)), (count, count))
        return rendered, decoded

    # Why: #1139
    def test_auto_mode_explains_the_risk_and_controls_in_markdown_and_json(self):
        home = agent_home(self.root, claude=json.dumps(self.selected()))
        for note, in self.notes(home, (), 1):
            for detail in (
                "Subagents and dynamic workflows can use your allowance quickly",
                AGENT_ADVICE,
                WORKFLOW_ADVICE,
                DISABLE_ADVICE,
                "/deep-research",
                "`claude -p` and the Agent SDK",
                "interactive workflow approval is separate",
                "auto mode can skip it after the first approval or when ultracode is on",
                "`CLAUDE_CODE_SUBAGENT_MODEL`",
                "`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` to `1`",
                "2.1.257 or later",
                "Forks and skills set to inherit the model still use the parent model",
                "Live approvals depend on the session and its other controls",
            ):
                self.assertIn(detail, note)

    # Why: #1139
    def test_each_selected_snapshot_reports_its_own_controls_in_markdown_and_json(self):
        home = agent_home(self.root)
        cases = (
            (self.selected(), ()),
            (self.selected(permissions={"ask": ["Agent"]}), ("Agent",)),
            (self.selected(permissions={"ask": ["Workflow"]}), ("Workflow",)),
            (self.selected(disableWorkflows=True), ("disable",)),
            (self.selected(permissions={"ask": ["Agent", "Workflow"]}, disableWorkflows=True),
             ("Agent", "Workflow", "disable")),
            (self.selected(permissions={"ask": ["Agent(Explore)", "Workflow(deep-research)"],
                                        "allow": ["Agent"], "deny": ["Workflow"]}, disableWorkflows="true"), ()),
            (self.selected(disableWorkflows=False), ()),
        )
        args = []
        for index, (config, _) in enumerate(cases):
            path = self.config(json.dumps(config), f"selected-{index}.json")
            args.extend(("--config", str(path)))
        for notes in self.notes(home, args, len(cases), invalid_workflow_source="settings-6"):
            for index, (note, (_, configured)) in enumerate(zip(notes, cases), 1):
                with self.subTest(snapshot=index, configured=configured):
                    self.assertIn(f"settings-{index}", note)
                    for tool, advice in (("Agent", AGENT_ADVICE), ("Workflow", WORKFLOW_ADVICE)):
                        self.assertEqual(f"The scan found `{tool}` in `permissions.ask`" in note,
                                         tool in configured, note)
                        visible = tool not in configured and (tool == "Agent" or "disable" not in configured)
                        self.assertEqual(advice in note, visible, note)
                    self.assertEqual(DISABLE_CONFIGURED in note, "disable" in configured, note)
                    self.assertEqual(DISABLE_ADVICE in note, "disable" not in configured, note)

    # Why: #1139
    def test_discovery_reports_controls_from_the_other_settings_file_in_both_formats(self):
        home = agent_home(self.root, claude=json.dumps(self.selected()))
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps({"permissions": {"ask": ["Agent"]}, "disableWorkflows": True}),
                            encoding="utf-8")
        for note, in self.notes(home, (), 1, cwd=project):
            self.assertIn("The scan found `Agent` in `permissions.ask`", note)
            self.assertIn(DISABLE_CONFIGURED, note)
            for advice in (AGENT_ADVICE, WORKFLOW_ADVICE, DISABLE_ADVICE):
                self.assertNotIn(advice, note)

    # Why: #1161
    def test_workflow_switches_and_forced_model_pair_are_snapshot_local(self):
        model = "CLAUDE_CODE_SUBAGENT_MODEL"
        force = "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"
        off = "CLAUDE_CODE_DISABLE_WORKFLOWS"
        pair = {model: "private-example", force: "1"}
        cases = [({"enableWorkflows": False}, "enableWorkflows", False),
                 ({"env": {off: "1", **pair}, "enableWorkflows": True}, off, True),
                 ({"env": pair}, "", True),
                 ({"env": {model: "private-example", off: 1}, "enableWorkflows": "false"}, "", False),
                 ({"env": {model: "inherit", force: "1"}}, "", False),
                 ({"env": {model: " ", force: "1"}}, "", False),
                 ({"env": {model: "private-example", force: True}}, "", False),
                 ({"env": {force: "1"}}, "", False)]
        report = inspect([self.config(json.dumps(self.selected(**data)), f"{i}.json")
                          for i, (data, _, _) in enumerate(cases)])
        for output in ("markdown", "plain", "json", "sarif"):
            text = render(report, output).replace("`", "")
            self.assertNotIn("private-example", text)
            notes = text.split("can use your allowance quickly")[1:]
            self.assertEqual(len(notes), len(cases))
            for note, (_, switch, forced) in zip(notes, cases):
                with self.subTest(output=output, switch=switch, forced=forced):
                    note = note.split("Live approvals")[0]
                    if switch:
                        self.assertIn(switch, note)
                    self.assertEqual("Set disableWorkflows" in note, not switch)
                    self.assertEqual("Add Workflow" in note, not switch)
                    self.assertIn("2.1.257 or later", note)
                    self.assertIn(force, note)
                    if forced:
                        self.assertIn("model override", note)
                        self.assertIn("session overrides may apply", note)
                    self.assertEqual("lower-cost model" in note, not forced)
                    self.assertIn("Forks and skills", note)

    # Why: #1161
    def test_project_values_override_user_controls_per_key(self):
        model = "CLAUDE_CODE_SUBAGENT_MODEL"
        force = "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"
        home = agent_home(self.root, claude=json.dumps(self.selected(enableWorkflows=False,
                                                                   env={model: "private-example", force: "1"})))
        project = self.root / "project"
        settings = project / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        for data, disabled, forced in (({"enableWorkflows": True, "env": {force: "0"}}, False, False),
                                       ({"enableWorkflows": True, "disableWorkflows": True}, True, True),
                                       ({"enableWorkflows": None, "env": {model: None}}, False, False)):
            settings.write_text(json.dumps(data), encoding="utf-8")
            for note, in self.notes(home, (), 1, cwd=project):
                self.assertEqual(DISABLE_ADVICE in note, not disabled)
                self.assertEqual("lower-cost model" in note, not forced)
                self.assertNotIn("private-example", note)

    # Why: #1161
    def test_managed_workflow_switch_overrides_a_user_choice(self):
        path = self.config(json.dumps(self.selected(enableWorkflows=True)))
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json", {"enableWorkflows": False})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "user"})
        note, = [gap for gap in report["inspection_gaps"] if "can use your allowance" in gap]
        self.assertIn("enableWorkflows: false", note)
        self.assertNotIn(DISABLE_ADVICE, note)

    # Why: #1161
    def test_manual_snapshot_does_not_lose_gaps_for_controls_outside_auto_guidance(self):
        manual = {"permissions": {"defaultMode": "default"}, "enableWorkflows": False,
                  "env": {"CLAUDE_CODE_SUBAGENT_MODEL": "private-example"}}
        report = inspect([self.config(json.dumps(manual), "manual.json"),
                          self.config(json.dumps(self.selected()), "auto.json")])
        gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("settings-1:")]
        self.assertIn("settings-1: Settings outside reader coverage were not evaluated: other fields whose names were withheld.", gaps)
        self.assertIn("settings-1: env was checked only for credential names stay-safe recognizes; its other names were withheld.", gaps)
