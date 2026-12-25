import json

from tests.support import agent_home, ConfigCase, run_home, section


RULE = "forked_skill_hooks"
UPSTREAM = "https://github.com/anthropics/claude-code/issues/120102"
HOOKS = """hooks:
  PreToolUse:
    - matcher: Read
      hooks:
        - type: command
          command: withheld-command-canary
"""


class ClaudeSkillHooks(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude="{}")
        self.project = self.root / "private-project-canary"
        self.project.mkdir()
        self.user_skills = self.home / ".claude" / "skills"
        self.project_skills = self.project / ".claude" / "skills"

    def skill(self, root, name, frontmatter):
        folder = root / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_bytes(frontmatter)

    def scan(self, fmt, *args, **env):
        return run_home(self.home, "--agent", "claude", "--format", fmt, *args, cwd=self.project, **env)

    # Why: #1321
    def test_forked_user_and_project_skills_with_hooks_get_guard_advice(self):
        for root, scope, context in ((self.user_skills, "user", "fork"),
                                     (self.project_skills, "project", '"fork" # Run in a subagent')):
            self.skill(root, f"{scope}-guard", f"---\ncontext: {context}\n{HOOKS}---\nFixture.\n".encode())
            self.skill(root, f"{scope}-inline", f"---\n{HOOKS}---\nFixture.\n".encode())
        self.skill(self.project_skills, "fork-without-hooks", b"---\ncontext: fork\n---\nFixture.\n")
        self.skill(self.project_skills, "empty-hooks", b"---\ncontext: fork\nhooks: {}\n---\nFixture.\n")
        self.skill(self.project_skills, "empty-handlers",
                   b"---\ncontext: fork\nhooks:\n  PreToolUse:\n  - hooks: []\n---\n")
        self.skill(self.project_skills, "body-example", f"Fixture.\n\n---\ncontext: fork\n{HOOKS}---\n".encode())

        markdown = self.scan("markdown")
        machine = self.scan("json")
        sarif = self.scan("sarif")
        for run in (markdown, machine, sarif):
            self.assertEqual(run.returncode, 0, run.stderr)
            for marker in ("private-project-canary", "withheld-command-canary", "user-inline",
                           "project-inline", "fork-without-hooks", "empty-hooks", "empty-handlers", "body-example"):
                self.assertNotIn(marker, run.stdout + run.stderr)

        findings = self.findings_for_rule(json.loads(machine.stdout), RULE)
        self.assertEqual(len(findings), 2, findings)
        md_findings = section(markdown.stdout, "Claude Code findings")
        sarif_findings = [result["message"]["text"] for result in
                          json.loads(sarif.stdout)["runs"][0]["results"] if result["ruleId"] == RULE]
        self.assertEqual(len(sarif_findings), 2, sarif_findings)
        for output in (md_findings, json.dumps(findings), " ".join(sarif_findings)):
            for phrase in ("user-guard", "project-guard", "reported", "2.1.357",
                           "settings", "permissions.deny", "sandbox.filesystem.denyRead"):
                self.assertIn(phrase, output)
        self.assertIn(UPSTREAM, markdown.stdout)
        self.assertIn("hook-425cfa", markdown.stdout)

    # Why: #1321
    def test_unsupported_and_unreadable_frontmatter_get_scoped_gaps(self):
        cases = {
            "unclosed": b"---\ncontext: fork\n",
            "duplicate": b"---\ncontext: fork\ncontext: inline\nhooks: {}\n---\n",
            "alias": b"---\ncontext: *mode\nhooks: {}\n---\n",
            "quoted-key": b'---\n"context": fork\nhooks: {}\n---\n',
            "non-mapping-hooks": b"---\ncontext: fork\nhooks: true\n---\n",
            "unreadable": b"---\ncontext: fork\n\xff\n---\n",
            "too-large": b"x" * (1024 * 1024 + 1),
        }
        for name, frontmatter in cases.items():
            self.skill(self.project_skills, name, frontmatter)
        run = self.scan("json")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assert_no_finding(report, RULE)
        for name in cases:
            self.assertTrue(any(f"project skill `{name}`" in gap and "frontmatter" in gap
                                for gap in report["inspection_gaps"]), report["inspection_gaps"])

    # Why: #1321
    def test_a_private_skill_name_and_frontmatter_stay_out_of_shared_reports(self):
        self.skill(self.user_skills, "sk-folder-canary",
                   f"---\nname: sk-frontmatter-canary\ncontext: fork\n{HOOKS}---\n".encode())
        for fmt in ("markdown", "json", "sarif"):
            run = self.scan(fmt)
            self.assertIn("user skill (name withheld)", run.stdout, fmt)
            for marker in ("sk-folder-canary", "sk-frontmatter-canary", "withheld-command-canary"):
                self.assertNotIn(marker, run.stdout + run.stderr)

    # Why: #1321
    def test_default_discovery_finds_a_project_with_just_a_skill(self):
        self.skill(self.project_skills, "project-guard", f"---\ncontext: fork\n{HOOKS}---\n".encode())
        run = run_home(self.root / "without-user-settings", "--format", "json", cwd=self.project)
        report = json.loads(run.stdout)
        findings = self.findings_for_rule(report, RULE)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("project skill `project-guard`", findings[0]["explanation"])
