import json
import re
import shutil

from scripts.report_size import FIXTURES, findings, sentences, without_link_targets, write_project
from stay_safe import claude_report
from stay_safe.report import render
from tests.chalkbadger_signature_support import signed_data
from tests.support import ROOT, ConfigCase, run_home, without_rule_links
from tests.paste_support import paste_settings


TITLE = "Claude can stop your programs or end your desktop session."
OPENING = "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking."


FIXTURE_EXIT_STATUS = {
    "cc-auto.json": 2,
    "cc-bypass.json": 2,
    "cc-default.json": 0,
    "cc-discovery.project": 2,
    "cc-hooks-mcp.json": 2,
    "cc-http-hook-allowlist.json": 2,
    "cc-multi-warning.project": 2,
    "cc-pretool-hooks.json": 0,
    "codex-default.toml": 2,
    "codex-profile.toml": 2,
    "codex-ww.toml": 2,
}


def finding_sentences(text):
    text = re.sub(r"(?m)^\*(?:Check|What to check|What to do|Evidence|How it has gone wrong):\* *", "", text)
    for sentence in sentences(without_link_targets(text).replace("**", "")):
        if sentence:
            yield sentence.replace("`", "")


def shared_repeats(missing, visible, shared):
    auto = "This file selects auto mode, where a classifier, not you, approves Bash commands."
    bypass = "This file selects bypassPermissions, where Bash commands run without asking you."
    mode_summary = {
        "In auto mode, a classifier, not you, approves Bash commands.": auto,
        "This file selects bypassPermissions.": bypass,
        auto: auto,
        bypass: bypass,
        "The Bash sandbox is off.": "The Bash sandbox is off.",
    }
    repeats = {sentence for sentence, summary in mode_summary.items() if summary in shared or sentence in shared}
    bash_limit = "Bash rules match the command as written."
    if bash_limit in shared:
        for sentence in missing:
            if sentence.startswith(bash_limit[:-1] + ", so "):
                remainder = sentence.removeprefix(bash_limit[:-1] + ", so ")
                if remainder[:1].upper() + remainder[1:] in visible:
                    repeats.add(sentence)
    return repeats


class FormatTests(ConfigCase):
    def assert_finding_opening(self, title, block, exported, sarif):
        opening = re.split(r"(?m)^\*(?:How it has gone wrong|Evidence|What to do|Change it|Rule)", block, 1)[0]
        for sentence in filter(None, sentences(f"{title}\n{opening}".replace("**", ""))):
            self.assertIn(sentence.replace("`", ""), exported.replace("`", ""))
            self.assertIn(sentence.replace("`", ""), sarif.replace("`", ""))

    # Why: #1268, #1381
    def test_auto_and_bypass_snapshot_labels_stay_outside_exported_titles(self):
        fixtures = ROOT / "tests" / "report_size_fixtures"
        args = ("--agent", "claude", "--config", str(fixtures / "cc-auto.json"),
                "--config", str(fixtures / "cc-bypass.json"))
        markdown, report, sarif = (run_home(self.root, *args, "--format", fmt).stdout
                                   for fmt in ("markdown", "json", "sarif"))
        report = json.loads(report)
        results = json.loads(sarif)["runs"][0]["results"]
        reads = "Unsandboxed Bash commands can read your credentials and change or delete your files."
        for number, mode in enumerate(("auto", "bypassPermissions"), 1):
            entry = f"settings-{number}:permissions.defaultMode"
            self.assertIn(f"{number + 1}. [Read credentials and change files](#claude-code-finding-{number + 1}) In `settings-{number}`.",
                          markdown.splitlines())
            rewrite = "Claude can rewrite `~/.claude/CLAUDE.md` without asking."
            for rule, title in (("unsandboxed_reads", reads), ("global_instructions_writable", rewrite)):
                with self.subTest(mode=mode, rule=rule):
                    self.assert_finding(report, rule, entry, title=title)
                    result, = (item for item in results if item["ruleId"] == rule
                               and item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry)
                    self.assertTrue(result["message"]["text"].startswith(f"{title} "))

    # Why: #1345, #1381
    def test_auto_mode_cleanup_has_the_same_title_and_opening_in_each_format(self):
        config = self.config('{"permissions": {"defaultMode": "auto"}}', "settings.json")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertEqual(result.returncode, 2, result.stderr)
            formats[name] = result.stdout

        markdown = without_rule_links(formats["markdown"])
        numbered = re.search(rf"(?m)^\d+\. \[Stop programs\]\(#claude-code-finding-(\d+)\)$", markdown)
        self.assertIsNotNone(numbered, markdown)
        start = f"### Claude Code finding {numbered[1]}\n\n"
        self.assertIn(f"{start}**{TITLE}** {OPENING}", markdown)
        self.assertIn("*Rule `unsandboxed_processes`", markdown.split(start)[1].split("\n### ", 1)[0])

        finding, = self.findings_for_rule(json.loads(formats["json"]), "unsandboxed_processes")
        sarif_result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                         if item["ruleId"] == "unsandboxed_processes")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), TITLE)
            self.assertTrue(finding["explanation"].startswith(OPENING), finding)
        with self.subTest(format="sarif"):
            message = sarif_result["message"]["text"]
            self.assertTrue(message.startswith(f"{TITLE} {OPENING}"), message)

    # Why: #1345, #1381
    def test_codex_inherited_environment_has_the_same_title_and_opening_in_each_format(self):
        title = "By default, Codex passes environment variables to the commands it runs."
        opening = ("For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
                   "the token has permission to read.")
        config = self.config('sandbox_mode = "read-only"\napproval_policy = "on-request"\n[features]\napps = false\n',
                             "config.toml")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "codex", "--config", str(config), "--format", name)
            self.assertEqual(result.returncode, 0, result.stderr)
            formats[name] = result.stdout

        self.assertIn(f"**{title}** {opening}", formats["markdown"])
        finding, = self.findings_for_rule(json.loads(formats["json"]), "environment_inheritance")
        result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "environment_inheritance")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), title)
            self.assertEqual(finding["explanation"], opening)
        with self.subTest(format="sarif"):
            message = result["message"]["text"]
            self.assertEqual(message, f"{title} {opening}")


    # Why: #1345, #1381
    def test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports(self):
        config = ROOT / "tests" / "report_size_fixtures" / "cc-pretool-hooks.json"
        title = "Two hooks can block or change a matching tool call, or approve it without asking you."
        opening = "Before the tool runs, each matching hook receives its name and arguments."
        outputs = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertEqual(result.returncode, 0, result.stderr)
            outputs[name] = result.stdout

        self.assertIn(f"2. [Attempt to run command hooks](#claude-code-finding-2)", outputs["markdown"])
        self.assertIn(f"### Claude Code finding 2\n\n**{title}** {opening}", outputs["markdown"])
        risk, = self.findings_for_rule(json.loads(outputs["json"]), "configured_program")
        result, = (item for item in json.loads(outputs["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "configured_program")
        message = result["message"]["text"]
        (heading, block), = next(blocks for (rule, _), blocks in findings(
            without_rule_links(outputs["markdown"])).items() if rule == "configured_program")
        self.assertEqual(risk["title"], title)
        self.assertEqual(heading, "Attempt to run command hooks")
        self.assert_finding_opening(title, block, f"{risk['title']} {risk['explanation']}", message)
        self.assertNotIn(title, risk["explanation"])
        self.assertNotIn("can also block or change a matching tool call", risk["explanation"])
        for hook in (2, 3):
            heading = f"**Hook {hook} can run before Claude uses a tool.**"
            edit = f"**Where to edit:** `<settings-1>`, under `hooks.PreToolUse`, matcher group 1, hook {hook}."
            self.assertIn(heading, block)
            self.assertIn(edit, block)
            for text in (risk["explanation"], message):
                self.assertIn(edit, text)


    # Why: #1345, #1381
    def test_all_fixture_opening_sentences_appear_in_json_and_sarif(self):
        for name, markdown, json_risks, sarif_risks, _ in self.fixture_findings():
            for key, blocks in markdown.items():
                with self.subTest(fixture=name, finding=key):
                    (title, block), = blocks
                    self.assert_finding_opening(title, block, json_risks[key], sarif_risks[key])
                    if name == "cc-hooks-mcp.json" and key[0] == "configured_program":
                        self.assertNotIn("can also block or change a matching tool call", json_risks[key])
                        self.assertNotIn("can also block or change a matching tool call", sarif_risks[key])

    # Why: #1381
    def test_all_exported_fixture_finding_sentences_appear_in_markdown(self):
        for name, markdown, json_risks, sarif_risks, (overview, numbered) in self.fixture_findings():
            shared = set(finding_sentences(overview))
            for key, blocks in markdown.items():
                (title, block), = blocks
                visible = set(finding_sentences(f"{title}\n{block}"))
                shared_edits = set()
                edits = {
                    "auto_mode_pushes": ("git push *", "gh pr create *", "gh pr merge *", "gh release create *"),
                    "auto_mode_deletes": ("rm *",),
                    "auto_mode_plugin_installs": ("claude plugin*",),
                }
                if key[0] in edits:
                    step = re.search(r"Follow \[What to change step (\d+)\]\(#what-to-change\)", block)[1]
                    self.assertEqual(step, "2")
                    self.assertEqual(overview.count("\n## What to change\n"), 1)
                    steps = overview.split("\n## What to change\n", 1)[1].strip().split("\n\n", 1)[0].splitlines()
                    change_line = steps[int(step) - 1]
                    self.assertTrue(change_line.startswith(f"{step}. Add "))
                    self.assertIn("Covers findings [3](#claude-code-finding-3), [4](#claude-code-finding-4) "
                                  "and [5](#claude-code-finding-5).", change_line)
                    self.assertTrue(numbered[str(3 + list(edits).index(key[0]))].strip().startswith(f"**{title}**"))
                    self.assertIn("to `permissions.ask` in `<settings-1>`.", change_line)
                    commands = [f"Bash({command})" for command in edits[key[0]]]
                    change, = [sentence for sentence in shared if sentence.startswith("Add the ask rules below")]
                    self.assertTrue(change.endswith(" to permissions.ask in <settings-1>."), change)
                    asks = paste_settings(overview)["permissions"]["ask"]
                    self.assertIn("the ask rules below", change_line)
                    for command in commands:
                        self.assertEqual(change_line.count(f"`{command}`"), 0)
                        self.assertEqual(change.count(command), 0)
                        self.assertEqual(asks.count(command), 1)
                        self.assertNotIn(command, block.replace("`", ""))
                    rules = " and ".join([", ".join(commands[:-1]), commands[-1]]) if len(commands) > 1 else commands[0]
                    outcome, = [sentence for sentence in visible if sentence.startswith("Claude Code normally asks before ")]
                    sentence = f"Add {rules} to permissions.ask so {outcome}"
                    self.assertIn(sentence, set(finding_sentences(sarif_risks[key])))
                    shared_edits.add(sentence)
                    if key[0] == "auto_mode_pushes":
                        extra = ["Bash(git -* push)", "Bash(git -* push *)", "Bash(npm publish *)",
                                 "Bash(npm -* publish)", "Bash(npm -* publish *)"]
                        for ask in extra:
                            self.assertEqual(asks.count(ask), 1)
                            self.assertNotIn(ask, block.replace("`", ""))
                        shared_edits.add("Also add " + ", ".join(extra[:-1]) + " and " + extra[-1] + " to permissions.ask.")
                if key[0] == "project_checks_off_launch":
                    location = {"project-package.json:launch-1": "Script 1 in `package.json`",
                                "project-package.json:launch-3": "Script 2 in `package.json`"}[key[1]]
                    self.assertEqual(title, f"{location} can start Claude Code without permission prompts.")
                    self.assertTrue(block.startswith(f"**{title}**"))
                    self.assertNotIn("requests a Claude Code launch without permission prompts", block)
                    flags = ["--dangerously-skip-permissions"]
                    if location.startswith("Script 1 "):
                        flags.append("--permission-mode=bypassPermissions")
                    repair = " and ".join(f"`{flag}`" for flag in flags)
                    self.assertIn(f"Remove {repair} and rescan.", block)
                    request = (location.replace("`", "") + " requests a Claude Code launch without permission prompts "
                               + f"({', '.join(flags)}).")
                    for export in (json_risks[key], sarif_risks[key]):
                        self.assertIn(request, set(finding_sentences(export)))
                    shared_edits.add(request)
                if name == "cc-multi-warning.project" and key == ("saved_approval", "settings-1:permissions.allow.2"):
                    scope = ("An allow rule can cover more than the command you remember. A rule for a program you use to "
                             "download a file can cover uploads too. Sandbox restrictions still apply when the command runs sandboxed.")
                    self.assertEqual(numbered["3"].count(scope), 1)
                    self.assertNotIn(scope, block)
                    for export in (json_risks[key], sarif_risks[key]):
                        self.assertIn(scope, export)
                    visible.update(finding_sentences(scope))
                    visible.update({"Claude Code may not load this settings file."}.intersection(finding_sentences(numbered["3"])))
                bypass_control = ('An administrator can set permissions.disableBypassPermissionsMode to "disable" in '
                                  "managed settings to turn off Claude Code's bypass mode.")
                for target in re.findall(r"\[(?:launch|bypass) guidance\]\(#(?:claude-code-)?finding-(\d+)\)", block):
                    visible.update({bypass_control}.intersection(finding_sentences(numbered[target])))
                for fmt, exported in (("json", json_risks[key]), ("sarif", sarif_risks[key])):
                    with self.subTest(fixture=name, finding=key, format=fmt):
                        missing = set(finding_sentences(exported)) - visible
                        self.assertEqual(missing - shared_repeats(missing, visible, shared),
                                         shared_edits if fmt == "sarif" or key[0] == "project_checks_off_launch" else set())

    # Why: #1381
    def test_mixed_hooks_report_the_startup_output_warning_once(self):
        config = FIXTURES / "cc-hooks-mcp.json"
        warning = ("When the `SessionStart` hook at matcher group 1, hook 1 exits with code 0, what it prints as "
                   "plain text is added to Claude's context, so it can tell Claude to install or run something. "
                   "Claude may follow it without asking you, depending on your permission settings.")
        key = ("configured_program", "settings-1:hooks")
        markdown, json_risks, sarif_risks, _ = self.scan_findings(config, 2)
        (_, block), = markdown[key]
        for fmt, text in (("markdown", block), ("json", json_risks[key]), ("sarif", sarif_risks[key])):
            with self.subTest(format=fmt):
                self.assertIn(warning, text)
                for sentence in sentences(warning):
                    self.assertEqual(text.count(sentence), 1, text)

    # Why: #1389
    def test_single_pretool_hook_finding_uses_the_same_words_in_exports(self):
        hook = {"type": "command", "command": "synthetic-hook"}
        hooks = {"PreToolUse": [{"matcher": "Bash|Monitor", "hooks": [hook]}]}
        self.assert_command_hook_words(
            hooks, "Hook 1 can block or change a matching tool call, or approve it without asking you.",
        )

    # Why: #1389
    def test_two_pretool_hooks_and_startup_hook_finding_use_the_same_words_in_exports(self):
        hook = {"type": "command", "command": "synthetic-hook"}
        title = "Two hooks can block or change a matching tool call, or approve it without asking you."
        warning = ("When the `SessionStart` hook at matcher group 1, hook {} exits with code 0, what it prints as "
                   "plain text is added to Claude's context, so it can tell Claude to install or run something. "
                   "Claude may follow it without asking you, depending on your permission settings.")
        for count in (1, 2):
            with self.subTest(startup_hooks=count):
                hooks = {"PreToolUse": [{"matcher": "Bash|Monitor", "hooks": [hook, hook]}],
                         "SessionStart": [{"hooks": [hook] * count}]}
                warnings = [warning.format(position) for position in range(1, count + 1)]
                self.assert_command_hook_words(hooks, title, warnings)

    def assert_command_hook_words(self, hooks, title, warnings=()):
        config = self.config(json.dumps({"hooks": hooks}), "cc-test.json")
        markdown, json_risks, sarif_risks, _ = self.scan_findings(config, 0)
        key = ("configured_program", "settings-1:hooks")
        (heading, block), = markdown[key]
        self.assertEqual(heading, title)
        visible = set(finding_sentences(f"{heading}\n{block}"))
        locations = [
            f"**Where to edit:** `<settings-1>`, under `hooks.{event}`, matcher group 1, hook {position}."
            for event, (group,) in hooks.items()
            for position in range(1, len(group["hooks"]) + 1)
        ]
        for fmt, text in (("markdown", f"{heading}\n{block}"), ("json", json_risks[key]), ("sarif", sarif_risks[key])):
            with self.subTest(format=fmt):
                self.assertIn(title, text)
                for warning in warnings:
                    self.assertIn(warning, text)
                if fmt != "markdown":
                    opening = block.split("\n\n", 1)[0]
                    self.assertLessEqual(set(finding_sentences(opening)), set(finding_sentences(text)))
                self.assertEqual(set(finding_sentences(text)) - visible, set())
                for location in locations:
                    self.assertIn(location, text)

    def fixture_findings(self):
        self.assertEqual({p.name for p in FIXTURES.iterdir() if p.is_dir() or p.suffix in (".json", ".project", ".toml")},
                         FIXTURE_EXIT_STATUS.keys())
        for name, status in FIXTURE_EXIT_STATUS.items():
            markdown, json_risks, sarif_risks, shared = self.scan_findings(FIXTURES / name, status)
            if name == "codex-profile.toml":
                self.assertEqual(markdown.keys(), {
                    ("unrestricted_filesystem", "config-1:default_permissions"),
                    ("commands_without_prompts", "config-1:approval_policy"),
                    ("automatic_tools", "config-1:approval_policy"),
                    ("environment_inheritance", "config-1:shell_environment_policy"),
                })
            yield name, markdown, json_risks, sarif_risks, shared
            if name == "cc-multi-warning.project":
                yield name, *self.scan_findings(FIXTURES / name, status, original=True)

    def check_grouped_launches(self, numbered, exported, sarif):
        first, second = numbered["1"], numbered["2"]
        for block in (first, second):
            self.assertTrue(block.strip().startswith("**Launch without permission prompts**"))
        self.assertIn("Remove the listed options and rescan.", first)
        self.assertIn("[Fix](#claude-code-finding-1)", second)
        flag = "--dangerously-skip-permissions"
        mode = "--permission-mode=bypassPermissions"
        package = "node_modules/demo/package.json"
        event = f"Line 2 of `{package}` (npm `postinstall`)"
        self.assertIn(f"{event} (Claude Code): Remove `{flag}`.", first)
        self.assertIn(f"Script 1 in `package.json` — Claude Code (`{flag}`), Claude Code (`{mode}`).", first)
        self.assertIn(f"Script 2 in `package.json` — Claude Code (`{flag}`).", second)
        control = ('An administrator can set `permissions.disableBypassPermissionsMode` to `"disable"` in '
                   "managed settings to turn off Claude Code's bypass mode.")
        self.assertIn(control, first)
        grouped = set()
        for entry, location, flags in (
            ("package.json:launch-1", "Script 1 in `package.json`", [flag, mode]),
            ("package.json:launch-3", "Script 2 in `package.json`", [flag]),
            (f"{package}:launch-1", event, [flag]),
        ):
            key = ("project_checks_off_launch", f"project-{entry}")
            grouped.add(key)
            options = [f"`{option}`" for option in flags]
            title = f"{location} can start Claude Code without permission prompts."
            request = f"{location} requests a Claude Code launch without permission prompts ({', '.join(options)})."
            self.assertEqual(exported[key], f"{title}\n{request}")
            self.assertEqual(sarif[key], f"{title} {request} Remove {' and '.join(options)} and rescan. {control}")
        return grouped

    def scan_findings(self, config, status, *, original=False):
        name = config.name
        agent = "claude" if name.startswith("cc-") else "codex"
        args = ("--agent", agent)
        cwd = None
        if config.suffix == ".project":
            cwd = self.root / name if not original else self.root / "original" / name
            write_project(config, cwd)
            if original:
                shutil.rmtree(cwd / "node_modules")
                settings = cwd / ".claude" / "settings.json"
                data = json.loads(settings.read_text(encoding="utf-8"))
                del data["permissions"]["allow"]
                settings.write_text(json.dumps(data), encoding="utf-8")
        else:
            args += ("--config", str(config))
        outputs = {}
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, *args, "--format", fmt, cwd=cwd)
            self.assertEqual(run.returncode, status, (name, fmt, run.stderr))
            outputs[fmt] = run.stdout
        numbered = dict(re.findall(r"(?ms)^### (?:Claude Code finding|Finding) (\d+)\n(.*?)(?=^#{1,3} |\Z)",
                                   outputs["markdown"]))
        text = without_rule_links(outputs["markdown"])
        if name == "cc-multi-warning.project" and not original:
            note = "Claude Code may not load this settings file."
            link = "See [finding 3](#claude-code-finding-3) about loading `.claude/settings.json`."
            target = numbered["3"]
            self.assertIn(f"**{note}**", target)
            self.assertIn("settings-1:permissions.allow.1", target)
            self.assertIn("settings-1:permissions.allow.2", target)
            self.assertIn("2 saved approvals. 2 narrower rules.](#claude-code-finding-3)", text)
            self.assertEqual(target.count(note), 1)
            self.assertNotIn(link, target)
            self.assertIn(link, numbered["6"])
            text = text.replace(link, note)
        markdown = findings(text)
        for blocks in markdown.values():
            (label, body), = blocks
            self.assertTrue(label)
            title = re.match(r"\*\*(.+?)\*\*(?: |$)", body, re.M)[1]
            self.assertNotEqual(label, title)
            blocks[title, body] = blocks.pop((label, body))
        json_findings = json.loads(outputs["json"])["risks"]
        sarif_results = json.loads(outputs["sarif"])["runs"][0]["results"]
        json_risks = {
            (risk["rule"], risk["entry"]): "\n".join(filter(None, (risk.get("title"), risk["explanation"],
                                                                   risk.get("workspace_trust"), risk.get("state_note"))))
            for risk in json_findings
        }
        sarif_risks = {(risk["ruleId"], risk["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]):
                       risk["message"]["text"] for risk in sarif_results}
        self.assertEqual(sum(sum(blocks.values()) for blocks in markdown.values()), len(markdown), name)
        self.assertEqual(len(json_findings), len(json_risks), name)
        self.assertEqual(len(sarif_results), len(sarif_risks), name)
        grouped = set()
        if name == "cc-multi-warning.project":
            if not original:
                grouped.update(self.check_grouped_launches(numbered, json_risks, sarif_risks))
            for server in ("git-image", "git-package"):
                entry = f"mcp-1:mcpServers.{server}"
                key = ("mcp_read_only_warning", entry)
                grouped.add(key)
                (_, block), = markdown["configured_program", entry]
                self.assertIn(json_risks[key], sarif_risks[key])
                self.assertTrue(set(finding_sentences(json_risks[key])) <= set(finding_sentences(block)))
        self.assertEqual(markdown.keys() | grouped, json_risks.keys(), name)
        self.assertEqual(markdown.keys() | grouped, sarif_risks.keys(), name)
        overview = outputs["markdown"].split("\n### ", 1)[0]
        entries = [entry for rule, entry in json_risks if rule == "saved_approval"]
        if entries and agent == "claude":
            data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
            warnings = [row for row in data.get("finding_warnings", []) if "saved_approval" in row["rule_ids"]]
            links = {(row["id"], "https://chalkbadger.com/#warnings/" + row["id"]) for row in warnings}
            cited = set.intersection(*(set(risk["incidents"]) for risk in json_findings
                                        if risk["rule"] == "saved_approval"))
            links.update((key, data["incidents"][key]["url"]) for row in warnings for key in row["incidents"]
                         if key not in cited)
            for fmt in ("markdown", "json", "sarif"):
                run = run_home(self.root, *args, "--format", fmt, cwd=cwd,
                               STAY_SAFE_TEST_NO_NETWORK="1", STAY_SAFE_TEST_BUNDLE="")
                self.assertEqual(run.returncode, status, (name, fmt, run.stderr))
                outputs[fmt] = run.stdout
            self.assert_approval_links(outputs, entries, links)
        return markdown, json_risks, sarif_risks, (overview, numbered)

    def assert_approval_links(self, outputs, entries, expected):
        blocks = re.findall(r"(?ms)^### Claude Code finding \d+\n(.*?)(?=^#{1,3} |\Z)", outputs["markdown"])
        risks = self.findings_for_rule(json.loads(outputs["json"]), "saved_approval")
        results = [row for row in json.loads(outputs["sarif"])["runs"][0]["results"]
                   if row["ruleId"] == "saved_approval"]
        self.assertCountEqual([risk["entry"] for risk in risks], entries)
        messages = {row["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]: row["message"]
                    for row in results}
        self.assertEqual(len(results), len(entries))
        self.assertEqual(set(messages), set(entries))
        for risk in risks:
            entry = risk["entry"]
            block, = [block for block in blocks if f"· setting `{entry}`" in block]
            message = messages[entry]
            for text in (risk["explanation"], message.get("markdown", ""), block):
                links = re.findall(r"\[([^\]]+)\]\((https://chalkbadger\.com/#(?:warnings|questions)/[^)]+)\)", text)
                self.assertCountEqual(links, expected, entry)
            for label, url in expected:
                with self.subTest(entry=entry, label=label):
                    link = f"[{label}]({url})"
                    self.assertEqual(risk["explanation"].count(link), 1)
                    self.assertEqual(message["markdown"].count(link), 1)
                    self.assertEqual(message["text"].count(f"{label} ({url})"), 1)
                    self.assertEqual(block.count(link), 1)
                    self.assertIn(link, block.split("*Change it:*", 1)[0])

    # Why: #1729
    def test_each_group_shows_each_exported_warning_and_incident_once_before_approval_rows(self):
        rules = ["Bash(curl *)", "Bash(gh api *)", "Bash(wget *)", "Bash(make *)", "Bash(git status)"]
        config = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}),
                             "settings.json")
        data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_bytes())
        data["incidents"]["I99"] = {"title": "Example", "url": "https://chalkbadger.com/#questions/i99"}
        data["finding_warnings"] = [
            {"id": "CBW-2026-9901", "rule_ids": ["saved_approval"], "incidents": ["I72"]},
            {"id": "CBW-2026-9902", "rule_ids": ["saved_approval"], "incidents": ["I72", "I99"]},
        ]
        path = self.root / "warnings.json"
        path.write_bytes(signed_data(json.dumps(data).encode()))
        outputs = {}
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", fmt,
                           "--data", str(path), STAY_SAFE_TEST_SIGNED_CATALOG="1", STAY_SAFE_TEST_NO_NETWORK="1")
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            outputs[fmt] = run.stdout
        entries = [f"settings-1:permissions.allow.{i}" for i in range(1, 6)]
        first, second = re.split(r"(?m)^### Claude Code finding \d+\n", outputs["markdown"])[1:]
        for block, group in ((first, entries[:3]), (second, entries[3:])):
            self.assertEqual(re.findall(r"· setting `([^`]+)`", block), group)
        self.assert_approval_links(outputs, entries, [
            ("CBW-2026-9901", "https://chalkbadger.com/#warnings/CBW-2026-9901"),
            ("CBW-2026-9902", "https://chalkbadger.com/#warnings/CBW-2026-9902"),
            ("I72", "https://chalkbadger.com/#questions/i72"),
            ("I99", "https://chalkbadger.com/#questions/i99"),
        ])

    # Why: #1729
    def test_one_group_keeps_distinct_warnings_from_different_approvals(self):
        settings = {"permissions": {"defaultMode": "default", "allow": ["Bash(curl *)", "Bash(wget *)"]}}
        report = claude_report.inspect([self.config(json.dumps(settings), "settings.json")])
        approvals = self.findings_for_rule(report, "saved_approval")
        self.assertEqual([risk["entry"] for risk in approvals],
                         ["settings-1:permissions.allow.1", "settings-1:permissions.allow.2"])
        identifiers = ("CBW-2026-9901", "CBW-2026-9902")
        for risk, identifier in zip(approvals, identifiers):
            risk["_finding_warnings"] = [(identifier, (("I72", "https://chalkbadger.com/#questions/i72"),))]
        block, = re.findall(r"(?ms)^### Claude Code finding \d+\n(.*?)(?=^#{1,3} |\Z)", render(report))
        exported = self.findings_for_rule(json.loads(render(report, "json")), "saved_approval")
        results = json.loads(render(report, "sarif"))["runs"][0]["results"]
        before, marker, edits = block.partition("*Change it:*")
        self.assertTrue(marker)
        for risk, identifier in zip(approvals, identifiers):
            self.assertIn(f"· setting `{risk['entry']}`", edits)
            link = f"[{identifier}](https://chalkbadger.com/#warnings/{identifier})"
            row, = [item for item in exported if item["entry"] == risk["entry"]]
            result, = [item for item in results
                       if item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == risk["entry"]]
            self.assertIn(link, row["explanation"])
            self.assertIn(link, result["message"]["markdown"])
            self.assertIn(link, before)
            self.assertEqual(block.count(link), 1)
        self.assertEqual(block.count("[I72](https://chalkbadger.com/#questions/i72)"), 1)

    # Why: #1560
    def test_each_runner_export_keeps_the_consequence_shared_in_markdown(self):
        config = self.root / "cc-runners.json"
        rules = ["Bash(npm test)", "Bash(make verify)", "Bash(npm install)"]
        config.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}), encoding="utf-8")
        markdown, exported, sarif, _ = self.scan_findings(config, 0)
        note = ("A matched command can run other programs without a new Claude Code prompt, even agents without permission prompts.")
        copies = 0
        for index in range(1, 4):
            key = ("saved_approval", f"settings-1:permissions.allow.{index}")
            self.assertEqual(exported[key].count(note), 1)
            self.assertEqual(sarif[key].count(note), 1)
            (_, block), = markdown[key]
            copies += block.count(note)
        self.assertEqual(copies, 1)
