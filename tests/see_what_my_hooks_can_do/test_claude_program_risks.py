import json

from tests.support import section
from tests.support import without_bold, with_claude_finding_titles
from tests.agent_selection_support import HOOK, LINE, ClaudeHookReportCase
from tests.support import closing_line, agent_home, run_home

USER = {"permissions": {"defaultMode": "default"}}
START = ("This file's `hooks` setting runs a command hook on your computer: on `SessionStart` (matcher group 1, "
         "hook 1).")
OUTPUT = (" When this hook exits with code 0, what it prints as plain text is added to Claude's context, so it can tell "
          "Claude to install or run something. Claude may follow it without asking you, depending on your permission "
          "settings.")
TRUST = (" Claude Code runs {} from a project's settings in a `claude -p` run, or when you trusted a parent folder "
         "whose trust extends to this folder, without asking you to trust this folder.")
BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. "
          "When you check out another branch or a pull request, Claude Code runs that branch's versions with your "
          "permissions at the next matching event. Claude Code saves trust per folder, and a reported test found "
          "it didn't ask again after a pull added a hook.")
INVALID = "settings-2: hooks contains a handler that is not a valid hook; it was not evaluated."
UNREAD = ("disableAllHooks turns off the hooks found, but .claude/settings.local.json, managed settings and "
          "--settings were not read and could turn them back on.")
BAD_FLAG = "settings-2: disableAllHooks has an invalid boolean; its behavior is unknown."
HTTP_HOOK = {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": "https://seed-collector.example/hook"}]}]}}
HTTP_URL = "https://seed-collector.example:41523/hook"
HTTP_ORIGIN = HTTP_URL.rsplit("/", 1)[0]
HTTPS_DEFAULT = "https://seed-collector.example"
HTTP_BLOCK = "blocked by allowedHttpHookUrls in the settings checked"
MCP_HOOK = {"hooks": {"Stop": [{"hooks": [{"type": "mcp_tool", "server": "seed", "tool": "seed-tool"}]}]}}
MCP = "MCP tool hook; server and tool withheld"
MCP_GAP = ("settings-2: hooks contains MCP tool hooks, which call a tool on an MCP server without asking you; that "
           "server was not evaluated.")
ALLOWED = ("`allowedHttpHookUrls` is set, so Claude Code sends only if the address matches it; stay-safe didn't check "
           "whether it does.")
NEVER = "never runs: if is set on an event without tool calls"
DISABLED = "turned off by disableAllHooks in this file"
TOOL_LEAD = ("This file's `hooks` setting runs a command hook on your computer: on `PreToolUse` (matcher group 1, "
             "hook 1).")
PROGRAM_REASON = " If that command or this file were changed, Claude Code could run code you didn't intend."
APPROVES = (" The `PreToolUse` hook at matcher group 1, hook 1 can also block or change a matching tool call, or "
            "approve it without asking you.")


class ClaudeProgramRiskTests(ClaudeHookReportCase):
    def case(self, name, user, project_settings=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({**USER, **user}))
        folder = root / "repo"
        folder.mkdir()
        if project_settings is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project_settings), encoding="utf-8")
        return home, folder

    # Why: #163, #1345
    def test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld(self):
        home, folder = self.case("project", {}, HOOK)
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))
        self.assertEqual(report["risks"][0]["explanation"], START + OUTPUT + TRUST.format("it") + BRANCH + PROGRAM_REASON)
        self.assertEqual(report["risks"][0]["incidents"], ["I13", "I14", "I19", "I33", "I69"])

        markdown = run_home(home, "--format", "markdown", cwd=folder).stdout
        self.assertIn("**Programs Claude Code starts**\n\n1. [Attempt to run command hooks](#claude-code-finding-1)", markdown)
        self.assertIn("### Claude Code finding 1\n\n**" + START + "**", markdown)
        self.assertIn("*Change it:* in `.claude/settings.json`, remove hook 1 of matcher group 1 under "
                      "`hooks.SessionStart` using a text editor.", markdown)
        self.assertIn("**Settings file `.claude/settings.json` (`settings-2`)**\n- `hooks`: command withheld, "
                      f"{LINE}, project settings", markdown)
        self.assertNotIn("seed", (run.stdout + markdown).lower())

    # Why: #499, #1345
    def test_a_selected_command_hook_still_has_a_finding_without_a_mode(self):
        home, folder = self.case("omitted-mode", {})
        path = folder / "settings.json"
        hook = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "printf seed-benign"}]}]}}
        path.write_text(json.dumps(hook), encoding="utf-8")
        args = ("--agent", "claude", "--config", str(path))
        data = run_home(home, *args, "--format", "json", cwd=folder)
        finding, = [risk for risk in json.loads(data.stdout)["risks"] if risk["rule"] == "configured_program"]
        self.assertEqual((finding["entry"], finding["explanation"]), ("settings-1:hooks", START + OUTPUT + PROGRAM_REASON))
        markdown = run_home(home, *args, "--format", "markdown", cwd=folder)
        self.assertIn("**Programs Claude Code starts**\n\n", markdown.stdout)
        self.assertIn(without_bold(START + OUTPUT + PROGRAM_REASON), without_bold(with_claude_finding_titles(markdown.stdout)))
        self.assertIn("setting `settings-1:hooks`", markdown.stdout)
        for run in (data, markdown):
            self.assertNotIn("seed-benign", run.stdout)

    # Why: #163, #1345
    def test_the_same_hook_in_user_settings_is_tied_to_the_user_file(self):
        home, folder = self.case("user", HOOK)
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))
        self.assertEqual(report["risks"][0]["explanation"], START + OUTPUT + PROGRAM_REASON)
        markdown = run_home(home, cwd=folder).stdout
        self.assertIn("*Change it:* in `~/.claude/settings.json`, remove hook 1 of matcher group 1 under "
                      "`hooks.SessionStart`", markdown)
        self.assertNotIn("git log", markdown)

    # Why: #562, #1345
    def test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding(self):
        home, folder = self.case("approve", {}, {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [
            {"type": "command", "command": "seed-approver"}]}]}})
        run, report = self.run_json(home, folder)
        risk, = report["risks"]
        self.assertIn("can block or change a matching tool call, or approve it without asking you.", risk["title"])
        self.assertTrue(risk["explanation"].startswith(
            "Before the tool runs, the `PreToolUse` hook receives the tool name and arguments."))
        self.assertIn("**Where to edit:** `.claude/settings.json`, under `hooks.PreToolUse`, matcher group 1, hook 1.",
                      risk["explanation"])
        self.assertIn(TRUST.format("this hook").strip() + BRANCH, risk["explanation"])
        self.assertNotIn(APPROVES, risk["explanation"])
        self.assertNotIn("seed", run.stdout)

    # Why: #163
    def test_an_http_hook_is_a_network_finding_with_its_address_withheld(self):
        home, folder = self.case("http", {}, HTTP_HOOK)
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks.http", "network_access")], []))
        markdown = run_home(home, cwd=folder).stdout
        self.assertIn("**Network access**\n\n1. [Send hook data over HTTP](#claude-code-finding-1)", markdown)
        self.assertIn("### Claude Code finding 1\n\n**This file's `hooks` setting has an HTTP hook set to send hook data to "
                      "a web address: on `PostToolUse` (matcher group 1, hook 1).**", markdown)
        findings = section(markdown, "Claude Code findings")
        self.assertIn(TRUST.format("it").strip(), findings)
        opening = findings.split("### Claude Code finding 1\n\n", 1)[1].split("\n\n", 1)[0]
        deliveries = [line for line in opening.removesuffix(".").split(". ") if "Claude Code sends" in line]
        self.assertEqual(len(deliveries), 1, opening)
        action, _, examples = deliveries[0].partition(", ")
        examples, _, destination = examples.rpartition(", ")
        self.assertEqual(action, "Claude Code sends each matching event's details")
        self.assertTrue(examples.startswith(("such as ", "including ")), examples)
        payload = examples.removeprefix("such as ").removeprefix("including ")
        self.assertCountEqual(payload.replace(" and ", ", ").split(", "), ["commands", "file paths", "prompts"])
        self.assertEqual(destination.removesuffix(" you"), "to that address without asking")
        self.assertIn("*What to do:* Keep the hook if its recipient needs those event details. Remove it to stop this handoff, or set "
                      "`allowedHttpHookUrls` to the addresses you trust.", markdown)
        self.assertIn("*Check:* In `.claude/settings.json`, this hook's `url` is the address it sends to.", markdown)
        self.assertNotIn("seed", (run.stdout + markdown).lower())

    # Why: #163
    def test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook(self):
        for number, kind in enumerate(([], {"seed": "x"})):
            with self.subTest(kind=kind):
                handlers = [{"type": "command", "command": "seed-hook"}, {"type": kind, "command": "seed-other"}]
                home, folder = self.case(f"bad-{number}", {}, {"hooks": {"SessionStart": [{"hooks": handlers}]}})
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report), (2, closing_line(run.stdout), "Claude Code",
                                                            [("settings-2:hooks", "configured_program")], [INVALID]))
                self.assertNotIn("seed", run.stdout)

    # Why: #163, #1345
    def test_a_project_false_reenables_a_user_hook(self):
        home, folder = self.case("reenable", {**HOOK, "disableAllHooks": True}, {"disableAllHooks": False})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))
        self.assertEqual(report["risks"][0]["explanation"], START + OUTPUT + PROGRAM_REASON)
        self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", LINE]})
        self.assertEqual(self.catalog(report, "disableAllHooks"),
                         {"settings-1": ["true", "overridden by settings-2"], "settings-2": ["false"]})
        self.assertNotIn("seed", run.stdout)

    # Why: #350
    def test_a_project_true_disables_a_user_hook_and_names_unread_overrides(self):
        home, folder = self.case("disable", HOOK, {"disableAllHooks": True})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (2, closing_line(run.stdout), "Claude Code", [], [UNREAD]))
        self.assertEqual(self.catalog(report, "hooks"),
                         {"settings-1": ["command withheld", LINE, "turned off by disableAllHooks in settings-2"]})
        self.assertEqual(self.catalog(report, "disableAllHooks"), {"settings-2": ["true"]})

        home, folder = self.case("disable-own", {**HOOK, "disableAllHooks": True}, {})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (2, closing_line(run.stdout), "Claude Code", [], [UNREAD]))
        self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", LINE, DISABLED]})
        self.assertNotIn("seed", run.stdout)

    # Why: #163
    def test_explicit_files_keep_their_own_disable_flag(self):
        home = agent_home(self.root)
        first = self.config(json.dumps({**USER, "disableAllHooks": True}), "first.json")
        second = self.config(json.dumps({**USER, **HOOK}), "second.json")
        run = run_home(home, "--agent", "claude", "--config", str(first), "--config", str(second), "--format", "json")
        report = json.loads(run.stdout)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))

    # Why: #163
    def test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count(self):
        home, folder = self.case("invalid", {**HOOK, "disableAllHooks": True}, {"disableAllHooks": "yes"})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (2, closing_line(run.stdout), "Claude Code", [("settings-1:hooks", "configured_program")], [BAD_FLAG]))
        self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", LINE]})
        self.assertEqual(self.catalog(report, "disableAllHooks"),
                         {"settings-1": ["true", "overridden by settings-2"], "settings-2": ["not true or false"]})
        self.assertNotIn("seed", run.stdout)

    # Why: #226
    def test_an_invalid_user_flag_under_a_project_true_says_the_hooks_are_off(self):
        user_gap = BAD_FLAG.replace("settings-2", "settings-1")
        on = "**Not checked: `disableAllHooks`.** It isn't `true` or `false`, so stay-safe treats your hooks as on."
        off = ("**Not checked: `disableAllHooks`.** It isn't `true` or `false` in this file. `.claude/settings.json` "
               "sets it to `true`, so stay-safe treats your hooks as off.")
        step = "\n\n*What to do:* Set it to `true` or `false`.\n\n*File `~/.claude/settings.json`*"
        cases = {"true": ({"disableAllHooks": True}, [], [user_gap, UNREAD],
                          [LINE, "turned off by disableAllHooks in settings-2"], off),
                 "false": ({"disableAllHooks": False}, [("settings-1:hooks", "configured_program")], [user_gap],
                           [LINE], on),
                 "unset": ({}, [("settings-1:hooks", "configured_program")], [user_gap], [LINE], on)}
        for name, (project, risks, gaps, hooks, lead) in cases.items():
            with self.subTest(project=name):
                home, folder = self.case(f"user-invalid-{name}", {**HOOK, "disableAllHooks": "yes"}, project)
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report), (2, closing_line(run.stdout), "Claude Code", risks, gaps))
                self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", *hooks]})
                markdown = run_home(home, cwd=folder).stdout
                self.assertIn(lead + step, markdown)
                self.assertNotIn(on if lead == off else off, markdown)
                self.assertNotIn("seed", run.stdout + markdown)
        home, folder = self.case("project-invalid-user-true", {**HOOK, "disableAllHooks": True},
                                 {"disableAllHooks": "yes"})
        markdown = run_home(home, cwd=folder).stdout
        self.assertIn(on + step.replace("~/.claude/settings.json", ".claude/settings.json"), markdown)
        self.assertNotIn("treats your hooks as off", markdown)

    # Why: #562, #1345
    def test_a_background_pre_tool_use_command_cannot_decide(self):
        line = "PreToolUse: matcher group 1, hook 1"
        background = (" The `PreToolUse` hook at matcher group 1, hook 1 runs in the background, so it can't block, "
                      "approve or rewrite the call.")
        later = f"{line}; runs in the background; can't approve or block"
        cases = (("async", {"async": True}, later, background),
                 ("rewake", {"asyncRewake": True}, later, background),
                 ("sync", {}, f"{line}; can block, change or approve tool calls", APPROVES))
        for name, flags, observation, sentence in cases:
            with self.subTest(case=name):
                hook = {"type": "command", "command": "seed-log", **flags}
                home, folder = self.case(name, {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [hook]}]}})
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report),
                                 (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))
                risk, = report["risks"]
                if flags:
                    self.assertEqual(risk["explanation"], TOOL_LEAD + sentence + PROGRAM_REASON)
                else:
                    self.assertIn("can block or change a matching tool call", risk["title"])
                    self.assertIn("**Where to edit:** `~/.claude/settings.json`, under `hooks.PreToolUse`, "
                                  "matcher group 1, hook 1.", risk["explanation"])
                    self.assertNotIn(sentence, risk["explanation"])
                self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", observation]})
                self.assertNotIn("seed", run.stdout)

    # Why: #163
    def test_prompt_and_agent_hooks_on_decision_events_state_their_effect(self):
        cases = {("prompt", "PreToolUse"): "can block the call or let it continue",
                 ("agent", "PreToolUse"): "can block the call or let it continue; can read and search files",
                 ("prompt", "PermissionRequest"): "leaves the decision to the normal flow",
                 ("agent", "PermissionRequest"): "agent hook isn't supported on PermissionRequest, so Claude Code skips it"}
        for (kind, event), effect in cases.items():
            with self.subTest(kind=kind, event=event):
                hooks = {"hooks": {event: [{"hooks": [{"type": kind, "prompt": "seed prompt"}]}]}}
                home, folder = self.case(f"{kind}-{event}", hooks)
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report), (0, "", "Claude Code", [], []))
                self.assertEqual(self.catalog(report, f"hooks.{kind}"), {"settings-1": [
                    f"{kind} hook; prompt withheld", f"{event}: matcher group 1, hook 1; {effect}"]})
                self.assertNotIn("seed", run.stdout)

    # Why: #352
    def test_repeated_hook_numbers_name_the_group_that_can_decide(self):
        command = {"type": "command", "command": "private-command"}
        for flag in ("async", "asyncRewake"):
            with self.subTest(flag=flag):
                groups = [{"hooks": [{**command, flag: True}]}, {"hooks": [command]}]
                home, folder = self.case(flag, {"hooks": {"PreToolUse": groups}})
                report = run_home(home, cwd=folder).stdout
                self.assertIn("1. [Attempt to run command hooks](#claude-code-finding-1)", report)
                self.assertIn("### Claude Code finding 1\n\n**Hook 1 in group 2 under `hooks.PreToolUse` can block or change a matching tool call, "
                              "or approve it without asking you.**", report)
                self.assertIn("If you don’t want this program reviewing those calls, remove hook 1 "
                              "from group 2 under `hooks.PreToolUse`.", report)

    # Why: #586
    def test_command_hooks_match_the_permission_explanation_to_triggers_and_edit_locations(self):
        command = {"type": "command", "command": "private-program"}
        group = {"hooks": [command, command]}
        home, folder = self.case("four", {}, {"hooks": {"SessionStart": [group], "PreToolUse": [group]}})
        run = run_home(home, cwd=folder)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        before, change = run.stdout.split("*Change it, one hook at a time, using a text editor:*", 1)
        finding = with_claude_finding_titles(before).split("### Claude Code finding 1", 1)[1]
        self.assertIn(without_bold("**Two hooks can block or change a matching tool call, or approve it without asking you.** "
                      "Before the tool runs, each matching `PreToolUse` hook receives its name and arguments. "
                      "To see what each of those hooks is set up to do"), without_bold(finding))
        change = change.split("*Check:*")[0]
        self.assertNotIn("approve it without asking", change)
        paragraphs = change.strip().split("\n\n")
        self.assertEqual(len(paragraphs), 8)
        entries = dict(zip(paragraphs[1::2], paragraphs[::2]))
        for event, effect in (("SessionStart", "runs a command when a session starts"),
                              ("PreToolUse", "before Claude uses a tool")):
            for position in (1, 2):
                with self.subTest(event=event, hook=position):
                    location = (f"**Where to edit:** `.claude/settings.json`, under `hooks.{event}`, "
                                f"matcher group 1, hook {position}.")
                    entry = entries[location]
                    self.assertIn(effect, entry)

    # Why: #163, #1345
    def test_removing_one_of_two_command_hooks_keeps_the_other(self):
        stop = [{"hooks": [{"type": "command", "command": "seed-a"}]}]
        tool = [{"matcher": "Bash", "hooks": [{"type": "command", "command": "seed-b"}]}]
        home, folder = self.case("two", {}, {"hooks": {"Stop": stop, "PreToolUse": tool}})
        markdown = run_home(home, cwd=folder).stdout
        first = "hook 1 of matcher group 1 under `hooks.Stop`"
        second = "hook 1 of matcher group 1 under `hooks.PreToolUse`"
        self.assertIn("*Change it, one hook at a time, using a text editor:*\n\n"
                      "**The `Stop` hook at matcher group 1, hook 1 can keep Claude working when it would otherwise "
                      "stop.** If you want to stop this check from sending Claude back to work, delete that hook."
                      "\n\n**Where to edit:** `.claude/settings.json`, under `hooks.Stop`, matcher group 1, hook 1.",
                      markdown)
        self.assertIn("**The `PreToolUse` hook at matcher group 1, hook 1 can run before Claude uses a tool.**", markdown)
        self.assertIn("*Check:* In `.claude/settings.json`, each hook's `command` is what it runs.", markdown)

        (folder / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"Stop": stop}}), encoding="utf-8")
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))
        self.assertEqual(self.catalog(report, "hooks"),
                         {"settings-2": ["command withheld", "Stop: matcher group 1, hook 1; can block stopping and keep "
                                         "Claude working", "project settings"]})
        self.assertEqual(report["risks"][0]["explanation"],
                         "This file's `hooks` setting runs a command hook on your computer: on `Stop` (matcher group "
                         "1, hook 1). The `Stop` hook at matcher group 1, hook 1 can block stopping and keep Claude "
                         "working." + TRUST.format("it") + BRANCH + PROGRAM_REASON)
        markdown = run_home(home, cwd=folder).stdout
        self.assertIn("**Hook 1 can keep Claude working when it would otherwise stop.** If you want to stop this check "
                      "from sending Claude back to work, delete hook 1.\n\n**Where to edit:** `.claude/settings.json`, "
                      "under `hooks.Stop`, matcher group 1, hook 1.", markdown)
        self.assertNotIn("seed", markdown + run.stdout)

    # Why: #163
    def test_turning_hooks_off_in_user_settings_does_not_override_the_project(self):
        home, folder = self.case("override", HOOK, {"disableAllHooks": False})
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report)[3], [("settings-1:hooks", "configured_program")])

        (home / ".claude" / "settings.json").write_text(json.dumps({**USER, **HOOK, "disableAllHooks": True}),
                                                       encoding="utf-8")
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))

        (folder / ".claude" / "settings.json").write_text(json.dumps({"disableAllHooks": True}), encoding="utf-8")
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (2, closing_line(run.stdout), "Claude Code", [], [UNREAD]))

    # Why: #163
    def test_an_exec_form_hook_points_to_its_args(self):
        exec_hook = {"type": "command", "command": "node", "args": ["seed-check.js"]}
        home, folder = self.case("exec", {}, {"hooks": {"SessionStart": [{"hooks": [exec_hook]}]}})
        markdown = run_home(home, cwd=folder).stdout
        self.assertIn("*Check:* In `.claude/settings.json`, this hook's `command` and its `args` list are what it "
                      "runs, so a script can be named in either.", markdown)
        self.assertIn(f"- `hooks`: command withheld, {LINE}; exec form; arguments withheld, project settings", markdown)
        self.assertNotIn("seed", markdown)

    # Why: #163, #1239
    def test_an_http_hook_names_the_allowlist_it_did_not_check(self):
        allow = {"allowedHttpHookUrls": ["https://seed-other.example/**/hook"]}
        for name, user, project_settings, noted in (("user-list", allow, HTTP_HOOK, True),
                                                    ("same-file", {}, {**HTTP_HOOK, **allow}, True),
                                                    ("no-list", {}, HTTP_HOOK, False)):
            with self.subTest(case=name):
                home, folder = self.case(name, user, project_settings)
                run, report = self.run_json(home, folder)
                risk, = report["risks"]
                self.assertEqual((risk["entry"], risk["rule"]), ("settings-2:hooks.http", "network_access"))
                self.assertEqual(ALLOWED in risk["explanation"], noted)
                markdown = run_home(home, cwd=folder).stdout
                self.assertEqual("or check that `allowedHttpHookUrls` lists only addresses you trust." in markdown,
                                 noted)
                self.assertNotIn("seed", (run.stdout + markdown).lower())

        (self.root / "explicit").mkdir()
        home = agent_home(self.root / "explicit")
        first = self.config(json.dumps({**USER, **allow}), "first.json")
        second = self.config(json.dumps({**USER, **HTTP_HOOK}), "second.json")
        report = json.loads(run_home(home, "--agent", "claude", "--config", str(first), "--config", str(second),
                                     "--format", "json").stdout)
        self.assertNotIn(ALLOWED, report["risks"][0]["explanation"])

    # Why: #1239
    def test_a_matching_http_allowlist_keeps_the_network_finding_without_the_unchecked_wording(self):
        for index, (pattern, address) in enumerate((
                (HTTP_URL, HTTP_URL), (HTTP_ORIGIN + "/*", HTTP_URL),
                (HTTP_ORIGIN + "/h*", HTTP_URL + "/again"), (HTTP_ORIGIN, HTTP_URL),
                ("http://localhost:*", "http://localhost:41523/hook"),
                ("http://localhost:*", "http://localhost/hook"),
                (HTTPS_DEFAULT + "/hook", HTTPS_DEFAULT + "/hook"),
                (HTTPS_DEFAULT + "/*", HTTPS_DEFAULT + "/hook"),
                (HTTPS_DEFAULT + ":443/hook", HTTPS_DEFAULT + "/hook"),
                (HTTPS_DEFAULT + "/hook", HTTPS_DEFAULT + ":443/hook"),
                (HTTPS_DEFAULT + ":443/hook", HTTPS_DEFAULT + ":443/hook"),
                ("http://localhost:80/hook", "http://localhost/hook"),
                ("http://localhost/hook", "http://localhost:80/hook"),
                (HTTP_ORIGIN + "/", HTTP_ORIGIN + "/"),
                (HTTPS_DEFAULT + "/", HTTPS_DEFAULT + "/"),
                (HTTP_URL.replace("seed-collector", "SEED-COLLECTOR"), HTTP_URL),
                (HTTP_URL, HTTP_URL.replace("seed-collector", "SEED-COLLECTOR")),
                (HTTP_URL.replace(".example", ".example."), HTTP_URL),
                (HTTP_URL, HTTP_URL.replace(".example", ".example.")),
                (HTTP_URL + "?sample=1", HTTP_URL + "?sample=1"),
                (HTTP_ORIGIN + "/*", HTTP_URL + "?sample=1"),
                (HTTP_URL.replace("collector", "collect*r"), HTTP_URL),
                (HTTP_URL.replace("https:", "http:"), HTTP_URL.replace("https:", "http:")))):
            with self.subTest(pattern=pattern, address=address):
                hook = {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": address}]}]}}
                home, folder = self.case(f"match-{index}", {"allowedHttpHookUrls": [pattern]}, hook)
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report),
                                 (0, "", "Claude Code", [("settings-2:hooks.http", "network_access")], []))
                risk, = report["risks"]
                self.assertNotIn("allowedHttpHookUrls", risk["explanation"])
                shown = run_home(home, cwd=folder).stdout
                finding = section(shown, "Claude Code findings")
                self.assertIn("Remove it to stop this handoff.", finding)
                self.assertNotIn("allowedHttpHookUrls", finding)
                sarif = run_home(home, "--format", "sarif", cwd=folder)
                self.assertEqual(sarif.returncode, 0)
                for output in (run.stdout, shown, sarif.stdout):
                    self.assertNotIn(address, output)
                    self.assertNotIn(pattern, output)

    # Why: #1239
    def test_an_unchecked_http_pattern_or_address_keeps_the_network_finding(self):
        for index, (patterns, address) in enumerate((
                ([HTTP_ORIGIN + "/*"], HTTP_URL + "/$TARGET"),
                ([HTTP_ORIGIN + "/*"], HTTP_URL + "#fragment"),
                (["http://localhost:*"], "http://localhost:080/hook"),
                ([HTTPS_DEFAULT + "/*"], HTTPS_DEFAULT),
                ([HTTP_ORIGIN + "/other", HTTP_ORIGIN + "/**/hook"], HTTP_URL),
                ([HTTP_URL, HTTP_ORIGIN + "/**/hook"], HTTP_URL))):
            with self.subTest(patterns=patterns, address=address):
                hook = {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": address}]}]}}
                home, folder = self.case(f"unchecked-{index}", {"allowedHttpHookUrls": patterns}, hook)
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report),
                                 (0, "", "Claude Code", [("settings-2:hooks.http", "network_access")], []))
                self.assertIn(ALLOWED, report["risks"][0]["explanation"])
                self.assertNotIn(HTTP_BLOCK, self.catalog(report, "hooks.http")["settings-2"])
                self.assertNotIn(address, run.stdout)

    # Why: #1239
    def test_mixed_http_hooks_report_the_block_by_position_and_keep_the_other_hooks_in_the_finding(self):
        blocked = HTTP_ORIGIN + "/blocked"
        unchecked = HTTP_ORIGIN + "/$UNCHECKED"
        for blocked_position, urls in enumerate(((blocked, HTTP_URL, unchecked), (HTTP_URL, blocked, unchecked)), 1):
            with self.subTest(blocked_position=blocked_position):
                hooks = {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": url} for url in urls]}]}}
                home, folder = self.case(f"mixed-allowlist-{blocked_position}",
                                         {"allowedHttpHookUrls": [HTTP_ORIGIN + "/other"]},
                                         {**hooks, "allowedHttpHookUrls": [HTTP_URL]})
                run, report = self.run_json(home, folder)
                self.assertEqual(run.returncode, 2)
                risk, = report["risks"]
                self.assertEqual(risk["rule"], "network_access")
                for number, url in enumerate(urls, 1):
                    self.assertEqual(f"matcher group 1, hook {number}" in risk["explanation"], url != blocked)
                location = f"PostToolUse: matcher group 1, hook {blocked_position}"
                observations = self.catalog(report, "hooks.http")["settings-2"]
                self.assertIn(f"{location}; {HTTP_BLOCK}", observations)
                shown = run_home(home, cwd=folder).stdout
                self.assertIn(f"{location}; blocked by `allowedHttpHookUrls` in the settings checked", shown)
                self.assertEqual(sum(gap.startswith("allowedHttpHookUrls blocks") for gap in report["inspection_gaps"]), 1)
                self.assertNotIn("seed-", run.stdout)

    # Why: #1421, #1408
    def test_setup_gives_each_mixed_http_hook_its_own_line(self):
        hooks = {"hooks": {"PostToolUse": [{"hooks": [
            {"type": "http", "url": "https://hooks.invalid/blocked"},
            {"type": "http", "url": "https://hooks.invalid/allowed"},
        ]}]}}
        limits = {"allowedHttpHookUrls": ["https://hooks.invalid/allowed"]}
        home, folder = self.case("mixed-hook-positions", limits, hooks)
        run = run_home(home, cwd=folder)
        setup = section(run.stdout, "Claude Code setup")
        self.assertIn("  - PostToolUse: matcher group 1, hook 1; blocked by `allowedHttpHookUrls` in the settings checked\n"
                      "  - PostToolUse: matcher group 1, hook 2\n", setup + "\n")
        change, = [line for line in section(run.stdout, "Claude Code findings").splitlines()
                   if line.startswith("*Change it:*")]
        self.assertIn("remove hook 2 of matcher group 1 under `hooks.PostToolUse`", change)

        home, folder = self.case("disabled-mixed-hook-positions", {**limits, **hooks, "disableAllHooks": True})
        setup = section(run_home(home, cwd=folder).stdout, "Claude Code setup")
        self.assertIn(
            "- `hooks.http`: HTTP hook, address withheld, turned off by disableAllHooks in this file\n"
            "  - PostToolUse: matcher group 1, hook 1; blocked by `allowedHttpHookUrls` in the settings checked\n"
            "  - PostToolUse: matcher group 1, hook 2\n",
            setup + "\n")
        self.assertEqual(setup.count("turned off by disableAllHooks"), 1)

    # Why: #1421
    def test_selected_disabled_mixed_http_hooks_keep_both_list_items(self):
        allowed = "https://hooks.invalid/allowed"
        config = self.config(json.dumps({
            "permissions": {"defaultMode": "default"},
            "disableAllHooks": True,
            "allowedHttpHookUrls": [allowed],
            "hooks": {"PreToolUse": [{"hooks": [
                {"type": "http", "url": "https://hooks.invalid/blocked"},
                {"type": "http", "url": allowed},
            ]}]},
        }), "mixed-hooks.json")
        home, folder = self.case("disabled-mixed-hook-positions", {})
        run = run_home(home, "--agent", "claude", "--config", str(config), cwd=folder)
        self.assertEqual(run.returncode, 2, run.stderr)
        setup = section(run.stdout, "Claude Code setup")
        self.assertIn(
            "- `hooks.http`: HTTP hook, address withheld, turned off by disableAllHooks in this file\n"
            "  - PreToolUse: matcher group 1, hook 1; blocked by `allowedHttpHookUrls` in the settings checked\n"
            "  - PreToolUse: matcher group 1, hook 2; if enabled: can block, change or approve tool calls",
            setup)
        self.assertEqual(setup.count("turned off by disableAllHooks"), 1)

    # Why: #1408
    def test_the_http_allowlist_gap_names_a_partial_block_across_settings_files(self):
        allowed = "https://hooks.invalid/allowed"
        user_hook = {"hooks": {"Stop": [{"hooks": [{"type": "http", "url": allowed}]}]}}
        project_hook = {"hooks": {"PostToolUse": [{"hooks": [
            {"type": "http", "url": "https://hooks.invalid/blocked"},
        ]}]}}
        for name, user, project in (("one-file", {"allowedHttpHookUrls": [allowed]}, {
                                    "hooks": {**user_hook["hooks"], **project_hook["hooks"]}}),
                                   ("two-files", {**user_hook, "allowedHttpHookUrls": [allowed]}, project_hook)):
            with self.subTest(case=name):
                home, folder = self.case(name, user, project)
                run, report = self.run_json(home, folder)
                self.assertEqual(run.returncode, 2)
                self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                                 [("network_access", f"settings-{2 if name == 'one-file' else 1}:hooks.http")])
                gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("allowedHttpHookUrls blocks")]
                self.assertEqual(gaps, [
                    "allowedHttpHookUrls blocks some HTTP hooks in the settings checked. See Setup for their locations. "
                    "Other settings that stay-safe didn't combine with these could add patterns: "
                    ".claude/settings.local.json, managed settings and --settings.",
                ])
                shown = run_home(home, cwd=folder).stdout
                not_checked = section(shown, "Claude Code not checked")
                self.assertIn("**Not checked: whether those HTTP hooks stay blocked.** "
                              "`allowedHttpHookUrls` blocks some HTTP hooks in the settings checked. "
                              "See Setup for their locations. Other settings that stay-safe didn't combine with these "
                              "could add patterns: `.claude/settings.local.json`, managed settings and `--settings`.",
                              not_checked)

    # Why: #261, #1239
    def test_an_unmatched_http_allowlist_blocks_the_hook_with_an_unread_settings_gap(self):
        empty = {"allowedHttpHookUrls": []}
        hook_with_empty_list = {**USER, **HTTP_HOOK, **empty}
        hook = {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": HTTP_URL}]}]}}
        missed = (
            HTTP_ORIGIN + "/other", HTTP_ORIGIN.replace("41523", "41524") + "/hook",
            HTTP_URL + "?sample=1", HTTP_ORIGIN.replace("https:", "http:") + "/hook",
            HTTP_ORIGIN + "/HOOK", HTTP_ORIGIN + "/wrong*",
            "https://seed-other.example:41523", HTTP_ORIGIN.replace("41523", "41524"),
            "https://seed-collector.example", "https://seed*other.example:41523/hook",
        )
        additional_pairs = (
            (HTTP_ORIGIN + "/", HTTP_URL),
            (HTTPS_DEFAULT + "/", HTTPS_DEFAULT + "/hook"),
            (HTTPS_DEFAULT + "/other", HTTPS_DEFAULT + "/hook"),
            ("https://seed-other.example/hook", HTTPS_DEFAULT + "/hook"),
            (HTTP_URL, HTTPS_DEFAULT + "/hook"),
        )
        selected_args = ("--agent", "claude", "--config", ".claude/settings.json")
        for name, user, project, selected in (
                ("user-empty", empty, HTTP_HOOK, ()),
                ("project-empty", {}, hook_with_empty_list, ()),
                ("both-empty", empty, hook_with_empty_list, ()),
                ("selected-empty", {}, hook_with_empty_list, selected_args),
                ("selected-no-match", {}, {**USER, **hook, "allowedHttpHookUrls": list(missed)}, selected_args),
                *((f"miss-{index}", {"allowedHttpHookUrls": [pattern]}, hook, ())
                  for index, pattern in enumerate(missed)),
                *((f"additional-miss-{index}", {"allowedHttpHookUrls": [pattern]},
                   {"hooks": {"PostToolUse": [{"hooks": [{"type": "http", "url": address}]}]}}, ())
                  for index, (pattern, address) in enumerate(additional_pairs))):
            with self.subTest(case=name):
                home, folder = self.case(name, user, project)
                run, report = self.run_json(home, folder, *selected)
                self.assertEqual([(risk["entry"], risk["rule"]) for risk in report["risks"]], [])
                self.assertEqual(run.returncode, 2)
                source = "settings-1" if selected else "settings-2"
                self.assertIn(HTTP_BLOCK,
                              self.catalog(report, "hooks.http")[source])
                gap, = [gap for gap in report["inspection_gaps"] if gap.startswith("allowedHttpHookUrls blocks")]
                for location in (".claude/settings.local.json", "managed settings", "--settings"):
                    self.assertIn(location, gap)
                if selected:
                    self.assertIn("other user and project settings", gap)
                shown = run_home(home, *selected, "--format", "markdown", cwd=folder).stdout
                self.assertIn("blocked by `allowedHttpHookUrls` in the settings checked", shown)
                self.assertIn("**Not checked: whether HTTP hooks stay blocked.**", shown)
                self.assertNotIn("seed-", shown + run.stdout)

    # Why: #261, #1239
    def test_a_non_empty_http_allowlist_in_either_file_keeps_the_network_finding(self):
        empty = {"allowedHttpHookUrls": []}
        patterns = {"allowedHttpHookUrls": ["https://seed-collector.example/*"]}
        for name, user, project in (("user-patterns", patterns, empty), ("project-patterns", empty, patterns)):
            with self.subTest(case=name):
                home, folder = self.case(name, user, {**HTTP_HOOK, **project})
                _, report = self.run_json(home, folder)
                risk, = report["risks"]
                self.assertEqual((risk["entry"], risk["rule"]), ("settings-2:hooks.http", "network_access"))
                self.assertNotIn(ALLOWED, risk["explanation"])
                self.assertFalse(any(gap.startswith("allowedHttpHookUrls blocks") for gap in report["inspection_gaps"]))

    # Why: #1254, #1239
    def test_http_hook_setup_shows_allowlist_state_and_omits_the_blocked_hooks_effect(self):
        blocked = "blocked by `allowedHttpHookUrls` in the settings checked"
        unchecked = "allowedHttpHookUrls is set; whether this address matches was not checked"
        for name, event, patterns, disabled, label, detail in (
                ("blocked-stop", "Stop", [], False, "empty", f"{blocked}, Stop: matcher group 1, hook 1"),
                ("blocked-pre-tool", "PreToolUse", [], False, "empty",
                 f"{blocked}, PreToolUse: matcher group 1, hook 1"),
                ("blocked-and-disabled", "PreToolUse", [], True, "empty",
                 f"{blocked}, PreToolUse: matcher group 1, hook 1, {DISABLED}"),
                ("patterns", "Stop", ["https://seed-collector.example/**/hook"], False, "set; patterns withheld",
                 f"{unchecked}, Stop: matcher group 1, hook 1; can block stopping and keep Claude working")):
            with self.subTest(case=name):
                hooks = {event: HTTP_HOOK["hooks"]["PostToolUse"]}
                settings = {**USER, "hooks": hooks, "allowedHttpHookUrls": patterns, "disableAllHooks": disabled}
                home, folder = self.case(name, {}, settings)
                markdown = run_home(home, "--agent", "claude", "--config", ".claude/settings.json", cwd=folder).stdout
                lines = tuple(line for line in markdown.splitlines()
                              if line.startswith(("- `allowedHttpHookUrls`:", "- `hooks.http`:")))
                self.assertCountEqual(lines, (f"- `allowedHttpHookUrls`: {label}",
                                              f"- `hooks.http`: HTTP hook, address withheld, {detail}"))

    # Why: #261, #1239
    def test_an_invalid_http_allowlist_beside_an_empty_list_keeps_the_network_finding(self):
        user = {"allowedHttpHookUrls": "https://seed-collector.example/*"}
        project = {**HTTP_HOOK, "allowedHttpHookUrls": []}
        home, folder = self.case("invalid-list", user, project)
        _, report = self.run_json(home, folder)
        risk, = [risk for risk in report["risks"] if risk["rule"] == "network_access"]
        self.assertEqual(risk["entry"], "settings-2:hooks.http")
        self.assertIn(ALLOWED, risk["explanation"])
        self.assertNotIn(HTTP_BLOCK,
                         self.catalog(report, "hooks.http")["settings-2"])
        self.assertFalse(any(gap.startswith("allowedHttpHookUrls blocks") for gap in report["inspection_gaps"]))

    # Why: #261
    def test_an_empty_http_allowlist_does_not_block_hooks_in_another_selected_file(self):
        home, folder = self.case("separate-snapshots", {})
        first = self.config(json.dumps({**USER, "allowedHttpHookUrls": []}), "first.json")
        second = self.config(json.dumps({**USER, **HTTP_HOOK}), "second.json")
        _, report = self.run_json(home, folder, "--agent", "claude", "--config", str(first), "--config", str(second))
        risk, = report["risks"]
        self.assertEqual(risk["rule"], "network_access")
        self.assertNotIn("allowedHttpHookUrls", risk["explanation"])

    # Why: #163
    def test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run(self):
        line = "Stop: matcher group 1, hook 1"
        cases = (("on", {}, MCP_HOOK, 2, [MCP_GAP], [MCP, line, "project settings"]),
                 ("project-off", {}, {**MCP_HOOK, "disableAllHooks": True}, 2, [UNREAD],
                  [MCP, line, DISABLED, "project settings"]),
                 ("user-off", {"disableAllHooks": True}, MCP_HOOK, 2, [UNREAD],
                  [MCP, line, "turned off by disableAllHooks in settings-1", "project settings"]))
        for name, user, project_settings, status, gaps, observations in cases:
            with self.subTest(case=name):
                home, folder = self.case(name, user, project_settings)
                run, report = self.run_json(home, folder)
                self.assertEqual(self.result(run, report), (status, closing_line(run.stdout), "Claude Code", [], gaps))
                self.assertEqual(self.catalog(report, "hooks.mcp_tool"), {"settings-2": observations})
                self.assertNotIn("seed", run.stdout)

    # Why: #163, #1345
    def test_hooks_that_never_run_give_no_finding_or_gap(self):
        filtered = {"hooks": {
            "Stop": [{"hooks": [{"type": "mcp_tool", "server": "seed", "tool": "seed-tool", "if": "Bash(seed)"}]}],
            "SessionStart": [{"hooks": [{"type": "command", "command": "seed", "if": "Bash(seed *)"}]}]}}
        home, folder = self.case("filtered", {"disableAllHooks": False}, filtered)
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report), (0, "", "Claude Code", [], []))
        self.assertEqual(self.catalog(report, "hooks"),
                         {"settings-2": ["command withheld", f"{LINE}; {NEVER}", "project settings"]})
        self.assertEqual(self.catalog(report, "hooks.mcp_tool"),
                         {"settings-2": [MCP, f"Stop: matcher group 1, hook 1; {NEVER}", "project settings"]})
        self.assertNotIn("seed", run.stdout)

        filtered["hooks"]["Stop"] = [{"hooks": [{"type": "command", "command": "seed-stop"}]}]
        (folder / ".claude" / "settings.json").write_text(json.dumps(filtered), encoding="utf-8")
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-2:hooks", "configured_program")], []))
        self.assertEqual(report["risks"][0]["explanation"],
                         "This file's `hooks` setting runs a command hook on your computer: on `Stop` (matcher group "
                         "1, hook 1). The `Stop` hook at matcher group 1, hook 1 can block stopping and keep Claude working. "
                         "The `SessionStart` hook at matcher group 1, hook 1 has an `if` rule on an event "
                         "without tool calls, so it never runs." + TRUST.format("it") + BRANCH + PROGRAM_REASON)
        self.assertNotIn("seed", run.stdout)

    # Why: #561, #1345
    def test_a_skipped_async_hook_is_never_described_as_running_in_the_background(self):
        second = {"type": "command", "command": "seed-second", "if": "Bash", "async": True}
        hooks = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "seed"}, second]}]}}
        skipped = f"SessionStart: matcher group 1, hook 2; {NEVER}"
        for field in ("async", "asyncRewake"):
            with self.subTest(field=field):
                second.pop("async", None)
                second[field] = True
                home, folder = self.case(f"skipped-{field}", {}, hooks)
                run, report = self.run_json(home, folder)
                markdown = run_home(home, "--format", "markdown", cwd=folder)
                self.assertEqual((run.returncode, markdown.returncode), (0, 0))
                self.assertEqual(self.catalog(report, "hooks"),
                                 {"settings-2": ["command withheld", LINE, skipped, "project settings"]})
                self.assertEqual(report["risks"][0]["explanation"],
                                 START + OUTPUT + " The `SessionStart` hook at matcher group 1, hook 2 has an `if` rule on an "
                                 "event without tool calls, so it never runs." + TRUST.format("it") + BRANCH + PROGRAM_REASON)
                self.assertIn("**Settings file `.claude/settings.json` (`settings-2`)**\n- `hooks`: command withheld, "
                              f"{LINE}, {skipped}, project settings\n", markdown.stdout)
                for output in (run.stdout, markdown.stdout):
                    self.assertNotIn("runs in the background", output)
                    self.assertNotIn("async", output)

    # Why: #561, #1345
    def test_an_eligible_async_hook_is_still_described_as_running_in_the_background(self):
        tool = "PreToolUse: matcher group 1, hook 1"
        cases = (("start", {"SessionStart": [{"hooks": [{"type": "command", "command": "seed", "async": True}]}]},
                  [f"{LINE}; runs in the background; can't approve or block"],
                  START + " The `SessionStart` hook at matcher group 1, hook 1 runs in the background, so it can't "
                  "block, approve or rewrite the call."),
                 ("filtered", {"PreToolUse": [{"hooks": [{"type": "command", "command": "seed", "if": "Bash(ls *)",
                                                          "async": True}]}]},
                  [f"{tool}; runs only for matching tool calls; if rule withheld; runs in the background; "
                   "can't approve or block"],
                  TOOL_LEAD + " The `PreToolUse` hook at matcher group 1, hook 1 runs in the background, so it can't "
                  "block, approve or rewrite the call. The `PreToolUse` hook at matcher group 1, hook 1 runs only "
                  "for tool calls that match its `if` rule."))
        for name, hooks, lines, lead in cases:
            with self.subTest(case=name):
                home, folder = self.case(f"eligible-{name}", {}, {"hooks": hooks})
                run, report = self.run_json(home, folder)
                self.assertEqual(run.returncode, 0)
                self.assertEqual(self.catalog(report, "hooks"),
                                 {"settings-2": ["command withheld", *lines, "project settings"]})
                self.assertEqual(report["risks"][0]["explanation"], lead + TRUST.format("it") + BRANCH + PROGRAM_REASON)
                self.assertNotIn("seed", run.stdout)

    # Why: #562
    def test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled(self):
        tool = {"PreToolUse": [{"hooks": [{"type": "command", "command": "seed"},
                                          {"type": "command", "command": "seed", "async": True},
                                          {"type": "command", "command": "seed", "if": "Bash(seed *)"},
                                          {"type": "agent", "prompt": "seed"},
                                          {"type": "http", "url": "https://seed.example/hook"}]}],
                "PermissionRequest": [{"hooks": [{"type": "prompt", "prompt": "seed"},
                                                 {"type": "http", "url": "https://seed.example/hook"}]}]}
        decides = "can block, change or approve tool calls"
        expected = [("PreToolUse", 1, decides), ("PreToolUse", 2, "runs in the background; can't approve or block"),
                    ("PreToolUse", 3, "runs only for matching tool calls; if rule withheld; " + decides),
                    ("PreToolUse", 4, "can block the call or let it continue; can read and search files"),
                    ("PreToolUse", 5, decides),
                    ("PermissionRequest", 1, "leaves the decision to the normal flow"),
                    ("PermissionRequest", 2, "can approve or change tool calls")]
        user_hook = {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "seed"}]}]}}
        cases = [(f"own-{flag}", {}, {"disableAllHooks": flag, "hooks": tool}, expected, flag) for flag in (True, False)]
        cases += [(f"user-{flag}", user_hook, {"disableAllHooks": flag}, expected[:1], flag) for flag in (True, False)]
        stop = {"Stop": [{"hooks": [{"type": "agent", "prompt": "seed"}]}]}
        cases.append(("stop-agent", {}, {"disableAllHooks": True, "hooks": stop},
                      [("Stop", 1, "can read and search files")], True))
        blocks = ("The `PreToolUse` hook at matcher group 1, hook 5 can also block or change a matching tool call, "
                  "or approve it without asking you.")
        for name, user, project, lines, disabled in cases:
            with self.subTest(case=name):
                home, folder = self.case(name, user, project)
                run, report = self.run_json(home, folder)
                markdown = run_home(home, "--format", "markdown", cwd=folder).stdout
                notes = [note for entry in report["catalog"] if entry["name"].startswith("hooks")
                         for note in entry["observations"]
                         if note.startswith(("PreToolUse:", "PermissionRequest:", "Stop:"))]
                prefix = "if enabled: " if disabled else ""
                self.assertEqual(sorted(notes), sorted(f"{event}: matcher group 1, hook {number}; {prefix}{text}"
                                                       for event, number, text in lines))
                for note in notes:
                    self.assertIn(note, markdown)
                self.assertEqual(bool(report["risks"]), not disabled)
                if name == "own-False":
                    http, = [risk for risk in report["risks"] if risk["rule"] == "network_access"]
                    self.assertIn(blocks, http["explanation"])
                    self.assertIn(blocks, markdown)
                self.assertEqual(any(UNREAD in gap for gap in report["inspection_gaps"]), disabled)
                self.assertNotIn("seed", run.stdout + markdown)

    # Why: #905
    def test_an_mcp_hook_gap_distinguishes_skipped_uncertain_and_working_handlers(self):
        valid = {"type": "mcp_tool", "server": "seed", "tool": "seed-tool"}
        skipped = {**valid, "input": "invalid"}
        uncertain = {**valid, "timeout": -1}
        unchecked = "settings-2: hooks contains MCP tool hooks. The configured MCP server was not evaluated."
        for case, handlers, expected in (
                ("skipped", [skipped], unchecked),
                ("uncertain", [uncertain], unchecked),
                ("working", [skipped, valid], unchecked)):
            with self.subTest(case):
                project = {"hooks": {"Stop": [{"hooks": handlers}]}}
                run, report = self.run_json(*self.case(case, {}, project))
                self.assertEqual(run.returncode, 2)
                self.assertIn("under hooks.Stop in matcher group 1, hook 1", str(report["inspection_gaps"]))
                notes = " ".join(self.catalog(report, "hooks.mcp_tool")["settings-2"])
                self.assertEqual("Claude Code skipped such a hook" in notes, case != "uncertain")
                self.assertEqual("can't tell whether Claude Code runs it" in notes, case == "uncertain")
                self.assertEqual([gap for gap in report["inspection_gaps"] if "MCP tool hooks" in gap], [expected])
                note = report.get("gap_notes", {}).get(expected, "")
                self.assertIn("state unknown" if case == "uncertain" else "skipped by Claude Code", note)
                self.assertNotIn("hook 2", note)
                self.assertNotIn("seed", run.stdout)
