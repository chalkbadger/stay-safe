from html import unescape
import json
import os
import re
import subprocess
import sys
from unittest.mock import patch

from stay_safe import claude, claude_decisions, claude_report
from stay_safe.report import inspect, render
from stay_safe.short_report import short_lines
from tests.support import ConfigCase, agent_home, fixture_pythonpath, hang_guard


YOU = "You decide."
AI = "Another AI decides."
PROGRAM = "A program decides."
APPROVED = "Already approved."
BLOCKED = "Blocked."
UNKNOWN = "We couldn't determine who decides."
ANSWERS = (YOU, AI, PROGRAM, APPROVED, BLOCKED, UNKNOWN)
CLAUDE_SOURCES = ("harnesses/claude-code.md: Saved shell prompts (deny, ask, then allow), Hooks on PreToolUse and "
                  "PermissionRequest (deny and ask rules still apply), Background command hooks, permissions.defaultMode")
CODEX_SOURCES = ("harnesses/codex.md: apps.*.approvals_reviewer and apps.*.tools.*.approvals_reviewer rows; "
                 "codex-rs/core/src/connectors.rs mcp_approvals_reviewer_from_layers at the pinned revision")
APP = """approval_policy = "on-request"
sandbox_mode = "read-only"
shell_environment_policy = { inherit = "none" }
[apps._default]
enabled = false
[apps.calendar]
enabled = true
default_tools_enabled = false
[apps.calendar.tools.lookup]
enabled = true
"""


def settings(allow=(), ask=(), deny=(), mode="default", hooks=None):
    data = {"permissions": {"defaultMode": mode, "allow": list(allow), "ask": list(ask), "deny": list(deny)}}
    if hooks:
        data["hooks"] = hooks
    return json.dumps(data)


def hook(event, matcher="Bash", kind="command", **fields):
    handler = {"type": kind, **fields}
    if kind == "command":
        handler.setdefault("command", "/opt/fictional/guard")
    elif kind == "mcp_tool":
        handler.update(server="fictional", tool="check")
    return {event: [{"matcher": matcher, "hooks": [handler]}]}


def rows(screen):
    return {match[1].strip(): match[2] for match in re.finditer(r"^\d+\. (\S+(?: \S+)*?)  +(.*)$", screen, re.M)}


def answer_for(screen, title):
    lines = screen.splitlines()
    for index, line in enumerate(lines):
        if re.match(rf"\d+\. {re.escape(title)}(  |$)", line):
            following = lines[index + 1] if index + 1 < len(lines) else ""
            for text in (line, following.strip() if following.startswith("    ") else ""):
                if found := [answer for answer in ANSWERS if text.endswith(answer)]:
                    return found[0]
            shared = [line[line.index(": ") + 2:] for line in lines if re.match(r"1-\d: ", line)]
            return next((answer for answer in ANSWERS for text in shared if text.startswith(answer)), APPROVED)
        if not re.match(r"\d+\. ", line) and title in line.partition("  ")[0].split(", "):
            text = line.partition("  ")[2] or (lines[index + 1].strip() if index + 1 < len(lines) else "")
            return next((answer for answer in ANSWERS if text.startswith(answer)), None)
    return None


def allow_decision(report):
    return {risk.get("decision") for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")}


def exported(report, sarif=True):
    for name in ("plain", "markdown", "html", "json"):
        yield name, unescape(render(report, name))
    if sarif:
        run = json.loads(render(report, "sarif"))["runs"][0]
        notes = run["invocations"][0]["toolExecutionNotifications"]
        yield "sarif", " ".join([*(item["message"]["text"] for item in (*run["results"], *notes)),
                                 *(" ".join(filter(None, (result["properties"].get("decision"),
                                                          result["properties"].get("decisionCheck"))))
                                   for result in run["results"])])


class WhoDecides(ConfigCase):
    def claude(self, text, name="settings.json"):
        return claude_report.inspect([self.config(text, name)])

    def screen(self, report):
        return "\n".join(short_lines([(report, {})])[0])

    def decisions(self, report):
        return {risk["entry"]: risk.get("decision") for risk in report["risks"]}

    # Why: #1905
    def test_each_claude_action_shows_who_decides_beside_its_cause(self):
        for config, title, answer, cause in (
            (settings(["Bash(rm -rf *)"]), "Delete files", APPROVED, "the file approves rm -rf"),
            (settings(["Bash(rm:*)"]), "Delete files", APPROVED, "the file approves every rm command"),
            (settings(["Bash"]), "Run any code", APPROVED, "the file approves all shell commands"),
            (settings(["mcp__fictional"]), "Use every tool on a server", APPROVED, "the file approves it through MCP"),
            (settings(["mcp__fictional__lookup"]), "Use a server tool", APPROVED, "the file approves it through MCP"),
            (settings(mode="bypassPermissions"), "Run any command", APPROVED, "the file sets bypass mode"),
            (settings(mode="auto"), "Delete files", AI, "auto mode can approve it"),
            (settings(mode="auto"), "Share code", AI, "auto mode can approve it"),
        ):
            with self.subTest(config=config, title=title):
                report = self.claude(config)
                screen = self.screen(report)
                found = rows(screen)
                self.assertIn(title, found, screen)
                self.assertEqual(answer_for(screen, title), answer, CLAUDE_SOURCES + "\n" + screen)
                self.assertTrue(found[title].startswith(cause), screen)
                self.assertLessEqual(max(map(len, screen.splitlines())), 80)
                self.assertIn(answer, self.decisions(report).values())
                self.assertNotIn(PROGRAM, screen)

    # Why: #1905
    def test_a_covering_deny_blocks_and_an_ask_leaves_the_prompt_to_me_outside_the_count(self):
        for config, answer, approved in (
            (settings(["Bash(rm -rf *)"], deny=["Bash(rm *)"]), BLOCKED, True),
            (settings(["Bash(rm -rf *)"], ask=["Bash(rm *)"]), YOU, True),
            (settings(["Bash(rm -rf *)"], ask=["Bash(rm *)"], deny=["Bash(rm *)"]), BLOCKED, True),
            (settings(ask=["Bash(rm *)"]), YOU, False),
            (settings(deny=["Bash(rm *)"]), BLOCKED, False),
            (settings(ask=["Bash(rm *)"], mode="auto"), YOU, False),
        ):
            with self.subTest(config=config):
                report = self.claude(config)
                screen = self.screen(report)
                self.assertNotIn("Delete files", rows(screen), screen)
                self.assertNotIn(answer, screen)
                if not approved:
                    continue
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)
                if answer == YOU:
                    self.assertNotIn(BLOCKED, screen)
                texts = dict(exported(report))
                for name, text in texts.items():
                    self.assertIn(answer, text, name)

    # Why: #1905
    def test_hooks_before_a_tool_call_leave_the_answer_open_and_observers_change_nothing(self):
        allow = ["Bash(rm -rf *)"]
        for hooks, answer in (
            (hook("PreToolUse"), UNKNOWN),
            (hook("PreToolUse", ""), UNKNOWN),
            (hook("PermissionRequest"), UNKNOWN),
            (hook("PreToolUse", kind="mcp_tool"), UNKNOWN),
            (hook("PreToolUse", kind="prompt", prompt="Check the call."), UNKNOWN),
            (hook("PreToolUse", "^Ba"), UNKNOWN),
            (hook("PostToolUse"), APPROVED),
            (hook("PreToolUse", **{"async": True}), APPROVED),
            (hook("PreToolUse", "Edit|Write"), APPROVED),
        ):
            with self.subTest(hooks=hooks):
                report = self.claude(settings(allow, hooks=hooks))
                screen = self.screen(report)
                self.assertEqual(answer_for(screen, "Delete files"), answer, CLAUDE_SOURCES + "\n" + screen)
                self.assertNotIn(PROGRAM, screen)
                event = next(iter(hooks))
                if answer == UNKNOWN:
                    self.assertIn(f"Check {event} group 1, hook 1.", screen)
                for name, text in exported(report):
                    self.assertNotIn(PROGRAM, text, name)
                    if answer == UNKNOWN:
                        self.assertIn(f"{event}: matcher group 1, hook 1", text, name)
                        self.assertIn(UNKNOWN, text, name)
        for hooks in (hook("PreToolUse"), hook("PermissionRequest")):
            with self.subTest(deny=hooks):
                report = self.claude(settings(allow, deny=["Bash(rm *)"], hooks=hooks))
                self.assertEqual(allow_decision(report), {BLOCKED}, CLAUDE_SOURCES)
            with self.subTest(ask=hooks):
                report = self.claude(settings(allow, ask=["Bash(rm *)"], hooks=hooks))
                self.assertEqual(allow_decision(report), {UNKNOWN}, CLAUDE_SOURCES)
                self.assertNotIn(YOU, json.dumps(json.loads(render(report, "json"))["risks"]))

    # Why: #1905
    def test_hooks_matched_to_agent_or_mcp_tools_leave_those_actions_open(self):
        report = self.claude(settings(["Bash(rm -rf *)"], hooks=hook("PreToolUse", "Agent")))
        self.assertEqual(claude_decisions.settle(APPROVED, ["Agent"], report["_deciding"]["settings-1"]),
                         (UNKNOWN, ("PreToolUse: matcher group 1, hook 1 in `<settings-1>`", "PreToolUse group 1, hook 1")))
        self.assertEqual(claude_decisions.settle(APPROVED, ["Bash"], report["_deciding"]["settings-1"]), (APPROVED, None))
        for matcher, answer in (("mcp__fictional__lookup", UNKNOWN), ("mcp__.*", UNKNOWN), ("", UNKNOWN),
                                ("mcp__other__lookup", APPROVED), ("mcp__fictional", APPROVED), ("Bash", APPROVED)):
            with self.subTest(matcher=matcher):
                report = self.claude(settings(["mcp__fictional__lookup"], hooks=hook("PreToolUse", matcher)))
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)

    # Why: #1905
    def test_only_a_deny_or_ask_covering_the_whole_approval_changes_its_answer(self):
        allow = ["Bash(npm install *)"]
        for deny, ask, answer in ((["Bash(npm install)"], [], APPROVED), (["Bash(npm install *)"], [], BLOCKED),
                                  (["Bash(npm *)"], [], BLOCKED), ([], ["Bash(npm install)"], APPROVED),
                                  ([], ["Bash(npm *)"], YOU), ([], ["Bash(npm:*)"], YOU)):
            with self.subTest(deny=deny, ask=ask):
                self.assertEqual(allow_decision(self.claude(settings(allow, ask, deny))), {answer}, CLAUDE_SOURCES)
        for deny, answer in ((["Bash(npm*covered)"], APPROVED), (["Bash(npm *)"], BLOCKED)):
            with self.subTest(wildcard=deny):
                report = self.claude(settings(["Bash(npm install covered *)"], deny=deny))
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)

    # Why: #1905
    def test_unread_enabled_plugin_hooks_leave_the_answer_open_unless_a_deny_covers_it(self):
        allow = ["Bash(npm install *)"]
        for enabled, deny, answer in ((True, [], UNKNOWN), (False, [], APPROVED), (True, ["Bash(npm *)"], BLOCKED)):
            with self.subTest(enabled=enabled, deny=deny):
                data = json.loads(settings(allow, deny=deny))
                data["enabledPlugins"] = {"sample@fictional": enabled}
                report = self.claude(json.dumps(data))
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)
                public, = [risk for risk in json.loads(render(report, "json"))["risks"]
                           if risk["entry"] == "settings-1:permissions.allow.1"]
                self.assertEqual("enabled plugin hooks" in public.get("decision_check", ""), answer == UNKNOWN)

    # Why: #1905
    def test_classify_all_shell_in_auto_mode_hands_saved_shell_approvals_to_the_classifier(self):
        for mode, classify, answer in (("auto", True, AI), ("auto", False, APPROVED), ("default", True, APPROVED)):
            with self.subTest(mode=mode, classify=classify):
                data = json.loads(settings(["Bash(rm -rf *)"], mode=mode))
                data["autoMode"] = {"classifyAllShell": classify}
                self.assertEqual(allow_decision(self.claude(json.dumps(data))), {answer}, CLAUDE_SOURCES)

    # Why: #1905
    def test_messages_from_other_sessions_keep_their_route_and_follow_the_classifier(self):
        push = {"permissions": {"defaultMode": "auto", "allow": ["Bash(git push:*)"]}}
        for extra, answer in (({}, APPROVED), ({"autoMode": {"classifyAllShell": True}}, AI),
                              ({"autoMode": {"classifyAllShell": True}, "crossSessionInbound": "refuse"}, None)):
            with self.subTest(extra=extra):
                report = self.claude(json.dumps({**push, **extra}))
                peers = [risk for risk in report["risks"] if risk["rule"] == "auto_mode_peer_messages"]
                self.assertEqual([risk.get("decision") for risk in peers], [answer] if answer else [], CLAUDE_SOURCES)
                for risk in peers:
                    self.assertEqual("that the classifier checks" in risk["title"], answer == AI, risk["title"])
                    self.assertEqual("without classifier checks" in risk["title"], answer == APPROVED, risk["title"])

    # Why: #1905
    def test_a_managed_hook_before_a_tool_call_leaves_the_answer_open_like_a_user_hook(self):
        system = self.root / "system"
        system.mkdir()
        managed = hook("PreToolUse", "Bash|Agent")
        for in_managed, answer in ((True, UNKNOWN), (False, UNKNOWN), (None, APPROVED)):
            with self.subTest(in_managed=in_managed):
                user = self.config(settings(["Bash(npm test *)"], hooks=managed if in_managed is False else None), "user.json")
                documents = [claude.ManagedDocument("file", system / "managed-settings.json", {"hooks": managed})] if in_managed else []
                with patch.object(claude, "windows_managed_paths", return_value=None), \
                        patch.object(claude, "MANAGED_SETTINGS_DIRS", {sys.platform: system}), \
                        patch.object(claude, "read_managed_documents", return_value=documents):
                    report = claude_report.inspect([user], discovered=True, scopes=["user"])
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)
                if in_managed:
                    risk, = [risk for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")]
                    self.assertIn("managed", risk["_who_check"][0])

    # Why: #1905
    def test_an_unreadable_managed_settings_file_leaves_the_answer_open_unless_a_deny_covers_it(self):
        system = self.root / "system"
        system.mkdir()
        for kind, readable, deny, answer in (("file", False, [], UNKNOWN), ("file", True, [], APPROVED),
                                             ("file", False, ["Bash(npm *)"], BLOCKED), ("plist", False, [], UNKNOWN),
                                             ("plist", True, [], APPROVED), ("plist", False, ["Bash(npm *)"], BLOCKED),
                                             ("HKLM", False, [], UNKNOWN), ("HKLM", True, [], APPROVED),
                                             ("drop-ins", False, [], UNKNOWN)):
            with self.subTest(kind=kind, readable=readable, deny=deny):
                user = self.config(settings(["Bash(npm test *)"], deny=deny), "user.json")
                path = system / {"file": "managed-settings.json", "plist": "com.anthropic.claudecode.plist",
                                 "HKLM": "Settings", "drop-ins": "managed-settings.d/10-fictional.json"}[kind]
                document = (claude.ManagedDocument(kind, path, {}) if readable else
                            claude.ManagedDocument(kind, path, None, "Could not read the policy."))
                with patch.object(claude, "windows_managed_paths", return_value=None), \
                        patch.object(claude, "MANAGED_SETTINGS_DIRS", {sys.platform: system}), \
                        patch.object(claude, "read_managed_documents", return_value=[document]):
                    report = claude_report.inspect([user], discovered=True, scopes=["user"])
                self.assertEqual(allow_decision(report), {answer}, CLAUDE_SOURCES)
                risk, = [risk for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")]
                self.assertEqual("managed settings" in risk.get("_who_check", ("",))[0], answer == UNKNOWN)

    # Why: #1905
    def test_closing_one_route_at_a_time_leaves_the_other_answer_visible(self):
        push, merge = "Bash(git push *)", "Bash(gh pr merge *)"
        for allow, ask, hooks, expected in (
            ([push], [], None, {"Publish code": APPROVED}),
            ([merge], [], None, {"Merge code": APPROVED}),
            ([push, merge], [], None, {"Publish code": APPROVED, "Merge code": APPROVED}),
            ([push, merge], [push], None, {"Merge code": APPROVED, "Publish code": None}),
            ([push, merge], [merge], None, {"Publish code": APPROVED, "Merge code": None}),
            ([push, merge], [push, merge], None, {"Publish code": None, "Merge code": None}),
            ([push, merge], [push], hook("PermissionRequest"), {"Merge code": UNKNOWN, "Publish code": None}),
        ):
            with self.subTest(allow=allow, ask=ask, hooks=bool(hooks)):
                screen = self.screen(self.claude(settings(allow, ask, hooks=hooks)))
                for title, answer in expected.items():
                    self.assertEqual(answer_for(screen, title), answer, CLAUDE_SOURCES + "\n" + screen)
                if not set(expected.values()) & {APPROVED, UNKNOWN} or not set(allow) - set(ask):
                    self.assertNotIn("without asking you", screen)

    # Why: #1905
    def test_the_suggested_ask_edit_rescans_to_my_prompt_unless_a_hook_still_answers(self):
        for hooks, after in ((None, YOU), (hook("PermissionRequest"), UNKNOWN), (hook("PreToolUse"), UNKNOWN)):
            with self.subTest(hooks=bool(hooks)):
                path = self.config(settings(["Bash(rm -rf *)"], hooks=hooks), "copy.json")
                report = claude_report.inspect([path])
                lines, targets = short_lines([(report, {})])
                asks = next(iter(targets.values()), []) if targets else ["Bash(rm -rf *)"]
                for risk in report["risks"]:
                    if risk.get("decision") and hooks:
                        self.assertNotIn(YOU, risk.get("advice", ""))
                data = json.loads(path.read_text(encoding="utf-8"))
                data["permissions"]["ask"] = asks
                path.write_text(json.dumps(data), encoding="utf-8")
                rescanned = claude_report.inspect([path])
                screen = self.screen(rescanned)
                self.assertNotIn("Delete files", screen)
                self.assertLessEqual(allow_decision(rescanned), {after}, CLAUDE_SOURCES)
                self.assertNotIn(APPROVED, allow_decision(rescanned))
                self.assertNotIn(BLOCKED, json.dumps(json.loads(render(rescanned, "json"))["risks"]))

    # Why: #1905
    def test_selected_claude_files_keep_their_own_answers(self):
        first = self.config(settings(["Bash(rm -rf *)"]), "one.json")
        second = self.config(settings(deny=["Bash(rm *)"]), "two.json")
        third = self.config(settings(["Bash(rm -rf *)"], hooks=hook("PreToolUse")), "three.json")
        report = claude_report.inspect([first, second, third])
        decisions = self.decisions(report)
        self.assertEqual(decisions.get("settings-1:permissions.allow.1"), APPROVED, CLAUDE_SOURCES)
        self.assertEqual(decisions.get("settings-3:permissions.allow.1"), UNKNOWN)
        screen = self.screen(report)
        self.assertNotIn(BLOCKED, screen)
        self.assertIn("Check PreToolUse group 1, hook 1.", screen)

    def app(self, extra="", tool="", reviewer=None, mode="prompt"):
        top = "" if reviewer is None else f'approvals_reviewer = "{reviewer}"\n'
        text = top + APP + (f'approval_mode = "{mode}"\n' if mode else "") + tool + extra
        return inspect([self.config(text)])

    def app_decision(self, report):
        risk, = [risk for risk in report["risks"] if risk["entry"] == "config-1:apps.calendar.tools.lookup"
                 and risk["rule"] == "destructive_tools"]
        return risk.get("decision")

    # Why: #1905
    def test_codex_app_prompts_go_to_the_tool_then_app_then_default_then_top_level_reviewer(self):
        for reviewer, tool, extra, answer in (
            ("user", "", "", YOU),
            ("auto_review", "", "", AI),
            ("guardian_subagent", "", "", AI),
            ("auto_review", 'approvals_reviewer = "user"\n', "", YOU),
            ("user", 'approvals_reviewer = "auto_review"\n', "", AI),
            ("user", 'approvals_reviewer = "guardian_subagent"\n', "", AI),
        ):
            with self.subTest(reviewer=reviewer, tool=tool):
                report = self.app(extra, tool, reviewer)
                self.assertEqual(self.app_decision(report), answer, CODEX_SOURCES)
                screen = self.screen(report)
                self.assertIn(f"Use the lookup tool of your calendar app  {answer}", screen.splitlines(), screen)
                self.assertNotIn("lookup", " ".join(rows(screen)))
        for reviewer, scope, answer in (("auto_review", "app", YOU), ("user", "app", AI),
                                        ("auto_review", "default", YOU), ("user", "default", AI)):
            with self.subTest(reviewer=reviewer, scope=scope):
                other = "user" if reviewer == "auto_review" else "auto_review"
                text = f'approvals_reviewer = "{reviewer}"\n' + APP + 'approval_mode = "prompt"\n'
                table = "[apps.calendar]" if scope == "app" else "[apps._default]"
                text = text.replace(table, f'{table}\napprovals_reviewer = "{other}"', 1)
                report = inspect([self.config(text)])
                self.assertEqual(self.app_decision(report), answer, CODEX_SOURCES)
        with self.subTest("app over default"):
            text = APP.replace("[apps._default]", '[apps._default]\napprovals_reviewer = "auto_review"', 1).replace(
                "[apps.calendar]", '[apps.calendar]\napprovals_reviewer = "user"', 1)
            report = inspect([self.config(text + 'approval_mode = "prompt"\n')])
            self.assertEqual(self.app_decision(report), YOU, CODEX_SOURCES)
        with self.subTest("linked account"):
            text = APP.replace("[apps.calendar]", '[apps.calendar]\napprovals_reviewer = "user"', 1)
            report = inspect([self.config(text + 'approval_mode = "prompt"\n'
                                          '[apps.calendar.links.account]\napprovals_reviewer = "auto_review"\n')])
            self.assertEqual(self.app_decision(report), UNKNOWN, CODEX_SOURCES)
        for requirements in ({"approvals_reviewer": {"source": "/etc/codex/managed_config.toml",
                                                     "configured_value": "auto_review"}},
                             {"approval_policy": {"source": "/etc/codex/requirements.toml",
                                                  "configured_allowed": ["on-request"]}}):
            with self.subTest(requirements=requirements):
                report = inspect([self.config('approvals_reviewer = "user"\n' + APP + 'approval_mode = "prompt"\n')],
                                 system_requirements=requirements)
                self.assertEqual(self.app_decision(report), UNKNOWN, CODEX_SOURCES)

    # Why: #1905
    def test_enabled_app_tools_need_an_approval_setting_to_count_as_already_approved(self):
        for mode, answer in (("approve", APPROVED), ("prompt", YOU), (None, UNKNOWN)):
            with self.subTest(mode=mode):
                report = self.app(reviewer="user", mode=mode)
                self.assertEqual(self.app_decision(report), answer, CODEX_SOURCES)
                screen = self.screen(report)
                lookup = [line for line in screen.splitlines() if "lookup" in line]
                if answer == APPROVED:
                    self.assertEqual(answer_for(screen, "Codex can use the lookup tool of your calendar app without asking."),
                                     APPROVED, screen)
                    self.assertNotIn("Use the lookup tool", screen)
                else:
                    self.assertEqual(lookup, [f"Use the lookup tool of your calendar app  {answer}"], screen)
        with self.subTest("tool setting over app default"):
            text = APP.replace("[apps.calendar]", '[apps.calendar]\ndefault_tools_approval_mode = "approve"', 1)
            report = inspect([self.config('approvals_reviewer = "user"\n' + text + 'approval_mode = "prompt"\n')])
            self.assertEqual(self.app_decision(report), YOU, CODEX_SOURCES)
            report = inspect([self.config('approvals_reviewer = "user"\n' + text)])
            self.assertEqual(self.app_decision(report), APPROVED, CODEX_SOURCES)

    # Why: #1905
    def test_selected_codex_files_keep_their_own_app_answers(self):
        first = self.config('approvals_reviewer = "user"\n' + APP + 'approval_mode = "prompt"\n', "one.toml")
        second = self.config('approvals_reviewer = "auto_review"\n' + APP + 'approval_mode = "prompt"\n', "two.toml")
        report = inspect([first, second])
        answers = {risk["entry"]: risk.get("decision") for risk in report["risks"] if risk["rule"] == "destructive_tools"}
        self.assertEqual(answers, {"config-1:apps.calendar.tools.lookup": YOU,
                                   "config-2:apps.calendar.tools.lookup": AI}, CODEX_SOURCES)

    # Why: #1905
    def test_app_and_claude_answers_reach_every_export(self):
        for report, answer in ((self.app(reviewer="auto_review"), AI), (self.app(reviewer="user", mode="approve"), APPROVED),
                               (self.claude(settings(["Bash(rm -rf *)"], hooks=hook("PreToolUse"))), UNKNOWN),
                               (self.claude(settings(mode="auto")), AI)):
            with self.subTest(answer=answer, harness=report["harness"]):
                public = json.loads(render(report, "json"))
                self.assertIn(answer, [risk.get("decision") for risk in public["risks"]])
                for risk in public["risks"]:
                    self.assertIn(risk.get("decision", YOU), ANSWERS)
                results = json.loads(render(report, "sarif"))["runs"][0]["results"]
                self.assertIn(answer, [result["properties"].get("decision") for result in results])
                for name in ("plain", "markdown", "html"):
                    self.assertIn(f"Who decides: {answer}", re.sub(r"<[^>]+>|\*", "", unescape(render(report, name))), name)


class WhoDecidesScreen(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                              env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                   "PATH": str(self.home / ".local/bin") + os.pathsep + os.defpath,
                                   "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                              capture_output=True, text=True, timeout=hang_guard())

    # Why: #1905
    def test_a_skipped_local_settings_file_leaves_the_answer_open(self):
        (self.home / ".claude").mkdir(exist_ok=True)
        (self.home / ".claude/settings.json").write_text(settings(["Bash(rm -rf *)"]), encoding="utf-8")
        local = self.project / ".claude/settings.local.json"
        local.parent.mkdir()
        local.write_text(json.dumps({"hooks": hook("PreToolUse")}), encoding="utf-8")
        for args, check in (((), ".claude/settings.local.json"), (("--include-private",), "PreToolUse: matcher group 1, hook 1")):
            with self.subTest(args=args):
                report = json.loads(self.scan("--agent", "claude", "--format", "json", *args).stdout)
                risk, = [risk for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")]
                self.assertEqual(risk["decision"], UNKNOWN, CLAUDE_SOURCES)
                self.assertIn(check, risk["decision_check"])
        local.write_text("{}", encoding="utf-8")
        report = json.loads(self.scan("--agent", "claude", "--format", "json", "--include-private").stdout)
        risk, = [risk for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")]
        self.assertEqual(risk["decision"], APPROVED)

    # Why: #1905
    def test_an_enabled_plugin_that_is_not_installed_leaves_the_answer_open(self):
        for enabled, answer in ((True, UNKNOWN), (False, APPROVED)):
            with self.subTest(enabled=enabled):
                data = json.loads(settings(["Bash(npm install *)"]))
                data["enabledPlugins"] = {"sample@fictional": enabled}
                (self.home / ".claude").mkdir(exist_ok=True)
                (self.home / ".claude/settings.json").write_text(json.dumps(data), encoding="utf-8")
                report = json.loads(self.scan("--agent", "claude", "--format", "json").stdout)
                risk, = [risk for risk in report["risks"] if risk["entry"].endswith(":permissions.allow.1")]
                self.assertEqual(risk["decision"], answer, CLAUDE_SOURCES)
                self.assertEqual("enabled plugin hooks" in risk.get("decision_check", ""), answer == UNKNOWN)

    # Why: #1905
    def test_combined_screen_keeps_answers_beside_three_actions_and_overflow_in_24_by_80(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)", "Read(~/.ssh/**)"]
        agent_home(self.root, claude=settings(rules, hooks=hook("PostToolUse")),
                   codex='approvals_reviewer = "auto_review"\n' + APP + 'approval_mode = "prompt"\n')
        result = self.scan()
        text = result.stdout
        self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"], text)
        self.assertIn("more like these", text)
        found = rows(text)
        self.assertTrue(found and all(answer_for(text, title) == APPROVED for title in found), text)
        self.assertIn(f"Use the lookup tool of your calendar app  {AI}", text)
        self.assertNotIn(PROGRAM, text)
        lines = (text + result.stderr).splitlines()
        self.assertLessEqual(len(lines), 24, text)
        self.assertLessEqual(max(map(len, lines)), 80, text)
        full = self.scan("--full").stdout
        for answer in (APPROVED, AI):
            self.assertIn(answer, full)
