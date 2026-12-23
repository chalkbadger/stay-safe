import json
import sys

from tests.support import without_bold, with_claude_finding_titles
from tests.managed_settings import KEY, ManagedSettingsCase
from tests.windows_managed_settings import WindowsManagedSettingsCase

REVIEW = "review@org"
PERSONAL = "review@personal"
LOCAL_POLICY = WindowsManagedSettingsCase if sys.platform == "win32" else ManagedSettingsCase


class ManagedPluginHookTests(LOCAL_POLICY):
    def setUp(self):
        super().setUp()
        self.write_settings({"enabledPlugins": {REVIEW: True, PERSONAL: True}}, "user")
        plugins = self.home / ".claude" / "plugins"
        records = {}
        for plugin in (REVIEW, PERSONAL):
            name, market = plugin.split("@")
            install = plugins / "cache" / market / name / "1.0.0"
            (install / "hooks").mkdir(parents=True)
            (install / "monitors").mkdir()
            hooks = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo hook"}]}]}}
            (install / "hooks" / "hooks.json").write_text(json.dumps(hooks), encoding="utf-8")
            monitors = [{"name": f"{market}-log", "command": "echo monitor"}]
            (install / "monitors" / "monitors.json").write_text(json.dumps(monitors), encoding="utf-8")
            records[plugin] = [{"scope": "user", "installPath": str(install)}]
        (plugins / "installed_plugins.json").write_text(json.dumps({"plugins": records}), encoding="utf-8")

    # Why: #982
    def test_managed_hook_lock_marks_both_plugin_findings_except_for_the_exact_force_enabled_id(self):
        self.managed.write_text(json.dumps({KEY: True, "enabledPlugins": {REVIEW: True, PERSONAL: False}}),
                                encoding="utf-8")
        self.assert_plugin_findings({PERSONAL: "file"})

    # Why: #982
    def test_plugin_findings_have_no_managed_block_when_the_lock_is_off_or_absent(self):
        for policy in (None, {KEY: False}):
            with self.subTest(policy=policy):
                if policy is not None:
                    self.managed.write_text(json.dumps(policy), encoding="utf-8")
                self.assert_plugin_findings({})

    # Why: #982
    def test_force_enablement_in_a_skipped_managed_source_does_not_exempt_plugins(self):
        self.managed.write_text(json.dumps({"enabledPlugins": {REVIEW: True}}), encoding="utf-8")
        if sys.platform == "win32":
            self.registry["HKLM"] = {KEY: True}
            source = "HKLM"
        else:
            self.write_profile({KEY: True})
            source = "plist"
        self.assert_plugin_findings({REVIEW: source, PERSONAL: source})

    # Why: #982
    def test_managed_drop_ins_override_the_plugin_ids_they_set(self):
        self.managed.write_text(json.dumps({KEY: True, "enabledPlugins": {REVIEW: True, PERSONAL: True}}),
                                encoding="utf-8")
        self.drop_ins.mkdir(exist_ok=True)
        (self.drop_ins / "20-plugins.json").write_text(json.dumps({"enabledPlugins": {PERSONAL: False}}),
                                                      encoding="utf-8")
        self.assert_plugin_findings({PERSONAL: "file + drop-ins"})

    # Why: #982
    def test_merged_policy_uses_the_highest_ranked_source_that_sets_enabled_plugins(self):
        self.managed.write_text(json.dumps({KEY: True, "enabledPlugins": {REVIEW: True, PERSONAL: True}}),
                                encoding="utf-8")
        higher = {"managedSourcesBehavior": "merge", "enabledPlugins": {REVIEW: True}}
        if sys.platform == "win32":
            self.registry["HKLM"] = higher
        else:
            self.write_profile(higher)
        self.assert_plugin_findings({PERSONAL: "file"})

    def assert_plugin_findings(self, blocked):
        structured, rendered = self.scan(), self.scan("markdown")
        self.assertEqual(structured.returncode, 2, structured.stderr)
        self.assertEqual(rendered.returncode, 2, rendered.stderr)
        report = json.loads(structured.stdout)
        gap, = report["inspection_gaps"]
        self.assertIn("This scan checks supported hooks in your plugins' cached copies.", gap)
        finding_text, _, setup = with_claude_finding_titles(rendered.stdout).partition("## Claude Code setup")
        entries = {entry["id"]: entry for entry in report["catalog"]}
        findings = [finding for finding in report["risks"] if finding["entry"].startswith("plugin-")]
        self.assertCountEqual(
            [(entries[finding["entry"]]["kind"], plugin)
             for finding in findings for plugin in (REVIEW, PERSONAL) if plugin in finding["explanation"]],
            [(kind, plugin) for kind in ("hook", "monitor") for plugin in (REVIEW, PERSONAL)])
        for finding in findings:
            entry_id = finding["entry"]
            entry = entries[entry_id]
            with self.subTest(entry=entry_id):
                plugin = next(plugin for plugin in (REVIEW, PERSONAL) if plugin in finding["explanation"])
                source = blocked.get(plugin)
                version = " on Claude Code v2.1.310 or later" if entry["kind"] == "monitor" else ""
                mark = (f"Blocked by `{KEY}` in managed settings (`{source}`), if this policy applies{version}."
                        if source else None)
                self.assertEqual(entry.get("state_note"), mark)
                self.assertEqual(finding.get("state_note"), mark)
                section = next(section for section in finding_text.split("\n### ") if f"`{entry_id}`" in section)
                if mark:
                    self.assertIn(f"**{mark}**", section)
                    self.assertIn("configures", finding["explanation"])
                    self.assertIn("configures", section)
                else:
                    self.assertNotIn(f"Blocked by `{KEY}`", section)
        self.assertEqual(setup.count(f"  - Blocked by `{KEY}`"), 2 * len(blocked))
