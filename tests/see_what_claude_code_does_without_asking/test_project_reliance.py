import json
import os
import re
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import ConfigCase, agent_home, run_home, fixture_pythonpath, scan_bytecode_cache, hang_guard

BYPASS = {"permissions": {"defaultMode": "bypassPermissions"}, "skipDangerousModePermissionPrompt": True}
SKIP_WARNING = {"skipDangerousModePermissionPrompt": True}
FLAG_ADVICE = "If you start Claude Code with `--dangerously-skip-permissions`"
FLAG_EXCEPTION = ("after you trust the folder if you start Claude Code with `--dangerously-skip-permissions` "
                  "and enter bypass mode")
FLAG_EXCEPTION_NOTE = FLAG_EXCEPTION.replace("`", "")
ALLOW = {"permissions": {"allow": ["Bash(ls *)"]}}
SERVERS = {"mcpServers": {"demo": {"command": "demo-server"}}}
ENTRY = "settings-1:permissions.defaultMode"
RELIES = "This project relies on permission prompts, and your user settings turn them off."
NOTHING = "Nothing in your user or project settings blocks or asks about a command."
RELIES_ON_RULES = ("This project relies on the {} in your user and project settings, and your user settings turn "
                   "permission prompts off.")
ONLY_RULES = ("They are the only rules left there. stay-safe didn't check what "
              "they cover.")
ALLOW_ROW = "The project's allow rules don't limit Claude Code in this mode."
SERVER_ROW = "The servers in `.mcp.json` can start without asking once you trust the folder."
ADVICE = ("Before you trust this folder, choose another permission mode for this project, for example with "
          "`claude --permission-mode default`, or open it in a container.")
INCIDENTS = ("I13", "I14", "I18", "I33")
HOOK = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "guard.sh"}]}]}}
ASKS_PLAIN = "An interactive session asks you before starting it."
ASKS_UNLESS_BYPASS = ("An interactive session asks you before starting it unless the bypass mode your user settings "
                      "select, with `skipDangerousModePermissionPrompt` on, applies here. stay-safe couldn't read every "
                      "setting that decides this.")
ASKS_FIRST = "an interactive session asks first"
ASKS_EXCEPT_BYPASS = ("An interactive session asks you before starting it, except in bypass mode with "
                      "`skipDangerousModePermissionPrompt` on, as your user settings set it.")
ASKS_FIRST_EXCEPT_BYPASS = "an interactive session asks first, except in bypass mode with skipDangerousModePermissionPrompt on"
ASKS_FIRST_UNLESS_BYPASS = ("an interactive session asks first unless bypass mode with "
                            "skipDangerousModePermissionPrompt on applies, which stay-safe couldn't fully check")
ASKS_EXCEPT_OLD_PROJECT_BYPASS = ("An interactive session asks you before starting it, except before v2.1.257 in the "
                                  "bypass mode your project's settings select, with "
                                  "`skipDangerousModePermissionPrompt` on, as your user settings set it.")
ASKS_FIRST_EXCEPT_OLD_PROJECT_BYPASS = ("an interactive session asks first, except before v2.1.257 in the bypass mode "
                                        "the project selects with skipDangerousModePermissionPrompt on")
DEFAULT_USER = {"permissions": {"defaultMode": "default"}}
LOCAL = "`.claude/settings.local.json`"
UNLESS_UNREAD = ("An interactive session asks you before starting it unless {}, which stay-safe didn't read, approves "
                 "it or selects bypass mode.")
UNLESS_UNREAD_APPROVES = ("An interactive session asks you before starting it unless {}, which stay-safe didn't read, "
                          "approves it.")
ALSO_UNREAD = "{}, which stay-safe didn't read, can also approve it or select bypass mode."
ASKS_FIRST_UNLESS_UNREAD = ("an interactive session asks first unless a settings file stay-safe didn't read approves it "
                            "or selects bypass mode")
ASKS_FIRST_UNLESS_UNREAD_APPROVES = ("an interactive session asks first unless a settings file stay-safe didn't read "
                                     "approves it")
OR_UNREAD = ", or when a settings file stay-safe didn't read approves it or selects bypass mode"
CALLS_SAFE = re.compile(r"(?i)\b(?:is|are|looks|seems) safe\b")


class ProjectReliesOnPrompts(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def project(self, user=BYPASS, project=ALLOW, servers=SERVERS):
        home = agent_home(self.root, claude=json.dumps(user))
        folder = self.root / "work"
        folder.mkdir()
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        if servers is not None:
            (folder / ".mcp.json").write_text(json.dumps(servers), encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments):
        json_run = run_home(home, "--agent", "claude", "--format", "json", *arguments, cwd=folder)
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", *arguments, cwd=folder)
        self.assertEqual(json_run.stderr.count("Traceback"), 0, json_run.stderr)
        self.assertEqual(markdown.stderr.count("Traceback"), 0, markdown.stderr)
        report = json.loads(json_run.stdout)
        self.assertNotRegex(markdown.stdout, CALLS_SAFE)
        return report, markdown.stdout

    def bypass(self, report):
        risk, = [risk for risk in report["risks"]
                 if risk["entry"] == ENTRY and risk["rule"] == "commands_without_prompts"]
        return risk

    def finding_block(self, markdown):
        blocks = [block for block in markdown.split("### Claude Code finding ")[1:]
                  if f"setting `{ENTRY}` = `bypassPermissions`*" in block
                  and "commands_without_prompts" in block]
        block, = blocks
        return block.split("\n## ")[0]

    def assert_absent(self, report, markdown):
        for text in (RELIES, NOTHING, ALLOW_ROW, SERVER_ROW, ADVICE, "This project relies on"):
            self.assertNotIn(text, json.dumps(report))
            self.assertNotIn(text, markdown)
        for risk in report["risks"]:
            self.assertNotIn("project_reliance", risk)
            if risk["rule"] == "commands_without_prompts":
                self.assertFalse(set(INCIDENTS) & set(risk["incidents"]), risk)

    def flag_advice(self, report, markdown):
        entry, = [entry for entry in report["catalog"]
                  if entry["id"] == "settings-1:skipDangerousModePermissionPrompt"]
        advice = entry.get("advice", "")
        self.assertTrue(advice.startswith(FLAG_ADVICE), advice)
        self.assertEqual(markdown.count(advice), 1)
        self.assertEqual(json.dumps(report).count(FLAG_ADVICE), 1)
        self.assert_absent(report, markdown)
        return advice

    # Why: #785
    def test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan(self):
        settings = {"permissions": {**ALLOW["permissions"], "defaultMode": "plan"}}
        report, markdown = self.scan(*self.project(user=SKIP_WARNING, project=settings))
        advice = self.flag_advice(report, markdown)
        for phrase in ("enter bypass mode", "permission prompts", "relies on permission prompts",
                       "allow rules won't limit commands", "once you trust the folder",
                       "can start without asking", "leave the flag off", "container"):
            self.assertIn(phrase, advice)
        self.assertIn("skips the bypass warning", advice)
        self.assertIn("stay-safe can't see", advice)

    # Why: #785
    def test_mcp_json_without_project_settings_gets_flag_advice_with_each_other_user_mode(self):
        for mode in ("default", "acceptEdits", "plan", "auto", "dontAsk"):
            with self.subTest(mode=mode):
                self.setUp()
                user = {**SKIP_WARNING, "permissions": {"defaultMode": mode}}
                advice = self.flag_advice(*self.scan(*self.project(user=user, project=None)))
                self.assertIn("can start without asking", advice)
                self.assertNotIn("allow rules", advice)

    # Why: #785
    def test_flag_advice_names_rules_and_counts_only_active_pre_tool_hooks(self):
        rules = {"deny": ["Bash(rm *)"], "ask": ["Bash(touch *)"]}
        bad_hook = {"hooks": {"PreToolUse": [{"hooks": [{"type": "prompt", "prompt": "Check", "timeout": "bad"}]}]}}
        for name, project, expected, absent in (
                ("active", {"permissions": rules, **HOOK}, ("deny rules", "ask rules", "`PreToolUse` hooks"), ()),
                ("off", {"permissions": rules, **HOOK, "disableAllHooks": True}, ("deny rules", "ask rules"),
                 ("`PreToolUse` hooks",)),
                ("unknown", {"permissions": rules, **bad_hook}, ("deny rules", "ask rules", "hook state"),
                 ("`PreToolUse` hooks",)),
                ("rejected", {"permissions": rules, "disabledMcpjsonServers": ["demo"]}, ("deny rules", "ask rules"),
                 ("can start without asking",))):
            with self.subTest(name=name):
                self.setUp()
                advice = self.flag_advice(*self.scan(*self.project(user=SKIP_WARNING, project=project)))
                for label in (*expected, "didn't check what they cover"):
                    self.assertIn(label, advice)
                for label in (*absent, "relies on permission prompts"):
                    self.assertNotIn(label, advice)

        with self.subTest(name="unknown disableAllHooks with no deny or ask rules"):
            self.setUp()
            project = {**HOOK, "disableAllHooks": "yes"}
            report, markdown = self.scan(*self.project(user=SKIP_WARNING, project=project))
            advice = self.flag_advice(report, markdown)
            self.assertIn("hook state is unknown", advice)
            self.assertNotIn("`PreToolUse` hooks", advice)
            self.assertNotIn("relies on permission prompts", advice)

        with self.subTest(name="reserved project MCP server"):
            self.setUp()
            servers = {"mcpServers": {"computer-use": {"command": "demo-server"}}}
            report, markdown = self.scan(*self.project(user=SKIP_WARNING, project=ALLOW, servers=servers))
            advice = self.flag_advice(report, markdown)
            self.assertNotIn("can start without asking", advice)
            entry, = [entry for entry in report["catalog"] if entry["id"] == "mcp-1:mcpServers.computer-use"]
            self.assertIn("reserved", entry["state_note"])
            self.assertIn(entry["state_note"], markdown)
            self.assertNotIn(FLAG_EXCEPTION_NOTE, " ".join(entry["observations"]))

    # Why: #785
    def test_flag_advice_stays_out_of_disabled_separate_or_incomplete_project_scans(self):
        disable = {"permissions": {"disableBypassPermissionsMode": "disable"}}
        for name, user, project, servers in (
                ("user disables bypass", {**SKIP_WARNING, **disable}, ALLOW, SERVERS),
                ("project disables bypass", SKIP_WARNING, disable, SERVERS),
                ("missing setting", DEFAULT_USER, ALLOW, SERVERS),
                ("false setting", {"skipDangerousModePermissionPrompt": False}, ALLOW, SERVERS),
                ("invalid setting", {"skipDangerousModePermissionPrompt": "true"}, ALLOW, SERVERS),
                ("invalid user mode", {**SKIP_WARNING, "permissions": {"defaultMode": "unknown"}}, ALLOW, SERVERS),
                ("project-only setting", DEFAULT_USER, SKIP_WARNING, SERVERS),
                ("no project input", SKIP_WARNING, None, None),
                ("unread local", SKIP_WARNING, ALLOW, SERVERS),
                ("invalid deny", SKIP_WARNING, {"permissions": {"deny": "Bash"}}, SERVERS),
                ("invalid project mode", SKIP_WARNING, {"permissions": {"defaultMode": "unknown"}}, SERVERS),
                ("unread project settings", SKIP_WARNING, ALLOW, SERVERS),
                ("configured bypass", BYPASS, ALLOW, SERVERS),
                ("selected snapshots", SKIP_WARNING, ALLOW, SERVERS)):
            with self.subTest(name=name):
                self.setUp()
                home, folder = self.project(user=user, project=project, servers=servers)
                if name == "unread local":
                    (folder / ".claude/settings.local.json").write_text("{}", encoding="utf-8")
                if name == "unread project settings":
                    (folder / ".claude/settings.json").write_text("{", encoding="utf-8")
                arguments = ("--config", str(home / ".claude/settings.json"), "--config",
                             str(folder / ".claude/settings.json")) if name == "selected snapshots" else ()
                report, markdown = self.scan(home, folder, *arguments)
                self.assertNotIn(FLAG_ADVICE, markdown)
                self.assertNotIn(FLAG_ADVICE, json.dumps(report))
                if name == "configured bypass":
                    self.assertIn("project_reliance", self.bypass(report))

    def test_the_issue_files_give_one_combined_statement_in_markdown_and_json(self):
        report, markdown = self.scan(*self.project())
        statement = " ".join([RELIES, NOTHING, ALLOW_ROW, SERVER_ROW, ADVICE])
        risk = self.bypass(report)
        self.assertEqual(risk["project_reliance"], statement)
        self.assertNotIn(RELIES, risk["explanation"])
        self.assertEqual(json.dumps(report).count(RELIES), 1)
        for identifier in INCIDENTS:
            self.assertIn(identifier, risk["incidents"])
            self.assertIn(identifier, report["incident_links"])
        block = self.finding_block(markdown)
        self.assertIn(statement, block)
        self.assertEqual(markdown.count(RELIES), 1)
        for identifier in INCIDENTS:
            self.assertIn(f"[{identifier}]({report['incident_links'][identifier]})", block)
        for other in report["risks"]:
            if other is not risk:
                self.assertNotIn("project_reliance", other)

    def test_a_deny_rule_ask_rule_or_pre_tool_hook_in_either_file_replaces_the_first_row(self):
        cases = {"deny rules": {"permissions": {"deny": ["Bash(rm *)"]}},
                 "ask rules": {"permissions": {"ask": ["Bash(touch *)"]}},
                 "`PreToolUse` hooks": HOOK}
        for kinds, added in cases.items():
            for where in ("user", "project"):
                with self.subTest(kinds=kinds, where=where):
                    self.setUp()
                    user = {**BYPASS, "permissions": {**BYPASS["permissions"], **added.get("permissions", {})},
                            **({"hooks": added["hooks"]} if "hooks" in added else {})} if where == "user" else BYPASS
                    project = ({"permissions": {**ALLOW["permissions"], **added.get("permissions", {})},
                                **({"hooks": added["hooks"]} if "hooks" in added else {})}
                               if where == "project" else ALLOW)
                    report, markdown = self.scan(*self.project(user=user, project=project))
                    explanation = self.bypass(report)["project_reliance"]
                    expected = " ".join([RELIES_ON_RULES.format(kinds), ONLY_RULES, ALLOW_ROW, SERVER_ROW, ADVICE])
                    self.assertEqual(explanation, expected)
                    self.assertNotIn(NOTHING, explanation)
                    self.assertNotIn(RELIES, explanation)
                    self.assertIn(expected, self.finding_block(markdown))

    def test_several_kinds_of_rule_are_named_together(self):
        user = {**BYPASS, "permissions": {**BYPASS["permissions"], "deny": ["Bash(rm *)"]}}
        project = {"permissions": {"allow": ["Bash(ls *)"], "ask": ["Bash(touch *)"]}, **HOOK}
        report, _ = self.scan(*self.project(user=user, project=project))
        self.assertIn(RELIES_ON_RULES.format("deny rules, ask rules and `PreToolUse` hooks"),
                      self.bypass(report)["project_reliance"])

    def test_a_pre_tool_hook_turned_off_by_disable_all_hooks_is_not_named(self):
        for where in ("user", "project"):
            with self.subTest(where=where):
                self.setUp()
                user = {**BYPASS, "disableAllHooks": True} if where == "user" else BYPASS
                project = {**ALLOW, **HOOK, **({"disableAllHooks": True} if where == "project" else {})}
                report, markdown = self.scan(*self.project(user=user, project=project))
                statement = " ".join([RELIES, NOTHING, ALLOW_ROW, SERVER_ROW, ADVICE])
                self.assertEqual(self.bypass(report)["project_reliance"], statement)
                self.assertIn(statement, self.finding_block(markdown))
                self.assertIn("disableAllHooks", markdown)

    def test_with_user_mode_default_the_statement_is_absent(self):
        user = {**BYPASS, "permissions": {"defaultMode": "default"}}
        self.assert_absent(*self.scan(*self.project(user=user)))

    def test_with_no_project_settings_or_mcp_json_the_statement_is_absent(self):
        report, markdown = self.scan(*self.project(project=None, servers=None))
        self.bypass(report)
        self.assert_absent(report, markdown)

    def test_rows_follow_what_the_project_has(self):
        report, _ = self.scan(*self.project(project=None))
        self.assertEqual(self.bypass(report)["project_reliance"], " ".join([RELIES, NOTHING, SERVER_ROW, ADVICE]))
        self.setUp()
        report, _ = self.scan(*self.project(project={"permissions": {"deny": []}}, servers=None))
        self.assertEqual(self.bypass(report)["project_reliance"], " ".join([RELIES, NOTHING, ADVICE]))
        self.setUp()
        user = {**BYPASS, "permissions": {**BYPASS["permissions"], "allow": ["Bash(ls *)"]}}
        report, _ = self.scan(*self.project(user=user, project={"permissions": {"deny": []}}))
        self.assertEqual(self.bypass(report)["project_reliance"], " ".join([RELIES, NOTHING, SERVER_ROW, ADVICE]))

    def test_a_post_tool_use_hook_alone_leaves_nothing_that_blocks_or_asks(self):
        hook = {"hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "log.sh"}]}]}}
        for where in ("user", "project"):
            with self.subTest(where=where):
                self.setUp()
                user = {**BYPASS, **hook} if where == "user" else BYPASS
                project = {**ALLOW, **hook} if where == "project" else ALLOW
                report, _ = self.scan(*self.project(user=user, project=project))
                self.assertEqual(self.bypass(report)["project_reliance"],
                                 " ".join([RELIES, NOTHING, ALLOW_ROW, SERVER_ROW, ADVICE]))

    def test_a_project_mode_removes_the_statement(self):
        for mode in ("plan", "default", "bypassPermissions", "not-a-mode"):
            with self.subTest(mode=mode):
                self.setUp()
                project = {"permissions": {**ALLOW["permissions"], "defaultMode": mode}}
                report, markdown = self.scan(*self.project(project=project))
                self.bypass(report)
                self.assert_absent(report, markdown)

    def test_disable_bypass_permissions_mode_in_either_file_removes_the_statement(self):
        disable = {"disableBypassPermissionsMode": "disable"}
        for where in ("user", "project"):
            with self.subTest(where=where):
                self.setUp()
                user = ({**BYPASS, "permissions": {**BYPASS["permissions"], **disable}} if where == "user"
                        else BYPASS)
                project = {"permissions": {**ALLOW["permissions"], **disable}} if where == "project" else ALLOW
                report, markdown = self.scan(*self.project(user=user, project=project))
                self.assert_absent(report, markdown)
                source = "settings-1" if where == "user" else "settings-2"
                entry, = [entry for entry in report["catalog"]
                          if entry["id"] == f"{source}:permissions.disableBypassPermissionsMode"]
                self.assertEqual(entry["observations"], ["disable"])
                self.assertIn("- Bypass mode: turned off by `permissions.disableBypassPermissionsMode`", markdown)
                self.assertNotIn("disableBypassPermissionsMode", " ".join(report["inspection_gaps"]))

    def test_without_skip_prompt_true_in_user_settings_servers_are_not_said_to_start_without_asking(self):
        for user, project in (({"permissions": BYPASS["permissions"]}, ALLOW),
                              ({**BYPASS, "skipDangerousModePermissionPrompt": False}, ALLOW),
                              ({"permissions": BYPASS["permissions"]},
                               {**ALLOW, "skipDangerousModePermissionPrompt": True})):
            with self.subTest(user=user, project=project):
                self.setUp()
                report, markdown = self.scan(*self.project(user=user, project=project))
                explanation = self.bypass(report)["project_reliance"]
                self.assertEqual(explanation, " ".join([RELIES, NOTHING, ALLOW_ROW, ADVICE]))
                self.assertNotIn(SERVER_ROW, markdown)
                self.assertNotIn("start without asking once you trust", markdown)
                if "skipDangerousModePermissionPrompt" in project:
                    self.assertIn("settings-2: Settings outside reader coverage were not evaluated: "
                                  "skipDangerousModePermissionPrompt.", report["inspection_gaps"])
                    self.assertNotIn("settings-2:skipDangerousModePermissionPrompt",
                                     [entry["id"] for entry in report["catalog"]])

    def test_skip_prompt_in_user_settings_is_read_and_listed(self):
        report, markdown = self.scan(*self.project())
        entry, = [entry for entry in report["catalog"] if entry["id"] == "settings-1:skipDangerousModePermissionPrompt"]
        self.assertEqual(entry["observations"], ["true"])
        self.assertIn("- Skip the bypass warning (`skipDangerousModePermissionPrompt`): on", markdown)
        self.assertNotIn("skipDangerousModePermissionPrompt", " ".join(report["inspection_gaps"]))

    def test_files_selected_with_config_get_no_combined_statement(self):
        home, folder = self.project()
        user, project = home / ".claude" / "settings.json", folder / ".claude" / "settings.json"
        report, markdown = self.scan(home, folder, "--config", str(user), "--config", str(project))
        self.assertIn("commands_without_prompts", [risk["rule"] for risk in report["risks"]])
        self.assert_absent(report, markdown)

    def test_the_scan_opens_mcp_json_once_and_starts_no_process_or_connection(self):
        home, folder = self.project()
        script = """
import json
import sys
from stay_safe.cli import main

seen, opened = [], []
FORBIDDEN = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
             "socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind")

def guard(event, args):
    if event in FORBIDDEN:
        seen.append(event)
        raise RuntimeError(event)
    if event == "open" and str(args[0]).endswith(".mcp.json"):
        opened.append(str(args[0]))

sys.addaudithook(guard)
try:
    main(["--agent", "claude", "--format", "json"])
finally:
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(json.dumps({"seen": seen, "opened": len(opened)}))
"""
        record = self.root / "record.json"
        run = subprocess.run([sys.executable, "-B", "-c", script, str(record)], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(json.loads(record.read_text(encoding="utf-8")), {"seen": [], "opened": 1}, run.stderr)
        self.assertTrue(self.bypass(json.loads(run.stdout))["project_reliance"].startswith(RELIES))

    def test_settings_stay_safe_could_not_read_remove_the_statement(self):
        cases = (("deny not a list", BYPASS, {"permissions": {"deny": "Bash(rm *)"}}),
                 ("hooks not an object", BYPASS, {**ALLOW, "hooks": []}),
                 ("unknown disable value", {**BYPASS, "permissions": {**BYPASS["permissions"],
                                                                      "disableBypassPermissionsMode": "yes"}}, ALLOW),
                 ("project deny rule not text", BYPASS, {"permissions": {"allow": ["Bash(ls *)"], "deny": [1]}}),
                 ("project ask rule not in tool form", BYPASS, {"permissions": {"allow": ["Bash(ls *)"],
                                                                                "ask": ["Bash(touch"]}}),
                 ("user deny rule blank", {**BYPASS, "permissions": {**BYPASS["permissions"], "deny": [""]}}, ALLOW),
                 ("user ask rule not text", {**BYPASS, "permissions": {**BYPASS["permissions"], "ask": [2]}}, ALLOW))
        for name, user, project in cases:
            with self.subTest(name=name):
                self.setUp()
                report, markdown = self.scan(*self.project(user=user, project=project))
                self.bypass(report)
                self.assert_absent(report, markdown)
                self.assertTrue(report["inspection_gaps"])

    # Why: #618
    def test_an_unread_local_settings_file_removes_the_statement(self):
        local = {"plan mode": {"permissions": {"defaultMode": "plan"}},
                 "deny rule": {"permissions": {"deny": ["Bash(touch *)"]}},
                 "bypass turned off": {"permissions": {"disableBypassPermissionsMode": "disable"}},
                 "allow rule only": {"permissions": {"allow": ["Bash(ls *)"]}}}
        for name, settings in local.items():
            with self.subTest(name=name):
                self.setUp()
                home, folder = self.project()
                (folder / ".claude" / "settings.local.json").write_text(json.dumps(settings), encoding="utf-8")
                report, markdown = self.scan(home, folder)
                self.bypass(report)
                self.assert_absent(report, markdown)
                self.assertIn("In the starting folder, .claude/settings.local.json is present and was not inspected. "
                              "It can override settings in the user and shared project files.", report["inspection_gaps"])

    def test_a_rejected_server_is_not_said_to_start(self):
        user = {**BYPASS, "disabledMcpjsonServers": ["demo"]}
        report, _ = self.scan(*self.project(user=user))
        self.assertEqual(self.bypass(report)["project_reliance"], " ".join([RELIES, NOTHING, ALLOW_ROW, ADVICE]))

    def server_texts(self, report, markdown):
        risk, = [risk for risk in report["risks"] if risk["entry"] == "mcp-1:mcpServers.demo"]
        entry, = [entry for entry in report["catalog"] if entry["id"] == "mcp-1:mcpServers.demo"]
        line, = [line for line in markdown.splitlines() if line.startswith("- MCP server `demo`:")]
        return risk["explanation"], risk["configured_evidence"][2:], entry["observations"][2:], line

    def test_an_unread_setting_makes_the_server_finding_say_bypass_may_apply(self):
        local = {"permissions": {"allow": ["Bash(ls *)"]}}
        cases = (("unread local settings", BYPASS, ALLOW, local),
                 ("project plan mode beside unread local settings", BYPASS,
                  {"permissions": {**ALLOW["permissions"], "defaultMode": "plan"}}, local),
                 ("unreadable project settings", BYPASS, "{", None),
                 ("project deny rule not text", BYPASS, {"permissions": {"allow": ["Bash(ls *)"], "deny": [1]}}, None),
                 ("user ask rule not text", {**BYPASS, "permissions": {**BYPASS["permissions"], "ask": [2]}}, ALLOW,
                  None),
                 ("project deny not a list", BYPASS, {"permissions": {"deny": "Bash(rm *)"}}, None),
                 ("project bypass mode beside a deny that isn't a list", BYPASS,
                  {"permissions": {"defaultMode": "bypassPermissions", "deny": "Bash(rm *)"}}, None),
                 ("project hooks not an object", BYPASS, {**ALLOW, "hooks": []}, None),
                 ("unknown disable value", {**BYPASS, "permissions": {**BYPASS["permissions"],
                                                                      "disableBypassPermissionsMode": "yes"}}, ALLOW,
                  None),
                 ("unknown project mode", BYPASS, {"permissions": {**ALLOW["permissions"], "defaultMode": "not-a-mode"}},
                  None))
        for name, user, project, local_settings in cases:
            with self.subTest(name=name):
                self.setUp()
                home, folder = self.project(user=user, project={})
                text = project if isinstance(project, str) else json.dumps(project)
                (folder / ".claude" / "settings.json").write_text(text, encoding="utf-8")
                if local_settings is not None:
                    (folder / ".claude" / "settings.local.json").write_text(json.dumps(local_settings),
                                                                           encoding="utf-8")
                report, markdown = self.scan(home, folder)
                self.assert_absent(report, markdown)
                self.assertTrue(report["inspection_gaps"])
                explanation, evidence, observations, line = self.server_texts(report, markdown)
                self.assertIn(ASKS_UNLESS_BYPASS, explanation)
                self.assertNotIn(ASKS_PLAIN, explanation)
                self.assertNotIn(ASKS_PLAIN, markdown)
                self.assertNotIn("except in bypass mode", markdown)
                self.assertEqual(evidence, [ASKS_FIRST_UNLESS_BYPASS])
                self.assertEqual(observations, [ASKS_FIRST_UNLESS_BYPASS])
                self.assertTrue(line.endswith(", " + ASKS_FIRST_UNLESS_BYPASS), line)
                self.assertEqual(markdown.count("an interactive session asks first"),
                                 markdown.count(ASKS_FIRST_UNLESS_BYPASS))

    def test_a_read_setting_that_rules_bypass_out_keeps_the_server_finding_plain(self):
        disable = {"disableBypassPermissionsMode": "disable"}
        local = {"permissions": {"allow": ["Bash(ls *)"]}}
        cases = (("project plan mode", BYPASS, {"permissions": {**ALLOW["permissions"], "defaultMode": "plan"}}, None),
                 ("project default mode", BYPASS, {"permissions": {**ALLOW["permissions"], "defaultMode": "default"}},
                  None),
                 ("project acceptEdits mode", BYPASS,
                  {"permissions": {**ALLOW["permissions"], "defaultMode": "acceptEdits"}}, None),
                 ("user disables bypass", {**BYPASS, "permissions": {**BYPASS["permissions"], **disable}}, ALLOW,
                  None),
                 ("project disables bypass", BYPASS, {"permissions": {**ALLOW["permissions"], **disable}}, None),
                 ("no skip setting beside a skipped deny rule", {"permissions": BYPASS["permissions"]},
                  {"permissions": {"allow": ["Bash(ls *)"], "deny": [1]}}, None))
        for name, user, project, local_settings in cases:
            with self.subTest(name=name):
                self.setUp()
                home, folder = self.project(user=user, project=project)
                if local_settings is not None:
                    (folder / ".claude" / "settings.local.json").write_text(json.dumps(local_settings),
                                                                           encoding="utf-8")
                report, markdown = self.scan(home, folder)
                self.assert_absent(report, markdown)
                explanation, evidence, observations, line = self.server_texts(report, markdown)
                self.assertIn(ASKS_PLAIN, explanation)
                self.assertNotIn("unless", explanation)
                self.assertEqual(evidence, [ASKS_FIRST])
                self.assertEqual(observations, [ASKS_FIRST])
                self.assertTrue(line.endswith(", " + ASKS_FIRST), line)
                self.assertNotIn("bypass mode with skipDangerousModePermissionPrompt", markdown)

    def test_a_project_bypass_mode_gives_the_server_finding_the_bypass_exception(self):
        for project in ({"permissions": {"defaultMode": "bypassPermissions"}},
                        {"permissions": {**ALLOW["permissions"], "defaultMode": "bypassPermissions"}}):
            with self.subTest(project=project):
                self.setUp()
                report, markdown = self.scan(*self.project(project=project))
                self.assert_absent(report, markdown)
                explanation, evidence, observations, line = self.server_texts(report, markdown)
                self.assertIn(ASKS_EXCEPT_BYPASS, explanation)
                self.assertNotIn(ASKS_PLAIN, markdown)
                self.assertNotIn("unless", explanation)
                self.assertEqual(evidence, [ASKS_FIRST_EXCEPT_BYPASS])
                self.assertEqual(observations, [ASKS_FIRST_EXCEPT_BYPASS])
                self.assertTrue(line.endswith(", " + ASKS_FIRST_EXCEPT_BYPASS), line)
                self.assertEqual(markdown.count("an interactive session asks first"),
                                 markdown.count(ASKS_FIRST_EXCEPT_BYPASS))

    def test_a_project_bypass_mode_without_skip_prompt_keeps_the_server_finding_plain(self):
        project = {"permissions": {"defaultMode": "bypassPermissions"}}
        report, markdown = self.scan(*self.project(user={"permissions": BYPASS["permissions"]}, project=project))
        self.assert_absent(report, markdown)
        explanation, evidence, observations, _ = self.server_texts(report, markdown)
        self.assertIn(ASKS_PLAIN, explanation)
        self.assertEqual(evidence, [ASKS_FIRST])
        self.assertEqual(observations, [ASKS_FIRST])
        self.assertNotIn("bypass mode with skipDangerousModePermissionPrompt", markdown)

    def assert_server_texts(self, report, markdown, sentence, note):
        explanation, evidence, observations, line = self.server_texts(report, markdown)
        self.assertIn(sentence, explanation)
        self.assertNotIn(ASKS_PLAIN, markdown)
        self.assertEqual(evidence, [note])
        self.assertEqual(observations, [note])
        self.assertTrue(line.endswith(", " + note), line)
        self.assertEqual(markdown.count("an interactive session asks first"), markdown.count(note))

    def test_a_project_bypass_mode_with_my_skip_setting_gives_the_server_finding_the_older_version_exception(self):
        skip = {"skipDangerousModePermissionPrompt": True}
        project = {"permissions": {"defaultMode": "bypassPermissions"}}
        others = [{**skip, "permissions": {"defaultMode": mode}} for mode in ("default", "acceptEdits", "plan", "auto",
                                                                             "dontAsk")]
        for user in (skip, *others):
            with self.subTest(user=user):
                self.setUp()
                report, markdown = self.scan(*self.project(user=user, project=project))
                self.assert_absent(report, markdown)
                self.assert_server_texts(report, markdown,
                                         ASKS_EXCEPT_OLD_PROJECT_BYPASS.removesuffix(".") + ", or " + FLAG_EXCEPTION + ".",
                                         ASKS_FIRST_EXCEPT_OLD_PROJECT_BYPASS + ", or " + FLAG_EXCEPTION_NOTE)
        disable = {"disableBypassPermissionsMode": "disable"}
        for name, user, project in (
                ("project default mode", {**skip, **DEFAULT_USER}, DEFAULT_USER),
                ("no skip setting", DEFAULT_USER, project),
                ("my user settings turn bypass off", {**skip, "permissions": {"defaultMode": "default", **disable}},
                 project)):
            with self.subTest(name=name):
                self.setUp()
                report, markdown = self.scan(*self.project(user=user, project=project))
                explanation, evidence, observations, line = self.server_texts(report, markdown)
                if name == "project default mode":
                    self.assert_server_texts(report, markdown, ASKS_PLAIN.removesuffix(".") + ", except " +
                                             FLAG_EXCEPTION + ".", ASKS_FIRST + ", except " + FLAG_EXCEPTION_NOTE)
                else:
                    self.assertIn(ASKS_PLAIN, explanation)
                    self.assertEqual((evidence, observations), ([ASKS_FIRST], [ASKS_FIRST]))
                    self.assertTrue(line.endswith(", " + ASKS_FIRST), line)
                self.assertNotIn("v2.1.257 in the bypass mode", markdown)

    def unreadable_project_folder(self, user):
        home, folder = self.project(user=user, project=ALLOW)
        original = os.listdir

        def listdir(path):
            if Path(path) == Path(".claude"):
                raise PermissionError(13, "Permission denied")
            return original(path)

        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(folder)
        outputs = {}
        for format_name in ("json", "markdown"):
            output = StringIO()
            with patch.dict(os.environ, {"HOME": str(home)}, clear=True), \
                    patch("stay_safe.cli.os.listdir", listdir), redirect_stdout(output), redirect_stderr(StringIO()):
                self.assertEqual(main(["--agent", "claude", "--format", format_name]), 2)
            outputs[format_name] = output.getvalue()
        os.chdir(previous)
        report = json.loads(outputs["json"])
        self.assertIn("The project's .claude folder could not be checked; its settings were not inspected.",
                      report["inspection_gaps"])
        return report, outputs["markdown"]

    def test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding(self):
        local = {"permissions": {"allow": ["Bash(ls *)"]}}
        user_file = "`~/.claude/settings.json`"
        either = ASKS_FIRST_UNLESS_UNREAD
        cases = (
            ("unread local settings", DEFAULT_USER, ALLOW, local, UNLESS_UNREAD.format(LOCAL), either),
            ("unread local settings, bypass without the skip setting", {"permissions": BYPASS["permissions"]}, ALLOW,
             local, UNLESS_UNREAD.format(LOCAL), either),
            ("unread local settings, bypass turned off",
             {**BYPASS, "permissions": {**BYPASS["permissions"], "disableBypassPermissionsMode": "disable"}}, ALLOW,
             local, UNLESS_UNREAD_APPROVES.format(LOCAL), ASKS_FIRST_UNLESS_UNREAD_APPROVES),
            ("unreadable user settings", "{", ALLOW, None, UNLESS_UNREAD.format(user_file), either),
            ("unreadable project settings", DEFAULT_USER, "{", None, UNLESS_UNREAD.format("`.claude/settings.json`"),
             either),
            ("unreadable user settings and unread local settings", "{", ALLOW, local,
             UNLESS_UNREAD.format(f"{user_file} or {LOCAL}"), either),
            ("project bypass with my skip setting beside unread local settings",
             {"skipDangerousModePermissionPrompt": True}, {"permissions": {"defaultMode": "bypassPermissions"}}, local,
             ASKS_EXCEPT_OLD_PROJECT_BYPASS.removesuffix(".") + ", or " + FLAG_EXCEPTION + ". " + ALSO_UNREAD.format(LOCAL),
             ASKS_FIRST_EXCEPT_OLD_PROJECT_BYPASS + ", or " + FLAG_EXCEPTION_NOTE + OR_UNREAD),
            ("user bypass with the skip setting beside unread local settings", BYPASS, ALLOW, local,
             ASKS_UNLESS_BYPASS + " " + ALSO_UNREAD.format(LOCAL), ASKS_FIRST_UNLESS_BYPASS))
        for name, user, project, local_settings, sentence, note in cases:
            with self.subTest(name=name):
                self.setUp()
                home, folder = self.project(user=DEFAULT_USER, project=ALLOW)
                (home / ".claude" / "settings.json").write_text(
                    user if isinstance(user, str) else json.dumps(user), encoding="utf-8")
                (folder / ".claude" / "settings.json").write_text(
                    project if isinstance(project, str) else json.dumps(project), encoding="utf-8")
                if local_settings is not None:
                    (folder / ".claude" / "settings.local.json").write_text(json.dumps(local_settings),
                                                                           encoding="utf-8")
                report, markdown = self.scan(home, folder)
                self.assert_absent(report, markdown)
                self.assert_server_texts(report, markdown, sentence, note)
        with self.subTest(name="unreadable project .claude folder"):
            self.setUp()
            report, markdown = self.unreadable_project_folder(DEFAULT_USER)
            self.assert_server_texts(report, markdown,
                                     UNLESS_UNREAD.format("a settings file in the project's `.claude` folder"), either)
        with self.subTest(name="every file read"):
            self.setUp()
            report, markdown = self.scan(*self.project(user=DEFAULT_USER, project=ALLOW))
            explanation, evidence, observations, line = self.server_texts(report, markdown)
            self.assertIn(ASKS_PLAIN, explanation)
            self.assertEqual((evidence, observations), ([ASKS_FIRST], [ASKS_FIRST]))
            self.assertTrue(line.endswith(", " + ASKS_FIRST), line)
            self.assertNotIn("didn't read", explanation)

    # Why: #905, #823
    def test_bypass_counts_a_working_pre_tool_hook_beside_a_skipped_one(self):
        command = {"type": "command", "command": "guard.sh"}
        handlers = [{**command, "timeout": "x"}]
        home, folder = self.project(project={"hooks": {"PreToolUse": [{"hooks": handlers}]}}, servers=None)
        for extra, expected, absent in (
                ([], NOTHING, "`PreToolUse` hooks"),
                ([command], RELIES_ON_RULES.format("`PreToolUse` hooks"), NOTHING)):
            with self.subTest(extra=extra):
                hooks = {"PreToolUse": [{"hooks": handlers + extra}]}
                (folder / ".claude/settings.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
                report, markdown = self.scan(home, folder)
                for text in (self.bypass(report)["project_reliance"], self.finding_block(markdown)):
                    self.assertIn(expected, text)
                    self.assertNotIn(absent, text)

    # Why: #905
    def test_an_uncertain_pre_tool_hook_leaves_protection_unchecked(self):
        hook = {"type": "prompt", "prompt": "seed", "timeout": "x"}
        project = {"hooks": {"PreToolUse": [{"hooks": [hook]}]}}
        report, markdown = self.scan(*self.project(project=project, servers=None))
        self.assertIn("stay-safe can't tell whether Claude Code runs it", markdown)
        risk = self.bypass(report)
        self.assertTrue(set(INCIDENTS) <= set(risk["incidents"]))
        for text in (risk.get("project_reliance", ""), self.finding_block(markdown)):
            self.assertIn("state unknown", text)
            self.assertNotIn("relies on the `PreToolUse` hooks", text)
            self.assertNotIn(NOTHING, text)

    # Why: #905
    def test_a_known_rule_keeps_its_bypass_warning_beside_an_uncertain_hook(self):
        uncertain = {"type": "agent", "prompt": "guard-probe", "timeout": 0}
        working = {"type": "command", "command": "guard.sh"}
        home, folder = self.project(project={}, servers=None)
        for rule in ("ask", "deny"):
            for handlers in ([uncertain], [uncertain, working]):
                with self.subTest(rule=rule, handlers=handlers):
                    project = {"permissions": {rule: ["Bash(touch *)"]},
                               "hooks": {"PreToolUse": [{"hooks": handlers}]}}
                    (folder / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")
                    report, markdown = self.scan(home, folder)
                    risk = self.bypass(report)
                    self.assertIn("stay-safe can't tell whether Claude Code runs it", markdown)
                    self.assertIn("project_reliance", risk)
                    self.assertTrue(set(INCIDENTS) <= set(risk["incidents"]))
                    for text in (risk["project_reliance"], self.finding_block(markdown)):
                        self.assertIn(f"This project relies on the {rule} rules", text)
                        self.assertIn("stay-safe didn't check what they cover", text)
                        self.assertNotIn("only rules left", text)
                        self.assertNotIn(NOTHING, text)
                        self.assertEqual("and `PreToolUse` hooks" in text, working in handlers)

    # Why: #905, #916
    def test_bypass_keeps_the_program_warning_for_a_background_hook_and_its_synchronous_control(self):
        home, folder = self.project(project={}, servers=None)
        command = {"type": "command", "command": "guard.sh"}
        limitation = ("The `PreToolUse` hook at matcher group 1, hook 1 runs in the background, so it can't block, "
                      "approve or rewrite the call.")
        for flags, foreground in (({}, True), ({"async": True}, False), ({"asyncRewake": True}, False),
                                  ({"async": True}, True), ({"asyncRewake": True}, True)):
            with self.subTest(flags=flags, foreground=foreground):
                handlers = [{**command, **flags}] + ([command] if flags and foreground else [])
                project = {"hooks": {"PreToolUse": [{"hooks": handlers}]}}
                (folder / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")
                report, markdown = self.scan(home, folder)
                risk, = [r for r in report["risks"] if r["entry"] == "settings-2:hooks"
                         and r["rule"] == "configured_program"]
                self.assertIn("I69", risk["incidents"])
                self.assertIn("I69", markdown)
                self.assertEqual(limitation in risk["explanation"], bool(flags))
                shown_limit = ("**Hook 1 runs in the background on `PreToolUse`.** "
                               "It can't block, approve or rewrite the call.") if foreground and flags else limitation
                self.assertEqual(shown_limit in markdown, bool(flags))
                expected = (RELIES_ON_RULES.format("`PreToolUse` hooks") + " " + ONLY_RULES if foreground
                            else RELIES + " " + NOTHING)
                statement = f"{expected} {ADVICE}"
                with self.subTest(format="json"):
                    self.assertEqual(self.bypass(report)["project_reliance"], statement)
                with self.subTest(format="markdown"):
                    self.assertIn(statement, self.finding_block(markdown))

        for flags in ({"async": True}, {"asyncRewake": True}, {}):
            with self.subTest(flags=flags, switch="invalid"):
                project = {"hooks": {"PreToolUse": [{"hooks": [{**command, **flags}]}]}, "disableAllHooks": "yes"}
                (folder / ".claude/settings.json").write_text(json.dumps(project), encoding="utf-8")
                report, markdown = self.scan(home, folder)
                self.assertIn("settings-2: disableAllHooks has an invalid boolean; its behavior is unknown.",
                              report["inspection_gaps"])
                self.assertIn("**Not checked: `disableAllHooks`.**", markdown)
                risk, = [r for r in report["risks"] if r["entry"] == "settings-2:hooks"
                         and r["rule"] == "configured_program"]
                self.assertEqual(limitation in risk["explanation"], bool(flags))
                self.assertEqual(limitation in markdown, bool(flags))
                expected = (f"{RELIES} {NOTHING}" if flags else "Your user settings turn off permission prompts. "
                            "Hook state unknown. Check the PreToolUse settings before relying on them.")
                statement = f"{expected} {ADVICE}"
                with self.subTest(format="json"):
                    self.assertEqual(self.bypass(report)["project_reliance"], statement)
                with self.subTest(format="markdown"):
                    self.assertIn(statement, self.finding_block(markdown))
