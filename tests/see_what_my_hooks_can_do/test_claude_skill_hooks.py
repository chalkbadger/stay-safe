import errno
import json
from unittest.mock import patch

from stay_safe import claude_skills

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
            frontmatter = f"---\ncontext: {context}\nallowed-tools:\n- Bash(ls *)\n{HOOKS}---\nFixture.\n"
            self.skill(root, f"{scope}-guard", frontmatter.encode())
            self.skill(root, f"{scope}-inline", f"---\n{HOOKS}---\nFixture.\n".encode())
        self.skill(self.project_skills, "indentless-list",
                   b"---\nallowed-tools:\n- Bash(ls *)\n---\nFixture.\n")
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
                           "project-inline", "indentless-list", "fork-without-hooks", "empty-hooks", "empty-handlers", "body-example"):
                self.assertNotIn(marker, run.stdout + run.stderr)

        findings = self.findings_for_rule(json.loads(machine.stdout), RULE)
        self.assertEqual(len(findings), 2, findings)
        md_findings = section(markdown.stdout, "Claude Code findings")
        sarif_findings = [result["message"]["text"] for result in
                          json.loads(sarif.stdout)["runs"][0]["results"] if result["ruleId"] == RULE]
        self.assertEqual(len(sarif_findings), 2, sarif_findings)
        for output in (md_findings, json.dumps(findings), " ".join(sarif_findings)):
            for phrase in ("user skill `user-guard`", "project skill `project-guard`", "reported", "2.1.357",
                           "settings", "permissions.deny", "sandbox.filesystem.denyRead"):
                self.assertIn(phrase, output)
        self.assertIn(UPSTREAM, markdown.stdout)
        self.assertIn("hook-425cfa", markdown.stdout)
        setup = section(markdown.stdout, "Claude Code setup")
        for scope in ("user", "project"):
            self.assertIn(f"Discovered {scope} skill `{scope}-guard` frontmatter", setup)
        self.assertNotIn("the file you passed with `--config`", setup)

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

    # Why: #1321
    def test_linked_skill_folders_give_gaps_without_opening_a_skill_file(self):
        outside = self.root / "private-linked-target"
        self.skill(outside, "external-guard", f"---\ncontext: fork\n{HOOKS}---\n".encode())
        self.project_skills.parent.mkdir()
        self.user_skills.mkdir()
        linked = self.user_skills / "linked-skill"
        try:
            self.project_skills.symlink_to(outside, target_is_directory=True)
            linked.symlink_to(outside / "external-guard", target_is_directory=True)
        except OSError as error:
            if error.errno not in (errno.EPERM, errno.EACCES, errno.ENOSYS, errno.ENOTSUP):
                raise
            self.skipTest(f"Directory symlink setup failed: {error}")

        roots = [(self.project, (".claude", "skills"), "project"),
                 (self.home / ".claude", ("skills",), "user")]
        with patch.object(claude_skills, "open_input", side_effect=AssertionError("opened a linked skill file")):
            entries, gaps = claude_skills.inspect(roots)
        self.assertEqual(entries, [])
        self.assertEqual(gaps, ["Skipped the Claude Code project skills folder because its path uses a link.",
                                "Skipped linked folder for user skill `linked-skill`."])

    # Why: #1321
    def test_a_skill_directory_denied_access_leaves_its_sibling_inspected(self):
        for name in ("locked-guard", "readable-guard"):
            self.skill(self.project_skills, name, f"---\ncontext: fork\n{HOOKS}---\n".encode())
        open_folder = claude_skills.open_folder

        def deny_one_folder(name, parent=None):
            if name == "locked-guard":
                raise PermissionError(errno.EACCES, "private-error-canary")
            return open_folder(name, parent)

        roots = [(self.project, (".claude", "skills"), "project")]
        with patch.object(claude_skills, "open_folder", side_effect=deny_one_folder):
            entries, gaps = claude_skills.inspect(roots)
        self.assertEqual(gaps, ["Could not read `SKILL.md` frontmatter for project skill `locked-guard`."])
        self.assertEqual([entry["facts"]["skill"] for entry in entries], ["project skill `readable-guard`"])

    # Why: #1321
    def test_an_unlistable_skills_root_gives_a_gap(self):
        self.project_skills.mkdir(parents=True)
        roots = [(self.project, (".claude", "skills"), "project")]
        with patch.object(claude_skills.os, "listdir", side_effect=PermissionError(errno.EACCES, "private-error")):
            entries, gaps = claude_skills.inspect(roots)
        self.assertEqual(entries, [])
        self.assertEqual(gaps, ["Could not check the Claude Code project skills folder."])

    # Why: #1321
    def test_discovery_from_a_subdirectory_includes_checkout_root_skills(self):
        git_dir = self.project / ".git"
        git_dir.mkdir()
        (git_dir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        start = self.project / "nested"
        self.skill(start / ".claude" / "skills", "nested-guard", f"---\ncontext: fork\n{HOOKS}---\n".encode())
        self.skill(self.project_skills, "root-guard", f"---\ncontext: fork\n{HOOKS}---\n".encode())
        self.skill(self.root / ".claude" / "skills", "outside-guard", f"---\ncontext: fork\n{HOOKS}---\n".encode())

        run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=start)
        report = json.loads(run.stdout)
        findings = self.findings_for_rule(report, RULE)
        self.assertEqual(len(findings), 2, findings)
        for name in ("nested-guard", "root-guard"):
            self.assertTrue(any(f"project skill `{name}`" in finding["explanation"] for finding in findings))
        self.assertNotIn("outside-guard", run.stdout)
