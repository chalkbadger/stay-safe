from itertools import permutations
import json
import re
from html import unescape

from stay_safe import claude_report
from stay_safe.report import render, render_all
from stay_safe.short_report import short_lines
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.overview_lists_findings_first.test_web_approvals import LOCK, settings
from tests.sharing_support import ASK_PUSH, PUBLISH_NEAR, NEAR, SHARE, SharingCase
from tests.support import agent_home, run_home


class InterpreterSharing(SharingCase):
    # Why: #1761
    def test_wildcard_interpreters_open_sharing_outside_auto(self):
        for command in ("python", "python3", "node", "ruby", "perl", "bash", "sh", "zsh"):
            for suffix in (" *", ":*"):
                rule = f"Bash({command}{suffix})"
                for mode in ("default", "manual", "acceptEdits", "auto"):
                    with self.subTest(rule=rule, mode=mode):
                        report = self.scan(settings(rule, defaultMode=mode))
                        self.assertEqual(SHARE in render(report), mode != "auto")
                        if mode != "auto":
                            self.assertIn(rule, report["risks"][0]["explanation"])
                            self.assertNotIn(NEAR, render(report))

    # Why: #1761
    def test_combined_reports_locate_the_interpreter_and_explain_narrowing(self):
        for mode in ("default", "acceptEdits"):
            for rule in ("Bash(python3 *)", "Bash(python3:*)"):
                report = self.scan(settings("Bash(git status)", rule, defaultMode=mode))
                location = "settings-1:permissions.allow.2"
                for fmt in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(mode=mode, rule=rule, fmt=fmt):
                        text = render_all([(self.report(QUIET), {}), (report, {})], fmt)
                        if fmt == "json":
                            first = json.loads(text)["reports"][1]["risks"][0]
                            self.assertEqual(first["entry"], location)
                            detail = str(first)
                        elif fmt == "sarif":
                            first = json.loads(text)["runs"][1]["results"][0]
                            self.assertEqual(first["locations"][0]["logicalLocations"][0]["fullyQualifiedName"], location)
                            detail = first["message"]["text"]
                        else:
                            if fmt == "html":
                                text = unescape(re.sub("<[^>]+>", "", text))
                            self.assertIn(SHARE, text.split("Codex configuration diagnostic")[0])
                            detail = text.split("Claude Code findings", 1)[1].split("Claude Code finding 2")[0]
                            self.assertIn(location, detail)
                        for phrase in (SHARE, rule, "running scripts", "Approve only needed scripts"):
                            self.assertIn(phrase, detail)

    # Why: #2014
    def test_a_file_approval_before_or_after_a_command_approval_gives_a_full_report(self):
        commands = ("Bash(python3 *)", "Bash(awk *)", "Bash(env *)", "Bash(xargs *)", "Bash(powershell *)",
                    "Bash(npx *)", "Bash(npm *)", "Bash(npm install *)", "PowerShell(*)")
        for command in commands:
            for mode in ("default", "auto", "bypassPermissions"):
                for rules in (("Write", command), (command, "Write")):
                    with self.subTest(rules=rules, mode=mode):
                        report = self.scan(settings(*rules, defaultMode=mode))
                        for fmt in ("markdown", "plain", "html"):
                            text = unescape(re.sub("<[^>]+>", "", render(report, fmt)))
                            self.assertIn("Claude Code finding 1", text)
                            for rule in rules if mode == "default" else ():
                                self.assertIn(rule, text)
                        if mode == "default":
                            self.assertTrue(report["risks"][0]["title"].startswith("A hijacked agent could "))
        text = render(self.scan(settings("Bash(python3 *)", "Write")))
        self.assertIn("Related examples", text.split("### Claude Code finding 1\n", 1)[1].split("### Claude Code finding 2\n")[0])

    # Why: #2023
    def test_credential_file_approvals_stay_visible_in_any_order_beside_a_command_approval(self):
        rules = ("Bash(python3 *)", "Write", "Read(~/.ssh/**)")
        for order in permutations(rules):
            with self.subTest(order=order):
                report = self.scan(settings(*order))
                self.assertEqual({risk["rule"] for risk in report["risks"]}, {"saved_approval", "file_grant"})
                grant, = self.findings_for_rule(report, "file_grant")
                self.assertIn("Read covers SSH", grant["explanation"])
                self.assertIn("Read your SSH keys", "\n".join(short_lines([(report, {})])[0]))
        for order in permutations(rules[:2]):
            with self.subTest(order=order):
                risk, = self.scan(settings(*order))["risks"]
                self.assertEqual(risk["rule"], "saved_approval")
                self.assertIn("Related examples", render(self.scan(settings(*order))))

    # Why: #1761, #1827
    def test_only_unblocked_unrestricted_approvals_count_even_in_the_sandbox(self):
        for spec in ("python3 scripts/check.py", "python3", "/bin/python3 *", "env python3 *", "py example.py *"):
            self.assertNotIn(SHARE, render(self.scan(settings(f"Bash({spec})"))))
        for rule in ("Bash", "Bash(*)"):
            report = self.scan(dict(settings(rule), sandbox=LOCK))
            self.assertEqual(report["risks"][0]["title"], SHARE)
        for command in ("npm", "python3"):
            data = settings(f"Bash({command} *)")
            self.assertIn(SHARE, render(self.scan(dict(data, sandbox=LOCK))))
            for kind in ("ask", "deny"):
                for block in ("Bash", "Bash(*)", f"Bash({command}:*)"):
                    blocked = settings(f"Bash({command} *)", **{kind: [block]})
                    self.assertNotIn(SHARE, render(self.scan(blocked)))

    # Why: #1761
    def test_discovery_applies_policy_and_selected_files_stay_independent(self):
        rule = "Bash(python3:*)"
        project = {"permissions": {"allow": [rule]}}
        user = settings(ask=["Bash(python3 *)"])
        self.assertNotIn(SHARE, render(self.discovery(user, project, {})))
        self.assertNotIn(SHARE, render(self.discovery(settings(defaultMode="auto"), project, {})))
        self.assertNotIn(SHARE, render(self.discovery(settings(defaultMode="auto"), settings(rule), {})))
        self.assertIn(SHARE, render(self.discovery(settings(), project, {})))
        policy = {"allowManagedPermissionRulesOnly": True}
        self.assertNotIn(SHARE, render(self.discovery(settings(), project, policy)))
        managed = render(self.discovery(user, {}, dict(policy, **project)))
        self.assertIn(SHARE, managed)
        self.assertIn("administrator", managed)
        home = agent_home(self.root, claude=json.dumps(settings()))
        folder = self.root / "project"
        (folder / ".claude").mkdir(parents=True)
        local = folder / ".claude" / "settings.local.json"
        local.write_text(json.dumps(project), encoding="utf-8")
        selected = claude_report.inspect([self.config(json.dumps(user), "blocked.json"), local])
        self.assertIn(SHARE, render(selected))
        self.assertIn("settings-2:permissions.allow.1", render(selected))
        run = run_home(home, "--agent", "claude", cwd=folder)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("settings.local.json", run.stdout)
        self.assertIn("Claude Code configuration diagnostic", run.stdout)
        self.assertNotIn(SHARE, run.stdout)

    # Why: #1762
    def test_auto_drops_and_restores_the_interpreter_in_combined_reports(self):
        for rule in ("Bash(python3 *)", "Bash(python3:*)"):
            report = self.scan(settings(rule, defaultMode="auto"))
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(rule=rule, fmt=fmt):
                    text = render_all([(self.report(QUIET), {}), (report, {})], fmt)
                    if fmt == "html":
                        text = unescape(re.sub("<[^>]+>", "", text))
                    text = text.replace("`", "")
                    self.assertNotIn("skip prompts when a command starts with python3", text)
                    self.assertIn("Claude Code drops allow rule 1 for python3 in auto mode", text)
                    self.assertIn("restores it when you leave", text)
                    self.assertIn("After you leave auto mode, a matched command can run other programs", text)
                    self.assertNotIn("A matched command can run other programs without a new Claude Code prompt", text)
                    self.assertIn("settings-1:permissions.allow.1", text)
                    if fmt not in ("json", "sarif"):
                        self.assertIn("Auto mode drops rule 1 for python3", text.split("Claude Code findings")[0])

    # Why: #1762
    def test_interpreter_wording_follows_discovery_and_selected_modes(self):
        rule = "Bash(python3 *)"
        auto = settings(defaultMode="auto")
        project = {"permissions": {"allow": [rule]}}
        dropped = "Claude Code drops allow rule 1"
        self.assertIn(dropped, render(self.discovery(auto, project, {})))
        self.assertIn(dropped, render(self.discovery({}, project, auto)))
        project_auto = settings(rule, defaultMode="auto")
        discovered = render(self.discovery(settings(), project_auto, {}))
        self.assertIn(SHARE, discovered)
        self.assertNotIn(dropped, discovered)
        self.assertNotIn("Auto mode drops rule 1", discovered)
        self.assertIn(dropped, render(self.scan(project_auto)))
        blocked = self.scan(settings(rule, defaultMode="auto", deny=["Bash"]))
        saved, = [risk for risk in blocked["risks"] if risk["rule"] == "saved_approval"]
        self.assertEqual(saved["title"], "A deny rule blocks all Bash commands, including allow rule 1 (starts with `python3`).")
        self.assertNotIn(dropped, render(blocked))
        manual = settings(rule, ask=[rule])
        self.assertEqual(self.scan(manual)["risks"], [])
        report = self.scan(settings(rule, defaultMode="auto"))
        risk, = [item for item in report["risks"] if item["rule"] == "saved_approval"]
        self.assertEqual(risk["entry"], "settings-1:permissions.allow.1")
        selected = self.scan(settings(rule, defaultMode="auto"), manual)
        text = render(selected)
        self.assertIn("Claude Code drops allow rule 1 in `settings-1`", text)
        self.assertNotIn("allow rule 1 in `settings-2`", text)
        self.assertNotIn(dropped, render(self.scan(settings("Bash(python3 check.py)", defaultMode="auto"))))

    # Why: #1762
    def test_auto_drops_interpreters_in_grouped_and_sharing_summaries(self):
        for other in ("Bash(git status)", "Bash(npm *)"):
            report = self.scan(settings("Bash(python3 *)", other, defaultMode="auto"))
            text = render(report)
            if other == "Bash(git status)":
                opening = text.split("Claude Code findings")[0]
                self.assertIn("Auto mode drops rule 1", opening)
                self.assertNotIn("covers every use of a program (`python3`)", opening)
            else:
                self.assertIn(SHARE, text)
                self.assertIn("Claude Code drops", report["risks"][0]["explanation"])
                self.assertIn("when you leave", report["risks"][0]["explanation"])

    # Why: #1771
    def test_auto_sharing_path_excludes_the_dropped_script_step(self):
        for rule in ("Bash(python3 *)", "Bash(python3:*)"):
            web = self.scan(settings("Bash(curl *)", rule, defaultMode="auto"))
            reminder = f"Outside auto mode, a script could still push. {NEAR}"
            self.assertEqual(render(web).count(reminder), 1)
            self.assertNotIn(NEAR, render(web).replace(reminder, ""))
            self.assertIn("restores it when you leave", render(web))
            mixed = self.scan(settings(rule, "Bash(curl http://localhost:*)", "Bash(npm *)", defaultMode="auto"))
            restored = [risk for risk in mixed["risks"] if "Claude Code drops" in risk["title"] + risk["explanation"]]
            self.assertEqual([risk["title"] for risk in restored], [SHARE])
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(rule=rule, fmt=fmt):
                    text = render_all([(self.report(QUIET), {}), (mixed, {})], fmt)
                    self.assertIn(SHARE, text)
                    self.assertIn("installing arbitrary packages", text)
                    self.assertNotIn("running scripts", text)
                    self.assertIn("restores the saved rules when you leave", text)

    # Why: #1771
    def test_restored_script_reminder_is_independent_of_publish_prompts(self):
        push, publish = "Bash(git push *)", "Bash(npm publish *)"
        for asks in ([], [push], [publish], [push, publish]):
            with self.subTest(asks=asks):
                report = self.scan(settings("WebFetch", "Bash(python3 *)", defaultMode="auto", ask=asks))
                restored, = [risk for risk in report["risks"] if "restores it when you leave" in risk["title"]]
                near = f"{ASK_PUSH} {PUBLISH_NEAR}" if push in asks else NEAR
                self.assertIn(f"Outside auto mode, a script could still push. {near}", restored["explanation"])
                self.assertNotIn("running scripts", render(report))
                self.assertNotIn(SHARE, render(report))

    # Why: #1878
    def test_open_command_runners_warn_and_respect_covered_prefixes(self):
        for program in ("awk", "env", "powershell"):
            for suffix in (" *", ":*"):
                rule = f"Bash({program}{suffix})"
                data = settings(rule)
                with self.subTest(rule=rule):
                    for report in (self.scan(data), self.discovery(data, {}, {}), self.discovery({}, data, {}),
                                   self.discovery({}, {}, data)):
                        self.assertIn("Run any code", "\n".join(short_lines([(report, {})])[0]))
                        for fmt in ("markdown", "json", "sarif"):
                            text = render(report, fmt)
                            self.assertIn(SHARE, text)
                            self.assertIn(rule, text)
                    for key in ("ask", "deny"):
                        block = {key: [f"Bash({program} *)"]}
                        held = self.scan(settings(rule, **block))
                        self.assertNotIn("Run any code", "\n".join(short_lines([(held, {})])[0]))
                        self.assertNotIn(SHARE, render(held))
                        separate = self.scan(data, settings(**block))
                        self.assertIn(SHARE, render(separate))

    # Why: #1827
    def test_code_approval_leads_in_discovery_and_private_reports(self):
        private = self.root / ".claude" / "settings.local.json"
        private.parent.mkdir(exist_ok=True)
        prefixes = ("python", "python3", "node", "ruby", "perl", "bash", "sh", "zsh",
                    "python3 -c", "python3 -m", "/usr/bin/python3", "python3.11",
                    "npx", "uvx", "uv run", "deno", "bun", "node -e", "bunx", "pnpm dlx")
        for rule in ["Bash", "Bash(*)", *(f"Bash({name}{end})" for name in prefixes for end in (" *", ":*"))]:
            for mode in ("manual", "acceptEdits"):
                data = settings(rule, defaultMode=mode)
                private.write_text(json.dumps(data), encoding="utf-8")
                reports = (self.discovery(data, {}, {}), self.discovery({}, data, {}),
                           self.discovery({}, {}, data), claude_report.inspect([private]))
                for scope, report in zip(("user", "project", "managed", "private"), reports):
                    with self.subTest(rule=rule, mode=mode, scope=scope):
                        opening, details = render(report).split("## Claude Code findings", 1)
                        self.assertIn(f"1. [{SHARE}](#claude-code-finding-1)", opening)
                        self.assertIn(SHARE, details.split("### Claude Code finding 2")[0])
                        first = json.loads(render(report, "json"))["risks"][0]
                        self.assertEqual(first["title"], SHARE)
                        self.assertNotIn(SHARE, first["explanation"])
                        self.assertIn("Approve only needed scripts", first["advice"])
                        if rule in ("Bash", "Bash(*)"):
                            self.assertIn("A web page could get Claude to share your project files.", first["explanation"])
                        message = json.loads(render(report, "sarif"))["runs"][0]["results"][0]["message"]["text"]
                        self.assertTrue(message.startswith(SHARE + " "), message)
                        self.assertEqual(message.count(SHARE), 1)

    # Why: #1827
    def test_code_requires_open_arguments_and_respects_the_saved_prefix(self):
        for command in ("python3 -m unittest", "python3 -c pass", "npx example *", "uvx example *",
                        "uv run example.py *", "bun run example *", "deno run example.ts *",
                        "node -e 1", "node -e 1 *", "node -e 1:*", "bunx example", "bunx example *",
                        "bunx example:*", "pnpm dlx example", "pnpm dlx example *", "pnpm dlx example:*",
                        "make *", "docker *", "pip install *", ":*", "env python3 *"):
            self.assertNotIn(SHARE, render(self.scan(settings(f"Bash({command})"))))
        for kind in ("ask", "deny"):
            for name, parent, narrower in (("node -e", "node", "node -e 1"),
                                           ("bunx", "bunx", "bunx example"),
                                           ("pnpm dlx", "pnpm", "pnpm dlx example")):
                for suffix in (" *", ":*"):
                    rule = f"Bash({name}{suffix})"
                    for block in (f"Bash({parent} *)", f"Bash({name}:*)", "Bash(*)"):
                        self.assertNotIn(SHARE, render(self.scan(settings(rule, **{kind: [block]}))))
                    report = self.scan(settings(rule, **{kind: [f"Bash({narrower} *)"]}))
                    self.assertEqual(report["risks"][0]["title"], SHARE)
            for rule, block in (("Bash", "Bash(*)"), ("Bash(*)", "Bash"), ("Bash(uv run *)", "Bash(uv:*)"),
                                ("Bash(python3 -c *)", "Bash(* -c *)"),
                                ("Bash(/usr/bin/python3 *)", "Bash(*/python3 *)"),
                                ("Bash(python3 -m:*)", "Bash(python3 *)"), ("Bash(npx *)", "Bash(npx:*)"),
                                ("Bash(/usr/bin/python3 *)", "Bash(/usr/bin/python3:*)")):
                self.assertNotIn(SHARE, render(self.scan(settings(rule, **{kind: [block]}))))
            for rule, block in (("Bash", "Bash(python3 *)"), ("Bash(python3 -c *)", "Bash(python3 -m *)"),
                                ("Bash(python3 *)", "Bash(env python3 *)"), ("Bash(npx *)", "Bash(npx example *)"),
                                ("Bash(/usr/bin/python3 *)", "Bash(python3 *)"), ("Bash(python3.11 *)", "Bash(python3 *)")):
                self.assertEqual(self.scan(settings(rule, **{kind: [block]}))["risks"][0]["title"], SHARE)

    # Why: #1827
    def test_auto_keeps_code_warnings_unless_the_drop_is_documented(self):
        for rule in ("Bash", "Bash(*)"):
            text = render(self.scan(settings(rule, defaultMode="auto")))
            self.assertNotIn(SHARE, text)
            self.assertIn("outside auto mode", text)
        for prefix in ("python3 -c", "python3 -m", "/usr/bin/python3", "npx", "uvx", "deno", "bun",
                       "python3.11", "uv run", "node -e", "bunx", "pnpm dlx"):
            for suffix in (" *", ":*"):
                with self.subTest(prefix=prefix, suffix=suffix):
                    report = self.scan(settings(f"Bash({prefix}{suffix})", defaultMode="auto"))
                    self.assertEqual(report["risks"][0]["title"], SHARE)
                    self.assertNotIn("Claude Code drops", render(report))

    # Why: #1973
    def test_saved_runners_and_blanket_powershell_follow_their_own_blocks(self):
        prefixes = ("xargs", "sudo", "cmd", "cmd.exe", "powershell.exe", "pwsh", ".venv/bin/python",
                    ".venv/Scripts/python.exe", "py", "php")
        rules = [f"Bash({name}{end})" for name in prefixes for end in (" *", ":*")]
        for rule in [*rules, "PowerShell", "PowerShell(*)"]:
            with self.subTest(rule=rule):
                report = self.scan(settings(rule))
                if rule.startswith("Bash("):
                    name = rule[5:-3]
                    lines, repairs = short_lines([(report, {})])
                    self.assertIn(f"every {name} command", "\n".join(lines))
                    self.assertEqual(repairs, {"--config file 1": [rule]})
                    self.assertIn(f"program: {name}", report["risks"][0]["configured_evidence"])
                for fmt in ("markdown", "html", "json", "sarif"):
                    text = render(report, fmt)
                    self.assertIn(SHARE, text)
                    self.assertIn(rule, text)
                for key in ("ask", "deny"):
                    block = "PowerShell" if rule.startswith("PowerShell") else rule.replace(":*", " *")
                    held = self.scan(settings(rule, **{key: [block]}))
                    self.assertNotIn(SHARE, render(held))
                    self.assertNotIn("Run any code", "\n".join(short_lines([(held, {})])[0]))
                if rule.startswith("PowerShell"):
                    self.assertIn(SHARE, render(self.scan(settings(rule, deny=["Bash"]))))

    # Why: #1973
    def test_auto_drops_blanket_powershell_and_interpreters_but_keeps_uncertain_runners(self):
        for rule in ("PowerShell", "PowerShell(*)", "Bash(python3 *)"):
            with self.subTest(rule=rule):
                report = self.scan(settings(rule, defaultMode="auto"))
                self.assertIn("Claude Code drops allow rule 1", render(report))
                self.assertNotIn(SHARE, render(report))
                self.assertIn(SHARE, render(self.discovery({}, settings(rule, defaultMode="auto"), {})))
        for name in ("sudo", "xargs", "py", ".venv/bin/python", ".venv/Scripts/python.exe",
                     "cmd", "cmd.exe", "powershell.exe", "pwsh", "php"):
            with self.subTest(name=name):
                text = render(self.scan(settings(f"Bash({name} *)", defaultMode="auto")))
                self.assertIn(SHARE, text)
                self.assertNotIn("Claude Code drops", text)

    # Why: #1972, #1973, #1986
    def test_saved_actions_follow_managed_policy_and_selected_snapshots(self):
        for rule, title in (("Read", "Read your SSH keys"), ("PowerShell", "Run any code"),
                            ("Bash(xargs:*)", "Run any code"), ("Bash(git reset *)", "Delete files"),
                            ("Bash(git push -f *)", "Publish code"), ("Bash(rsync *)", "Send your files out")):
            data = settings(rule)
            with self.subTest(rule=rule):
                for report in (self.discovery(data, {}, {}), self.discovery(settings(), data, {}),
                               self.discovery(settings(), {}, data)):
                    self.assertIn(title, "\n".join(short_lines([(report, {})])[0]))
                for key in ("ask", "deny"):
                    block = settings(**{key: [rule]})
                    for report in (self.discovery(block, data, {}), self.discovery(data, {}, block)):
                        self.assertNotIn(title, "\n".join(short_lines([(report, {})])[0]))
                    self.assertIn(title, "\n".join(short_lines([(self.scan(data, block), {})])[0]))

    # Why: #1973
    def test_saved_runner_row_tracks_the_existing_interpreter_across_modes(self):
        for mode in ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"):
            for rule in ("Bash(php *)", "PowerShell(*)"):
                with self.subTest(mode=mode, rule=rule):
                    report = self.scan(settings(rule, defaultMode=mode))
                    dropped = mode == "auto" and rule == "PowerShell(*)"
                    self.assertEqual("Run any code" in "\n".join(short_lines([(report, {})])[0]), not dropped)
                    self.assertEqual("Claude Code drops allow rule 1" in render(report), dropped)
                    self.assertNotIn("every Bash command", render(report))

    # Why: #1973, #1986
    def test_runner_hooks_and_narrow_blocks_leave_the_other_tool_alone(self):
        for rule, tool in (("PowerShell", "PowerShell"), ("Bash(xargs *)", "Bash")):
            for matcher in ("PowerShell", "Bash"):
                data = settings(rule)
                data["hooks"] = {"PreToolUse": [{"matcher": matcher, "hooks": [{"type": "command", "command": "fictional-hook"}]}]}
                report = self.scan(data)
                with self.subTest(rule=rule, matcher=matcher):
                    grant, = [risk for risk in report["risks"] if risk["rule"] == "saved_approval"]
                    answer = "We couldn't determine who decides." if matcher == tool else "Already approved."
                    self.assertEqual(grant["decision"], answer)
        for key in ("ask", "deny"):
            for spec, title in (("git clean", "Delete files"), ("git push -f", "Publish code"), ("rsync", "Send your files out")):
                data = settings(f"Bash({spec} *)", **{key: [f"Bash({spec})"]})
                with self.subTest(spec=spec, key=key):
                    self.assertIn(title, "\n".join(short_lines([(self.scan(data), {})])[0]))
        report = self.scan(settings("Bash(rsync *)"), settings())
        self.assertIn("file 1: rsync", "\n".join(short_lines([(report, {})])[0]))

    # Why: #1973
    def test_whole_project_python_runners_require_a_virtual_environment(self):
        for folder in ("venv", ".venv", "./venv", "./.venv"):
            for directory in ("bin", "Scripts"):
                for name in ("python", "python3", "python.exe"):
                    prefix = f"{folder}/{directory}/{name}"
                    for suffix in (" *", ":*"):
                        with self.subTest(prefix=prefix, suffix=suffix):
                            report = self.scan(settings(f"Bash({prefix}{suffix})"))
                            self.assertIn(SHARE, render(report))
                            lines, repairs = short_lines([(report, {})])
                            self.assertIn("Run any code", "\n".join(lines))
                            self.assertEqual(repairs, {"--config file 1": [f"Bash({prefix}{suffix})"]})
                            self.assertNotIn(SHARE, render(self.scan(settings(f"Bash({prefix} script.py{suffix})"))))
        for command in ("./bin/python *", "./project/Scripts/python.exe *", "./venv/bin/python3", "venv/bin/python3.11 *"):
            self.assertNotIn(SHARE, render(self.scan(settings(f"Bash({command})"))))
