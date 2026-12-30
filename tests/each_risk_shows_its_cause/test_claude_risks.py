import json
import re
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render

from tests.paste_support import check_sandbox
from tests.support import approval_details, check_title_link, without_bold
from tests.support import with_claude_finding_titles
from tests.support import closing_line, ConfigCase, ReportRuns, agent_home, items, run_home, section, without_rule_links

SETTINGS = {"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash", "Bash(git push:*)", "WebFetch"]},
            "sandbox": {"enabled": False}}
BYPASS_SCOPE = "From v2.1.257, project and project-local settings cannot enable bypassPermissions."
BYPASS_CONDITION = " This file selects bypassPermissions."
PROJECT_CLOUD = " Cloud threads in projects skip this file's hooks and permission rules."


class ClaudeRiskTests(ConfigCase, ReportRuns):
    # Why: #1506
    def test_git_allow_warnings_distinguish_prefixes_and_clear_on_rescan(self):
        rules = ["Bash(git:*)", "Bash(git *)", "Bash(git push:*)", "Bash(git push *)",
                 "Bash(git push private-remote *)", "Bash(git push*)", "Bash(git push)"]
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        args = ("--agent", "claude", "--config", str(path))
        run = self.run_cli(*args)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        overview, details = with_claude_finding_titles(run.stdout).split("## Claude Code findings", 1)
        self.assertIn("1. [7 saved approvals. 2 cover every use of a program (`git`). "
                      "5 narrower rules.](#claude-code-finding-1)", overview)
        self.assertEqual(details.count("### Claude Code finding "), 1)
        group = approval_details(section(run.stdout, "Claude Code findings"))
        self.assertEqual(len(group), 7)
        for number, command in enumerate(("git", "git", "git push", "git push", None, None, None), 1):
            phrase = (f"when a command starts with `{command}` and" if command else
                      "for a narrower set of `git` commands when")
            title = f"Bash can skip prompts {phrase} allow rule {number} applies."
            self.assertEqual(details.count(f"**{title}**"), 1)
            self.assertIn(f"**{title}**", group[number - 1])
            self.assertIn(f"settings-1:permissions.allow.{number}`", group[number - 1])
        path.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": rules[:1]}}),
                        encoding="utf-8")
        again = self.run_cli(*args, "--format", "json")
        self.assertEqual((again.returncode, again.stderr), (0, ""))
        self.assertEqual([r["entry"] for r in json.loads(again.stdout)["risks"] if r["rule"] == "saved_approval"],
                         ["settings-1:permissions.allow.1"])

        blocked = {"allow": ["Bash(git push:*)", "Bash(git private-sub:*)"], "deny": ["Bash"]}
        literal = {"allow": ["Bash(git status:* --short)"]}
        for permissions, titles in (
            (blocked, ["A deny rule blocks all Bash commands, including allow rule 1 (starts with `git push`).",
                       "A deny rule blocks all Bash commands, including allow rule 2 (a narrower set of `git` commands)."]),
            (literal, ["Bash allow rule 1 covers a narrower set of `git` commands and can skip prompts for its literal pattern."]),
        ):
            with self.subTest(permissions=permissions):
                path.write_text(json.dumps({"permissions": {"defaultMode": "default", **permissions}}), encoding="utf-8")
                run = self.run_cli(*args)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                check_title_link(self, run.stdout, titles[0])
                if permissions == blocked:
                    self.assertIn("2 saved approvals. A deny rule blocks these commands.", run.stdout)
                    self.assertEqual(run.stdout.count("### Claude Code finding "), 1)
                    self.assertEqual(run.stdout.count(f"**{titles[1]}**"), 1)
                    self.assertIn(f"**{titles[1]}**", approval_details(section(run.stdout, "Claude Code findings"))[1])
                self.assertNotIn("private-sub", run.stdout)

    # Why: #163, #1287, #1282, #1506
    def test_each_claude_code_warning_names_its_rule_setting_and_incidents(self):
        path = self.config(json.dumps(SETTINGS), "settings.json")
        run = self.run_cli("--agent", "claude", "--config", str(path), "--format", "json")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(run.stdout)
        self.assertEqual([(risk["rule"], risk["entry"], risk["incidents"], risk["configured_evidence"])
                          for risk in report["risks"]], [
            ("saved_approval", "settings-1:permissions.allow.1", ["I26", "I30", "credentials-bf682e"],
             ["tool: Bash", "broad: every command"]),
            ("network_access", "settings-1:permissions.allow.3", ["I15", "I21"], ["tool: WebFetch", "every address"]),
            ("commands_without_prompts", "settings-1:permissions.defaultMode", ["I2", "I3", "I24"],
             ["bypassPermissions"]),
            ("saved_approval", "settings-1:permissions.allow.2", ["I26", "I30"], ["tool: Bash", "program: git", "prefix: git push"]),
            ("unsandboxed_reads", "settings-1:permissions.defaultMode", ["I34", "I35", "I55", "I57", "I59", "deletion-bbde1a"], ["bypassPermissions"]),
            ("global_instructions_writable", "settings-1:permissions.defaultMode", ["instructions-d00cc6"],
             ["bypassPermissions"]),
        ])
        self.assertTrue(all(risk["interpretation_source"] is None or
                            risk["interpretation_source"].endswith("/harnesses/claude-code.md") for risk in report["risks"]))

        run = self.run_cli("--agent", "claude", "--config", str(path))
        text = without_rule_links(run.stdout)
        found = items(section(with_claude_finding_titles(text), "Claude Code findings").split("\n\n", 1)[1])
        self.assertTrue(all(re.match(r"### Claude Code finding \d+\n\n", item) for item in found))
        self.assertEqual(len(found), 5)
        self.assertIn("A hijacked agent could reach other people through your account.](#claude-code-finding-1)", text)
        heads = [item.split("\n\n")[1].split("** ", 1)[0] + "**" for item in found]
        self.assertEqual(heads, [
            "**A hijacked agent could reach other people through your account.**",
            "**Claude can skip permission prompts.**",
            "**Unsandboxed Bash commands can read your credentials and change or delete your files.**",
            "**Claude can rewrite `~/.claude/CLAUDE.md` without asking.**",
            "**Bash can skip prompts when a command starts with `git push` and allow rule 2 applies.**",
        ])
        self.assertIn("From v2.1.257, project and project-local settings cannot enable bypassPermissions.", found[1])
        changes = section(text, "What to change")
        self.assertIn("the sandbox settings below in `<settings-1>`", changes)
        check_sandbox(self, changes)
        self.assertNotIn("`settings-1` leaves the Bash sandbox off.", changes)
        for rule, setting in (("commands_without_prompts", "settings-1:permissions.defaultMode"),
                              ("global_instructions_writable", "settings-1:permissions.defaultMode"),
                              ("saved_approval", "settings-1:permissions.allow.2"),
                              ("network_access", "settings-1:permissions.allow.3")):
            self.assertIn(f"*Rule `{rule}` · setting `{setting}`", text)

    # Why: #163, #1287, #1345
    def test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown(self):
        project = self.root / "project/.claude"
        project.mkdir(parents=True)
        path = project / "settings.json"
        args = ("--agent", "claude", "--config", str(path))
        path.write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        data = self.run_cli(*args, "--format", "json")
        self.assertEqual((data.returncode, data.stderr), (0, ""))
        risk, = [risk for risk in json.loads(data.stdout)["risks"] if risk["rule"] == "commands_without_prompts"]
        self.assertIn(BYPASS_SCOPE, risk["explanation"])
        markdown = self.run_cli(*args, "--format", "markdown")
        self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
        expected = ("Claude can skip permission prompts. "
                    + risk["explanation"].removesuffix(BYPASS_CONDITION))
        self.assertIn(expected, without_bold(section(with_claude_finding_titles(markdown.stdout), "Claude Code findings")))

        path.write_text('{"permissions":{"defaultMode":"default"}}')
        self.assertEqual(json.loads(self.run_cli(*args, "--format", "json").stdout)["risks"], [])
        self.assertNotIn("project and project-local settings cannot enable bypassPermissions.",
                         self.run_cli(*args, "--format", "markdown").stdout)

    # Why: #1380
    def test_a_recognized_ask_rule_keeps_its_note_without_an_unchecked_match(self):
        path = self.config('{"permissions":{"allow":["Bash(npm *)"],"ask":["Bash(rm *)"]}}')
        run = self.run_cli("--agent", "claude", "--config", str(path), "--format", "markdown")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        findings = section(run.stdout, "Claude Code findings")
        self.assertIn("This file also has ask rules that could require approval.", findings)
        self.assertNotIn("Their matches were not checked.", findings)
        self.assertIn("stay-safe checked every Claude Code setting it supports", section(run.stdout, "Claude Code not checked"))

    # Why: #1380
    def test_a_checked_mcp_ask_rule_keeps_the_bash_note_without_an_unchecked_match(self):
        path = self.config(json.dumps({"permissions": {"allow": ["Bash(npm *)", "mcp__github"],
                                                       "ask": ["mcp__github__create_pull_request"]}}))
        run = self.run_cli("--agent", "claude", "--config", str(path), "--format", "json")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        report = json.loads(run.stdout)
        self.assertEqual(report["inspection_gaps"], [])
        bash, = (risk for risk in report["risks"] if risk["rule"] == "saved_approval")
        self.assertIn("This file also has ask rules that could require approval.", bash["explanation"])
        self.assertNotIn("Their matches were not checked.", bash["explanation"])

    # Why: #1380
    def test_discovered_allowance_names_a_recognized_project_deny_without_an_unchecked_match(self):
        home = agent_home(self.root, claude='{"permissions":{"allow":["Bash"]}}')
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        shared.write_text('{"permissions":{"deny":["Bash(rm *)"]}}')
        run = run_home(home, "--agent", "claude", cwd=project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        findings = section(run.stdout, "Claude Code findings")
        self.assertIn("Your project settings (settings-2) have deny rules that could block this action.", findings)
        self.assertNotIn("Their matches were not checked.", findings)

    # Why: #1380
    def test_discovered_allowance_marks_an_unsupported_project_deny_as_unchecked(self):
        home = agent_home(self.root, claude='{"permissions":{"allow":["Bash(npm *)"]}}')
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        shared.write_text('{"permissions":{"deny":["WebFetch(foo:bar)"]}}')
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        report = json.loads(run.stdout)
        self.assertEqual(report["inspection_gaps"], ["settings-2: Could not check rule 1 in permissions.deny. "
                                                    "It uses an unsupported WebFetch specifier. Its value was withheld."
                                                    + PROJECT_CLOUD])
        bash, = (risk for risk in report["risks"] if risk["rule"] == "saved_approval")
        self.assertIn("Your project settings (settings-2) have deny rules that could block this action. "
                      "Their matches were not checked.", bash["explanation"])

    # Why: #387, #1345, #1380, #1506
    def test_competing_permission_rules_are_visible_on_each_affected_finding(self):
        rules = ["Bash(git status)", "WebFetch"]
        for ask, status, gaps in (
            (rules, 2, ["settings-1: Rules 1 and 2 in permissions.ask were not checked."]),
            (["Bash(git *)"], 0, []),
        ):
            with self.subTest(ask=ask):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules, "ask": ask},
                                               "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                                           "failIfUnavailable": True}}))
                args = ("--agent", "claude", "--config", str(path))
                data = self.run_cli(*args, "--format", "json")
                self.assertEqual(data.returncode, status, data.stderr)
                report = json.loads(data.stdout)
                self.assertEqual(report["inspection_gaps"], gaps)
                expected = ["saved_approval", "network_access"] if gaps else ["network_access", "saved_approval"]
                self.assertEqual([r["rule"] for r in report["risks"]], [*expected, "read_tool_env"])
                md = self.run_cli(*args, "--format", "markdown").stdout
                overview, details = with_claude_finding_titles(md).split("## Claude Code findings", 1)
                for risk in report["risks"][:-1]:
                    lead = risk["explanation"]
                    self.assertIn("ask rules", lead)
                    self.assertEqual("Their matches were not checked." in lead, bool(gaps))
                    self.assertNotIn("outside the sandbox", lead)
                    first, _, rest = lead.partition(". ")
                    title = (first + "." if risk["rule"] == "network_access" else
                             "Bash can skip prompts for a narrower set of `git` commands when allow rule 1 applies.")
                    if risk["rule"] == "network_access" and not gaps:
                        title = "A web page could get Claude to share project information in a request."
                        self.assertIn(f"[{title}](#claude-code-finding-1)", overview)
                        rest = lead
                    else:
                        check_title_link(self, overview + details, title)
                    explanation = lead if risk["rule"] == "saved_approval" else rest
                    self.assertIn(f"{title} {explanation}", without_bold(details))

    # Why: #272, #1345, #1506
    def test_discovered_allowance_names_competing_rules_in_the_other_file(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude/settings.json"
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        for key, rule, effect in (("deny", "Bash(git status)", "block this action"),
                                  ("ask", "WebFetch", "require approval")):
            for peer, scope, source in ((user, "user", "settings-1"), (shared, "project", "settings-2")):
                with self.subTest(key=key, peer=scope):
                    for path in (user, shared):
                        permissions = {"defaultMode": "default", key if path == peer else "allow": [rule]}
                        path.write_text(json.dumps({"permissions": permissions}))
                    args = ("--agent", "claude")
                    run = run_home(home, *args, "--format", "json", cwd=project)
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    report = json.loads(run.stdout)
                    self.assertEqual(report["inspection_gaps"], [f"{source}: Rule 1 in permissions.{key} was not checked."
                                                                 + (PROJECT_CLOUD if scope == "project" else "")])
                    risk, = report["risks"]
                    lead = risk["explanation"]
                    self.assertIn(f"{scope} settings ({source})", lead)
                    self.assertIn(f"{key} rules that could {effect}", lead)
                    self.assertIn("matches were not checked", lead)
                    run = run_home(home, *args, cwd=project)
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    overview, details = with_claude_finding_titles(run.stdout).split("## Claude Code findings", 1)
                    first, _, rest = lead.partition(". ")
                    target = "`~/.claude/settings.json`" if peer == shared else "`.claude/settings.json`"
                    title = (first + "." if risk["rule"] == "network_access" else
                             f"Bash can skip prompts for a narrower set of `git` commands when allow rule 1 in {target} applies.")
                    check_title_link(self, overview + details, title)
                    explanation = lead if risk["rule"] == "saved_approval" else rest
                    self.assertIn(f"{title} {explanation}", without_bold(details))

                    selected = run_home(home, *args, "--config", str(user), "--config", str(shared),
                                        "--format", "json", cwd=project)
                    self.assertEqual((selected.returncode, selected.stderr), (2, closing_line(selected.stdout)))
                    independent, = json.loads(selected.stdout)["risks"]
                    self.assertNotIn(f"{key} rules", independent["explanation"])

    # Why: #272, #1345, #1380
    def test_malformed_ask_and_deny_entries_keep_valid_competitors_visible(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["Bash"]}}')
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        args = ("--agent", "claude")
        for kind, effect in (("ask", "require approval"), ("deny", "block this action")):
            for valid_rule in (None, "Read(private-competitor)", "mcp__private-competitor__*"):
                with self.subTest(kind=kind, valid_rule=valid_rule):
                    values = [{"private-competitor": 1}, "  ", "private-competitor(", None]
                    if valid_rule:
                        values.insert(3, valid_rule)
                    shared.write_text(json.dumps({"permissions": {kind: values}}))
                    run = run_home(home, *args, "--format", "json", cwd=project)
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    report = json.loads(run.stdout)
                    risk, = report["risks"]
                    gaps = [f"settings-2: Rule {n} in permissions.{kind} must be written as text."
                            for n in (1, len(values))]
                    gaps.append(f"settings-2: Rule 2 in permissions.{kind} cannot be blank.")
                    gaps.append(f"settings-2: Rule 3 in permissions.{kind} must use Tool or Tool(specifier).")
                    if valid_rule:
                        gaps.append(f"settings-2: Rule 4 in permissions.{kind} was not checked." + PROJECT_CLOUD)
                        self.assertIn(f"project settings (settings-2) have {kind} rules that could {effect}",
                                      risk["explanation"])
                    else:
                        gaps[0] += PROJECT_CLOUD
                        self.assertNotIn(f"{kind} rules", risk["explanation"])
                    self.assertCountEqual(report["inspection_gaps"], gaps)
                    self.assertNotIn("private-competitor", run.stdout)
                    markdown = run_home(home, *args, cwd=project)
                    self.assertEqual((markdown.returncode, markdown.stderr), (2, closing_line(markdown.stdout)))
                    self.assertNotIn("private-competitor", markdown.stdout)
                    overview, details = with_claude_finding_titles(markdown.stdout).split("## Claude Code findings", 1)
                    title = "A hijacked agent could reach other people through your account."
                    tail = risk["explanation"]
                    self.assertIn(f"[{title}](#claude-code-finding-1)", overview)
                    self.assertIn(f"{title} {tail}".rstrip(), without_bold(details))

    # Why: #1748
    def test_unrelated_managed_process_rules_do_not_qualify_an_npm_allowance(self):
        path = self.config('{"permissions":{"defaultMode":"default","allow":["Bash(npm *)"]}}')
        for kind, rule in (("deny", "Bash(pkill *)"), ("ask", "Bash(kill *)"), ("deny", "Bash(killall *)")):
            policy = claude.ManagedDocument("file", self.root / "managed-settings.json", {"permissions": {kind: [rule]}})
            with self.subTest(kind=kind, rule=rule), patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                    claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                    claude, "read_managed_documents", return_value=[policy]):
                report = inspect([path], discovered=True, scopes=["user"], discovered_files={"settings-1": "~/.claude/settings.json"})
                risk, = self.findings_for_rule(report, "saved_approval")
                self.assertIn("npm", risk["explanation"])
                self.assertNotIn("managed settings", risk["explanation"])
                self.assertNotIn(f"{kind} rules that could", render(report))
