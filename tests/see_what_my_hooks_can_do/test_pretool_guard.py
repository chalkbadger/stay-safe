import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.see_what_my_hooks_can_do.test_monitor_hook_coverage import HOOK, HTTP_HOOK, PluginHookCase, hooks
from tests.support import run_home


CLIENT = "A pre-tool hook guards matching calls only in clients that load it."
VERIFY = "Check that it fires in each client you use."
MERGE = "For protection across clients, enforce the rule outside Claude Code, such as a repository ruleset for merges."
BASH = "A Bash hook sees command text before execution. Checking that text cannot enforce file write limits."
BLOCK = "To block writes by sandboxed commands, add the protected path to sandbox.filesystem.denyWrite."


def settings(matcher, handler=HOOK, event="PreToolUse", **extra):
    return {"permissions": {"defaultMode": "default"}, "hooks": hooks(matcher, handler, event), **extra}


class PreToolGuard(PluginHookCase):
    def selected(self, *snapshots):
        return inspect([self.config(json.dumps(data), f"snapshot-{i}.json") for i, data in enumerate(snapshots)])

    def check_reports(self, report, guard, bash, rule="configured_program"):
        for fmt in ("markdown", "plain", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt).replace("`", "")
                if fmt == "json":
                    detail = " ".join(r["explanation"] + " " + r.get("advice", "") for r in json.loads(text)["risks"]
                                      if r["rule"] == rule)
                elif fmt == "sarif":
                    detail = " ".join(r["message"]["text"] for r in json.loads(text)["runs"][0]["results"]
                                      if r["ruleId"] == rule)
                else:
                    detail = text.partition("Claude Code findings\n")[2].partition("Claude Code setup\n")[0]
                for phrase, expected in ((CLIENT, guard), (VERIFY, guard), (MERGE, guard), (BASH, bash), (BLOCK, bash)):
                    with self.subTest(phrase=phrase):
                        self.assertEqual(text.count(phrase), int(expected), phrase)
                        self.assertEqual(detail.count(phrase), int(expected), phrase)

    # Why: #1746, #1679
    def test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input(self):
        for matcher in ("Bash", "Write|Bash", "^(Bash|Read)$", "Ba.*", "*", None):
            with self.subTest(matcher=matcher):
                self.check_reports(self.selected(settings(matcher)), True, True)
        self.check_reports(self.selected(settings("*", {**HOOK, "if": "Edit(specs/**)"})), True, False)
        self.check_reports(self.selected(settings("Edit|Write"), settings("*", {**HTTP_HOOK, "if": "Bash"}),
                                         settings("Bash", {**HOOK, "async": True})), True, True, "network_access")

    # Why: #1679
    def test_file_guards_keep_the_write_warning_and_only_get_the_client_condition(self):
        report = self.selected(settings("Edit|Write"))
        self.check_reports(report, True, False)
        self.assertIn("This hook doesn't see files written by Bash commands.", render(report))

    # Why: #1746, #1679
    def test_no_guard_advice_without_a_pretool_decision(self):
        for data in (settings(None, event="Stop"), settings("Bash", event="PermissionRequest"),
                     settings("Bash", disableAllHooks=True), settings("Bash", {**HOOK, "async": True}),
                     settings("Bash", {**HOOK, "timeout": -1}), settings("Bash", HTTP_HOOK, allowedHttpHookUrls=[])):
            with self.subTest(data=data):
                self.check_reports(self.selected(data), False, False)

    # Why: #1746, #1679
    def test_user_project_selected_local_managed_and_plugin_guards_share_the_limits(self):
        data = settings("Bash")
        for scope in ("user", "project", "plugin", "settings.local.json", "managed-settings.json"):
            with self.subTest(scope=scope):
                home, folder, _ = self.case(scope, hooks={"hooks": data["hooks"]} if scope == "plugin" else None,
                                            user=data if scope == "user" else None)
                args = []
                if scope == "project":
                    (folder / ".claude").mkdir()
                    (folder / ".claude/settings.json").write_text(json.dumps(data), encoding="utf-8")
                elif scope.endswith(".json"):
                    path = folder / scope
                    path.write_text(json.dumps(data), encoding="utf-8")
                    args = ["--config", str(path)]
                run = run_home(home, "--agent", "claude", *args, "--format", "json", cwd=folder)
                self.assertIn(run.returncode, (0, 2), run.stderr)
                risk, = (r for r in json.loads(run.stdout)["risks"] if r["rule"] == "configured_program")
                self.assertIn(CLIENT, risk["explanation"])
                self.assertIn(BASH, risk["explanation"])
                self.assertIn(VERIFY, risk["advice"])
                self.assertIn(BLOCK, risk["advice"].replace("`", ""))
