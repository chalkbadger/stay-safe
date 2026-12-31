import json
import re
import sys
from html import unescape
from unittest.mock import patch

from stay_safe import claude, claude_report
from stay_safe.report import render, render_all
from tests.paste_support import check_sandbox, paste_settings
from tests.overview_lists_findings_first.test_overview import QUIET
from tests.report_support import OverviewCase
from tests.support import agent_home, run_home, section


TITLE = "A web page could get Claude to share your project files."
GITHUB = "Text on GitHub could get Claude to share your project files."
FETCH = "A web page could get Claude to share project information in a request."
LOCK = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False,
        "network": {"strictAllowlist": True}}


def settings(*rules, **permissions):
    return {"permissions": {"defaultMode": "default", "allow": list(rules), **permissions}}


class WebApprovals(OverviewCase):
    def scan(self, *configs):
        return claude_report.inspect([self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(configs)])

    def discovery(self, user, project, managed):
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed)
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return claude_report.inspect([self.config(json.dumps(user), "user.json"),
                                          self.config(json.dumps(project), "project.json")],
                                         discovered=True, scopes=["user", "project"],
                                         discovered_files={"settings-1": "user", "settings-2": "project"})

    # Why: #1906
    def test_file_sending_keeps_both_full_report_controls(self):
        pair = ["Bash(curl *)", "Bash(gh api *)"]
        for rules in (pair, pair[::-1]):
            found = self.scan(settings(*rules))
            for fmt in ("plain", "markdown", "json", "html", "sarif"):
                with self.subTest(rules=rules, fmt=fmt):
                    text = render(found, fmt)
                    for term in (*rules, "settings-1:permissions.allow.1", "settings-1:permissions.allow.2",
                                 "sandbox.network.allowedDomains"):
                        self.assertIn(term, text)

    # Why: #1700
    def test_broad_approvals_lead_in_each_format_and_name_the_rule(self):
        for rule in ["Bash", "Bash(*)", "WebFetch", "WebFetch(domain:*)",
                     *(f"Bash({prefix}{end})" for prefix in ("curl", "wget", "gh", "gh api") for end in (":*", " *"))]:
            with self.subTest(rule=rule):
                title = GITHUB if rule.startswith("Bash(gh") else FETCH if rule.startswith("WebFetch") else TITLE
                report = self.scan(settings("Bash(make *)", rule, "Bash(git status)", defaultMode="auto"))
                for fmt in ("markdown", "plain", "html"):
                    raw = render(report, fmt)
                    text = unescape(re.sub("<[^>]+>", "", raw)) if fmt == "html" else raw.replace("`", "")
                    opening, details = text.split("Claude Code findings", 1)
                    self.assertLess(opening.index(title), opening.index("2 saved approvals"))
                    first, rest = details.split("Claude Code finding 2", 1)
                    for part in (title, rule, "your settings allow", "without asking", "settings-1:permissions.allow.2"):
                        self.assertIn(part, first)
                    self.assertNotIn("settings-1:permissions.allow.2", rest)
                    if rule in ("Bash", "Bash(*)"):
                        self.assertIn("outside auto mode", first)
                risk = json.loads(render(report, "json"))["risks"][0]
                self.assertEqual(risk["title"], title)
                self.assertEqual(risk["entry"], "settings-1:permissions.allow.2")
                self.assertIn(rule, risk["explanation"])
                row = json.loads(render(report, "sarif"))["runs"][0]["results"][0]
                for part in (title, rule, risk["advice"]):
                    self.assertIn(part, row["message"]["text"])
                summary = render_all([(self.report(QUIET), {}), (report, {})]).split("# Codex configuration")[0]
                self.assertIn(title, summary)

    # Why: #1700
    def test_bounded_and_overridden_rules_stay_out(self):
        for rule in ("Bash(curl https://example.invalid)", "Bash(/bin/wget *)",
                     "Bash(fetch *)", "WebFetch(domain:example.invalid)"):
            for title in (TITLE, GITHUB, FETCH):
                self.assertNotIn(title, render(self.scan(settings(rule))))
        for key in ("deny", "ask"):
            for rule, block in (("Bash(curl *)", "Bash(curl:*)"), ("Bash(wget:*)", "Bash(*)"),
                                ("Bash(gh api:*)", "Bash(gh *)"), ("Bash", "Bash"),
                                ("WebFetch", "WebFetch(domain:*)"), ("WebFetch(domain:*)", "WebFetch")):
                with self.subTest(key=key, rule=rule):
                    for title in (TITLE, GITHUB, FETCH):
                        self.assertNotIn(title, render(self.scan(settings(rule, **{key: [block]}))))
        self.assertIn(GITHUB, render(self.scan(settings("Bash(gh *)", deny=["Bash(gh api *)"]))))

    # Why: #1700
    def test_shell_repair_closes_only_restricted_commands_and_names_remaining_approvals(self):
        data = settings("Bash(curl *)", "Bash(gh *)", "WebFetch")
        output = render(self.scan(data))
        first = (section(output, "What to change").splitlines()[0] +
                 section(output, "Claude Code findings").split("### Claude Code finding 2")[0])
        for term in ("sandbox.enabled", "failIfUnavailable", "allowUnsandboxedCommands", "false", "strictAllowlist",
                     "excludedCommands", "allowedDomains", "Bash(gh *)", "allowed sites", "WebFetch", "outside"):
            self.assertIn(term, first)
        data["sandbox"] = LOCK
        self.assertIn("WebFetch", self.scan(data)["risks"][0]["explanation"])
        data = dict(settings("Bash(curl *)", "Bash(gh *)", defaultMode="auto"), sandbox=LOCK)
        self.assertNotIn(TITLE, render(self.scan(data)))
        for change in ({"enabled": False}, {"failIfUnavailable": False}, {"allowUnsandboxedCommands": True},
                       {"excludedCommands": ["curl *"]}, {"network": {}},
                       {"network": {"strictAllowlist": True, "allowedDomains": ["api.github.com"]}}):
            with self.subTest(change=change):
                result = self.scan(dict(data, sandbox={**LOCK, **change}))
                self.assertEqual(result["risks"][0].get("title"), GITHUB if change.get("network") else TITLE)
                if "network" in change:
                    self.assertIn("Bash(gh *)", result["risks"][0]["explanation"])
        self.assertNotIn(TITLE, render(self.scan(dict(data, sandbox={**LOCK, "excludedCommands": ["make *"]}))))
        self.assertNotIn(TITLE, render(self.scan(settings("WebFetch(domain:example.invalid)"))))

    # Why: #1700
    def test_domain_wildcard_also_opens_shell_access_and_hooks_may_intervene(self):
        for web in ("WebFetch", "WebFetch(domain:*)"):
            report = self.scan(dict(settings("Bash(curl *)", web), sandbox=LOCK))
            first = report["risks"][0]
            self.assertEqual(first.get("title"), TITLE if ":" in web else FETCH)
            self.assertIn(web, first["explanation"])
            self.assertEqual("curl" in first["explanation"], ":" in web)
            if ":" in web:
                self.assertIn("sandbox", first["explanation"])
        hooks = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "private-check"}]}]}
        text = self.scan(dict(settings("Bash(curl *)"), hooks=hooks))["risks"][0]["explanation"]
        self.assertIn("hook might stop", text)
        self.assertIn("can't tell", text)
        self.assertNotIn("private-check", text)

    # Why: #1700
    def test_discovery_respects_scope_and_managed_rules_but_selections_are_independent(self):
        user = settings("Bash(curl *)")
        project = settings(ask=["Bash(curl:*)"])
        self.assertNotIn(TITLE, render(self.discovery(user, project, {})))
        self.assertIn(TITLE, render(self.scan(user, project)))
        self.assertNotIn(TITLE, render(self.discovery(user, {}, {"allowManagedPermissionRulesOnly": True})))
        self.assertNotIn(TITLE, render(self.discovery(user, {}, settings(deny=["Bash"]))))
        self.assertIn(TITLE, render(self.discovery({}, {}, settings("Bash(wget:*)"))))
        self.assertIn(TITLE, render(self.discovery(settings("Bash(curl *)", defaultMode="auto"), {"sandbox": LOCK}, {})))
        self.assertNotIn(TITLE, render(self.discovery(user, {}, {"sandbox": LOCK})))

    # Why: #1700
    def test_unread_local_notice_precedes_count_and_explicit_local_scan_leads_with_web_finding(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=QUIET, claude=json.dumps(settings("Bash(curl *)")))
        project = home / "project"
        local = project / ".claude" / "settings.local.json"
        local.parent.mkdir(parents=True)
        local.write_text(json.dumps(settings("Bash(wget *)")))
        run = run_home(home, cwd=project)
        self.assertEqual(run.returncode, 2, run.stderr)
        opening = run.stdout.split("# Codex configuration")[0]
        self.assertLess(opening.index("saved approvals"), opening.index("1 finding,"))
        self.assertIn(TITLE, opening)
        self.assertNotIn("Bash(wget *)", run.stdout)
        self.assertIn("Bash(wget *)", claude_report.inspect([local])["risks"][0]["explanation"])

    # Why: #1700
    def test_managed_and_user_network_limits_filter_project_exceptions_and_hosts(self):
        user = dict(settings("Bash(curl *)"), sandbox=LOCK)
        project = {"sandbox": {"network": {"allowedDomains": ["example.invalid"]},
                               "allowUnsandboxedCommands": True}}
        self.assertNotIn(TITLE, render(self.discovery(user, project, {})))
        project["sandbox"]["excludedCommands"] = ["curl *"]
        self.assertIn(TITLE, render(self.discovery(user, project, {})))
        self.assertNotIn(TITLE, render(self.discovery(user, project, {"sandbox": LOCK})))
        user["sandbox"] = {**LOCK, "network": {"allowedDomains": ["example.invalid"]}}
        policy = {"sandbox": {"network": {"allowManagedDomainsOnly": True}}}
        self.assertNotIn(TITLE, render(self.discovery(user, {}, policy)))
        policy["sandbox"]["network"]["allowedDomains"] = ["*"]
        self.assertIn(TITLE, render(self.discovery(user, {}, policy)))

    # Why: #1700
    def test_shell_uses_domain_grants_even_with_fetch_blocked_and_checks_proxy_and_denied_hosts(self):
        config = dict(settings("Bash(curl *)", "WebFetch(domain:*)", deny=["WebFetch"]), sandbox=LOCK)
        self.assertIn(TITLE, render(self.scan(config)))
        config["permissions"]["deny"] = ["WebFetch(domain:*)"]
        self.assertNotIn(TITLE, render(self.scan(config)))
        config["sandbox"] = {**LOCK, "network": {"strictAllowlist": True, "httpProxyPort": 8000}}
        self.assertIn(TITLE, render(self.scan(config)))
        self.assertIn("restrict hosts at the proxy", self.scan(config)["risks"][0]["advice"])
        config["sandbox"] = {**LOCK, "network": {"allowedDomains": ["example.invalid"], "deniedDomains": ["*"]}}
        self.assertNotIn(TITLE, render(self.scan(config)))

    # Why: #1700
    def test_shell_classifier_qualification_and_mixed_blocked_rules(self):
        data = dict(settings("Bash(gh api *)", "Bash(curl:*)", ask=["Bash(gh *)"]),
                    autoMode={"classifyAllShell": True})
        first = self.scan(data)["risks"][0]
        self.assertEqual(first.get("title"), TITLE)
        self.assertIn("outside auto mode", first["explanation"])
        self.assertIn("Bash(curl:*)", first["explanation"])
        self.assertNotIn("gh api", first["explanation"])

    # Why: #1700
    def test_only_local_scan_trusts_the_required_shell_sandbox(self):
        path = self.config(json.dumps(dict(settings("Bash(curl *)"), sandbox=LOCK)), "settings.json")
        local = render(claude_report.inspect([path], hosted=False))
        self.assertNotIn(TITLE, local)
        self.assertIn("settings-1:permissions.allow.1", local)
        for options in ({"hosted": True}, {"cloud": True}):
            with self.subTest(options=options):
                hosted = render(claude_report.inspect([path], **options))
                self.assertIn(f"1. [{TITLE}](#claude-code-finding-1)", hosted)
                self.assertIn("Bash(curl *)", hosted)

    # Why: #1700, #1827
    def test_first_finding_keeps_the_approval_edit_check_and_blanket_scope(self):
        for rule in ("Bash", "Bash(*)", "Bash(curl *)", "WebFetch", "WebFetch(domain:*)", "Bash(make *)"):
            with self.subTest(rule=rule):
                report = self.scan(settings(rule))
                first = section(render(report), "Claude Code findings").split("### Claude Code finding 2")[0]
                self.assertIn("rule 1 of `permissions.allow`", first)
                self.assertIn("or ask Claude Code:", first)
                self.assertIn("remove it", first)
                self.assertIn("show only what you change", first)
                self.assertIn("*Check:* Look at `permissions.allow`", first)
                if rule in ("Bash", "Bash(*)"):
                    for text in (first, render(report, "json"), render(report, "sarif")):
                        self.assertIn("every Bash command", text)
                        self.assertIn("without asking", text)
                        self.assertIn("outside auto mode", text)
                        self.assertIn("allow only the commands you run often", text)
                    control = render(self.scan(dict(settings(rule), sandbox=LOCK)))
                    self.assertIn("A hijacked agent could reach other people through your account.", control)
                    self.assertIn(rule, control)
                    self.assertNotIn(TITLE, control)

    # Why: #1700
    def test_strict_named_sites_close_open_web_access_but_github_and_fetch_can_remain(self):
        for rule in ("Bash(curl *)", "Bash(wget:*)", "Bash(gh *)", "Bash(gh api:*)"):
            data = settings(rule)
            github = rule.startswith("Bash(gh")
            with self.subTest(rule=rule):
                first = self.scan(data)["risks"][0]
                self.assertEqual(first["title"], GITHUB if github else TITLE)
                self.assertIn("only the sites", first["advice"])
                self.assertIn("allowed sites", first["advice"])
                self.assertNotIn("Clear `sandbox.network.allowedDomains`", first["advice"])
                for site in ("registry.npmjs.org", "*.example.invalid", "api.github.com", "*.github.com", "github.com", "*"):
                    data["sandbox"] = {**LOCK, "network": {"strictAllowlist": True, "allowedDomains": [site]}}
                    report = self.scan(data)
                    expected = site == "*" or github and site.endswith("github.com")
                    self.assertEqual((GITHUB if github else TITLE) in render(report), expected, site)
                    if expected:
                        self.assertIn(rule, report["risks"][0]["explanation"])
        data = dict(settings("Bash(curl *)", "Bash(gh *)", "WebFetch"),
                    sandbox={**LOCK, "network": {"strictAllowlist": True, "allowedDomains": ["github.com"]}})
        first = self.scan(data)["risks"][0]
        self.assertIn("Bash(gh *)", first["explanation"])
        self.assertIn("WebFetch", first["explanation"])
        self.assertNotIn("curl", first["explanation"])

    # Why: #1700
    def test_new_host_decisions_depend_on_mode_unless_commands_can_run_outside(self):
        sandbox = {**LOCK, "network": {}}
        for mode in ("default", "manual", "acceptEdits", "dontAsk", "auto", "bypassPermissions", "plan"):
            with self.subTest(mode=mode):
                data = dict(settings("Bash(curl *)", defaultMode=mode), sandbox=sandbox)
                report = self.scan(data)
                if mode in ("auto", "bypassPermissions", "plan"):
                    self.assertEqual(report["risks"][0]["title"], TITLE)
                    text = report["risks"][0]["explanation"]
                    self.assertIn({"auto": "classifier", "plan": "bypass", "bypassPermissions": "bypassPermissions"}[mode], text)
                else:
                    self.assertNotIn(TITLE, render(report))
                for change in ({"allowUnsandboxedCommands": True}, {"excludedCommands": ["curl *"]}):
                    self.assertIn(TITLE, render(self.scan(dict(data, sandbox={**sandbox, **change}))))
        blocked = settings("Bash(curl *)", defaultMode="plan", disableBypassPermissionsMode="disable")
        self.assertNotIn(TITLE, render(self.scan(dict(blocked, sandbox=sandbox))))

    # Why: #1700
    def test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits(self):
        data = settings("Bash(gh api *)", "Bash(curl *)", "WebFetch", defaultMode="auto")
        result = self.scan(data)
        first = result["risks"][0]
        self.assertEqual(first["title"], TITLE)
        repair = section(render(result), "What to change")
        step = repair.splitlines()[0]
        for phrase in ("1. ", "only the sites", "WebFetch", "gh", "#claude-code-finding-1)", "the sandbox settings below"):
            self.assertIn(phrase, step)
        self.assertEqual(check_sandbox(self, repair)["permissions"]["deny"], ["Read(~/.ssh/**)", "Read(~/.aws/**)"])
        self.assertEqual(repair.count("#claude-code-finding-1)"), 1)
        self.assertNotIn("`", first["advice"].split(".")[0])
        detail = render(result).split("*What to do:* ", 1)[1]
        self.assertNotIn("`", detail.split(".", 1)[0])
        for rule in ("WebFetch", "WebFetch(domain:*)"):
            report = self.scan(settings(rule))
            self.assertIn("web request", report["risks"][0]["explanation"])
            self.assertNotIn("send files", report["risks"][0]["explanation"])
            self.assertIn("1. Remove", section(render(report), "What to change"))

    # Why: #1700
    def test_applying_first_step_in_user_settings_clears_the_web_warning(self):
        for mode, rule in (("default", "Bash(curl *)"), ("auto", "Bash(curl *)"), ("default", "Bash(curl:*)")):
            for enabled in (False, True):
                with self.subTest(mode=mode, rule=rule, enabled=enabled):
                    data = dict(settings(rule, defaultMode=mode), sandbox={"enabled": enabled, "excludedCommands": ["curl *"]})
                    before = render(self.scan(data))
                    self.assertIn(TITLE, before)
                    step = section(before, "What to change").splitlines()[0]
                    self.assertEqual("Turn on the sandbox" in step, not enabled)
                    self.assertIn("user settings", step)
                    self.assertIn("`sandbox.network.strictAllowlist` to `true`", step)
                    self.assertIn("`sandbox.network.allowedDomains`", step)
                    self.assertIn("only the sites", step)
                    self.assertIn("Clear `sandbox.excludedCommands`", step)
                    data["sandbox"]["excludedCommands"] = []
                    applied = paste_settings(before)["sandbox"] if "sandbox settings below" in step else {}
                    for keys, value in re.findall(r"(`sandbox\.[\w.]+`(?: and `sandbox\.[\w.]+`)*) to `(true|false)`", step):
                        for key in re.findall(r"`sandbox\.([\w.]+)`", keys):
                            applied[key] = value == "true"
                    self.assertEqual(applied.get("network.strictAllowlist"), True)
                    data["sandbox"]["enabled"] = applied.pop("enabled", enabled)
                    self.assertTrue(data["sandbox"]["enabled"])
                    self.assertEqual(applied["failIfUnavailable"], True)
                    self.assertEqual(applied["allowUnsandboxedCommands"], False)
                    data["sandbox"]["network"] = {"strictAllowlist": applied.pop("network.strictAllowlist"),
                                                   "allowedDomains": ["registry.npmjs.org"]}
                    data["sandbox"].update(applied)
                    self.assertNotIn(TITLE, render(self.scan(data)))
                    detail = section(before, "Claude Code findings").split("### Claude Code finding 2")[0]
                    action = detail.split("*What to do:* ", 1)[1].split("\n\n", 1)[0]
                    expected = ("List only the sites commands need" if enabled else
                                "Turn on the sandbox and list only the sites commands need")
                    self.assertTrue(action.startswith(expected), action)
                    self.assertIn("allowed sites", action)

    # Why: #1700
    def test_disabled_sandbox_does_not_claim_limits_apply(self):
        data = dict(settings("Bash(curl:*)"), sandbox={"enabled": False})
        report = self.scan(data)
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt)
                self.assertIn(TITLE, text)
                self.assertNotIn("Sandbox limits apply.", text)

    # Why: #1726
    def test_trailing_wildcards_lead_and_offer_scoped_choices(self):
        for spec in ("curl*", "wget*", "gh api*", "gh api read *", "curl -s https://hiddenhost.invalid/*",
                     "wget https://hiddenhost.invalid:*", "gh api repos/hiddenhost/issues*"):
            with self.subTest(spec=spec):
                title = GITHUB if spec.startswith("gh") else TITLE
                report = self.scan(settings("Bash(make *)", f"Bash({spec})"))
                self.assertEqual(report["risks"][0]["title"], title)
                for fmt in ("markdown", "plain", "html", "json", "sarif"):
                    text = render(report, fmt)
                    self.assertNotIn("hiddenhost", text)
                    for part in (title, "additional arguments", "WebFetch(domain:example.com)",
                                 "local request", "view a GitHub issue", "allowedDomains",
                                 "Require the host-limited sandbox for downloads."):
                        self.assertIn(part, text)
                self.assertIn(title, render_all([(self.report(QUIET), {}), (report, {})]).split("# Codex configuration")[0])
        for spec in ("curl -s http://localhost/health", "gh api repos/demo/issues", "curlish*", "gh apis*"):
            self.assertNotIn("could get Claude to share", render(self.scan(settings(f"Bash({spec})"))))

    # Why: #1726
    def test_wildcard_scope_and_sandbox_leave_only_open_prefixes(self):
        rule = "Bash(curl -s http://localhost/*)"
        user = settings(rule)
        for key in ("ask", "deny"):
            for block in (rule, "Bash(curl -s *)", "Bash(curl:*)", "Bash(curl*)", "Bash"):
                other = settings(**{key: [block]})
                self.assertNotIn(TITLE, render(self.discovery(user, other, {})))
                self.assertNotIn(TITLE, render(self.discovery(user, {}, other)))
                self.assertIn(TITLE, render(self.scan(user, other)))
            self.assertIn(TITLE, render(self.scan(settings(rule, **{key: ["Bash(curl -s http://localhost/health)"]}))))
        self.assertIn(TITLE, render(self.discovery({}, {}, user)))
        self.assertNotIn(TITLE, render(self.discovery({}, user, {"allowManagedPermissionRulesOnly": True})))
        for exclusion, open_path in (("curl -s *", True), ("curl*", True), ("curl -v *", False)):
            sandbox = dict(LOCK, excludedCommands=[exclusion])
            self.assertEqual(TITLE in render(self.scan(dict(user, sandbox=sandbox))), open_path)
        narrower = dict(LOCK, excludedCommands=["curl -s *"])
        self.assertIn(TITLE, render(self.scan(dict(settings("Bash(curl*)"), sandbox=narrower))))

    # Why: #1726
    def test_existing_broad_rules_keep_their_advice_and_api_sharing(self):
        for spec in ("curl *", "wget:*", "gh *", "gh api:*"):
            text = render(self.scan(settings(f"Bash({spec})", "Bash(python3:*)")))
            self.assertNotIn("additional arguments", text)
            self.assertNotIn("Require the host-limited sandbox for downloads.", text)
            self.assertNotIn("Check each listed rule", text)
            self.assertEqual("sharing through a GitHub write" in text, spec == "gh api:*")

    # Why: #1762
    def test_local_curl_wildcards_explain_other_addresses_without_disclosing_arguments(self):
        for host in ("localhost", "127.0.0.1", "[::1]", "private.invalid", "localhost.private.invalid"):
            local = host in ("localhost", "127.0.0.1", "[::1]")
            for spec in (f"curl http://{host}:31234*", f"curl http://{host}:31234:*", f"curl -s https://{host}/hiddenpath*"):
                report = self.scan(settings(f"Bash({spec})"))
                self.assertEqual(report["risks"][0]["title"], TITLE)
                for fmt in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(spec=spec, fmt=fmt):
                        text = render_all([(self.report(QUIET), {}), (report, {})], fmt)
                        for private in (host, "31234", "hiddenpath"):
                            self.assertNotIn(private, text)
                        self.assertIn(TITLE, text)
                        self.assertIn("curl wildcard (arguments withheld)", text)
                        self.assertEqual("starts with a local address" in text, local)
                        self.assertEqual("wildcard allows other addresses" in text, local)
                        self.assertEqual("A trailing wildcard leaves additional arguments open." in text, not local)
        local = "Bash(curl http://localhost:3000*)"
        for other in ("Bash(curl https://example.com/*)", "Bash(gh api *)", "Bash(wget https://example.com/*)"):
            with self.subTest(other=other):
                report = self.scan(settings(other, local, "Bash(curl http://127.0.0.1:31234*)"))
                for fmt in ("markdown", "plain", "html", "json", "sarif"):
                    text = render(report, fmt)
                    messages = [text]
                    if fmt == "json":
                        messages = [risk["explanation"] for risk in json.loads(text)["risks"]]
                    elif fmt == "sarif":
                        messages = [result["message"]["text"] for result in json.loads(text)["runs"][0]["results"]]
                    self.assertEqual(len(messages), 3 if fmt in ("json", "sarif") else 1)
                    for message in messages:
                        self.assertEqual(message.count("A trailing wildcard leaves additional arguments open."), 1)
                        self.assertEqual(message.count("starts with a local address"), 1)
                    self.assertNotIn("localhost", text)
                    self.assertNotIn("127.0.0.1", text)
                    self.assertNotIn("31234", text)
