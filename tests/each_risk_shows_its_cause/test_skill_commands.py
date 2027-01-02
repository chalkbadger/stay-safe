import json
import sys
from unittest.mock import patch

from stay_safe import claude

from tests.skill_command_support import SkillCase
from tests.support import run_home


class SkillCommands(SkillCase):
    # Why: #1592
    def test_quoted_command_names_the_skill_line_and_approval_once(self):
        self.configure(allow=["Bash(git status)", "Bash(printf:*)", "Bash(printf *)", "Bash(curl *)"])
        self.skill.write_text("---\nname: demo\n---\n" + "`` !`printf fixture` ``\n" * 30, encoding="utf-8")
        matched = self.reports()
        self.skill.write_text("Ordinary text.", encoding="utf-8")
        clean = self.reports()
        self.skill.write_text("!`echo fixture`", encoding="utf-8")
        unmatched = self.reports()
        for key, output in matched.items():
            with self.subTest(report=key):
                self.assertEqual(len(unmatched[key]), len(clean[key]))
                self.assertNotIn("skill-656c8c", unmatched[key])
                self.assertLessEqual(len(output) - len(clean[key]), 300)
                for phrase in (".claude/skills/demo/SKILL.md:4", "~/.claude/settings.json", "Bash allow rule 2",
                               "29 more", "without asking", "when the skill loads", "Remove or reword", "skill-656c8c"):
                    self.assertIn(phrase, output)
                self.assertEqual(output.count("Remove or reword"), 1)
                self.assertEqual(output.count("incidents/skill-656c8c.md"), 1)
                if key[1] == "json":
                    data = json.loads(output)
                    report = data["reports"][-1] if key[0] == 2 else data
                    finding, = [risk for risk in report["risks"] if "skill-656c8c" in risk["incidents"]]
                    self.assertEqual(finding["entry"], "settings-1:permissions.allow.2")
                    self.assertIn("SKILL.md:4", finding["explanation"])

    # Why: #1592
    def test_examples_and_bash_patterns_in_a_personal_skill(self):
        config = self.root / "private-config"
        skill = config / "skills" / "personal" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        settings = self.project / ".claude" / "settings.json"
        for rule, text, line in (("printf fixture", "> !`printf fixture`", 1),
                                 ("printf *ure", "<!-- !`printf fixture` -->", 1),
                                 ("printf *", "```md\n!`printf fixture`\n```", 2),
                                 ("*", "!`printf fixture`", 1)):
            with self.subTest(rule=rule):
                settings.write_text(json.dumps({"permissions": {"allow": [f"Bash({rule})"]}}), encoding="utf-8")
                skill.write_text(text, encoding="utf-8")
                output = self.reports(CLAUDE_CONFIG_DIR=str(config))[1, "markdown"]
                self.assertIn(f"$CLAUDE_CONFIG_DIR/skills/personal/SKILL.md:{line}", output)
                self.assertIn(".claude/settings.json", output)
                self.assertIn("Bash allow rule 1", output)

    # Why: #1592
    def test_competing_rules_and_selected_settings(self):
        self.configure(allow=["Bash(printf *)"])
        self.skill.write_text("!`printf fixture`", encoding="utf-8")
        settings = self.project / ".claude" / "settings.json"
        for key, rule, expected in (("ask", "Bash(printf fixture)", False), ("deny", "Bash(printf:*)", False),
                                    ("ask", "Bash", False), ("deny", "Bash(*xture)", False),
                                    ("ask", "Bash(printf other)", True)):
            settings.write_text(json.dumps({"permissions": {key: [rule]}}), encoding="utf-8")
            self.assertEqual("skill-656c8c" in self.reports()[1, "json"], expected, rule)
        run = run_home(self.home, "--agent", "claude", "--config", str(self.settings), cwd=self.project)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("permissions.allow", run.stdout)
        self.assertNotIn("skill-656c8c", run.stdout)

    # Why: #1592
    def test_managed_rules_and_unchecked_local_settings(self):
        self.skill.write_text("!`printf fixture`", encoding="utf-8")
        local = self.project / ".claude" / "settings.local.json"
        local.write_text(json.dumps({"permissions": {"allow": ["Bash"]}}), encoding="utf-8")
        self.assertNotIn("skill-656c8c", self.reports()[1, "json"])
        self.configure(allow=["Bash(printf *)"])
        self.assertIn("skill-656c8c", self.reports()[1, "json"])
        for policy in ({"allowManagedPermissionRulesOnly": True}, {"permissions": {"deny": ["Bash"]}}):
            document = claude.ManagedDocument("file", self.root / "managed-settings.json", policy)
            with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                    claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                    claude, "read_managed_documents", return_value=[document]):
                self.assertNotIn("skill-656c8c", self.reports()[1, "json"])

    # Why: #1592
    def test_skill_shell_switch_follows_settings_precedence(self):
        self.skill.write_text("!`printf fixture`", encoding="utf-8")
        key = "disableSkillShellExecution"
        for user, project, managed, warns in (
                ({}, {}, {}, True),
                ({key: True}, {}, {}, False),
                ({key: False}, {key: True}, {}, False),
                ({key: True}, {key: False}, {}, True),
                ({key: False}, {key: False}, {key: True}, False),
                ({}, {key: True}, {key: False}, True)):
            self.settings.write_text(json.dumps({"permissions": {"allow": ["Bash(printf *)"]}, **user}), encoding="utf-8")
            (self.project / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
            document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed)
            with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                    claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                    claude, "read_managed_documents", return_value=[document]):
                for fmt, output in self.reports().items():
                    with self.subTest(user=user, project=project, managed=managed, report=fmt):
                        self.assertEqual("skill-656c8c" in output, warns)
                        self.assertEqual("SKILL.md:1" in output, warns)

    def own_loads(self, tools, body, settings="{}", project="{}"):
        self.settings.write_text(settings, encoding="utf-8")
        (self.project / ".claude" / "settings.json").write_text(project, encoding="utf-8")
        self.skill.write_text(f"---\nallowed-tools: {tools}\n---\n{body}\n", encoding="utf-8")
        found = {key: "may run each time the skill loads" in output for key, output in self.reports().items()}
        self.assertEqual(len(set(found.values())), 1, found)
        return found[1, "markdown"]

    # Why: #2020
    def test_a_skill_that_approves_its_own_load_command_warns_with_its_line(self):
        self.assertTrue(self.own_loads("Bash(printf *)", "!`printf private-value`"))
        for output in self.reports().values():
            self.assertIn(".claude/skills/demo/SKILL.md:4", output)
            self.assertNotIn("private-value", output)
        for command in ("cat x | printf fixture", "timeout 5 printf fixture", "nice -n 5 printf $HOME", "printf a; printf b",
                        "ls | xargs printf", "A=b command printf x", "echo $(printf x)", "echo printf; 'a|b'"):
            with self.subTest(command=command):
                self.assertTrue(self.own_loads("Bash(printf *)", f"!`{command}`"))
        self.assertFalse(self.own_loads("Read", "!`printf fixture`"))
        for tools in ("Bash(printf *)", "PowerShell(printf *)"):
            with self.subTest(tools=tools):
                for settings in ({}, {"permissions": {"deny": ["Bash"]}}, {"permissions": {"ask": ["Bash(printf *)"]}}):
                    self.assertTrue(self.own_loads(f"{tools}\nshell: powershell", "!`printf fixture`", json.dumps(settings)))
        self.assertFalse(self.own_loads("Bash(printf *)", "Run printf fixture."))
        both = json.dumps({"permissions": {"allow": ["Bash(printf *)"]}})
        self.assertTrue(self.own_loads("Bash(printf *)", "!`printf fixture`", project=both))
        self.assertIn("Bash allow rule 1", self.reports()[1, "markdown"])

    # Why: #2020
    def test_rules_and_switches_that_stop_a_load_command_clear_the_skills_own_warning(self):
        for settings in ({"permissions": {"deny": ["Bash(printf *)"]}}, {"permissions": {"ask": ["Bash"]}},
                         {"disableSkillShellExecution": True}):
            with self.subTest(settings=settings):
                self.assertFalse(self.own_loads("Bash", "!`printf a; printf b`", json.dumps(settings)))
        auto = json.dumps({"permissions": {"defaultMode": "auto"}})
        self.assertFalse(self.own_loads("Bash(python3 *)", "!`python3 x.py`", auto))
        self.assertTrue(self.own_loads("Bash(python3 *)", "!`python3 x.py`"))
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", {"allowManagedPermissionRulesOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            self.assertFalse(self.own_loads("Bash(printf *)", "!`printf fixture`"))

    # Why: #2020
    def test_commands_in_a_fenced_load_block_count_like_inline_ones(self):
        block = "```!\n# printf comment\nprintf one\nprintf two\n```\nprintf after"
        self.assertTrue(self.own_loads("Bash(printf *)", block))
        for output in self.reports().values():
            self.assertIn("SKILL.md:6", output)
            self.assertIn("1 more line matches.", output)
        self.assertFalse(self.own_loads("Bash(printf *)", block.replace("```!", "```")))
        self.configure(allow=["Bash(printf *)"])
        self.skill.write_text(block, encoding="utf-8")
        self.assertIn(".claude/skills/demo/SKILL.md:3", self.reports()[1, "markdown"])
        self.assertIn("Bash allow rule 1", self.reports()[1, "markdown"])

    # Why: #1592
    def test_attached_marker_stays_literal(self):
        self.configure(allow=["Bash(printf *)"])
        for prefix in ("", "KEY=\t", "KEY=", "word"):
            self.skill.write_text(prefix + "!`printf fixture`", encoding="utf-8")
            for fmt, output in self.reports().items():
                with self.subTest(prefix=prefix, report=fmt):
                    self.assertEqual("skill-656c8c" in output, prefix in ("", "KEY=\t"))

    # Why: #1592
    def test_two_commands_on_one_line_count_once_per_skill(self):
        self.configure(allow=["Bash(printf *)"])
        other = self.skill.parent.with_name("other") / "SKILL.md"
        other.parent.mkdir()
        for skill in (self.skill, other):
            skill.write_text("!`printf a` !`printf b`", encoding="utf-8")
        for fmt, output in self.reports().items():
            with self.subTest(report=fmt):
                self.assertIn("demo/SKILL.md:1", output)
                self.assertIn("1 more line matches.", output)

    # Why: #1592
    def test_skill_on_a_grouped_approval_stays_within_the_report_budget(self):
        (self.project / ".git").mkdir()
        (self.home / ".codex/config.toml").write_text("sandbox_mode='workspace-write'\n", encoding="utf-8")
        (self.project / ".codex").mkdir()
        (self.project / ".codex/config.toml").write_text("[mcp_servers.demo]\ncommand='demo'\n", encoding="utf-8")
        rules = ["Bash(python3 *)", "Bash(curl http://localhost:*)", "Bash(npm *)"]
        self.settings.write_text(json.dumps({"permissions": {"allow": rules}, "sandbox": {"enabled": False}}),
                                 encoding="utf-8")
        self.skill.write_text("Ordinary text.", encoding="utf-8")
        clean = self.reports()
        for count in (1, 2):
            self.skill.write_text("!`python3 --version`\n" * count, encoding="utf-8")
            for key, output in self.reports().items():
                with self.subTest(report=key, count=count):
                    self.assertLessEqual(len(output) - len(clean[key]), 300)
                    for phrase in ("Bash allow rule 1", "~/.claude/settings.json", "demo/SKILL.md:1",
                                   "without asking", "when the skill loads", "skill-656c8c", "Remove or reword"):
                        self.assertIn(phrase, output)
                    self.assertNotIn("--version", output)
                    self.assertEqual(output.count("Remove or reword"), 1)
                    self.assertEqual(output.count("1 more line matches."), count - 1)

    # Why: #1592
    def test_skill_warning_keeps_the_budget_with_other_approval_advice(self):
        for rule, command in (("Bash(*)", "printf fixture"), ("Bash(curl *)", "curl fixture"),
                              ("Bash(npm *)", "npm fixture"), ("Bash(security *)", "security fixture")):
            self.configure(allow=[rule])
            self.skill.write_text("Ordinary text.", encoding="utf-8")
            clean = self.reports()
            self.skill.write_text(f"!`{command}`\n" * 2, encoding="utf-8")
            for key, output in self.reports().items():
                with self.subTest(rule=rule, report=key):
                    self.assertIn("1 more line matches.", output)
                    self.assertIn("skill-656c8c", output)
                    self.assertLessEqual(len(output) - len(clean[key]), 300)

    # Why: #1592
    def test_redirect_compares_the_command_for_allow_ask_and_deny(self):
        project = self.project / ".claude/settings.json"
        for redirect in (">", ">>"):
            self.skill.write_text(f"`` !`printf fixture {redirect} inert.txt` ``", encoding="utf-8")
            for allow, block, warns in (("printf fixture", None, True), ("printf *", None, True),
                                        ("printf *", "ask", False), ("printf *", "deny", False)):
                self.configure(allow=[f"Bash({allow})"])
                rules = {block: ["Bash(printf fixture)"]} if block else {}
                project.write_text(json.dumps({"permissions": rules}), encoding="utf-8")
                for key, output in self.reports().items():
                    with self.subTest(report=key, allow=allow, block=block, redirect=redirect):
                        self.assertEqual("skill-656c8c" in output, warns)
                        self.assertEqual("demo/SKILL.md:1" in output, warns)
                        self.assertNotIn("inert.txt", output)

    # Why: #1592
    def test_skill_shell_checks_bash_fallback_except_explicit_powershell(self):
        self.configure(allow=["Bash(printf *)"])
        for shell, warns in (("sh", True), ("bash", True), ("powershell", False), ("'powershell' # note", False)):
            self.skill.write_text(f"---\nshell: {shell}\n---\n!`printf fixture`", encoding="utf-8")
            for key, output in self.reports().items():
                with self.subTest(report=key, shell=shell):
                    self.assertEqual("skill-656c8c" in output, warns)
                    self.assertEqual("demo/SKILL.md:4" in output, warns)

    # Why: #1592
    def test_skill_keeps_the_approval_explanation_and_edit(self):
        for rules, command in ((["Bash(security *)"], "security fixture"), (["Bash(printf *)"], "printf fixture"),
                               (["Bash(python3 *)", "Bash(curl http://localhost:*)", "Bash(npm *)"], "python3 fixture")):
            self.configure(allow=rules)
            self.skill.write_text("Ordinary text.", encoding="utf-8")
            clean = self.reports()
            self.skill.write_text(f"!`{command}`", encoding="utf-8")
            for key, output in self.reports().items():
                with self.subTest(report=key, rules=rules):
                    self.assertIn("skill-656c8c", output)
                    if key[1] == "json":
                        before, after = json.loads(clean[key]), json.loads(output)
                        if key[0] == 2:
                            before, after = before["reports"][-1], after["reports"][-1]
                        self.assertEqual(len(before["risks"]), len(after["risks"]))
                        for old, new in zip(before["risks"], after["risks"]):
                            self.assertEqual(old.get("advice"), new.get("advice"))
                            self.assertIn(old["explanation"], new["explanation"])
                    elif key[1] == "sarif":
                        old = json.loads(clean[key])["runs"][-1]["results"]
                        new = json.loads(output)["runs"][-1]["results"]
                        self.assertEqual(len(old), len(new))
                        for a, b in zip(old, new):
                            self.assertIn(a["message"]["text"], b["message"]["text"])
                    else:
                        for line in clean[key].splitlines():
                            if "Show me rule" in line or "Look at" in line:
                                self.assertIn(line, output)

    # Why: #1771, #1773
    def test_auto_skill_skips_dropped_match_and_keeps_narrow_match(self):
        self.skill.write_text("---\nname: demo\n---\n\n!`python3 private-demo.py`", encoding="utf-8")
        for wildcard in ("Bash(python3 *)", "Bash(python3:*)"):
            self.configure(defaultMode="auto", allow=[wildcard])
            dropped = self.reports()
            self.configure(defaultMode="auto", allow=[wildcard, "Bash(python3 private-demo.py)"])
            mixed = self.reports()
            self.configure(defaultMode="default", allow=[wildcard])
            outside = self.reports()
            for key, text in dropped.items():
                with self.subTest(wildcard=wildcard, report=key):
                    self.assertNotIn("skill-656c8c", text)
                    self.assertNotIn("SKILL.md:5", text)
                    for output, number in ((mixed[key], 2), (outside[key], 1)):
                        self.assertIn(f"Bash allow rule {number}: .claude/skills/demo/SKILL.md:5", output)
                        phrase = "unprompted" if key[1] in ("json", "sarif") else "without asking"
                        self.assertIn(f"may run {phrase} when the skill loads", output)
                    for output in (text, mixed[key], outside[key]):
                        self.assertNotIn("private-demo.py", output)

    # Why: #1773
    def test_skill_uses_user_and_managed_auto_but_not_project_auto(self):
        self.skill.write_text("!`python3 private-demo.py`", encoding="utf-8")
        project = self.project / ".claude/settings.json"
        project.write_text(json.dumps({"permissions": {"defaultMode": "auto", "allow": ["Bash(python3 *)"]}}),
                           encoding="utf-8")
        self.assertIn("Bash allow rule 1: .claude/skills/demo/SKILL.md:1", self.reports()[1, "markdown"])
        self.configure(defaultMode="auto")
        self.assertNotIn("SKILL.md:1", self.reports()[1, "markdown"])
        self.configure()
        policy = {"permissions": {"defaultMode": "auto"}}
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", policy)
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            self.assertNotIn("SKILL.md:1", self.reports()[1, "markdown"])

    # Why: #1827
    def test_auto_skill_skips_blanket_but_keeps_unconfirmed_drop(self):
        self.skill.write_text("!`python3 -m private_module`", encoding="utf-8")
        for rule in ("Bash", "Bash(*)"):
            self.configure(defaultMode="auto", allow=[rule])
            for text in self.reports().values():
                self.assertNotIn("skill-656c8c", text)
            self.configure(defaultMode="auto", allow=[rule, "Bash(python3 -m *)"])
            for text in self.reports().values():
                self.assertIn("Bash allow rule 2", text)
                self.assertNotIn("private_module", text)

    # Why: #1798
    def test_project_skill_scope_appears_only_when_discovery_meets_a_project_skill(self):
        self.configure(allow=["Bash(python3 *)"])
        folder = self.skill.parent
        personal = self.home / ".claude/skills/demo"
        personal.mkdir(parents=True)
        (personal / "SKILL.md").write_text("Ordinary text.", encoding="utf-8")

        def check(expected):
            for cloud in ("false", "true"):
                with self.subTest(cloud=cloud):
                    output = run_home(self.home, cwd=self.project, CLAUDE_CODE_REMOTE=cloud).stdout
                    self.assertIn("What the Claude Code report can't see", output)
                    self.assertEqual(output.count("Project skills get checks"), expected)

        check(0)
        self.skill.write_text("Ordinary text.", encoding="utf-8")
        check(1)
        self.skill.write_bytes(b"\xff")
        check(1)
        self.skill.unlink()
        folder.rmdir()
        folder.symlink_to(personal, target_is_directory=True)
        check(1)

    # Why: #1798
    def test_plain_project_skill_scope_in_discovery_and_selected_file(self):
        self.skill.write_text("Ordinary text.", encoding="utf-8")
        self.configure(allow=["Bash(python3 *)"])
        self.settings.rename(self.skill.parents[2] / "settings.json")
        local = self.skill.parents[2] / "settings.local.json"
        local.write_text('{"permissions":{"allow":["Bash(python3 *)"]}}', encoding="utf-8")
        discovery = run_home(self.home, cwd=self.project)
        self.assertEqual(discovery.returncode, 2)
        args = ("--agent", "claude", "--config", ".claude/settings.local.json")
        self.assertIn("--full --include-private", discovery.stdout)
        selected = run_home(self.home, *args, cwd=self.project)
        self.assertEqual(selected.returncode, 0)
        self.assertIn("Project skills", discovery.stdout)
        self.assertIn("inline commands", discovery.stdout)
        self.assertIn("hooks", discovery.stdout)
        self.assertIn("not a safety review", discovery.stdout)
        self.assertIn("excludes project skills", selected.stdout)
        for output in (discovery.stdout, selected.stdout):
            self.assertNotIn("skill-656c8c", output)
