import json

from tests.support import ConfigCase, agent_home, run_home


class HostedClaudeTests(ConfigCase):
    # Why: #300
    def test_cloud_discovery_identifies_the_project_hook_and_its_removal(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["Bash"]}}')
        project = self.root / "checkout"
        settings = project / ".claude/settings.json"
        settings.parent.mkdir(parents=True)
        data = {"permissions": {"defaultMode": "bypassPermissions", "allow": ["WebFetch"]},
                "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "seed-private-command"}]}]}}
        settings.write_text(json.dumps(data))
        cloud = {"CLAUDE_CODE_REMOTE": "true"}
        args = ("--agent", "claude")
        run = run_home(home, *args, "--format", "json", cwd=project, **cloud)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual([r["rule"] for r in report["risks"]], ["network_access", "configured_program"])
        mode = next(entry for entry in report["catalog"] if entry["name"] == "permissions.defaultMode")
        self.assertIn("bypassPermissions", mode["observations"])
        self.assertIn("cannot select", " ".join(mode["observations"]))
        hook = report["risks"][1]["explanation"]
        self.assertIn("SessionStart", hook)
        self.assertIn("cloud workspace", hook)
        self.assertIn("standalone", hook)
        rendered = run_home(home, *args, cwd=project, **cloud)
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        for part in ("remove hook 1 of matcher group 1", ".claude/settings.json", "network policy",
                     "setup scripts", "organization policy", "Project thread", "cannot select"):
            self.assertIn(part, rendered.stdout)
        for wrong in ("skips permission prompts", "on your computer", "trusted a parent folder", "seed-private"):
            self.assertNotIn(wrong, rendered.stdout)
        del data["hooks"]
        settings.write_text(json.dumps(data))
        after = run_home(home, "--format", "json", cwd=project, **cloud)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual([r["rule"] for r in json.loads(after.stdout)["risks"]], ["network_access"])
        data["permissions"]["allow"] = 23
        settings.write_text(json.dumps(data))
        gap = run_home(home, *args, "--format", "json", cwd=project, **cloud)
        self.assertEqual(gap.returncode, 2, gap.stderr)
        self.assertIn("permissions.allow", " ".join(json.loads(gap.stdout)["inspection_gaps"]))
        data["permissions"]["allow"] = ["WebFetch"]
        settings.write_text(json.dumps(data))
        local = run_home(home, *args, "--format", "json", cwd=project, CLAUDE_CODE_REMOTE="false")
        self.assertIn("commands_without_prompts", [r["rule"] for r in json.loads(local.stdout)["risks"]])

    def test_cloud_discovery_reports_an_unreadable_or_linked_project_settings_folder(self):
        home = agent_home(self.root, claude='{"permissions":{"allow":["Bash"]}}')
        checkout = self.root / "project"
        checkout.mkdir()
        for linked in (False, True):
            with self.subTest(linked=linked):
                if linked:
                    (checkout / ".claude").symlink_to(home / ".claude", target_is_directory=True)
                run = run_home(home, "--agent", "claude", "--format", "json", cwd=checkout, CLAUDE_CODE_REMOTE="true")
                self.assertEqual(run.returncode, 2, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual(report["risks"], [])
                self.assertEqual(report["sources_read"], [])
                self.assertTrue(report["inspection_gaps"])
