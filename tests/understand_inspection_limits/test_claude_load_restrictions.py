from html import unescape
import json
import re
import subprocess
import sys

from tests.support import ConfigCase, agent_home, copy_checkout, fixture_pythonpath, hang_guard


INVALID = ({"cleanupPeriodDays": "invalid"}, {"sandbox": {"network": {"httpProxyPort": None}}},
           {"sandbox": {"network": {"socksProxyPort": None}}})
DENY = {"deny": ["Bash"]}
ALLOW = {"allow": ["Bash(npm install *)"]}
UNKNOWN = "We couldn't determine who decides."
LIMIT = "so this can't tell what your agent can do without asking."
CAUTION = "A file like this can make an unsafe project look safe."
AUTHOR = "If you didn't write it, find out who did before you open the project."


class LoadRestrictionTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude="{}", codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        self.user = self.home / ".claude/settings.json"
        self.project = self.root / "sample"
        self.shared = self.project / ".claude/settings.json"
        self.shared.parent.mkdir(parents=True)

    def scan(self, *args, combined=False, status=2):
        save = "--save" in args
        checkout = copy_checkout(self.root / "scanner") if save else None
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *([] if combined else ["--agent", "claude"]), *args],
                             cwd=self.project, env={"HOME": str(self.home), "STAY_SAFE_TEST_NO_NETWORK": "1",
                                                    "PYTHONPATH": fixture_pythonpath(checkout) if save else fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(run.returncode, status, run.stderr)
        if save:
            return unescape(re.sub("<[^>]+>", "", (checkout / "stay-safe-report.html").read_text(encoding="utf-8")))
        return run.stdout

    # Why: #1947
    def test_the_opening_names_the_file_and_setting_until_repaired(self):
        for path, label in ((self.shared, ".claude/settings.json"), (self.user, "~/.claude/settings.json")):
            for gap, field in zip(INVALID, ("cleanupPeriodDays", "httpProxyPort", "socksProxyPort")):
                with self.subTest(label=label, field=field):
                    path.write_text(json.dumps(gap), encoding="utf-8")
                    text = " ".join(self.scan().split())
                    self.assertTrue(text.startswith(f"Claude Code may skip {label}, {LIMIT}"), text)
                    self.assertIn(f"Fix or remove `{field}`, then rescan.", text)
                    for sentence in (CAUTION, AUTHOR):
                        self.assertEqual(text.count(sentence), int(path == self.shared))
            path.write_text('{"permissions":{"defaultMode":"default"}}' if path == self.user else '{}', encoding="utf-8")
            self.assertNotIn(LIMIT, " ".join(self.scan(status=0).split()))

    # Why: #1947
    def test_multiple_corrections_identify_their_files_in_the_combined_screen_and_exports(self):
        self.user.write_text(json.dumps({**INVALID[0], "permissions": {"defaultMode": "auto", **ALLOW}}), encoding="utf-8")
        self.shared.write_text("{", encoding="utf-8")
        for fmt in ("combined", "markdown", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                raw = (self.scan(combined=True) if fmt == "combined" else self.scan("--save") if fmt == "html"
                       else self.scan("--format", fmt))
                text = " ".join(raw.split())
                self.assertIn("Claude Code may skip ~/.claude/settings.json and we couldn't read .claude/settings.json", text)
                field = "cleanupPeriodDays" if fmt == "html" else "`cleanupPeriodDays`"
                self.assertIn(f"Fix or remove {field} in ~/.claude/settings.json, then rescan.", text)
                self.assertIn("Check .claude/settings.json, then rescan.", text)
                if fmt == "combined":
                    self.assertLessEqual(len(raw.splitlines()), 24)
                    self.assertLessEqual(max(map(len, raw.splitlines())), 80)
        self.user.write_text("{}", encoding="utf-8")
        self.shared.write_text('{"sandbox":{"network":{"httpProxyPort":null,"socksProxyPort":null}}}', encoding="utf-8")
        self.assertIn("Fix or remove `httpProxyPort` and `socksProxyPort`, then rescan.", " ".join(self.scan().split()))

    # Why: #1947
    def test_project_warning_once_in_each_export_and_before_three_combined_actions(self):
        self.user.write_text(json.dumps({"permissions": {"defaultMode": "auto", **ALLOW}}), encoding="utf-8")
        self.shared.write_text(json.dumps(INVALID[0]), encoding="utf-8")
        for fmt in ("markdown", "json", "sarif", "html", "combined"):
            with self.subTest(fmt=fmt):
                raw = (self.scan(combined=True) if fmt == "combined" else self.scan("--save") if fmt == "html"
                       else self.scan("--format", fmt))
                text = " ".join(raw.split())
                for sentence in (f"Claude Code may skip .claude/settings.json, {LIMIT}", CAUTION, AUTHOR):
                    self.assertEqual(text.count(sentence), 1, sentence)
                self.assertIn("cleanupPeriodDays", text)
                self.assertIn("rescan", text)
                if fmt == "combined":
                    self.assertLess(text.index(LIMIT), text.index("1. Codex"))
                    self.assertEqual(re.findall(r"^(\d+)\. ", raw, re.M), ["1", "2", "3"])
                    self.assertIn("more like these", text)
                    self.assertLessEqual(len(raw.splitlines()), 24)
                    self.assertLessEqual(max(map(len, raw.splitlines())), 80)

    # Why: #1947
    def test_unreadable_malformed_and_private_project_files_prompt_an_author_check(self):
        local = self.shared.with_name("settings.local.json")
        for path, args in ((self.shared, ()), (local, ("--include-private",))):
            for data in ("{", None, json.dumps(INVALID[1])):
                with self.subTest(name=path.name, data=data):
                    if data is None:
                        path.mkdir()
                    else:
                        path.write_text(data, encoding="utf-8")
                    text = " ".join(self.scan(*args).split())
                    if data is None:
                        path.rmdir()
                    else:
                        path.unlink()
                    self.assertIn(path.name, text)
                    self.assertIn(CAUTION, text)
                    self.assertIn(AUTHOR, text)
                    if data and data != "{":
                        self.assertIn("httpProxyPort", text)

    # Why: #1947
    def test_only_a_loaded_deny_establishes_that_the_command_is_blocked(self):
        for user, project, expected, status in (
            ({"permissions": ALLOW}, {**INVALID[0], "permissions": DENY}, UNKNOWN, 2),
            ({**INVALID[1], "permissions": DENY}, {"permissions": ALLOW}, UNKNOWN, 2),
            ({"permissions": ALLOW}, {"permissions": DENY}, "Blocked.", 0),
            ({"permissions": {**ALLOW, **DENY}}, {**INVALID[2], "permissions": DENY}, "Blocked.", 2),
        ):
            with self.subTest(user=user, project=project):
                self.user.write_text(json.dumps(user), encoding="utf-8")
                self.shared.write_text(json.dumps(project), encoding="utf-8")
                report = json.loads(self.scan("--format", "json", status=status))
                source = "settings-1" if "allow" in user["permissions"] else "settings-2"
                self.assert_finding(report, "saved_approval", source + ":permissions.allow.1", decision=expected)

    # Why: #1947
    def test_a_skippable_github_deny_leaves_the_answer_open(self):
        rule = "mcp__github__merge_pull_request"
        server = {"type": "http", "url": "https://api.githubcopilot.com/mcp/"}
        (self.home / ".claude.json").write_text(json.dumps({"mcpServers": {"github": server}}), encoding="utf-8")
        self.user.write_text(json.dumps({"permissions": {"allow": [rule]}}), encoding="utf-8")
        self.shared.write_text(json.dumps({**INVALID[0], "permissions": {"deny": [rule]}}), encoding="utf-8")
        self.assertNotIn("blocked by deny", self.scan())
        report = json.loads(self.scan("--format", "json"))
        self.assert_finding(report, "approved_mcp_tools", "settings-1:permissions.allow.1", decision=UNKNOWN)

    # Why: #1947
    def test_selected_snapshots_keep_separate_answers_and_private_labels(self):
        for path, gap in ((self.user, INVALID[0]), (self.shared, {})):
            path.write_text(json.dumps({**gap, "permissions": {**ALLOW, **DENY}}), encoding="utf-8")
        text = self.scan("--config", str(self.user), "--config", str(self.shared), "--format", "json")
        report = json.loads(text)
        self.assertIn("Claude Code may skip settings-1", text)
        self.assertNotIn(CAUTION, text)
        self.assertNotIn(str(self.root), text)
        for number, answer in enumerate((UNKNOWN, "Blocked."), 1):
            self.assert_finding(report, "saved_approval", f"settings-{number}:permissions.allow.1", decision=answer)

    # Why: #1954
    def test_project_container_errors_name_the_field_until_repaired(self):
        for field in ("hooks", "permissions", "permissions.allow", "permissions.ask", "permissions.deny",
                      "sandbox", "sandbox.filesystem", "enabledPlugins"):
            with self.subTest(field=field):
                parent, _, key = field.partition(".")
                data = {parent: {key: False} if key else False}
                self.shared.write_text(json.dumps(data), encoding="utf-8")
                text = " ".join(self.scan().split())
                self.assertTrue(text.startswith(f"Claude Code may skip .claude/settings.json, {LIMIT}"), text)
                self.assertIn(f"Fix or remove `{field}`, then rescan.", text)
                report = json.loads(self.scan("--format", "json"))
                gap, = [item for item in report["inspection_gaps"] if item.startswith(f"settings-2: {field} ")]
                self.assertIn(f"Fix or remove `{field}`, then rescan.", report.get("gap_notes", {}).get(gap, ""))
        self.shared.write_text('{"enabledPlugins":{}}', encoding="utf-8")
        self.assertNotIn(LIMIT, " ".join(self.scan(status=0).split()))

    # Why: #1954
    def test_project_container_warning_in_full_reports_and_before_combined_actions(self):
        self.user.write_text(json.dumps({"permissions": {"defaultMode": "auto", **ALLOW}}), encoding="utf-8")
        self.shared.write_text('{"permissions":{"ask":false}}', encoding="utf-8")
        for fmt in ("combined", "terminal", "markdown", "json", "sarif", "html"):
            with self.subTest(fmt=fmt):
                raw = (self.scan(combined=True) if fmt == "combined" else self.scan("--save") if fmt == "html"
                       else self.scan("--full") if fmt == "terminal" else self.scan("--format", fmt))
                text = " ".join(raw.split()).replace("`", "")
                self.assertIn(f"Claude Code may skip .claude/settings.json, {LIMIT}", text)
                self.assertIn("Fix or remove permissions.ask, then rescan.", text)
                if fmt == "combined":
                    self.assertLess(text.index(LIMIT), text.index("1. Codex"))
                    self.assertEqual(re.findall(r"^(\d+)\. ", raw, re.M), ["1", "2", "3"])
                    self.assertIn("more like these", text)
                    self.assertLessEqual(len(raw.splitlines()), 24)
                    self.assertLessEqual(max(map(len, raw.splitlines())), 80)

    # Why: #1954
    def test_project_local_container_warning_requires_private_inclusion(self):
        local = self.shared.with_name("settings.local.json")
        local.write_text('{"hooks":[]}', encoding="utf-8")
        self.assertNotIn(LIMIT, " ".join(self.scan().split()))
        text = " ".join(self.scan("--include-private").split())
        self.assertIn("Claude Code may skip .claude/settings.local.json", text)
        self.assertIn("Fix or remove `hooks`, then rescan.", text)

    # Why: #1954
    def test_individual_errors_and_nonproject_containers_do_not_warn_about_file_loading(self):
        for data in ({"permissions": {"ask": [False]}}, {"permissions": {"ask": ["Bash("]}},
                     {"hooks": {"UnknownEvent": []}},
                     {"enabledPlugins": {"sample": []}}):
            with self.subTest(data=data):
                self.shared.write_text(json.dumps(data), encoding="utf-8")
                self.assertNotIn(LIMIT, " ".join(self.scan().split()))
        self.shared.write_text('{"hooks":[]}', encoding="utf-8")
        self.assertNotIn(LIMIT, " ".join(self.scan("--config", str(self.shared)).split()))
        self.shared.write_text("{}", encoding="utf-8")
        self.user.write_text('{"hooks":[]}', encoding="utf-8")
        self.assertNotIn(LIMIT, " ".join(self.scan().split()))

    # Why: #1954
    def test_project_container_error_leaves_a_deny_uncertain(self):
        self.user.write_text(json.dumps({"permissions": ALLOW}), encoding="utf-8")
        for extra, answer, status in (({"ask": False}, UNKNOWN, 2), ({"ask": []}, "Blocked.", 0)):
            with self.subTest(extra=extra):
                self.shared.write_text(json.dumps({"permissions": {**DENY, **extra}}), encoding="utf-8")
                report = json.loads(self.scan("--format", "json", status=status))
                self.assert_finding(report, "saved_approval", "settings-1:permissions.allow.1", decision=answer)

    # Why: #1954
    def test_combined_project_container_corrections_fit_with_three_actions_and_overflow(self):
        self.user.write_text(json.dumps({"permissions": {"defaultMode": "auto", **ALLOW}}), encoding="utf-8")
        self.shared.write_text('{"permissions":{"ask":false}}', encoding="utf-8")
        self.shared.with_name("settings.local.json").write_text('{"permissions":{"deny":false}}', encoding="utf-8")
        raw = self.scan("--include-private", combined=True)
        text = " ".join(raw.split())
        self.assertIn("Fix or remove `permissions.ask` in .claude/settings.json, then rescan.", text)
        self.assertIn("Fix or remove `permissions.deny` in .claude/settings.local.json, then rescan.", text)
        self.assertEqual(re.findall(r"^(\d+)\. ", raw, re.M), ["1", "2", "3"])
        self.assertIn("more like these", text)
        self.assertLessEqual(max(map(len, raw.splitlines())), 80)
        self.assertLessEqual(len(raw.splitlines()), 24)
        self.shared.write_text(json.dumps({"permissions": {"allow": False, "ask": False, "deny": False},
                                           "sandbox": {"filesystem": False}, "hooks": [], "enabledPlugins": []}),
                               encoding="utf-8")
        crowded = self.scan("--include-private", combined=True)
        self.assertEqual(re.findall(r"^\d+\. .*", raw, re.M), re.findall(r"^\d+\. .*", crowded, re.M))
        for part in ("permissions.allow", "sandbox.filesystem", "enabledPlugins", "more like these.", "Not checked:"):
            self.assertIn(part, crowded)
        self.assertLessEqual(max(map(len, crowded.splitlines())), 80)
        self.assertLessEqual(len(crowded.splitlines()), 24)
