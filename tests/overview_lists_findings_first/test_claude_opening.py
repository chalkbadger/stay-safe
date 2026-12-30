import json
import re

from tests.paste_support import check_sandbox
from tests.overview_lists_findings_first.test_overview import Targets
from tests.support import (REPORT, ROOT, ConfigCase, auto_mode_scope, closing_line, copy_checkout, run_checkout, run_home,
                           section, without_rule_links)

ABILITIES = "## What Claude can do without asking you"
CHANGES = "## What to change"
MODE = "This file selects auto mode, where a classifier, not you, approves Bash commands."
SANDBOX = "The Bash sandbox is off."
READ_LINE = "Unsandboxed Bash commands can read your credentials and change or delete your files."
AUTO = {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test:*)"]}}


def detail_titles(markdown):
    return {int(number): title for number, title in
            re.findall(r"(?m)^### Claude Code finding (\d+)\n\n\*\*(.+?)\*\*(?: |$)", markdown)}


class ClaudeOpeningTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.home.mkdir()

    def settings_args(self, settings):
        return [arg for index, data in enumerate(settings, 1)
                for arg in ("--config", str(self.config(json.dumps(data), f"claude-{index}.json")))]

    def scan(self, *settings, output="markdown"):
        return run_home(self.home, "--agent", "claude", *self.settings_args(settings), "--format", output, cwd=self.root)

    # Why: #1271, #1273, #1329
    def test_short_shell_consequences_show_which_lines_depend_on_auto_mode(self):
        shell_rules = ("unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes", "auto_mode_deletes",
                       "auto_mode_plugin_installs", "global_instructions_writable")
        for settings in (AUTO, {}):
            with self.subTest(settings=settings):
                run = self.scan(settings)
                self.assertEqual(run.returncode, 2 if settings else 0, run.stderr)
                opening = section(run.stdout, ABILITIES.removeprefix("## "))
                titles = detail_titles(run.stdout)
                self.assertEqual([int(n) for n in re.findall(r"(?m)^(\d+)\. \[.*\]\(#claude-code-finding-\1\)$", opening)],
                                 list(titles))
                details = without_rule_links(section(run.stdout, "Claude Code findings"))
                by_rule = {rule: int(number) for number, rule in re.findall(
                    r"(?ms)^### Claude Code finding (\d+)\n(?:(?!^### ).)*?^\*Rule `([a-z_]+)`", details)}
                rules = (*shell_rules, "auto_mode_peer_messages", "saved_approval") if settings else shell_rules
                numbers = [by_rule[rule] for rule in rules]
                self.assertEqual(numbers, sorted(numbers))
                lines = [titles[number] for number in numbers]
                self.assertEqual(lines[0], READ_LINE)
                self.assertEqual(lines[1], "Claude can stop your programs or end your desktop session.")
                self.assertEqual(lines[2], "Claude can push to any branch (including the default branch), "
                                 "open pull requests or try merging them and try publishing releases.")
                self.assertIn("delete files in your working folder", lines[3])
                self.assertEqual(lines[4], "Claude can install plugins and add plugin marketplaces if the classifier approves.")
                self.assertIn("rewrite", lines[5])
                self.assertTrue(all(len(line.split()) <= 17 for line in lines[:2] + lines[3:]), lines)
                mode = MODE if settings else "In auto mode, a classifier, not you, approves Bash commands."
                scoped = auto_mode_scope(opening, mode)
                self.assertTrue(set(scoped) <= titles.keys(), scoped)
                self.assertEqual([number for number in scoped if number in numbers],
                                 numbers[1:-1] if settings else numbers[1:])
                if settings:
                    self.assertEqual(opening.count("auto mode"), 1)
                    self.assertNotIn("auto mode", " ".join(lines))
                    self.assertEqual(lines[6], "Your other Claude sessions can trigger commands matching your Bash "
                                              "allow rules without classifier checks.")
                else:
                    self.assertNotIn("auto mode", " ".join(lines[:5]))
                    self.assertIn("in built-in auto mode", lines[5])
                    self.assertEqual(" ".join(lines).count("built-in auto mode"), 1)
                self.assertIn("even with the sandbox on", run.stdout)

    # Why: #1271, #1329
    def test_explicit_and_built_in_auto_conditions_name_their_own_findings(self):
        run = self.scan(AUTO, {})
        self.assertEqual(run.returncode, 2, run.stderr)
        opening = section(run.stdout, ABILITIES.removeprefix("## "))
        self.assertRegex(opening, r"`settings-1` selects auto mode[^.]+\. Findings 3, 5, 7, 9, 11 and 13 depend")
        self.assertRegex(opening, r"In auto mode with `settings-2`[^.]+\. Findings 4, 6, 8, 10 and 12 depend")
        self.assertIn("12. [Rewrite global instructions](#claude-code-finding-12)", opening)
        self.assertTrue(detail_titles(run.stdout)[12].endswith("in built-in auto mode."))
        for number in (1, 2):
            self.assertIn(f"{number}. [Read credentials and change files](#claude-code-finding-{number})", opening)
            self.assertEqual(detail_titles(run.stdout)[number], READ_LINE)
        self.assertRegex(opening, r"14\. \[[^\n]*starts with `npm`[^\n]*\]\(#claude-code-finding-14\)")

    # Why: #1287
    def test_bypass_and_auto_conditions_name_their_own_findings(self):
        run = self.scan({"permissions": {"defaultMode": "bypassPermissions"}}, AUTO)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        opening = section(run.stdout, ABILITIES.removeprefix("## "))
        self.assertIn("`settings-1` selects bypassPermissions, where Bash commands run without asking you. "
                      "Findings 1 and 8 depend on that mode.", opening)
        self.assertIn("`settings-2` selects auto mode, where a classifier, not you, approves Bash commands. "
                      "Findings 4, 5, 6, 7, 9 and 10 depend on that mode.", opening)
        self.assertEqual(opening.count("bypassPermissions"), 1)
        self.assertEqual(opening.count("auto mode"), 1)
        self.assertIn("1. [Skip permission prompts](#claude-code-finding-1)", opening)
        self.assertIn("8. [Rewrite global instructions](#claude-code-finding-8)", opening)
        self.assertEqual(detail_titles(run.stdout)[1], "Claude can skip permission prompts.")
        self.assertEqual(detail_titles(run.stdout)[8], "Claude can rewrite `~/.claude/CLAUDE.md` without asking.")

    # Why: #1287
    def test_two_bypass_files_list_only_their_own_mode_findings(self):
        bypass = {"permissions": {"defaultMode": "bypassPermissions"}}
        run = self.scan(bypass, bypass)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        opening = section(run.stdout, ABILITIES.removeprefix("## "))
        self.assertCountEqual(re.findall(r"`settings-\d+` selects bypassPermissions[^.]*\. [^.]+\.", opening), [
            "`settings-1` selects bypassPermissions, where Bash commands run without asking you. "
            "Findings 1 and 5 depend on that mode.",
            "`settings-2` selects bypassPermissions, where Bash commands run without asking you. "
            "Findings 2 and 6 depend on that mode.",
        ])

    # Why: #1271, #1704
    def test_grouped_bash_details_keep_programs_and_withheld_rule_numbers(self):
        run = self.scan({"permissions": {"defaultMode": "default", "allow": [
            "Bash(npm test:*)", "Bash(make test:*)", "Bash(private-program *)",
        ]}})
        self.assertEqual(run.returncode, 0, run.stderr)
        opening = section(run.stdout, ABILITIES.removeprefix("## "))
        self.assertIn("1. [3 saved approvals. 1 covers every use of a program. "
                      "2 narrower rules.](#claude-code-finding-1)", opening)
        self.assertEqual(opening.count("](#claude-code-finding-"), 1)
        details = section(run.stdout, "Claude Code findings")
        self.assertEqual(details.count("### Claude Code finding "), 1)
        for number, program in enumerate(("`npm`", "`make`"), 1):
            self.assertIn(f"starts with {program} and allow rule {number} applies", details)
        self.assertIn("Matching Bash commands can skip prompts when allow rule 3 applies", details)
        self.assertNotIn("private-program", run.stdout)

    # Why: #1271
    def test_sandboxed_auto_without_the_read_warning_still_scopes_auto_mode(self):
        run = self.scan({"permissions": {"defaultMode": "auto"},
                         "sandbox": {"enabled": True, "allowUnsandboxedCommands": False}})
        self.assertEqual(run.returncode, 2, run.stderr)
        opening = section(run.stdout, ABILITIES.removeprefix("## "))
        shell = opening.split("**Network access**", 1)[0]
        self.assertEqual(shell.count("auto mode"), 1)
        self.assertIn("4. [Read `.env`]", opening)
        self.assertIn("findings 1–3", opening.lower())
        self.assertNotIn("install plugins", opening)
        self.assertNotIn("[In auto mode", shell)
        self.assertIn("even with the sandbox on", run.stdout)

    # Why: #1249, #1273, #1346
    def test_auto_markdown_moves_the_conditions_and_links_each_title_once(self):
        result = self.scan(AUTO)
        self.assertEqual(result.returncode, 2, result.stderr)
        markdown = result.stdout
        self.assertEqual(markdown.split("\n\n", 3)[2], ABILITIES)
        top = markdown.split(ABILITIES + "\n\n", 1)[1].split(CHANGES, 1)[0]
        self.assertRegex(top, rf"\A{re.escape(MODE)} Findings \d+(?:–\d+|(?:, \d+)* and \d+) depend on that mode\. "
                         rf"{re.escape(SANDBOX)}\n\n\*\*Shell commands and permission mode\*\*")
        self.assertEqual(markdown.count(MODE), 1)
        self.assertEqual(markdown.count(SANDBOX), 1)
        details = re.split(r"(?m)^### Claude Code finding (\d+)\n\n", section(markdown, "Claude Code findings"))
        numbers = [str(number) for number, _ in enumerate(details[1::2], 1)]
        self.assertEqual(details[1::2], numbers)
        titles = re.findall(r"(?m)^(\d+)\. \[(.+)\]\(#claude-code-finding-(\d+)\)$", top)
        self.assertEqual([(number, target) for number, _, target in titles],
                         [(number, number) for number in numbers])
        self.assertEqual(detail_titles(markdown)[1], READ_LINE)
        for number, label, _ in titles:
            self.assertEqual(top.count(f"[{label}]"), 1)
            title = detail_titles(markdown)[int(number)]
            self.assertNotIn(title, top)
            self.assertEqual(markdown.count(title), 1)
            self.assertEqual(top.count(f"](#claude-code-finding-{number})"), 1)
        for detail in details[2::2]:
            for text in ("*How it has gone wrong:*", "*What to do:*", "*Rule "):
                self.assertIn(text, detail)
            if any(f"`{rule}`" in detail for rule in ("unsandboxed_reads", "auto_mode_peer_messages", "saved_approval")):
                self.assertIn("*Change it:*", detail)
                self.assertIn("*Check:*", detail)

    # Why: #1249
    def test_two_selected_files_name_the_file_that_selects_auto_and_leaves_the_sandbox_off(self):
        quiet = {"permissions": {"defaultMode": "default"}}
        for auto_source, snapshots in ((1, (AUTO, quiet)), (2, (quiet, AUTO))):
            with self.subTest(auto_source=auto_source):
                result = self.scan(*snapshots)
                top = section(result.stdout, ABILITIES.removeprefix("## "))
                filename = f"`settings-{auto_source}`"
                self.assertIn(f"{filename} selects auto mode, where a classifier, not you, approves Bash commands.", top)
                self.assertIn(f"The Bash sandbox is off in {filename}.", top)
                self.assertNotIn(MODE, top)
                self.assertNotIn(SANDBOX, top)
                self.assertNotIn(f"`settings-{3 - auto_source}`", top)
                self.assertIn("in `settings-1` and `settings-2` without starting Claude Code.", result.stdout)

    # Why: #1249, #1282
    def test_discovery_uses_the_sandbox_step_without_repeating_the_sandbox_off_note(self):
        settings = self.home / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps(AUTO), encoding="utf-8")
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=project)
        opening = run.stdout.split("## Claude Code findings", 1)[0]
        self.assertIn("`~/.claude/settings.json` selects auto mode", opening)
        self.assertNotIn("leave the Bash sandbox off", opening)
        self.assertNotIn(SANDBOX, opening)
        self.assertIn("the sandbox settings below", opening)
        check_sandbox(self, opening)
        self.assertNotIn("To enable the Bash sandbox, set `sandbox.enabled` to `true`.", opening)

    # Why: #1249, #1287
    def test_bypass_mode_uses_the_linked_title_and_keeps_the_bash_consequence_in_details(self):
        fixture = ROOT / "tests" / "report_size_fixtures" / "cc-bypass.json"
        result = run_home(self.home, "--agent", "claude", "--config", str(fixture), "--format", "markdown", cwd=self.root)
        self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
        top = section(result.stdout, ABILITIES.removeprefix("## "))
        self.assertTrue(top.startswith("This file selects bypassPermissions, where Bash commands run without asking you. "
                                       "Findings 1 and 3 depend on that mode. The Bash sandbox is off.\n\n"))
        self.assertEqual(top.count("bypassPermissions"), 1)
        self.assertIn("1. [Skip permission prompts](#claude-code-finding-1)", top)
        self.assertIn("3. [Rewrite global instructions](#claude-code-finding-3)", top)
        self.assertEqual(detail_titles(result.stdout)[1], "Claude can skip permission prompts.")
        self.assertEqual(detail_titles(result.stdout)[3], "Claude can rewrite `~/.claude/CLAUDE.md` without asking.")
        details = section(result.stdout, "Claude Code findings")
        self.assertIn("From v2.1.257, project and project-local settings cannot enable bypassPermissions.", details)
        self.assertIn("When bypassPermissions applies, Bash commands that can run do so without asking you", details)

    # Why: #1249
    def test_no_findings_omit_both_sections(self):
        quiet = {"permissions": {"defaultMode": "default"}}
        result = self.scan(quiet)
        self.assertIn("0 findings,", result.stdout)
        self.assertNotIn(ABILITIES, result.stdout)
        self.assertNotIn(CHANGES, result.stdout)
        report = json.loads(self.scan(quiet, output="json").stdout)
        self.assertEqual(report["grouped_changes"], {"edits": [], "individual_findings": []})

    # Why: #1249
    def test_saved_page_has_both_sections_and_working_links(self):
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--agent", "claude", *self.settings_args([AUTO]), "--save",
                           cwd=self.root, env={"HOME": str(self.home)})
        self.assertEqual(run.returncode, 2, run.stderr)
        page = (checkout / REPORT).read_text(encoding="utf-8")
        self.assertIn(">What Claude can do without asking you</h2>", page)
        self.assertIn(">What to change</h2>", page)
        self.assertEqual(page.count(READ_LINE), 1)
        self.assertIn(f'<a href="#claude-code-finding-1">Read credentials and change files</a>', page)
        self.assertIn(f"<strong>{READ_LINE}</strong>", page.split('id="claude-code-finding-1"')[1].split("<h3")[0])
        self.assertNotIn("<strong>Fix first</strong>", page)
        targets = Targets(page)
        for number in range(1, 9):
            target = f"claude-code-finding-{number}"
            self.assertEqual(targets.ids.count(target), 1)
            self.assertEqual(targets.links.count(f"#{target}"), 2)
