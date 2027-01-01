import json
import os
import re
from html import unescape
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render_all
from stay_safe.short_report import short_lines

from tests.sharing_support import ASK_PUSH, DENY_PUSH, SHARE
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
        summary = text.partition("Skills can approve these actions during use")[2].split("\n\n")[0]
        self.assertIn("~/.claude/skills/sample/SKILL.md", summary)
        self.assertIn("Bash(git push *)", summary)
        self.assertNotIn("sample/SKILL.md", text.replace(summary, ""))
        finding = text.split("### Claude Code finding 1")[1].split("### Claude Code finding 2")[0]
        self.assertIn(SHARE, finding)
        self.assertIn(".claude/skills/demo/SKILL.md", finding)
        self.assertIn("settings-1:permissions.allow.1", finding)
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
                state = ASK_PUSH if kind == "ask" else DENY_PUSH
                self.assertEqual(finding["explanation"].count(state), 1)
                self.assertNotIn("git push", finding["explanation"].replace(state, ""))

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
        self.skill.write_text("---\nallowed-tools: Bash(git status) Bash(ls *)\n---\nallowed-tools: Bash\n", encoding="utf-8")
        self.assertEqual(self.reports(), baseline)

    def screens(self):
        with patch.dict(os.environ, {"HOME": str(self.home)}, clear=True):
            args = SimpleNamespace(workspace=None, config=None, rules=None, check_header_credentials=False)
            runs = discover_runs(args, ["claude"], check_launcher=False)
        return "\n".join(short_lines(runs)[0]), render_all(runs, "markdown")

    # Why: #466, #1906
    def test_skill_approvals_keep_the_saved_actions_without_a_false_clear(self):
        for action, rules in (
                ("Run any code", ("Bash", "Bash(*)", "Bash(node *)", "Bash(python3:*)", "Bash(env python3 *)",
                                  "Bash(npm *)", "Bash(npx *)", "Bash(uv run *)")),
                ("Publish code", ("Bash(git push *)", "Bash(git *)", "Bash(npm publish *)", "Bash(twine upload *)")),
                ("Merge code", ("Bash(gh pr merge *)",)),
                ("Delete files", ("Bash(rm -rf *)", "Bash(rm private-argument *)")),
                ("Install packages", ("Bash(npm install *)", "Bash(pip install *)")),
                ("Send your files out", ("Bash(curl *)", "Bash(wget *)", "Bash(gh api *)")),
                ("Read your SSH keys", ("Read(~/.ssh/**)",)),
                ("Read credential files", ("Read(~/.aws/**)",)),
                ("Edit files", ("Edit", "Write")),
                ("Fetch web pages", ("WebFetch", "WebFetch(domain:example.invalid)")),
                ("Use every tool on a server", ("mcp__demo__*",)),
                ("Open pull requests", ("mcp__demo__create_pull_request",)),
                ("Use a server tool", ("mcp__demo__private_tool",))):
            for rule in rules:
                with self.subTest(rule=rule):
                    self.skill.write_text("Plain text.", encoding="utf-8")
                    self.configure(defaultMode="default", allow=[rule])
                    self.assertIn(action, self.screens()[0])
                    self.configure(defaultMode="default")
                    self.grant(self.skill, rule)
                    short, full = self.screens()
                    reason = {"Bash(curl *)": "skill in use: curl", "Bash(wget *)": "skill in use: wget",
                              "Bash(gh api *)": "skill in use: GitHub CLI"}.get(rule, "a skill approves it while in use")
                    self.assertRegex(short, re.escape(action) + " +" + re.escape(reason) + r"(?:\n|$)")
                    self.assertNotIn("We didn't find anything risky", short)
                    self.assertNotIn("None of stay-safe's rules matched", full)
                    self.assertNotIn("0 findings, 0 things not checked", full)
                    for marker in ("private-argument", "private_tool", "example.invalid"):
                        self.assertNotIn(marker, short + full)
                    for key in ("ask", "deny"):
                        self.configure(defaultMode="default", **{key: [rule]})
                        self.assertNotIn(reason, self.screens()[0])

    # Why: #466
    def test_push_skill_keeps_settings_actions_and_adds_evidence_to_existing_path(self):
        self.grant(self.skill, "Bash(git push *)")
        for saved, title in (("WebFetch", "Fetch web pages"), ("Bash(node *)", "Run any code")):
            self.configure(defaultMode="default", allow=[saved])
            short, full = self.screens()
            self.assertIn(title, short)
            self.assertRegex(short, "Publish code +a skill approves it while in use")
            self.assertNotIn("We didn't find anything risky", short)
            if saved == "WebFetch":
                self.assertNotIn(SHARE, full)
            else:
                self.assertIn(SHARE, full)
                finding = full.split("### Claude Code finding 1")[1].split("## Claude Code not checked")[0]
                for phrase in (".claude/skills/demo/SKILL.md", "Bash(git push *)", "Bash(node *)", "turn that uses"):
                    self.assertIn(phrase, finding)

    # Why: #466
    def test_actions_outside_the_sharing_finding_locate_only_shareable_rules(self):
        self.grant(self.skill, "Bash(git push *)")
        private = self.personal.parent.with_name("sk-private-canary") / "SKILL.md"
        private.parent.mkdir()
        self.grant(private, "Bash(git push private-destination) Bash(rm private-file *)")
        for saved in ([], ["WebFetch"], ["Bash(node *)"]):
            with self.subTest(saved=saved):
                self.configure(defaultMode="default", allow=saved)
                reports = self.reports()
                for raw in reports.values():
                    for marker in ("sk-private-canary", "private-destination", "private-file", str(self.project)):
                        self.assertNotIn(marker, raw)
                text = reports[1, "markdown"]
                note = text.partition("Skills can approve these actions during use")[2].split("\n\n")[0]
                self.assertIn("allowed-tools", note)
                self.assertIn("rm (arguments withheld)", note)
                self.assertIn("name withheld", text)
                self.assertIn("git push (arguments withheld)", text)
                self.assertIn(".claude/skills/demo/SKILL.md", text)
                self.assertIn("Bash(git push *)", text)
                if not saved:
                    self.assertIn("Publish code", note)
                    self.assertIn(".claude/skills/demo/SKILL.md", note)
                    self.assertEqual(json.loads(reports[1, "json"])["risks"], [])
                if saved == ["Bash(node *)"]:
                    self.assertIn(SHARE, text)
                    self.assertNotIn("git push (arguments withheld)", note)

    # Why: #1874
    def test_skill_edit_and_duration_follow_the_grant_once(self):
        private = self.personal.parent.with_name("sk-private-canary") / "SKILL.md"
        private.parent.mkdir()
        for path, grant, location, label in (
                (self.skill, "Bash(git push *)", ".claude/skills/demo/SKILL.md", "Bash(git push *)"),
                (private, "[WebFetch, Bash(git push private-target)]", "name withheld", "git push (arguments withheld)"),
                (self.personal, "\n  - WebFetch\n  - Bash(node *)\n  - Bash(git push *)\n  - Bash(rm *)",
                 "~/.claude/skills/sample/SKILL.md", "Bash(git push *)")):
            self.grant(path, grant)
            for key, raw in self.reports().items():
                with self.subTest(grant=grant, key=key):
                    text = " ".join(re.sub("<[^>]+>", "", unescape(raw)).replace("`", "").split())
                    self.assertIn(location, text)
                    self.assertIn(label, text)
                    self.assertNotIn("private-target", text)
                    self.assertNotIn("sk-private-canary", text)
                    self.assertEqual(text.count("In the main conversation, skill approvals clear when you send "
                                                "a message after the turn that uses the skill ends."), 1)
                    self.assertEqual(text.count("Narrow or remove allowed-tools in the skill file"), 1)
                    self.assertNotIn("applies only during the turn", text)
            path.unlink()

    # Why: #1874
    def test_skill_edit_leaves_independent_saved_approval(self):
        push = "Bash(git push *)"
        for saved in ([], [push]):
            self.configure(defaultMode="default", allow=saved)
            self.grant(self.skill, push)
            short, full = self.screens()
            self.assertIn("Publish code", short)
            self.assertIn("Narrow or remove `allowed-tools`", full)
            self.skill.write_text("---\nname: demo\n---\nPlain text.\n", encoding="utf-8")
            short, full = self.screens()
            self.assertEqual("Publish code" in short, bool(saved))
            self.assertEqual("settings-1:permissions.allow.1" in full, bool(saved))
            self.assertNotIn("allowed-tools", short + full)

    # Why: #1874
    def test_unreliable_rules_cannot_close_skill_approvals(self):
        push = "Bash(git push *)"
        for grant in ("WebFetch Bash(node *)", "WebFetch Bash(node *) " + push):
            self.grant(self.skill, grant)
            for kind, state in (("ask", ASK_PUSH), ("deny", DENY_PUSH)):
                for invalid in (False, True):
                    with self.subTest(grant=grant, kind=kind, invalid=invalid):
                        data = {"permissions": {"defaultMode": "default", kind: [push]}}
                        if invalid:
                            data["cleanupPeriodDays"] = None
                        self.settings.write_text(json.dumps(data), encoding="utf-8")
                        short, full = self.screens()
                        self.assertIn(SHARE, full)
                        self.assertEqual("Publish code" in short, invalid and push in grant)
                        self.assertEqual(full.count(state), int(not invalid))
                        self.assertEqual("cleanupPeriodDays" in full, invalid)
                        self.assertIn("Narrow or remove `allowed-tools`", full)

        self.grant(self.skill, "Bash(node *) Bash(git push *)")
        self.settings.write_text(json.dumps({"cleanupPeriodDays": None, "permissions": {
            "defaultMode": "default", "allow": ["Bash(curl *)"]}}), encoding="utf-8")
        risks = json.loads(self.reports()[1, "json"])["risks"]
        finding, = [risk for risk in risks if risk.get("title") == SHARE]
        self.assertIn("`Bash(curl *)` at `settings-1:permissions.allow.1`", finding["explanation"])
        self.assertIn("couldn't fully check settings-1 for sharing", finding["explanation"])

    # Why: #1874
    def test_skill_edit_tracks_remaining_actions(self):
        push, run = "Bash(git push *)", "Bash(node *)"
        both = f"{push} {run}"
        for grant, blocked, publish, execute in (
                (push, [], True, False), (run, [], False, True), (both, [], True, True),
                (both, [push], False, True), (both, [run], True, False), (both, [push, run], False, False)):
            with self.subTest(grant=grant, blocked=blocked):
                self.grant(self.skill, grant)
                self.configure(defaultMode="default", deny=blocked)
                short, full = self.screens()
                self.assertEqual("Publish code" in short, publish)
                self.assertEqual("Run any code" in short, execute)
                self.assertEqual(SHARE in full, execute)
                self.assertEqual("Narrow or remove allowed-tools" in short, publish or execute)
                self.assertEqual(full.count("Narrow or remove `allowed-tools`"), int(publish or execute))
