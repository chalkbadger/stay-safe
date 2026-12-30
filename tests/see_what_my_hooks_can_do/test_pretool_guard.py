import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.see_what_my_hooks_can_do.test_monitor_hook_coverage import HOOK, HTTP_HOOK, PluginHookCase, hooks
from tests.support import run_home


CLIENT = "A pre-tool hook guards matching calls only in clients that load it."
VERIFY = "Check that it fires in each client you use."
MERGE = "For protection across clients, enforce the rule outside Claude Code, such as a repository ruleset for merges."
BASH_CLIENT = "This hook guards calls only in clients that load it."
BASH_VERIFY = "Test it in each client."
BASH_MERGE = "Enforce shared rules outside Claude Code, e.g. merge rulesets."
BASH = "Bash hooks see command text but miss commands inside scripts and can't limit file writes."
BLOCK = ("For sandboxed commands, add ./<folder> to sandbox.filesystem.denyWrite in the project's "
         ".claude/settings.json, set sandbox.enabled to true and set sandbox.allowUnsandboxedCommands to false.")
SHARED = "For sandboxed commands, follow the write-block steps for the file hook."
CHECK = "For sandboxed commands, check that sandbox.filesystem.denyWrite covers the protected path."


def settings(matcher, handler=HOOK, event="PreToolUse", **extra):
    return {"permissions": {"defaultMode": "default"}, "hooks": hooks(matcher, handler, event), **extra}


class PreToolGuard(PluginHookCase):
    def selected(self, *snapshots):
        return inspect([self.config(json.dumps(data), f"snapshot-{i}.json") for i, data in enumerate(snapshots)])

    def check_reports(self, report, guard, bash, rule="configured_program", *, shared=False):
        for fmt in ("markdown", "plain", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt).replace("`", "")
                if fmt == "json":
                    detail = " ".join(r["explanation"] for r in json.loads(text)["risks"]
                                      if r["rule"] == rule)
                elif fmt == "sarif":
                    detail = " ".join(r["message"]["text"] for r in json.loads(text)["runs"][0]["results"]
                                      if r["ruleId"] == rule)
                else:
                    detail = text.partition("Claude Code findings\n")[2].partition("Claude Code setup\n")[0]
                pointer = shared and fmt in ("markdown", "plain")
                client, verify, merge = (BASH_CLIENT, BASH_VERIFY, BASH_MERGE) if bash else (CLIENT, VERIFY, MERGE)
                for phrase, expected in ((client, guard), (verify, guard), (merge, guard), (BASH, bash),
                                         (BLOCK, bash and not pointer), (SHARED, pointer)):
                    with self.subTest(phrase=phrase):
                        self.assertEqual(text.count(phrase), int(expected), phrase)
                        self.assertEqual(detail.count(phrase), int(expected), phrase)

    # Why: #1746, #1679, #1808
    def test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input(self):
        for matcher in ("Bash", "Write|Bash", "^(Bash|Read)$", "Ba.*", "*", None):
            with self.subTest(matcher=matcher):
                self.check_reports(self.selected(settings(matcher)), True, True)
        self.check_reports(self.selected(settings("*", {**HOOK, "if": "Edit(specs/**)"})), True, False)
        self.check_reports(self.selected(settings("Edit|Write"), settings("*", {**HTTP_HOOK, "if": "Bash"}),
                                         settings("Bash", {**HOOK, "async": True})), True, True, "network_access", shared=True)
        for snapshots, source in (((settings("Edit|Write"), settings("Bash")), "settings-2"),
                                  ((settings("Bash"), settings("Edit|Write")), "settings-1")):
            report = self.selected(*snapshots)
            self.check_reports(report, True, True, shared=True)
            risk, = [item for item in report["risks"] if BASH in item["explanation"]]
            self.assertEqual(risk["entry"], f"{source}:hooks")
            self.assertIn(BASH_CLIENT, risk["explanation"])

    # Why: #1746
    def test_sandbox_steps_follow_the_bash_snapshot_and_share_matching_file_advice(self):
        off = settings("Bash", sandbox={"enabled": False})
        self.check_reports(self.selected(off), True, True)
        off["hooks"]["PreToolUse"].extend(hooks("Edit|Write")["PreToolUse"])
        mixed = self.selected(off)
        self.check_reports(mixed, True, True, shared=True)
        for fmt in ("markdown", "plain", "json", "sarif"):
            text = render(mixed, fmt).replace("`", "")
            if fmt in ("markdown", "plain"):
                opening, _, text = text.partition("Claude Code findings\n")
                self.assertEqual(opening.count("To enable the Bash sandbox, set sandbox.enabled to true."), 1)
            for step in ("sandbox.filesystem.denyWrite", "set sandbox.enabled to true",
                         "set sandbox.allowUnsandboxedCommands to false"):
                self.assertEqual(text.count(step), 1, (fmt, step))
        strict = {"enabled": True, "allowUnsandboxedCommands": False, "filesystem": {"denyWrite": ["./specs"]}}
        for sandbox in (strict, {**strict, "filesystem": {**strict["filesystem"], "disabled": True}}):
            report = self.selected(settings("Edit"), settings("Bash", sandbox=sandbox))
            risk, = [item for item in report["risks"] if BASH in item["explanation"]]
            detail = risk["explanation"].replace("`", "")
            self.assertIn(CHECK, detail)
            self.assertNotIn("set sandbox.enabled", detail)
            self.assertNotIn("set sandbox.allowUnsandboxedCommands", detail)
            self.assertEqual("Remove sandbox.filesystem.disabled" in detail, "disabled" in sandbox["filesystem"])
        off["sandbox"] = {**strict, "enabled": False}
        for fmt in ("markdown", "plain", "json", "sarif"):
            text = render(self.selected(off), fmt).replace("`", "")
            self.assertEqual(text.count(CHECK), 1)
            self.assertEqual(text.count("Set sandbox.enabled to true."), 1)

    # Why: #1746, #1679, #1808
    def test_auto_mode_ask_warning_stays_before_the_guard_paragraph(self):
        report = self.selected(settings("Bash", permissions={"defaultMode": "auto"}))
        self.assertIn("returned `ask`.\n\n" + BASH_CLIENT, render(report))

    # Why: #1679
    def test_file_guards_keep_the_write_warning_and_only_get_the_client_condition(self):
        report = self.selected(settings("Edit|Write"))
        self.check_reports(report, True, False)
        self.assertIn("This hook doesn't see files written by Bash commands.", render(report))

    # Why: #1746, #1679, #1808
    def test_no_guard_advice_without_a_pretool_decision(self):
        for data in (settings(None, event="Stop"), settings("Bash", event="PermissionRequest"),
                     settings("Bash", disableAllHooks=True), settings("Bash", {**HOOK, "async": True}),
                     settings("Bash", {**HOOK, "timeout": -1}), settings("Bash", HTTP_HOOK, allowedHttpHookUrls=[])):
            with self.subTest(data=data):
                self.check_reports(self.selected(data), False, False)

    # Why: #1746, #1679, #1808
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
                guidance = " ".join((BASH_CLIENT, BASH, BASH_VERIFY, BASH_MERGE, BLOCK))
                self.assertEqual(risk["explanation"].replace("`", "").count(guidance), 1)
