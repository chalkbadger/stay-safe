import json
import re
from html import unescape

from stay_safe import claude_report
from stay_safe.report import render, render_all
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.overview_lists_findings_first import test_web_approvals as web
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.paste_support import paste_settings
from tests.report_support import OverviewCase


SHARE = "A hijacked agent could reach other people through your account."
SHORT = "Outside text could get Claude to run code."
NEAR = "One approval away: pushing or publishing."
SCRIPT = "Bash(python3:*)"
PUSH = "Bash(git push *)"
INSTALL = "Bash(npm install *)"


class SharingPath(OverviewCase):
    scan = web.WebApprovals.scan
    discovery = web.WebApprovals.discovery

    # Why: #1706
    def test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format(self):
        report = self.scan(settings("WebFetch", SCRIPT, "Bash(git push private-target)"))
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            raw = render(report, fmt)
            self.assertNotIn("private-target", raw)
            if fmt == "html":
                raw = unescape(re.sub("<[^>]+>", "", raw))
            if fmt == "json":
                rows = json.loads(raw)["risks"]
                raw = str(rows[0])
            if fmt == "sarif":
                rows = json.loads(raw)["runs"][0]["results"]
                raw = rows[0]["message"]["text"]
            if fmt in ("json", "sarif"):
                self.assertEqual(sum(SHARE in str(row) for row in rows), 1)
                self.assertNotRegex(str(rows[1:]), r"settings-1:permissions.allow.[123]\b")
            else:
                first, _, rest = raw.partition("Claude Code finding 2")
                self.assertIn(SHARE, first)
                self.assertNotRegex(rest.split("Configuration")[0], r"Rule .*settings-1:permissions.allow.[123]\b")
            for phrase in (SHARE, SHORT, "your settings allow", "required reviews", "WebFetch", SCRIPT,
                           "git push", "outside auto mode", "could still push", "project information"):
                self.assertIn(phrase, raw)
        self.assertIn(SHARE, render_all([(self.report(QUIET), {}), (report, {})]).split("# Codex configuration")[0])

    # Why: #1706
    def test_matching_rules_break_only_the_covered_steps(self):
        for kind in ("ask", "deny"):
            for block in ("WebFetch", "Bash(python3 *)", "Bash(git:*)", "Bash(git push *)", "Bash(git pu*)"):
                text = render(self.scan(settings("WebFetch", SCRIPT, PUSH, **{kind: [block]})))
                self.assertNotIn(SHARE, text)
                self.assertEqual(NEAR in text, "git" in block)
            for block in ("Bash(git push)", "Bash(git push other)"):
                self.assertIn(SHARE, render(self.scan(settings("WebFetch", SCRIPT, PUSH, **{kind: [block]}))))
            exact = "Bash(git push private-target)"
            self.assertNotIn(SHARE, render(self.scan(settings("WebFetch", SCRIPT, exact, **{kind: [exact]}))))
        for rules in ((PUSH, SCRIPT), ("WebFetch", PUSH), ("Bash(npm ci)", PUSH)):
            text = render(self.scan(settings(*rules)))
            self.assertNotIn(SHARE, text)
            self.assertNotIn(NEAR, text)
        self.assertIn(NEAR, render(self.scan(settings(INSTALL))))
        self.assertIn(SHARE, render(self.scan(settings("WebFetch", "Edit", PUSH))))

    # Why: #1706
    def test_merged_block_leaves_only_script_or_package_access(self):
        for rules, remaining in (([INSTALL], INSTALL), (["WebFetch", SCRIPT], SCRIPT)):
            commands = [PUSH, "Bash(gh pr merge *)", "Bash(npm publish *)"]
            data = settings(*rules, PUSH, "Bash(gh pr merge:*)", "Bash(npm publish)")
            before = render(self.scan(data))
            self.assertIn(SHARE, before)
            block = paste_settings(before)
            self.assertCountEqual(block["permissions"]["ask"], commands)
            data["permissions"].update(block.pop("permissions"))
            data.update(block)
            after = render(self.scan(data))
            self.assertNotIn(SHARE, after)
            self.assertIn(NEAR, after)
            self.assertIn(remaining, after)
            self.assertIn("could still push", after)
            self.assertNotIn("permissions.allow.3`", after.split("## Configuration")[0])

    # Why: #1706
    def test_discovery_managed_policy_and_selected_snapshots(self):
        user, project = settings("Bash(gh api *)", SCRIPT), settings(PUSH)
        self.assertIn(SHARE, render(self.discovery(user, project, {})))
        for managed in ({"allowManagedPermissionRulesOnly": True}, {"permissions": {"ask": [PUSH]}}):
            self.assertNotIn(SHARE, render(self.discovery(user, project, managed)))
        self.assertNotIn(SHARE, render(self.scan(user, project)))
        private = self.root / ".claude" / "settings.local.json"
        private.parent.mkdir(exist_ok=True)
        private.write_text(json.dumps(settings(INSTALL, PUSH)), encoding="utf-8")
        self.assertIn(SHARE, render(claude_report.inspect([private])))

    # Why: #1706
    def test_mixed_readers_share_one_change_and_name_the_remaining_command(self):
        data = settings("WebFetch", "Bash(curl *)", SCRIPT, PUSH, "Bash(npm publish:*)", ask=["Bash(git *)"])
        report = self.scan(data)
        text = render(report)
        self.assertEqual(paste_settings(text)["permissions"]["ask"], ["Bash(npm publish *)"])
        self.assertIn("npm and GitHub logins stay readable unless you block them", text)
        self.assertIn("as written", text)
        self.assertIn("aliases", text)
        self.assertEqual(sum(SHARE in str(risk) for risk in report["risks"]), 1)
        self.assertNotIn("git push", report["risks"][0]["explanation"])
        self.assertIn("npm publish", report["risks"][0]["explanation"])

    # Why: #1726
    def test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private(self):
        api = "Bash(gh api repos/hiddenrepo/issues*)"
        data = settings(api, SCRIPT)
        report = self.scan(data)
        first = report["risks"][0]
        self.assertEqual(first["title"], SHARE)
        self.assertEqual(first["explanation"].count("gh api"), 1)
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            text = render(report, fmt)
            for phrase in (SHARE, SHORT, "send files", "GitHub write"):
                self.assertIn(phrase, text)
            self.assertNotIn("hiddenrepo", text)
            self.assertNotIn("Bash(gh api *)", text)
        self.assertIn(SHARE, render_all([(self.report(QUIET), {}), (report, {})]).split("# Codex configuration")[0])
        self.assertNotIn(SHARE, render(self.scan(settings(api))))
        self.assertNotIn(SHARE, render(self.scan(dict(data, sandbox=web.LOCK))))
        self.assertIn(SHARE, render(self.discovery(settings(api), settings(SCRIPT), {})))
        self.assertNotIn(SHARE, render(self.scan(settings(api), settings(SCRIPT))))
        private = self.root / ".claude" / "settings.local.json"
        private.parent.mkdir(exist_ok=True)
        private.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn(SHARE, render(claude_report.inspect([private])))
        for key in ("ask", "deny"):
            for block in (api, "Bash(gh api repos/*)", "Bash(gh api:*)", "Bash(gh *)"):
                mixed = settings(api, SCRIPT, "Bash(wget*)", **{key: [block]})
                text = render(self.scan(mixed))
                self.assertNotIn(SHARE, text)
                self.assertIn(NEAR, text)
                self.assertIn(web.TITLE, text)

    # Why: #1726
    def test_wildcard_reader_keeps_the_push_prompt_scoped(self):
        data = settings("Bash(curl*)", SCRIPT, PUSH)
        text = render(self.scan(data))
        self.assertIn(SHARE, text)
        ask = paste_settings(text)["permissions"]["ask"]
        self.assertEqual(ask, [PUSH])
        data["permissions"]["ask"] = ask
        after = render(self.scan(data))
        self.assertNotIn(SHARE, after)
        self.assertIn(NEAR, after)

    # Why: #1726
    def test_mixed_web_rules_pair_each_safe_label_with_its_slot_and_share_removal_advice(self):
        data = settings("Bash(curl *)", SCRIPT, PUSH, "Bash(curl -s http://localhost/*)",
                        "Bash(wget https://example.invalid/*)", "Bash(gh api repos/demo/notes/issues*)")
        report = self.scan(data)
        self.assertEqual([risk["title"] for risk in report["risks"]], [SHARE])
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            text = render(report, fmt)
            if fmt == "html":
                text = unescape(re.sub("<[^>]+>", "", text))
            if fmt == "json":
                text = str(json.loads(text)["risks"][0])
            if fmt == "sarif":
                text = json.loads(text)["runs"][0]["results"][0]["message"]["text"]
            text = text.replace("`", "")
            for slot, label in enumerate(("Bash(curl *)", SCRIPT, PUSH, "curl wildcard (arguments withheld)",
                                          "wget wildcard (arguments withheld)", "gh api wildcard (arguments withheld)"), 1):
                self.assertEqual(text.count(f"{label} at settings-1:permissions.allow.{slot}"), 1, (fmt, label))
            self.assertEqual(text.count("Check each listed rule in permissions.allow"), 1)
            self.assertIn("remove any you no longer need", text)
            self.assertEqual(text.count("Your other rules can still allow matching commands."), 1)
        data["permissions"].update(paste_settings(render(report))["permissions"])
        first = self.scan(data)["risks"][0]
        self.assertIn("GitHub write", first["explanation"])
        self.assertNotIn("git push", first["explanation"])
        data["permissions"]["ask"].append(data["permissions"]["allow"].pop())
        self.assertIn(NEAR, render(self.scan(data)))
