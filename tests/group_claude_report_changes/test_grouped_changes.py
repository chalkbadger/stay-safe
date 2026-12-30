import json
import re

from tests.paste_support import check_sandbox
from tests.sharing_support import GIT_OPTIONS, PUBLISH
from tests.support import REPORT, ConfigCase, agent_home, copy_checkout, plugin_home, run_checkout, run_home, section

BASH_NOTE = "Bash rules match the command as written"
HOOK = {"type": "command", "command": "/usr/local/bin/guard.sh"}
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}


class GroupedChangesTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.home.mkdir()

    def settings_args(self, settings):
        return [arg for index, data in enumerate(settings, 1)
                for arg in ("--config", str(self.config(json.dumps(data), f"claude-{index}.json")))]

    def scan(self, *settings, output="markdown"):
        return run_home(self.home, "--agent", "claude", *self.settings_args(settings), "--format", output, cwd=self.root)

    def change_summary(self, markdown):
        return section(markdown, "What to change").split("\n\nstay-safe read", 1)[0]

    def finding_number(self, markdown, rule, entry):
        for match in re.finditer(r"(?ms)^### Claude Code finding (\d+)\n(.*?)(?=^### |\Z)", markdown):
            if re.search(r"Rule .*`" + re.escape(rule) + r"`.*`" + re.escape(entry) + r"`", match[2]):
                return int(match[1])
        self.fail(f"Missing finding {rule} at {entry}")

    def json_finding_number(self, report, rule, entry):
        return report["risks"].index(self.assert_finding(report, rule, entry)) + 1

    # Why: #1546
    def test_what_to_change_points_one_gemini_launch_to_its_own_fix(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text("{}", encoding="utf-8")
        (self.root / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.root,
                       STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        summary = self.change_summary(run.stdout)
        link = re.search(r"(?m)^See \[the fix in finding (\d+)\]\(#claude-code-finding-\1\)\.$", summary)
        self.assertIsNotNone(link, summary)
        self.assertNotIn("shared", summary)
        self.assertNotIn("own fix", summary)
        detail = run.stdout.split(f"### Claude Code finding {link[1]}\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Remove each listed option", detail)
        self.assertIn("Line 1 of `GEMINI.md`", detail)
        self.assertIn("`--yolo`", detail)

    # Why: #1546
    def test_what_to_change_points_mixed_launches_to_their_shared_fix(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text("{}", encoding="utf-8")
        (self.root / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
        (self.root / "Makefile").write_text("check:\n\tclaude --dangerously-skip-permissions -p fixture\n",
                                           encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.root,
                       STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        summary = self.change_summary(run.stdout)
        link = re.search(r"(?im)^.*\[(?:launch|removal) (?:fix|guidance|options|advice)\]\(#claude-code-finding-(\d+)\).*$", summary)
        self.assertIsNotNone(link, summary)
        self.assertRegex(link[0], r"(?i)shared")
        launches = re.findall(
            r"(?m)^\d+\. \[(?:Line 1 of `GEMINI.md`|Line 2 of `Makefile`)\]\(#claude-code-finding-(\d+)\)", run.stdout)
        self.assertEqual(len(launches), 2)
        self.assertEqual(run.stdout.count("[Options request launches without permission prompts]("), 1)
        for number in launches:
            self.assertIn(f"### Claude Code finding {number}\n\n**Launch without permission prompts**", run.stdout)
            self.assertIn(f"[{number}](#claude-code-finding-{number})", link[0])
            self.assertNotRegex(summary, rf"(?m)^.*#claude-code-finding-{number}\).+own fix")
        self.assertRegex(run.stdout.split(f"### Claude Code finding {link[1]}\n", 1)[1]
                         .split("\n### ", 1)[0], r"Remove (?:each|the) listed options?")

    # Why: #1599
    def test_what_to_change_links_the_codex_alias_and_shared_launch_advice(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        (self.root / "Makefile").write_text("check:\n\tclaude --dangerously-skip-permissions\n\tcodex --yolo\n",
                                           encoding="utf-8")
        for compact in (False, True):
            with self.subTest(compact=compact):
                if compact:
                    (self.root / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
                run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.root)
                self.assertEqual(run.returncode, 0, run.stderr)
                summary = self.change_summary(run.stdout)
                blocks = dict(re.findall(r"(?ms)^### Claude Code finding (\d+)\n(.*?)(?=^### |^## |\Z)", run.stdout))
                codex, = [number for number, detail in blocks.items() if "Line 3 of `Makefile`" in detail]
                self.assertIn(f"](#claude-code-finding-{codex})", summary)
                self.assertIn("`--yolo`", blocks[codex])
                claude, = [detail for detail in blocks.values() if "Line 2 of `Makefile`" in detail]
                self.assertIn('An administrator can set `permissions.disableBypassPermissionsMode` to '
                              '`"disable"` in managed settings', claude)
                self.assertNotIn("permissions.disableBypassPermissionsMode", blocks[codex])
                if compact:
                    link = re.search(r"(?i)shared \[launch fix\]\(#claude-code-finding-(\d+)\)", summary)
                    self.assertIsNotNone(link, summary)
                    self.assertIn("*What to do:* Remove the listed options and rescan.", blocks[link[1]])
                    self.assertNotIn("permissions.disableBypassPermissionsMode", blocks[link[1]])
                else:
                    self.assertIn("*What to do:* Remove `--dangerously-skip-permissions` and rescan.", claude)
                    self.assertIn("[Shared incident]", blocks[codex])

    # Why: #1478
    def test_what_to_change_names_the_failing_hook_and_links_its_finding_in_bypass_mode(self):
        bypass = {"defaultMode": "bypassPermissions"}
        cases = (
            (bypass, {}, True), ({**bypass, "deny": ["Monitor"]}, {}, True),
            (bypass, {"onFailure": "block"}, False), (bypass, {"command": "guard || true"}, False),
            (bypass, {"async": True}, False), ({"defaultMode": "default"}, {}, False),
        )
        for permissions, fields, should_edit in cases:
            with self.subTest(permissions=permissions, fields=fields):
                settings = self.home / ".claude"
                settings.mkdir(exist_ok=True)
                hook = {"type": "command", "command": "echo crashed >&2; exit 1", **fields}
                (settings / "settings.json").write_text(json.dumps({
                    "permissions": permissions, "skipDangerousModePermissionPrompt": True,
                    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [hook]}]},
                }), encoding="utf-8")
                run = run_home(self.home, cwd=self.root, STAY_SAFE_TEST_NO_NETWORK="1")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                summary = self.change_summary(run.stdout)
                steps = [line for line in summary.splitlines() if '`"onFailure": "block"`' in line]
                if should_edit:
                    finding = self.finding_number(run.stdout, "configured_program", "settings-1:hooks")
                    self.assertEqual(len(steps), 1, summary)
                    step, = steps
                    self.assertRegex(step, r"^\d+\. Set ")
                    self.assertIn("`~/.claude/settings.json`", step)
                    self.assertIn("`hooks.PreToolUse`, matcher group 1, hook 1", step)
                    self.assertTrue(step.endswith(f"Covers [finding {finding}](#claude-code-finding-{finding})."), step)
                    closing = summary.partition("\n\n")[2]
                    self.assertNotIn(f"#claude-code-finding-{finding})", closing)
                else:
                    self.assertEqual(steps, [])

    # Why: #1346
    def test_auto_findings_point_to_their_steps_in_selected_and_discovered_reports(self):
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text(json.dumps(AUTO), encoding="utf-8")
        for discovery in (False, True):
            with self.subTest(discovery=discovery):
                run = (run_home(self.home, "--agent", "claude", cwd=self.root)
                       if discovery else self.scan(AUTO))
                self.assertEqual(run.returncode, 2, run.stderr)
                process = self.finding_number(run.stdout, "unsandboxed_processes", "settings-1:permissions.defaultMode")
                detail = run.stdout.split(f"### Claude Code finding {process}\n", 1)[1].split("\n### ", 1)[0]
                path = "~/.claude/settings.json" if discovery else "<settings-1>"
                self.assertIn(f"*Change it:* Edit `permissions.deny` and `permissions.ask` in `{path}`. Keep any existing entries.", detail)
                self.assertIn(f"*Check:* Review `permissions.ask` and `permissions.deny` in `{path}`, then scan again.", detail)
                self.assertNotIn("#what-to-change", detail)
                permission_step = 2
                for rule, step in (
                    ("global_instructions_writable", 2 if discovery else 3),
                    ("auto_mode_pushes", permission_step),
                    ("auto_mode_deletes", permission_step),
                    ("auto_mode_plugin_installs", permission_step),
                ):
                    with self.subTest(rule=rule):
                        number = self.finding_number(run.stdout, rule, "settings-1:permissions.defaultMode")
                        detail = run.stdout.split(f"### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
                        reference = f"[What to change step {step}](#what-to-change)"
                        self.assertEqual(detail.count(reference), 1, detail)
                        self.assertNotIn("*Change it:*", detail)
                        self.assertNotIn("*Check:*", detail)

    # Why: #1346
    def test_saved_finding_links_to_the_numbered_step_after_the_bypass_step(self):
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--agent", "claude", "--save", cwd=self.root, env={"HOME": str(home)})
        self.assertEqual(run.returncode, 0, run.stderr)
        page = (checkout / REPORT).read_text(encoding="utf-8")
        heading = '<h2 id="what-to-change">What to change</h2>'
        self.assertEqual(page.count(heading), 1)
        summary = page.split(heading, 1)[1].split("<h2", 1)[0]
        instruction = "<li>Add the ask rules below"
        self.assertIn('"Edit(~/.claude/CLAUDE.md)"', summary)
        self.assertIn(instruction, summary)
        before, _, step = summary.partition(instruction)
        self.assertEqual(before.count("<li>"), 2)
        target = re.search(r'href="#(claude-code-finding-\d+)"', step.split("</li>", 1)[0])[1]
        detail = page.split(f'<h3 id="{target}">', 1)[1].split("<h3", 1)[0]
        self.assertIn('<a href="#what-to-change">What to change step 3</a>', detail)

    # Why: #1329
    def test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step(self):
        mode = "settings-1:permissions.defaultMode"
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"bypassPermissions"}}')
        (home / ".claude/CLAUDE.md").write_text("Project notes\n", encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        bypass = self.finding_number(run.stdout, "commands_without_prompts", mode)
        edit = self.finding_number(run.stdout, "global_instructions_writable", mode)
        opening = section(run.stdout, "What Claude can do without asking you")
        self.assertIn(f"Findings {bypass} and {edit} depend on that mode.", opening)
        steps = self.change_summary(run.stdout).splitlines()
        self.assertEqual(steps[0], "1. Set `permissions.defaultMode` to `default` in `~/.claude/settings.json`. "
                         f"Covers findings [{bypass}](#claude-code-finding-{bypass}) and "
                         f"[{edit}](#claude-code-finding-{edit}).")
        self.assertIn("3. Add the ask rules below", steps[2])
        self.assertEqual(check_sandbox(self, run.stdout)["permissions"]["ask"], ["Edit(~/.claude/CLAUDE.md)"])
        self.assertEqual(check_sandbox(self, run.stdout)["permissions"].get("defaultMode"), "default")
        self.assertTrue(steps[2].endswith(f"Covers [finding {edit}](#claude-code-finding-{edit})."), steps[2])
        detail = run.stdout.split(f"### Claude Code finding {edit}\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn("[What to change step 3](#what-to-change)", detail)

    # Why: #1249, #1266, #1273, #1367, #1508
    def test_markdown_groups_fixes_in_finding_order_and_links_the_rest(self):
        markdown = self.scan(AUTO).stdout
        summary = self.change_summary(markdown)
        mode = "settings-1:permissions.defaultMode"
        reads, processes, push, delete, plugins, edit, peers = [
            self.finding_number(markdown, rule, mode) for rule in (
                "unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes", "auto_mode_deletes",
                "auto_mode_plugin_installs", "global_instructions_writable", "auto_mode_peer_messages")]
        approval = self.finding_number(markdown, "saved_approval", "settings-1:permissions.allow.1")
        link = "#claude-code-finding-"
        steps, _, remaining = summary.partition("\n\n")
        subject_findings = {reads, processes, edit, push, delete, plugins, peers}
        numbered_link = rf"\[\d+\]\({link}\d+\)"
        subject_steps = []
        for ordinal, line in enumerate(steps.splitlines(), 1):
            number, _, step = line.partition(". ")
            self.assertEqual(number, str(ordinal))
            instruction, _, coverage = step.partition(" Covers ")
            links, period, note = coverage.partition(".")
            pairs = [(int(label), int(target)) for label, target in
                     re.findall(rf"\[(?:finding )?(\d+)\]\({link}(\d+)\)", links)]
            subject_links = [(label, target) for label, target in pairs
                             if label in subject_findings or target in subject_findings]
            if subject_links:
                self.assertEqual(period, ".")
                self.assertRegex(links, rf"^(?:\[finding \d+\]\({link}\d+\)|"
                                 rf"findings {numbered_link}(?:, {numbered_link})* and {numbered_link})$")
                subject_steps.append((instruction, subject_links, note))
        self.assertEqual(subject_steps, [
            ("Use the sandbox settings below in `<settings-1>`.", [(reads, reads), (processes, processes)], ""),
            ("Add the ask rules below "
             "to `permissions.ask` in `<settings-1>`.", [(push, push), (delete, delete), (plugins, plugins)], f" {BASH_NOTE}."),
            ("Add `Edit(~/.claude/CLAUDE.md)` to `permissions.ask` in your user settings.", [(edit, edit)], ""),
            ('Set `autoMode.classifyAllShell` to `true` in your user settings, or set `crossSessionInbound` to `"refuse"` there.',
             [(peers, peers)], ""),
        ])
        approval_link = f"]({link}{approval})"
        self.assertEqual(summary.count(approval_link), 1)
        settings = check_sandbox(self, summary)
        self.assertEqual(settings["permissions"], {"deny": ["Read(~/.ssh/**)", "Read(~/.aws/**)"], "ask": [
            "Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)", *GIT_OPTIONS, *PUBLISH,
            "Bash(rm *)", "Bash(claude plugin*)"]})
        self.assertEqual(remaining.split("\n\n")[0], f"See [the fix in finding {approval}]({link}{approval}).")

    # Why: #1249, #1266, #1273, #1367
    def test_json_keeps_independent_snapshots_and_deduplicates_user_rules(self):
        second = {"permissions": {"defaultMode": "auto"}}
        report = json.loads(self.scan(AUTO, second, output="json").stdout)
        changes = report["grouped_changes"]
        subject_edits = [edit for edit in changes["edits"]
                         if edit["file"] in ("settings-1", "settings-2", "user settings")
                         and edit["setting"] in ("sandbox", "permissions.ask")]
        self.assertEqual([(edit["file"], edit["setting"]) for edit in subject_edits],
                         [("settings-1", "sandbox"), ("settings-2", "sandbox"), ("user settings", "permissions.ask"),
                          ("settings-1", "permissions.ask"), ("settings-2", "permissions.ask")])
        ask_edits = [edit for edit in subject_edits if edit["setting"] == "permissions.ask"]
        mode = "permissions.defaultMode"
        file_1, file_2 = f"settings-1:{mode}", f"settings-2:{mode}"
        expected_ask_edits = [
            ("user settings", ["Edit(~/.claude/CLAUDE.md)"],
             [self.json_finding_number(report, "global_instructions_writable", entry) for entry in (file_1, file_2)]),
            *[(file, ["Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)", *GIT_OPTIONS, *PUBLISH, "Bash(rm *)", "Bash(claude plugin*)"],
               [self.json_finding_number(report, rule, f"{file}:{mode}") for rule in ("auto_mode_pushes", "auto_mode_deletes", "auto_mode_plugin_installs")])
              for file in ("settings-1", "settings-2")],
        ]
        subject_findings = {number for _, _, numbers in expected_ask_edits for number in numbers}
        self.assertEqual([(edit["file"], edit["rules"], [number for number in edit["findings"] if number in subject_findings])
                          for edit in ask_edits], expected_ask_edits)
        self.assertEqual(sorted([number for edit in changes["edits"] for number in edit["findings"]]
                                + changes["individual_findings"]), list(range(1, len(report["risks"]) + 1)))
        own_individual = [
            self.json_finding_number(report, "saved_approval", "settings-1:permissions.allow.1"),
            self.json_finding_number(report, "auto_mode_peer_messages", file_1),
        ]
        self.assertEqual([number for number in changes["individual_findings"] if number in own_individual],
                         own_individual)

    # Why: #1266
    def test_sandbox_change_covers_the_process_finding_for_its_own_file(self):
        settings = (AUTO, {"permissions": {"defaultMode": "auto"}})
        report = json.loads(self.scan(*settings, output="json").stdout)
        sandbox_edits = [edit for edit in report["grouped_changes"]["edits"] if edit["setting"] == "sandbox"]
        self.assertEqual([(edit["file"], edit["findings"]) for edit in sandbox_edits], [
            (file, [self.json_finding_number(report, rule, f"{file}:permissions.defaultMode")
                    for rule in ("unsandboxed_reads", "unsandboxed_processes")])
            for file in ("settings-1", "settings-2")
        ])

    # Why: #1317
    def test_discovery_sandbox_step_names_the_file_that_sets_enabled(self):
        (self.root / ".claude").mkdir()
        for mode, status in (("bypassPermissions", 0), ("auto", 2)):
            user_settings = {"permissions": {"defaultMode": mode}}
            (self.home / ".claude").mkdir(exist_ok=True)
            (self.home / ".claude/settings.json").write_text(json.dumps(user_settings), encoding="utf-8")
            for sandbox, source, path in (
                ({"enabled": False}, "settings-2", ".claude/settings.json"),
                ({}, "settings-1", "~/.claude/settings.json"),
            ):
                self.config(json.dumps({"sandbox": sandbox}), ".claude/settings.json")
                with self.subTest(mode=mode, sandbox=sandbox, format="markdown"):
                    run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.root)
                    self.assertEqual(run.returncode, status, run.stderr)
                    summary = self.change_summary(run.stdout)
                    self.assertIn(f"sandbox settings below in `{path}`.", summary)
                    opening = run.stdout.split("\n## Claude Code findings\n", 1)[0]
                    self.assertEqual(opening.count('"enabled":true'), 1, opening)
                    number = self.finding_number(run.stdout, "unsandboxed_reads", "settings-1:permissions.defaultMode")
                    detail = run.stdout.split(f"### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
                    step, = [line for line in summary.splitlines() if "sandbox settings below" in line]
                    check_sandbox(self, summary)
                    self.assertIn(f"#claude-code-finding-{number})", step)
                    self.assertIn(f"*Change it:* Use [What to change step {step.split('.')[0]}](#what-to-change) in `{path}`.", detail)
                    self.assertIn(f"*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in `{path}`.",
                                  detail)
                with self.subTest(mode=mode, sandbox=sandbox, format="json"):
                    run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.root)
                    self.assertEqual(run.returncode, status, run.stderr)
                    report = json.loads(run.stdout)
                    rules = ["unsandboxed_reads"]
                    if mode == "auto":
                        rules.append("unsandboxed_processes")
                    covered = [self.json_finding_number(report, rule, "settings-1:permissions.defaultMode")
                               for rule in rules]
                    edits = report["grouped_changes"]["edits"]
                    self.assertEqual([(edit["file"], edit["findings"]) for edit in edits if edit["setting"] == "sandbox"],
                                     [(source, sorted(covered))])

    # Why: #1266
    def test_markdown_states_the_bash_rule_limit_once_and_keeps_each_findings_examples(self):
        markdown = self.scan(AUTO).stdout
        self.assertEqual(markdown.count(BASH_NOTE), 1)
        examples = {
            "unsandboxed_processes": ("`Bash(pkill *)` and `Bash(killall *)`",
                                      "These rules can't see commands inside a script"),
            "auto_mode_pushes": ("`git -C <folder> push`", "a git alias", "`gh api`"),
            "auto_mode_deletes": ("`git worktree remove`", "`find -delete`"),
            "auto_mode_plugin_installs": ("`~/.claude/settings.json`", "plugin files", "script"),
        }
        for rule, phrases in examples.items():
            number = self.finding_number(markdown, rule, "settings-1:permissions.defaultMode")
            detail = markdown.split(f"### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
            for phrase in phrases:
                self.assertIn(phrase, detail)

    # Why: #1266, #1367
    def test_bash_note_stays_in_the_first_finding_when_no_change_adds_bash_rules(self):
        config = {"permissions": {"defaultMode": "auto", "ask": [
            "Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)", "Bash(gh release create *)", *GIT_OPTIONS, *PUBLISH, "Bash(rm *)", "Bash(claude plugin*)"]}}
        markdown = self.scan(config, config).stdout
        self.assertNotIn(BASH_NOTE, self.change_summary(markdown))
        number = self.finding_number(markdown, "unsandboxed_processes", "settings-1:permissions.defaultMode")
        detail = markdown.split(f"### Claude Code finding {number}\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn(BASH_NOTE, detail)
        other = self.finding_number(markdown, "unsandboxed_processes", "settings-2:permissions.defaultMode")
        other_detail = markdown.split(f"### Claude Code finding {other}\n", 1)[1].split("\n### ", 1)[0]
        self.assertIn("These rules can't see commands inside a script", other_detail)
        self.assertEqual(markdown.count(BASH_NOTE), 1)

    # Why: #1266
    def test_saved_page_links_the_bash_hook_matcher_edit_only_when_monitor_is_missing(self):
        checkout = copy_checkout(self.root / "checkout")
        for matcher in ("Bash", "Bash|Monitor"):
            with self.subTest(matcher=matcher):
                config = {**AUTO, "hooks": {"PreToolUse": [{"matcher": matcher, "hooks": [HOOK]}]}}
                markdown = self.scan(config).stdout
                number = self.finding_number(markdown, "configured_program", "settings-1:hooks")
                result = run_checkout(checkout, "--agent", "claude", *self.settings_args([config]), "--save",
                                      cwd=self.root, env={"HOME": str(self.home)})
                self.assertEqual(result.returncode, 2, result.stderr)
                page = (checkout / REPORT).read_text(encoding="utf-8")
                summary = page.split(">What to change</h2>", 1)[1].split("<h2", 1)[0]
                step = ("Include <code>Monitor</code> in each <code>PreToolUse</code> matcher with "
                        "<code>Bash</code> and without <code>Monitor</code> "
                        "(such as <code>Bash|Monitor</code>) in <code>&lt;settings-1&gt;</code>, or add "
                        "<code>Monitor</code> to <code>permissions.deny</code>.")
                link = f'<a href="#claude-code-finding-{number}">finding {number}</a>'
                if matcher == "Bash":
                    self.assertIn(f"{step} Covers {link}.", summary)
                else:
                    self.assertNotIn(step, summary)
                    self.assertIn(f'<a href="#claude-code-finding-{number}">{number}</a>', summary)

    # Why: #1266
    def test_auto_mode_monitor_edit_covers_each_bash_matcher_group(self):
        config = {**AUTO, "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [HOOK]}] * 2}}
        summary = self.change_summary(self.scan(config).stdout)
        self.assertIn("Include `Monitor` in each `PreToolUse` matcher with `Bash` and without `Monitor`", summary)

    # Why: #1266
    def test_auto_mode_keeps_the_plugin_hook_with_a_monitor_gap_on_the_closing_line(self):
        hooks = {"PreToolUse": [{"matcher": "Bash", "hooks": [HOOK]}]}
        home = plugin_home(self.root, AUTO, hooks)
        result = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root)
        self.assertEqual(result.returncode, 2, result.stderr)
        number = self.finding_number(result.stdout, "configured_program", "plugin-1:hooks")
        summary = self.change_summary(result.stdout)
        self.assertIn("this matcher includes `Bash` and omits `Monitor`", section(result.stdout, "Claude Code findings"))
        self.assertNotIn("Include `Monitor`", summary)
        closing = summary.split("\n\n")[1]
        approval = self.finding_number(result.stdout, "saved_approval", "settings-1:permissions.allow.1")
        first, second = sorted((approval, number))
        self.assertEqual(closing, f"See findings [{first}](#claude-code-finding-{first}) "
                         f"and [{second}](#claude-code-finding-{second}).")

    # Why: #1266, #1282, #1329
    def test_bypass_change_comes_first_for_a_known_settings_file(self):
        config = {"permissions": {"defaultMode": "bypassPermissions"}}
        discovery = self.root / "discovery"
        discovery.mkdir()
        home = agent_home(discovery, claude=json.dumps(config))
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=self.root).stdout
        entry = "settings-1:permissions.defaultMode"
        bypass = self.finding_number(markdown, "commands_without_prompts", entry)
        edit = self.finding_number(markdown, "global_instructions_writable", entry)
        summary = self.change_summary(markdown).splitlines()
        self.assertEqual(summary[0], "1. Set `permissions.defaultMode` to `default` in `~/.claude/settings.json`. "
                         f"Covers findings [{bypass}](#claude-code-finding-{bypass}) and "
                         f"[{edit}](#claude-code-finding-{edit}).")
        self.assertRegex(summary[1], r"^2\. (?:Use|In WSL2, use) the sandbox settings below")
        self.assertTrue(summary[2].startswith("3. Add the ask rules below"), summary[2])
        self.assertEqual(check_sandbox(self, markdown)["permissions"]["ask"], ["Edit(~/.claude/CLAUDE.md)"])
        snapshot = self.scan(config).stdout
        number = self.finding_number(snapshot, "commands_without_prompts", entry)
        self.assertTrue(self.change_summary(snapshot).split("\n\n")[1].endswith(f"See [the fix in finding {number}](#claude-code-finding-{number})."))
        self.assertNotIn("Set `permissions.defaultMode`", self.change_summary(snapshot))
