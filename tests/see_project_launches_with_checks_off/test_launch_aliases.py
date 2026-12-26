import json

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


ALIASES = (
    ("gemini", "Gemini CLI", "-y"),
    ("gemini", "Gemini CLI", "--approval-mode=yolo"),
    ("gemini", "Gemini CLI", "--approval-mode yolo"),
    ("codex", "Codex", "--yolo"),
)


class LaunchAliasTests(DirectLaunchCase):
    # Why: #1572
    def test_aliases_show_the_location_and_exact_repair_until_removed(self):
        for command, tool, flag in ALIASES:
            template = json.dumps({"scripts": {"check": f"{command} {{option}} {SOURCE_MARKER}"}})
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, tool=tool, flag=flag):
                    self.check_launch(agent, "package.json", template, "Script 1 in", tool, flag)

    # Why: #1572
    def test_one_instruction_lists_both_edits_and_clears_on_rescan(self):
        path = self.project / "AGENTS.md"
        path.write_text(f"Run `gemini -y --approval-mode yolo {SOURCE_MARKER}`.\n", encoding="utf-8")
        findings = self.findings("codex")
        self.assertEqual(len(findings), 1)
        self.assertIn("Line 1 of `AGENTS.md`", findings[0]["explanation"])
        repair = "Remove `-y` and `--approval-mode yolo` and rescan."
        self.assertIn(repair, findings[0]["advice"])
        self.assertEqual(self.scan_project("codex", "markdown").count(repair), 1)
        path.write_text(f"Run `gemini {SOURCE_MARKER}`.\n", encoding="utf-8")
        self.assertEqual(self.findings("codex"), [])

    # Why: #1572
    def test_other_modes_and_non_options_leave_the_launch_check_clear(self):
        commands = (
            "gemini --approval-mode auto_edit", "gemini --approval-mode=default",
            "gemini --approval-mode yolo-extra", "gemini --approval-mode=yolo-extra",
            "gemini '--approval-mode yolo'", "gemini -- -y", "codex -- --yolo",
            "codex -y", "codex --approval-mode yolo", "claude --yolo", "gemini -yes",
        )
        (self.project / "Makefile").write_text("check:\n\t" + "\n\t".join(commands) + "\n", encoding="utf-8")
        self.assertEqual(self.findings("codex"), [])

    # Why: #1572
    def test_mixed_launches_share_advice_within_each_location_budget(self):
        (self.project / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
        package = self.project / "package.json"
        for agent in ("codex", "claude"):
            for relayed in (False, True):
                scripts = {"check": f"claude {CLAUDE_OPTION}"}
                package.write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
                previous = self.scan_project(agent, "markdown")
                for index, (command, tool, flag) in enumerate(ALIASES, 2):
                    launch = f"{command} {flag}"
                    scripts[str(index)] = f"claude -p 'Run {launch}.'" if relayed else launch
                    package.write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
                    current = self.scan_project(agent, "markdown")
                    with self.subTest(agent=agent, relayed=relayed, flag=flag):
                        row = f"Script {index} in `package.json` — {tool} (`{flag}`)"
                        self.assertEqual(current.count(row), 1)
                        self.assertEqual(current.count("Remove the listed options and rescan."), 1)
                        self.assertLessEqual(len(current) - len(previous), 130)
                    previous = current

    # Why: #1572
    def test_first_alias_fits_the_mixed_package_budget_with_its_advice(self):
        scripts = {"check": f"claude {CLAUDE_OPTION}", "review": "gemini --yolo"}
        package = self.project / "package.json"
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                package.write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
                before = self.scan_project(agent, "markdown")
                package.write_text(json.dumps({"scripts": dict(scripts, test="gemini --approval-mode=yolo")}),
                                   encoding="utf-8")
                after = self.scan_project(agent, "markdown")
                self.assertIn("Script 3 in `package.json` (Gemini CLI): Remove `--approval-mode=yolo`.", after)
                self.assertEqual(after.count("Other launch locations."), 1)
                self.assertNotIn("Remove these. Rescan.", after)
                self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", after)
                self.assertIn("1 more launch location", after)
                self.assertLessEqual(len(after) - len(before), 130)
                package.write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
                self.assertEqual(self.scan_project(agent, "markdown"), before)

    # Why: #1572
    def test_alias_and_existing_handoff_keep_the_full_shared_instruction(self):
        scripts = {"first": f"claude {CLAUDE_OPTION}", "second": "gemini --yolo",
                   "third": "claude -p 'Run gemini --yolo.'", "fourth": "gemini -y"}
        (self.project / "package.json").write_text(json.dumps({"scripts": scripts}), encoding="utf-8")
        for agent in ("codex", "claude"):
            report = self.scan_project(agent, "markdown")
            self.assertIn("Also covers 2 more launch locations.", report)
            self.assertEqual(report.count("Other launch locations. Remove the listed options and scan again."), 1)
            self.assertIn("Script 3 in `package.json` — Gemini CLI (`--yolo`)", report)
            self.assertIn("Script 4 in `package.json` — Gemini CLI (`-y`)", report)

    # Why: #1572
    def test_first_additional_recipe_fits_the_budget_with_every_removal(self):
        path = self.project / "Makefile"
        recipe = f"check:\n\tclaude {CLAUDE_OPTION}\n\tgemini"
        for agent in ("codex", "claude"):
            path.write_text(recipe + "\n", encoding="utf-8")
            before = self.scan_project(agent, "markdown")
            for options, repair in (
                ("-y", "`-y`"),
                ("-y --approval-mode=yolo --approval-mode yolo", "`-y`, `--approval-mode yolo`, `--approval-mode=yolo`"),
            ):
                with self.subTest(agent=agent, options=options):
                    path.write_text(f"{recipe} {options}\n", encoding="utf-8")
                    after = self.scan_project(agent, "markdown")
                    detail, = [block for block in after.split("\n### ")[1:] if "Line 3 of `Makefile`" in block]
                    self.assertEqual(detail.count("Line 3 of `Makefile`"), 1)
                    self.assertNotIn("Line 2 of `Makefile`", detail)
                    self.assertIn(f"Line 3 of `Makefile` (Gemini CLI): Remove {repair}.", after)
                    self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", after)
                    self.assertIn(f"Line 3 of `Makefile` (Gemini CLI): Remove {repair}.", detail)
                    self.assertLessEqual(len(after) - len(before), 130)
                    path.write_text(recipe + "\n", encoding="utf-8")
                    self.assertEqual(self.scan_project(agent, "markdown"), before)

    # Why: #1508
    def test_makefile_aliases_keep_one_gemini_title_and_both_repairs(self):
        path = self.project / "Makefile"
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                path.write_text(f"check:\n\tgemini -y {SOURCE_MARKER}\n\tcodex --yolo\n", encoding="utf-8")
                report = self.scan_project(agent, "markdown")
                title = "Line 2 of `Makefile` can start Gemini CLI without permission prompts."
                self.assertEqual(report.count(title), 1)
                self.assertIn(f"\n\n**{title}**", report)
                self.assertNotIn("requests a Gemini CLI launch without permission prompts", report)
                self.assertEqual(report.count("Remove `-y` and rescan."), 1)
                self.assertIn("Line 3 of `Makefile` (Codex): Remove `--yolo`.", report)
                self.assertNotIn(SOURCE_MARKER, report)
                path.write_text("check:\n\tgemini\n\tcodex\n", encoding="utf-8")
                self.assertEqual(self.findings(agent), [])

    # Why: #1599
    def test_distinct_tools_have_separate_linked_findings_in_either_order(self):
        launches = [("claude", "Claude Code", CLAUDE_OPTION), ("codex", "Codex", "--yolo"),
                    ("gemini", "Gemini CLI", "-y")]
        for agent, label in (("codex", "Finding"), ("claude", "Claude Code finding")):
            for order in (launches, launches[::-1]):
                with self.subTest(agent=agent, order=order):
                    recipe = "".join(f"\t{command} {flag}\n" for command, _, flag in order)
                    (self.project / "Makefile").write_text("check:\n" + recipe, encoding="utf-8")
                    markdown = self.scan_project(agent, "markdown")
                    overview, *details = markdown.split("### " + label + " ")
                    for line, (_, tool, flag) in enumerate(order, 2):
                        location = f"Line {line} of `Makefile`"
                        detail, = [block for block in details if location in block]
                        self.assertEqual(detail.count("of `Makefile`"), 1)
                        self.assertIn(tool, detail)
                        self.assertIn(f"Remove `{flag}`", detail)
                        target = label.lower().replace(" ", "-") + "-" + detail.splitlines()[0]
                        self.assertIn(f"](#{target})", overview)

    # Why: #1599
    def test_separate_compact_launches_say_what_to_remove_in_their_own_detail(self):
        (self.project / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
        (self.project / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION}\n\tcodex --yolo\n", encoding="utf-8")
        for agent, label in (("codex", "Finding"), ("claude", "Claude Code finding")):
            markdown = self.scan_project(agent, "markdown")
            blocks = markdown.split(f"### {label} ")[1:]
            for line, tool, flag in ((2, "Claude Code", CLAUDE_OPTION), (3, "Codex", "--yolo")):
                with self.subTest(agent=agent, tool=tool):
                    detail, = [block for block in blocks if f"Line {line} of `Makefile`" in block]
                    self.assertIn(tool, detail)
                    self.assertIn(f"`{flag}`", detail)
                    self.assertIn("Remove", detail.split("\n## ")[0])
                    self.assertEqual("An administrator can set" in detail, tool == "Claude Code")
