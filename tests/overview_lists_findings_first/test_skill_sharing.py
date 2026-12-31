import json
from html import unescape

from tests.sharing_support import SHARE
from tests.skill_command_support import SkillCase
from tests.support import run_home


class SkillSharing(SkillCase):
    def setUp(self):
        super().setUp()
        self.configure(defaultMode="default")
        self.personal = self.settings.parent / "skills" / "sample" / "SKILL.md"
        self.personal.parent.mkdir(parents=True)

    def grant(self, path, value):
        path.write_text(f"---\nallowed-tools: {value}\n---\nPlain text.\n", encoding="utf-8")

    # Why: #466
    def test_one_skill_leads_once_with_turn_and_shareable_rules(self):
        for path, value, location in (
                (self.skill, "WebFetch, Bash(node *), Bash(git push *)", ".claude/skills/demo/SKILL.md"),
                (self.personal, "WebFetch Bash(node *) Bash(git push *)", "~/.claude/skills/sample/SKILL.md"),
                (self.skill, "\n  - WebFetch\n  - 'Bash(node *)'\n  - Bash(git push *)", ".claude/skills/demo/SKILL.md"),
                (self.personal, '[WebFetch, "Bash(node *)", Bash(git push *)]', "~/.claude/skills/sample/SKILL.md")):
            self.grant(path, value)
            for (count, fmt), raw in self.reports().items():
                with self.subTest(value=value, count=count, fmt=fmt):
                    text = unescape(raw)
                    if fmt == "json":
                        data = json.loads(raw)
                        risks = (data["reports"][-1] if count == 2 else data)["risks"]
                        self.assertEqual(risks[0]["title"], SHARE)
                        self.assertEqual(sum(r.get("title") == SHARE for r in risks), 1)
                        text = str(risks[0])
                    elif fmt == "sarif":
                        rows = [row["message"]["text"] for run in json.loads(raw)["runs"] for row in run["results"]]
                        text, = [row for row in rows if SHARE in row]
                    elif fmt == "markdown":
                        self.assertIn(SHARE, raw.split("# Codex configuration")[0])
                    for phrase in (SHARE, location, "allowed-tools", "turn that uses", "WebFetch", "Bash(node *)",
                                   "Bash(git push *)"):
                        self.assertIn(phrase, text)
                    self.assertNotIn("private-project", raw)
            path.unlink()

    # Why: #466
    def test_only_settings_can_supply_a_missing_step_and_blocks_win(self):
        self.grant(self.skill, "WebFetch Edit")
        self.grant(self.personal, "Bash(git push *)")
        self.assertNotIn(SHARE, self.reports()[1, "markdown"])
        self.configure(allow=["Bash(git push *)"])
        text = self.reports()[1, "markdown"]
        self.assertIn(SHARE, text)
        self.assertIn(".claude/skills/demo/SKILL.md", text)
        self.assertNotIn("sample/SKILL.md", text)
        self.assertIn("settings-1:permissions.allow.1", text)
        selected = run_home(self.home, "--agent", "claude", "--config", str(self.settings), cwd=self.project)
        self.assertEqual(selected.returncode, 0, selected.stderr)
        self.assertNotIn(SHARE, selected.stdout)
        for kind in ("ask", "deny"):
            for block in ("WebFetch", "Edit", "Bash(git push:*)"):
                self.configure(allow=["Bash(git push *)"], **{kind: [block]})
                self.assertNotIn(SHARE, self.reports()[1, "markdown"], (kind, block))

        self.personal.unlink()
        self.grant(self.skill, "WebFetch Bash(node *) Bash(git push *)")
        for kind in ("ask", "deny"):
            with self.subTest(kind=kind):
                self.configure(defaultMode="default", **{kind: ["Bash(git push *)"]})
                reports = self.reports()
                text = reports[1, "markdown"]
                self.assertIn(SHARE, text)
                self.assertNotIn("None of stay-safe's rules matched", text)
                finding, = json.loads(reports[1, "json"])["risks"]
                self.assertEqual(finding["title"], SHARE)
                for phrase in ("WebFetch", "Bash(node *)", ".claude/skills/demo/SKILL.md", "turn that uses"):
                    self.assertIn(phrase, finding["explanation"])
                self.assertNotIn("git push", finding["explanation"])

    # Why: #466
    def test_custom_home_and_private_arguments(self):
        self.configure(allow=["WebFetch", "Edit"])
        private = self.personal.parent.with_name("sk-private-demo") / "SKILL.md"
        private.parent.mkdir()
        self.grant(private, "Bash(git push private-target)")
        for key, raw in self.reports(CLAUDE_CONFIG_DIR=str(self.settings.parent)).items():
            self.assertIn(SHARE, raw, key)
            self.assertIn("$CLAUDE_CONFIG_DIR/skills/", raw)
            self.assertIn("name withheld", raw)
            self.assertIn("git push (arguments withheld)", raw)
            for hidden in ("sk-private-demo", "private-target", str(self.home)):
                self.assertNotIn(hidden, raw)

    # Why: #466
    def test_mixed_path_includes_the_edit_location_and_directs_me_to_the_skill(self):
        self.configure(allow=["WebFetch", "Edit"])
        self.grant(self.skill, "Bash(git push *)")
        reports = self.reports()
        text = reports[1, "markdown"]
        finding, = [risk for risk in json.loads(reports[1, "json"])["risks"] if risk.get("title") == SHARE]
        self.assertEqual((finding["rule"], finding["entry"]), ("network_access", "settings-1:permissions.allow.1"))
        self.assertIn("tool: WebFetch", finding["configured_evidence"])
        self.assertIn("`Edit` at `settings-1:permissions.allow.2`", text)
        opening = text.split("## Claude Code findings")[0]
        self.assertIn("allowed-tools", opening)
        self.assertNotIn("<skill-grant>", text)

    # Why: #466
    def test_unrelated_grants_and_body_text_leave_the_report_unchanged(self):
        self.skill.write_text("Plain text.\n", encoding="utf-8")
        baseline = self.reports()
        self.skill.write_text("---\nallowed-tools: Read Grep\n---\nallowed-tools: Bash\n", encoding="utf-8")
        self.assertEqual(self.reports(), baseline)
