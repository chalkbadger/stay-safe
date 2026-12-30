import json

from tests.support import ConfigCase, agent_home, items, run_home, section

SETTINGS = ('{"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash(*)", "Bash(git push:*)", '
            '"WebFetch(domain:seed-host.example)"]}, "sandbox": {"enabled": false}}')


def without_fallback(risks):
    return [risk for risk in risks if risk["rule"] != "sandbox_fallback"]


def without_read_risks(risks):
    return [risk for risk in without_fallback(risks) if risk["rule"] != "unsandboxed_reads"]


class ClaudeSandboxAdviceTests(ConfigCase):
    # Why: #288
    def test_bash_allowance_edit_names_the_remaining_sandbox_approval(self):
        user_settings = {"permissions": {"defaultMode": "default", "allow": ["Bash"]}}
        home = agent_home(self.root, claude=json.dumps(user_settings))
        project = self.root / "project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text(json.dumps({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}))

        def report():
            run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            data = json.loads(run.stdout)
            self.assertEqual(data["inspection_gaps"], [])
            return data

        risk, read = without_fallback(report()["risks"])
        self.assertEqual(read["rule"], "read_tool_env")
        self.assertEqual(risk["entry"], "settings-1:permissions.allow.1")
        run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        finding = section(run.stdout, "Claude Code findings")
        step = finding.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
        for advice in (risk.get("advice", ""), step):
            for detail in ("Remove this rule", "eligible sandboxed Bash commands", "without asking",
                           "regular permission checks", "set `sandbox.autoAllowBashIfSandboxed` to `false`",
                           "in `.claude/settings.json`"):
                self.assertIn(detail, advice)
        self.assertIn("rule 1 of `permissions.allow` in `~/.claude/settings.json`", finding)

        del user_settings["permissions"]["allow"]
        (home / ".claude/settings.json").write_text(json.dumps(user_settings))
        after = report()
        self.assertEqual(without_fallback(after["risks"]), [read])
        self.assertEqual([row["observations"] for row in after["catalog"]
                          if row["id"] == "settings-2:sandbox.autoAllowBashIfSandboxed"], [["true"]])

        user_settings["permissions"]["allow"] = ["Bash"]
        user_settings["sandbox"] = {"autoAllowBashIfSandboxed": True, "enabled": True}
        (home / ".claude/settings.json").write_text(json.dumps(user_settings))
        shared = folder / "settings.json"
        shared.write_text('{"sandbox":{"enabled":true}}')
        advice = report()["risks"][0]["advice"]
        self.assertIn("in `~/.claude/settings.json`", advice)
        self.assertNotIn("in `.claude/settings.json`", advice)

        shared.write_text("{")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        unchecked = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        self.assertTrue(any("settings-2" in gap and "JSON" in gap for gap in unchecked["inspection_gaps"]))
        self.assertNotIn("autoAllowBashIfSandboxed", unchecked["risks"][0]["advice"])

    # Why: #288
    def test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval(self):
        settings = {"permissions": {"defaultMode": "default", "allow": ["Bash", "Bash(git status)"]},
                    "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True}}
        path = self.config(json.dumps(settings))
        home = agent_home(self.root)
        args = ("--agent", "claude", "--config", str(path))
        data = run_home(home, *args, "--format", "json")
        markdown = run_home(home, *args, "--format", "markdown")
        self.assertEqual((data.returncode, markdown.returncode), (0, 0))
        broad, scoped, read = without_fallback(json.loads(data.stdout)["risks"])
        self.assertEqual(read["rule"], "read_tool_env")
        self.assertIn("broad: every command", broad["configured_evidence"])
        self.assertIn("program: git", scoped["configured_evidence"])
        first = items(section(markdown.stdout, "Claude Code findings"))[0]
        step = first.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
        for label, advice in (("JSON", broad["advice"]), ("Markdown", step)):
            with self.subTest(format=label):
                self.assertIn("set `sandbox.autoAllowBashIfSandboxed` to `false`", advice)
                self.assertIn("Check your other rules for overlapping allowances.", advice)

    # Why: #288
    def test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on(self):
        home = agent_home(self.root)
        for rule, enabled, auto in (("Bash(*)", True, True), ("Bash", True, False), ("Bash", False, True),
                                    ("WebFetch", True, True), ("Bash(git status)", True, True)):
            with self.subTest(rule=rule, enabled=enabled, auto=auto):
                settings = {"permissions": {"defaultMode": "default", "allow": [rule]},
                            "sandbox": {"enabled": enabled, "autoAllowBashIfSandboxed": auto}}
                path = self.config(json.dumps(settings))
                args = ("--agent", "claude", "--config", str(path))
                data = json.loads(run_home(home, *args, "--format", "json").stdout)
                risk, *other = without_fallback(data["risks"])
                self.assertEqual([item["rule"] for item in other], ["read_tool_env"] if enabled else [])
                markdown = section(run_home(home, *args).stdout, "Claude Code findings")
                for advice in (risk.get("advice", ""), markdown):
                    if rule == "Bash(*)":
                        self.assertIn("set `sandbox.autoAllowBashIfSandboxed` to `false` in `<settings-1>`", advice)
                    else:
                        self.assertNotIn("sandbox.autoAllowBashIfSandboxed", advice)
                        if rule == "Bash":
                            self.assertIn("Remove this rule", advice)

    # Why: #288
    def test_separately_selected_sandbox_does_not_change_bash_allowance_advice(self):
        home = agent_home(self.root)
        user = self.config('{"permissions":{"defaultMode":"default","allow":["Bash"]}}')
        project = self.config('{"permissions":{"defaultMode":"default"},'
                              '"sandbox":{"enabled":true,"autoAllowBashIfSandboxed":true}}', "project.json")
        args = ("--agent", "claude", "--config", str(user), "--config", str(project))
        risk, read = without_fallback(json.loads(run_home(home, *args, "--format", "json").stdout)["risks"])
        self.assertEqual((read["rule"], read["entry"]), ("read_tool_env", "settings-2:sandbox.enabled"))
        for advice in (risk.get("advice", ""), section(run_home(home, *args).stdout, "Claude Code findings")):
            self.assertIn("Remove this rule", advice)
            self.assertNotIn("sandbox.autoAllowBashIfSandboxed", advice)
