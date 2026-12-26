import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home


class FileAllows(ConfigCase):
    def settings(self, name="settings.json", **rules):
        return self.config(json.dumps({"permissions": {"defaultMode": "default", **rules}}), name)

    def grants(self, report):
        return [risk for risk in report["risks"] if ":permissions.allow." in risk["entry"]]

    # Why: #1502
    def test_numbered_grants_share_one_fix_and_withhold_paths(self):
        rules = ["Read(~/.ssh/**)", "Edit(~/.aws/credentials)", "Edit(./.env)", "Read(~/private-marker/**)"]
        path = self.settings(allow=rules)
        home = agent_home(self.root)
        for output in ("markdown", "json", "sarif"):
            with self.subTest(output=output):
                run = run_home(home, "--agent", "claude", "--config", str(path), "--format", output)
                self.assertEqual(run.returncode, 2)
                for hidden in ("private-marker", "~/.ssh/**", "~/.aws/credentials", "./.env"):
                    self.assertNotIn(hidden, run.stdout + run.stderr)
                for number, tool, location in ((1, "Read", "SSH"), (2, "Edit", "AWS"), (3, "Edit", ".env")):
                    self.assertIn(f"settings-1:permissions.allow.{number}", run.stdout)
                    self.assertIn(tool, run.stdout)
                    self.assertIn(location, run.stdout)
                if output == "markdown":
                    self.assertEqual(run.stdout.count("Remove or narrow"), 1)
                    self.assertIn("Rule 4", run.stdout)
        self.assertEqual(self.grants(inspect([self.settings(allow=[])])), [])

    # Why: #1502
    def test_only_the_uncovered_location_survives_a_partial_block(self):
        for kind in ("deny", "ask"):
            with self.subTest(kind=kind):
                path = self.settings(allow=["Read(~/.ssh/**)", "Edit(~/.aws/credentials)", "Edit(.env)"],
                                     **{kind: ["Read(~/.ssh/config)", "Edit(~/.aws/**)", "Edit(**/.env)"]})
                report = inspect([path])
                self.assertEqual([risk["entry"] for risk in self.grants(report)], ["settings-1:permissions.allow.1"])
                self.assertIn("SSH", render(report))

    # Why: #1502
    def test_edit_rules_cover_write_but_path_specific_write_rules_do_not_match(self):
        path = self.settings(allow=["Write", "Write(~/.ssh/**)"], ask=["Edit(~/.aws/**)", "Edit(.env)"])
        report = inspect([path])
        self.assertEqual([risk["entry"] for risk in self.grants(report)], ["settings-1:permissions.allow.1"])
        text = render(report)
        self.assertIn("Write", text)
        self.assertIn("SSH", text)
        self.assertNotIn("AWS", text)
        self.assertNotIn(".env", text)
        self.assertEqual(self.grants(inspect([self.settings(allow=["Write"], deny=["Edit"])])), [])

    # Why: #1502
    def test_a_user_read_deny_covers_project_edits_only_in_discovery(self):
        user = self.settings("user.json", deny=["Read(~/.ssh/**)"])
        project = self.settings("project.json", allow=["Edit(~/.ssh/**)"])
        paths = [user, project]
        selected = inspect(paths)
        self.assertEqual([risk["entry"] for risk in self.grants(selected)], ["settings-2:permissions.allow.1"])
        discovered = inspect(paths, discovered=True, scopes=["user", "project"],
                             discovered_files={"settings-1": "~/.claude/settings.json",
                                               "settings-2": ".claude/settings.json"})
        self.assertEqual(self.grants(discovered), [])

    # Why: #1502
    def test_unresolved_file_rules_keep_their_positions(self):
        path = self.settings(allow=["Read(~/.ssh/**)", "Edit(~/private-marker/**)"],
                             ask=["Read(~/.ssh/[ab]*)"])
        report = inspect([path])
        gaps = " ".join(report["inspection_gaps"])
        self.assertIn("Rule 2 in permissions.allow", gaps)
        self.assertIn("Rule 1 in permissions.ask", gaps)
        self.assertNotIn("private-marker", render(report))
