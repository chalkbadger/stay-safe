import json
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude
from tests.managed_settings import FILE, KEY, SOURCE, ManagedSettingsCase


class ManagedSettingTests(ManagedSettingsCase):
    # Why: #490
    def test_system_boolean_and_user_hook_appear_in_both_reports(self):
        self.write_settings({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo sample"}]}]}},
                            "user")
        for value in (True, False):
            with self.subTest(value=value):
                self.write_managed({KEY: value})
                expected = str(value).lower()
                run = self.scan()
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertIn(SOURCE, report["sources_read"])
                managed = [entry for entry in report["catalog"] if entry["source"] == SOURCE]
                self.assertEqual([(entry["name"], entry["observations"][0]) for entry in managed], [(KEY, expected)])
                self.assertIn("settings-1:hooks", {risk["entry"] for risk in report["risks"]})

                markdown = self.scan("markdown").stdout
                self.assertIn(f"{FILE}` (`file`): read", markdown)
                self.assertIn(f"`{KEY}` = `{expected}`", markdown)
                self.assertIn("`settings-1:hooks`", markdown)
                advice = "If this policy applies, Claude Code blocks user, project and local hooks."
                self.assertEqual(advice in markdown, value)
                self.assertEqual(any(advice in note for note in managed[0]["observations"]), value)

    # Why: #490
    def test_missing_system_file_or_absent_key_supplies_no_switch(self):
        for exists in (False, True):
            with self.subTest(exists=exists):
                if exists:
                    self.write_managed({"disableAllHooks": True})
                report = json.loads(self.scan().stdout)
                self.assertNotIn(KEY, {entry["name"] for entry in report["catalog"]})

    # Why: #962
    def test_managed_lock_marks_user_and_project_hooks_and_their_findings(self):
        self.write_startup_hooks()
        for policy, source in (({KEY: True}, "file"), ({KEY: False}, None),
                               ({"cleanupPeriodDays": 7}, None), (None, None)):
            with self.subTest(policy=policy):
                if policy is None:
                    self.managed.unlink()
                else:
                    self.write_managed(policy)
                self.assert_hook_policy_mark(source)
        self.assert_marked_finding_text()

    # Why: #962
    def test_hook_lock_uses_last_drop_in_and_only_the_contributing_sources(self):
        self.write_startup_hooks()
        self.write_managed({KEY: True})
        self.write_drop_in("20-last.json", {KEY: False})
        self.write_drop_in("10-first.json", {KEY: True})
        self.assert_hook_policy_mark(None, access="deny:20-last.json")
        self.assert_hook_policy_mark(None)
        self.write_drop_in("20-last.json", {KEY: True})
        self.write_profile({"cleanupPeriodDays": 7})
        self.assert_hook_policy_mark(None)
        self.write_profile({"managedSourcesBehavior": "merge", KEY: False})
        self.assert_hook_policy_mark("file + drop-ins")
        self.write_profile({KEY: True})
        self.assert_hook_policy_mark("plist")

    def write_startup_hooks(self):
        for scope in ("user", "project"):
            self.write_settings({"hooks": {"SessionStart": [
                {"hooks": [{"type": "command", "command": "echo sample"}]}]}}, scope)

    def assert_hook_policy_mark(self, managed_source, access="read"):
        run = self.scan(access=access)
        markdown = self.scan("markdown", access=access)
        for result in (run, markdown):
            self.assertEqual(result.returncode, 0 if access == "read" else 2)
            if access == "read":
                self.assertEqual(result.stderr, "")
        report = json.loads(run.stdout)
        if access != "read":
            self.assertTrue(report["managed_policy"]["uncertain"])
            gap = "20-last.json: The path could not be read."
            self.assertTrue(any(item.endswith(gap) for item in report["inspection_gaps"]))
            self.assertIn(gap, markdown.stdout.replace("`", ""))
        entries = {entry["id"]: entry for entry in report["catalog"]}
        findings = {risk["entry"]: risk for risk in report["risks"]}
        mark = (f"Blocked by `{KEY}` in managed settings (`{managed_source}`), if this policy applies."
                if managed_source else None)
        before_setup, _, setup = markdown.stdout.partition("## Claude Code setup")
        for entry_id in ("settings-1:hooks", "settings-2:hooks"):
            with self.subTest(entry=entry_id):
                entry, risk = entries[entry_id], findings[entry_id]
                self.assertEqual(entry.get("state_note"), mark)
                self.assertEqual(risk.get("state_note"), mark)
                self.assertEqual(risk["rule"], "configured_program")
                if mark:
                    self.assertIn("configures a command hook", risk["explanation"])
                    if entry_id == "settings-2:hooks":
                        self.assertIn("With hooks on, Claude Code runs", risk["explanation"])
                        self.assertIn("with hooks on, Claude Code can run that branch's versions", risk["explanation"])
        if mark:
            self.assertEqual(before_setup.count(f"**{mark}**"), 2)
            self.assertEqual(setup.count(f"  - {mark}"), 2)
        else:
            self.assertNotIn(f"Blocked by `{KEY}`", markdown.stdout)

    def assert_marked_finding_text(self):
        self.write_settings({"hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 check.py"}]}],
            "SessionStart": [{"hooks": [{"type": "command", "command": "node .claude/setup.mjs"}]}],
        }}, "project")
        self.write_managed({KEY: True})
        report = json.loads(self.scan().stdout)
        worm = next(risk for risk in report["risks"] if risk["rule"] == "known_worm_hook")
        self.assertIn("specifies `node .claude/setup.mjs`", worm["explanation"])
        self.assertNotIn("Claude Code runs it when a session starts", worm["explanation"])
        copy_advice = "Others using this repository need their own copy of a hook you move."
        marked = self.scan("markdown").stdout
        self.assertIn("If this hook policy does not apply, hook 1", marked)
        self.assertIn("Check with your administrator before relying on this hook.", marked)
        self.assertNotIn(copy_advice, marked)
        self.write_managed({KEY: False})
        unmarked = self.scan("markdown").stdout
        self.assertNotIn("If this hook policy does not apply, hook 1", unmarked)
        self.assertIn("runs `node .claude/setup.mjs`", unmarked)
        self.assertIn(copy_advice, unmarked)

    # Why: #490
    def test_selected_snapshots_and_codex_leave_the_system_file_unopened(self):
        self.write_managed({KEY: True})
        selected = self.home / ".claude" / "settings.json"
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('approval_policy = "on-request"\nsandbox_mode = "read-only"\n',
                                         encoding="utf-8")
        for agent, args in (("claude", ("--config", str(selected))), ("codex", ())):
            with self.subTest(agent=agent):
                run = self.scan("json", *args, agent=agent, access="forbid")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertNotIn(KEY, run.stdout)
                self.assertNotIn(SOURCE, run.stdout)

    # Why: #961
    def test_local_policy_reports_ranked_documents_and_selected_sources_in_both_formats(self):
        self.write_drop_in("20-last.json", {KEY: True})
        self.write_drop_in("10-first.json", {KEY: False})
        self.write_managed({KEY: True})
        self.write_profile({KEY: False})
        cases = (
            ({KEY: False}, "first-wins", ["plist"], ["file + drop-ins"]),
            ({"managedSourcesBehavior": "first-wins", "wslInheritsWindowsSettings": True},
             "first-wins", ["file + drop-ins"], []),
            ({"managedSourcesBehavior": "merge", KEY: False}, "merge", ["plist", "file + drop-ins"], []),
            ({"managedSourcesBehavior": "merge"}, "merge", ["file + drop-ins"], []),
        )
        names = [self.profile.name, FILE, "10-first.json", "20-last.json"]
        for profile, behavior, chosen, skipped in cases:
            with self.subTest(profile=profile):
                self.write_profile(profile)
                values = [profile.get(KEY), True, False, True]
                self.assert_policy_report(names, values, behavior, chosen, skipped)
        self.write_profile({KEY: False})
        self.write_drop_in("20-last.json", {KEY: True, "managedSourcesBehavior": "merge"})
        self.assert_policy_report(names, [False, True, False, True], "first-wins", ["plist"], ["file + drop-ins"])
        self.profile.unlink()
        self.assert_policy_report(names[1:], [True, False, True], "merge", ["file + drop-ins"], [])
        self.managed.unlink()
        self.assert_policy_report(names[2:], [False, True], "merge", ["drop-ins"], [])

        self.write_managed({KEY: False, "disableAllHooks": True})
        self.write_drop_in("10-first.json", {KEY: False, "managedSourcesBehavior": "first-wins"})
        self.write_drop_in("20-last.json", {KEY: True, "managedSourcesBehavior": "merge"})
        open_folder = claude.open_folder

        def under_fixture_root(name, parent=None):
            return open_folder(self.fake_root if name == "/" and parent is None else name, parent)

        with patch.object(claude, "open_folder", side_effect=under_fixture_root):
            documents = claude.read_managed_documents(Path("/") / self.system.relative_to(self.fake_root),
                                                       Path("/") / self.profile.relative_to(self.fake_root))
        resolution = claude.resolve_managed_policy(documents)
        self.assertEqual(len(resolution.chosen), 1, resolution)
        source, = resolution.chosen
        self.assertEqual((resolution.behavior, source.label), ("merge", "file + drop-ins"))
        self.assertEqual(source.data, {KEY: True, "disableAllHooks": True, "managedSourcesBehavior": "merge"})
        self.assertEqual([document.data[KEY] for document in documents], [False, False, True])

    def assert_policy_report(self, names, values, behavior, chosen, skipped):
        run = self.scan()
        markdown = self.scan("markdown")
        for result in (run, markdown):
            self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertNotIn("ignore.txt", run.stdout + markdown.stdout)
        self.assertNotIn(".hidden.json", run.stdout + markdown.stdout)
        policy = json.loads(run.stdout).get("managed_policy", {})
        self.assertEqual(policy.get("behavior"), behavior)
        self.assertEqual(policy["chosen_sources"], chosen)
        self.assertEqual(policy["skipped_sources"], skipped)
        self.assertFalse(policy["uncertain"])
        documents = policy["documents"]
        self.assertEqual([document["path"].rsplit("/", 1)[-1] for document in documents], names)
        self.assertEqual([document["status"] for document in documents], ["read"] * len(names))
        self.assertEqual([document.get(KEY) for document in documents], values)
        setup = markdown.stdout.partition("### Local managed policy")[2].partition("\n## ")[0]
        self.assertIn(f"Behavior: `{behavior}`", setup)
        self.assertIn("Chosen sources: " + ", ".join(f"`{name}`" for name in chosen), setup)
        self.assertIn("Skipped sources: " + (", ".join(f"`{name}`" for name in skipped) or "none"), setup)
        shown = [line for line in setup.splitlines() if any(f"{name}`" in line for name in names)]
        self.assertEqual(len(shown), len(names))
        for line, document, value in zip(shown, documents, values):
            self.assertIn(f"`{document['path']}` (`{document['source']}`):", line)
            self.assertIn("read", line)
            if value is None:
                self.assertNotIn(f"`{KEY}`", line)
            else:
                self.assertIn(f"`{KEY}` = `{str(value).lower()}`", line)

    # Why: #961
    def test_selected_snapshots_and_codex_leave_all_local_policy_unopened(self):
        self.write_managed({KEY: True})
        self.write_profile({KEY: True})
        self.write_drop_in("10-policy.json", {KEY: True})
        selected = self.home / ".claude" / "settings.json"
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('approval_policy = "on-request"\nsandbox_mode = "read-only"\n',
                                         encoding="utf-8")
        for agent, args in (("claude", ("--config", str(selected))), ("codex", ())):
            with self.subTest(agent=agent):
                run = self.scan("json", *args, agent=agent, access="forbid")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertNotIn(KEY, run.stdout)
                self.assertNotIn("managed_policy", run.stdout)
