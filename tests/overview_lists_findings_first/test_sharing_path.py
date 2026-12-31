import json
import re
from html import unescape

from stay_safe import claude_report
from stay_safe.report import render, render_all
from tests.overview_lists_findings_first import test_web_approvals as web
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.paste_support import paste_settings
from tests.sharing_support import ASK_PUSH, DENY_PUSH, INSTALL, PUBLISH_NEAR, GIT_OPTIONS, NEAR, PUSH, PREFIX, SCRIPT, SHARE, SHORT, SharingCase


class SharingPath(SharingCase):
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

    # Why: #1726
    def test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private(self):
        api = "Bash(gh api repos/hiddenrepo/issues*)"
        data = settings(api, PREFIX)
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
        self.assertIn(SHARE, render(self.discovery(settings(api), settings(PREFIX), {})))
        self.assertNotIn(SHARE, render(self.scan(settings(api), settings(PREFIX))))
        private = self.root / ".claude" / "settings.local.json"
        private.parent.mkdir(exist_ok=True)
        private.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn(SHARE, render(claude_report.inspect([private])))
        for key in ("ask", "deny"):
            for block in (api, "Bash(gh api repos/*)", "Bash(gh api:*)", "Bash(gh *)"):
                mixed = settings(api, PREFIX, "Bash(wget*)", **{key: [block]})
                text = render(self.scan(mixed))
                self.assertNotIn(SHARE, text)
                self.assertIn(NEAR, text)
                self.assertIn(web.TITLE, text)

    # Why: #1897
    def test_push_limits_follow_the_snapshot_and_leave_other_routes_open(self):
        for kind, state in (("ask", ASK_PUSH), ("deny", DENY_PUSH)):
            for block in (PUSH, "Bash(git push:*)", "Bash(git *)", "Bash(git pu*)"):
                for extra in ([], [SCRIPT], ["Bash(npm publish *)"]):
                    with self.subTest(kind=kind, block=block, extra=extra):
                        data = settings(INSTALL, PUSH, *extra, **{kind: [block]})
                        first = self.scan(data)["risks"][0]
                        self.assertEqual(first["title"], SHARE if extra else "A hijacked agent could hurt you.")
                        detail = first["explanation"]
                        self.assertEqual(detail.count(state), 1)
                        self.assertNotIn(NEAR, detail)
                        self.assertNotIn("No push, merge or publish", detail)
                        self.assertEqual(PUBLISH_NEAR in detail, not extra)
            exact = "Bash(git push)"
            for approvals in ([], [exact]):
                with self.subTest(kind=kind, approvals=approvals):
                    text = render(self.scan(settings(INSTALL, *approvals, **{kind: [exact]})))
                    self.assertIn(f"Rule 1 in permissions.{kind} was not checked.", text)
                    self.assertIn(NEAR, text)
                    self.assertNotIn(state, text)
            for narrow in ("Bash(git push origin main)", "Bash(git push)", "Bash( * )"):
                first = self.scan(settings(INSTALL, PUSH, **{kind: [narrow]}))["risks"][0]
                self.assertEqual(first["title"], SHARE)
                self.assertNotIn(state, first["explanation"])
        user = settings(INSTALL, PUSH, ask=[PUSH])
        project = settings(deny=["Bash(git *)"])
        self.assertIn(DENY_PUSH, render(self.discovery(user, project, {})))
        managed = dict(user, allowManagedPermissionRulesOnly=True)
        self.assertIn(ASK_PUSH, render(self.discovery({}, project, managed)))
        separate = self.scan(user, settings(INSTALL, deny=[PUSH]))
        details = [risk["explanation"] for risk in separate["risks"] if risk["title"].endswith("hurt you.")]
        self.assertEqual([(ASK_PUSH in d, DENY_PUSH in d) for d in details], [(True, False), (False, True)])

    # Why: #1897
    def test_push_ask_qualifies_only_a_hook_that_can_approve_bash(self):
        for matcher in ("Bash", "Read"):
            data = settings(INSTALL, ask=[PUSH])
            data["hooks"] = {"PermissionRequest": [{"matcher": matcher, "hooks": [{"type": "command", "command": "true"}]}]}
            text = render(self.scan(data))
            if matcher == "Bash":
                self.assertIn("As written, git push asks first, but a hook may approve it.", text)
                self.assertNotIn(ASK_PUSH, text)
                hook = dict(settings(INSTALL), hooks=data["hooks"])
                separate = render(self.scan(settings(INSTALL, ask=[PUSH]), hook))
                self.assertIn(ASK_PUSH, separate)
                self.assertNotIn("a hook may approve it", separate)
                self.assertIn(NEAR, separate)
            else:
                self.assertIn(ASK_PUSH, text)
            self.assertIn(PUBLISH_NEAR, text)

    # Why: #1726, #1897
    def test_wildcard_reader_keeps_the_push_prompt_scoped(self):
        data = settings("Bash(curl*)", PREFIX, PUSH)
        text = render(self.scan(data))
        self.assertIn(SHARE, text)
        ask = paste_settings(text)["permissions"]["ask"]
        self.assertEqual(ask, [PUSH, *GIT_OPTIONS])
        data["permissions"]["ask"] = ask
        after = render(self.scan(data))
        self.assertNotIn(SHARE, after)
        self.assertIn(f"{ASK_PUSH} {PUBLISH_NEAR}", after)
        self.assertNotIn(NEAR, after)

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
        self.assertEqual(first["explanation"].count("git push"), 1)
        self.assertIn(ASK_PUSH, first["explanation"])
        data["permissions"]["ask"].append(data["permissions"]["allow"].pop())
        remaining = self.scan(data)["risks"][0]
        self.assertEqual(remaining["title"], SHARE)
        self.assertIn(SCRIPT, remaining["explanation"])
        self.assertNotIn("GitHub write", remaining["explanation"])
        self.assertEqual(remaining["explanation"].count("git push"), 1)
        self.assertIn(ASK_PUSH, remaining["explanation"])
        data["permissions"]["allow"][1] = PREFIX
        self.assertIn(f"{ASK_PUSH} {PUBLISH_NEAR}", render(self.scan(data)))

    # Why: #1726
    def test_managed_api_wildcard_and_script_respect_policy(self):
        api = "Bash(gh api repos/hiddenrepo/issues*)"
        policy = dict(settings(api, PREFIX, PUSH), allowManagedPermissionRulesOnly=True)
        report = self.discovery(settings(ask=["Bash"]), settings(), policy)
        self.assertIn(SHARE, render(report))
        self.assertIn("GitHub write", report["risks"][0]["explanation"])
        self.assertIn("administrator", render(report))
        self.assertNotIn("hiddenrepo", render(report))
        self.assertNotIn("permissions", report["grouped_changes"].get("paste", {}).get("settings", {}))
        policy["permissions"]["deny"] = ["Bash(gh api *)"]
        self.assertNotIn(SHARE, render(self.discovery(settings(), settings(), policy)))
        mixed = self.discovery(settings(api), settings(), settings(SCRIPT))
        self.assertIn(SHARE, render(mixed))
        self.assertIn(SCRIPT, mixed["risks"][0]["explanation"])

    # Why: #1829
    def test_impact_leads_single_and_combined_reports_only_for_recognized_paths(self):
        install = "Bash(npm install *)"
        hurt = "A hijacked agent could hurt you."
        for rules, title in (((install,), hurt), (("WebFetch", PREFIX), hurt),
                             ((install, PUSH), SHARE), ((SCRIPT,), SHARE),
                             ((install, "mcp__github__push_files"), "Check whether MCP allows sharing."),
                             (("WebFetch",), web.FETCH), ((PUSH,), None)):
            report = self.scan(settings(*rules))
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(rules=rules, fmt=fmt):
                    raw = render(report, fmt)
                    self.assertEqual(hurt in raw, title == hurt)
                    self.assertEqual(SHARE in raw, title == SHARE)
                    if not title:
                        continue
                    if fmt == "json":
                        first = json.loads(raw)["risks"][0]
                        self.assertEqual(first["title"], title)
                        detail = first["explanation"]
                    elif fmt == "sarif":
                        detail = json.loads(raw)["runs"][0]["results"][0]["message"]["text"]
                        self.assertTrue(detail.startswith(title + " "), detail)
                    else:
                        self.assertIn(title, raw.split("What to change")[0])
                        combined = render_all([(self.report(QUIET), {}), (report, {})], fmt)
                        self.assertIn(title, combined.split("Codex configuration diagnostic")[0])
                        detail = raw.split("Claude Code findings", 1)[1]
                    if title == hurt:
                        self.assertIn("No push, merge or publish approval found in the settings read.", detail)
                        self.assertIn("installing arbitrary packages" if install in rules else SHORT, detail)
                        self.assertIn(NEAR, detail)

    # Why: #1829
    def test_bypass_request_keeps_sharing_uncertain_in_its_snapshot(self):
        install = "Bash(npm install *)"
        mode = "bypassPermissions"
        gap = "A bypass request leaves sharing uncertain."
        hurt = "A hijacked agent could hurt you."
        for rules in ((install,), ("WebFetch", PREFIX), (install, PUSH)):
            bypass = settings(*rules, defaultMode=mode)
            for report in (self.scan(bypass), self.discovery(settings(defaultMode=mode), {"permissions": {"allow": list(rules)}}, {})):
                for fmt in ("markdown", "plain", "json", "sarif"):
                    with self.subTest(rules=rules, fmt=fmt):
                        raw = render(report, fmt)
                        self.assertNotIn(hurt, raw)
                        self.assertNotIn(NEAR, raw)
                        self.assertNotIn("No push, merge or publish approval", raw)
                        title = SHARE if PUSH in rules else gap
                        if fmt == "json":
                            self.assertEqual(json.loads(raw)["risks"][0]["title"], title)
                        elif fmt == "sarif":
                            message = json.loads(raw)["runs"][0]["results"][0]["message"]["text"]
                            self.assertTrue(message.startswith(title), message)
                        else:
                            self.assertIn(title, raw.split("What to change")[0])
        selected = self.scan(settings(install, defaultMode=mode), settings(install))
        self.assertEqual([risk["title"] for risk in selected["risks"][:2]], [gap, hurt])
        disabled = settings(install, defaultMode=mode, disableBypassPermissionsMode="disable")
        self.assertEqual(self.scan(disabled)["risks"][0]["title"], hurt)
