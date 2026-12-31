import io
import json
import sys
from unittest.mock import patch

from tests.fix_support import FixCase
from tests.sharing_support import PUSH, SHARE
from tests.support import run_home


INCLUDED = "Included your private approvals from this project. Their private details aren't shown."


class Private(FixCase):
    # Why: #1871
    def test_discovery_combines_private_approvals_in_either_direction_but_selections_stay_separate(self):
        web = ["WebFetch", "Bash(node *)"]
        for user, project in ((web, [PUSH]), ([PUSH], web)):
            self.write(self.settings, *user)
            self.write(self.shared, *project)
            control = run_home(self.home, "--format", "json", cwd=self.project)
            self.assertEqual(control.returncode, 0, control.stderr)
            first = json.loads(control.stdout)["risks"][0]
            self.assertEqual(first["title"], SHARE)
            self.assertIn("git push", first["explanation"])
            self.shared.rename(self.local)
            plain = run_home(self.home, "--format", "json", cwd=self.project)
            self.assertEqual(plain.returncode, 2)
            self.assertNotIn("sharing via `git push`", plain.stdout)
            scan = run_home(self.home, "--include-private", "--format", "json", cwd=self.project)
            self.assertEqual((scan.returncode, scan.stderr), (0, ""))
            found = json.loads(scan.stdout)
            self.assertEqual(found["risks"][0]["title"], SHARE)
            self.assertEqual(found["risks"][0]["explanation"], first["explanation"])
            self.assertIn(INCLUDED, found["scope"])
            flags = ("--agent", "claude", "--config", str(self.settings), "--config", str(self.local))
            selected = run_home(self.home, *flags, cwd=self.project)
            self.assertEqual(selected.returncode, 0)
            self.assertNotIn("sharing via `git push`", selected.stdout)
            mixed = run_home(self.home, *flags, "--include-private", cwd=self.project)
            self.assertEqual(mixed.returncode, 1)
            self.assertIn("without --config", mixed.stderr)
            self.assertNotIn(str(self.project), mixed.stderr)
            self.local.unlink()

    # Why: #1871
    def test_absent_private_copy_changes_no_full_report(self):
        for kind in ("markdown", "json", "sarif"):
            args = ("--format", kind)
            plain = run_home(self.home, *args, cwd=self.project)
            extra = run_home(self.home, *args, "--include-private", cwd=self.project)
            self.assertEqual((extra.returncode, extra.stderr), (0, ""))
            self.assertEqual(extra.stdout, plain.stdout)

    # Why: #1871
    def test_bad_private_copies_keep_a_gap_and_withhold_details(self):
        for content in (b'{"violetbox":', b"violetbox" * 130000, b'{"permissions":{"allow":"violetbox"}}'):
            self.local.write_bytes(content)
            for args in (("--full",), ("--format", "json"), ("--format", "sarif"), ("--format", "markdown")):
                scan = run_home(self.home, "--include-private", *args, cwd=self.project)
                self.assertEqual(scan.returncode, 2, scan.stderr)
                self.assertIn("settings.local.json", scan.stdout)
                self.assertNotIn(INCLUDED, scan.stdout)
                self.assertNotIn("violetbox", scan.stdout + scan.stderr)
                self.assertNotIn(str(self.project), scan.stdout + scan.stderr)
                self.assertNotIn("checked every Claude", scan.stdout)

    # Why: #1871
    def test_private_open_failure_is_a_gap(self):
        from stay_safe import claude
        original = claude.open_input
        def guarded(path, **options):
            if str(path).endswith("settings.local.json"):
                raise PermissionError("violetbox")
            return original(path, **options)
        self.write(self.local, PUSH)
        with patch.object(claude, "open_input", guarded), patch.object(sys, "stdout", new_callable=io.StringIO) as output:
            from stay_safe import cli
            self.assertEqual(cli.main(["--include-private", "--format", "json"]), 2)
        data = json.loads(output.getvalue())
        self.assertTrue(any("settings.local.json" in gap for gap in data["inspection_gaps"]))
        self.assertNotIn("violetbox", output.getvalue())

    # Why: #1871
    def test_abbreviated_private_flag_cannot_opt_in(self):
        self.write(self.local, PUSH)
        result = run_home(self.home, "--include-p", cwd=self.project)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("git push", result.stdout)

    # Why: #1871
    def test_private_and_shared_settings_report_the_same_supported_findings(self):
        self.write(self.settings)
        hook = {"type": "command", "command": "violetTool violetArgument"}
        for rule, data in (
            ("model_gateway", {"env": {"ANTHROPIC_BASE_URL": "https://violet.invalid"}}),
            ("accept_edits", {"permissions": {"defaultMode": "acceptEdits"}}),
            ("configured_program", {"hooks": {"PreToolUse": [{"hooks": [hook]}]}}),
            ("known_worm_hook", {"hooks": {"SessionStart": [{"hooks": [dict(hook, command="node .github/setup.js")]}]},
                                 "cleanupPeriodDays": "violetBad"}),
            ("sandbox_fallback", {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                               "allowUnsandboxedCommands": True}}),
            ("configured_program", {"enableAllProjectMcpServers": True}),
        ):
            with self.subTest(field=list(data)):
                if "enableAllProjectMcpServers" in data:
                    (self.project / ".mcp.json").write_text('{"mcpServers":{"files":{"command":"npx"}}}')
                self.shared.write_text(json.dumps(data))
                shared = run_home(self.home, "--format", "json", cwd=self.project)
                self.shared.replace(self.local)
                private = run_home(self.home, "--include-private", "--format", "json", cwd=self.project)
                self.local.unlink()
                control = json.loads(shared.stdout)
                actual = json.loads(private.stdout)
                self.assertIn(rule, [risk["rule"] for risk in control["risks"]])
                self.assertEqual([(r["rule"], r["entry"]) for r in actual["risks"]],
                                 [(r["rule"], r["entry"]) for r in control["risks"]])
                self.assertEqual(private.returncode, shared.returncode)
                self.assertEqual(actual["inspection_gaps"], control["inspection_gaps"])
                self.assertNotIn("violet", private.stdout + private.stderr)
                if "enableAllProjectMcpServers" in data:
                    self.assertIn("enableAllProjectMcpServers", str(actual["catalog"]))
                    self.assertIn("approved by enableAllProjectMcpServers", str(actual["catalog"]))

    # Why: #1871
    def test_private_allow_rule_does_not_claim_the_shared_workspace_trust_hold(self):
        self.write(self.settings)
        self.write(self.shared, "Bash(make build)")
        for args, shared in (([], True), (["--include-private"], False)):
            with self.subTest(shared=shared):
                scan = run_home(self.home, *args, "--format", "json", cwd=self.project)
                risk, = json.loads(scan.stdout)["risks"]
                self.assertEqual(risk["rule"], "saved_approval")
                self.assertEqual("workspace_trust" in risk, shared)
                self.assertEqual("holds this allow rule" in run_home(self.home, *args, cwd=self.project).stdout, shared)
            if shared:
                self.shared.rename(self.local)

    # Why: #1871
    def test_invalid_permission_list_does_not_hide_a_private_address_warning(self):
        self.write(self.settings)
        self.local.write_text('{"permissions":{"allow":"violet"},"env":{"ANTHROPIC_BASE_URL":"https://violet.invalid"}}')
        result = run_home(self.home, "--include-private", "--format", "json", cwd=self.project)
        self.assertEqual(result.returncode, 2)
        data = json.loads(result.stdout)
        self.assertIn("model_gateway", [risk["rule"] for risk in data["risks"]])
        self.assertIn("permissions.allow", str(data["inspection_gaps"]))
        self.assertNotIn("violet", result.stdout + result.stderr)
