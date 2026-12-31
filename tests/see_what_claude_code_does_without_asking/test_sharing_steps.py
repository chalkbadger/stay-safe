import json
import subprocess
import sys

from stay_safe import claude_report
from stay_safe.claude_report_context import PROJECT_FOLDER_GAP, PROJECT_LOCAL_GAP
from stay_safe.report import render
from tests.overview_lists_findings_first.test_web_approvals import settings
from tests.paste_support import paste_settings
from tests.startup_config import CHROME, StartupConfigCase
from tests.support import fixture_pythonpath, hang_guard
from tests.sharing_support import ASK_PUSH, DENY_PUSH, PUBLISH_NEAR, NPM_OPTIONS, INSTALL, NEAR, PUSH, PREFIX, SHARE, SharingCase


class SharingPath(SharingCase):
    # Why: #1706
    def test_matching_rules_break_only_the_covered_steps(self):
        for kind in ("ask", "deny"):
            for block in ("WebFetch", "Bash(python3 *)", "Bash(git:*)", "Bash(git push *)", "Bash(git pu*)"):
                text = render(self.scan(settings("WebFetch", PREFIX, PUSH, **{kind: [block]})))
                self.assertNotIn(SHARE, text)
                self.assertNotIn(NEAR, text)
                state = ASK_PUSH if kind == "ask" else DENY_PUSH
                self.assertEqual(f"{state} {PUBLISH_NEAR}" in text, "git" in block)
            for block in ("Bash(git push)", "Bash(git push other)"):
                self.assertIn(SHARE, render(self.scan(settings("WebFetch", PREFIX, PUSH, **{kind: [block]}))))
            exact = "Bash(git push private-target)"
            self.assertNotIn(SHARE, render(self.scan(settings("WebFetch", PREFIX, exact, **{kind: [exact]}))))
        for rules in ((PUSH, PREFIX), ("WebFetch", PUSH), ("Bash(npm ci)", PUSH), ("Bash(npm ci *)", PUSH)):
            text = render(self.scan(settings(*rules)))
            self.assertNotIn(SHARE, text)
            self.assertNotIn(NEAR, text)
        self.assertIn(NEAR, render(self.scan(settings(INSTALL))))
        self.assertIn(SHARE, render(self.scan(settings("WebFetch", "Edit", PUSH))))

    # Why: #1706
    def test_discovery_managed_policy_and_selected_snapshots(self):
        user, project = settings("Bash(curl *)", PREFIX), settings(PUSH)
        self.assertIn(SHARE, render(self.discovery(user, project, {})))
        for managed in ({"allowManagedPermissionRulesOnly": True}, {"permissions": {"ask": [PUSH]}}):
            self.assertNotIn(SHARE, render(self.discovery(user, project, managed)))
        self.assertNotIn(SHARE, render(self.scan(user, project)))
        private = self.root / ".claude" / "settings.local.json"
        private.parent.mkdir(exist_ok=True)
        private.write_text(json.dumps(settings(INSTALL, PUSH)), encoding="utf-8")
        self.assertIn(SHARE, render(claude_report.inspect([private])))

    # Why: #1706
    def test_managed_approvals_only_supplement_a_recognized_path(self):
        unrelated = settings("Bash(git status)", PREFIX, "Read(./**)", "mcp__srv__tool")
        quiet = self.discovery(settings(), settings(), unrelated)
        self.assertEqual(quiet["risks"], [])
        self.assertEqual(quiet["inspection_gaps"], [])
        self.assertNotIn("managed-policy-1:permissions.allow", render(quiet))
        for policy in (unrelated, settings(PREFIX, PUSH)):
            report = self.discovery(settings("WebFetch"), settings(PUSH), policy)
            self.assertIn(SHARE, render(report))
            self.assertIn("python3 (arguments withheld)", report["risks"][0]["explanation"])
            self.assertEqual(report["inspection_gaps"], [])
            self.assertEqual(len(report["risks"]), 1)
        policy = dict(settings(INSTALL, PUSH), allowManagedPermissionRulesOnly=True)
        managed = self.discovery(settings(deny=["Bash"]), settings(), policy)
        self.assertIn(SHARE, render(managed))
        self.assertIn("administrator", render(managed))
        self.assertNotIn("Bash(git push *)", managed["grouped_changes"].get("paste", {}).get(
            "settings", {}).get("permissions", {}).get("ask", []))
        policy["permissions"]["deny"] = [PUSH]
        self.assertNotIn(SHARE, render(self.discovery(settings(), settings(), policy)))

    # Why: #1706
    def test_edit_and_install_blocks_remove_the_path(self):
        for tool in ("Edit", "Write"):
            self.assertIn(SHARE, render(self.scan(settings("WebFetch", tool, PUSH))))
            for kind in ("ask", "deny"):
                self.assertNotIn(SHARE, render(self.scan(settings("WebFetch", tool, PUSH, **{kind: [tool]}))))
        for command in ("npm install", "npm i", "pip install", "pip3 install", "yarn add", "pnpm add"):
            with self.subTest(command=command):
                rule = f"Bash({command} *)"
                self.assertIn(SHARE, render(self.scan(settings(rule, PUSH))))
                for kind in ("ask", "deny"):
                    blocked = settings(rule, PUSH, **{kind: [f"Bash({command}:*)"]})
                    self.assertNotIn(SHARE, render(self.scan(blocked)))

    # Why: #1706
    def test_each_publishing_rule_opens_and_closes_direct_sharing(self):
        for command in ("npm publish", "pnpm publish", "yarn publish", "twine upload"):
            for suffix in ("", " *", ":*"):
                with self.subTest(command=command, suffix=suffix):
                    rule = f"Bash({command}{suffix})"
                    text = render(self.scan(settings("WebFetch", PREFIX, rule)))
                    self.assertIn(SHARE, text)
                    self.assertEqual(paste_settings(text)["permissions"]["ask"], [f"Bash({command} *)"] + (NPM_OPTIONS if command == "npm publish" else []))
                    for kind in ("ask", "deny"):
                        blocked = settings("WebFetch", PREFIX, rule, **{kind: [rule]})
                        self.assertNotIn(SHARE, render(self.scan(blocked)))

    # Why: #1706
    def test_github_writes_join_the_path_once_and_respect_blocks(self):
        server = "mcp__team_git"
        for name in ("merge_pull_request", "push_files", "create_or_update_file", "delete_file"):
            rule = server + "__" + name
            data = settings("WebFetch", "Bash(python3 *)", rule)
            report = self.github(data, "team.git")
            self.assertEqual([risk.get("title") for risk in report["risks"]], [SHARE])
            self.assertIn(rule, report["risks"][0]["explanation"])
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                text = render(report, fmt)
                self.assertIn(SHARE, text)
                self.assertNotIn(NEAR, text)
                self.assertNotIn("approved_mcp_tools", text)
            for kind in ("ask", "deny"):
                for block in (rule, server, server + "__*", "mcp__*", server + "__" + name[:3] + "*",
                              "mcp__*__" + name[:3] + "*" + name[-1]):
                    blocked = settings("WebFetch", PREFIX, rule, **{kind: [block]})
                    self.assertNotIn(SHARE, render(self.github(blocked, "team.git")))

    # Why: #1706
    def test_unverified_github_write_qualifies_the_missing_step(self):
        write = "mcp__github__push_files"
        data = settings("WebFetch", PREFIX, write)
        for report in (self.github(data, url="https://other.invalid/mcp"), self.scan(data),
                       self.github(data, url="https://api.githubcopilot.com/mcp/readonly"),
                       self.github(dict(data, disabledMcpjsonServers=["github"])),
                       self.github(settings("WebFetch", PREFIX, "mcp__team_git__push_files"), "team.git", alias="team_git"),
                       self.github(settings("WebFetch", PREFIX, "mcp__github__unknown_write"))):
            text = render(report)
            self.assertNotIn(SHARE, text)
            self.assertNotIn(NEAR, text)
            self.assertIn("Check whether MCP allows sharing", text)
        for name in ("get_file_contents", "issue_write", "add_issue_comment"):
            report = self.github(settings("WebFetch", PREFIX, "mcp__github__" + name))
            self.assertNotIn(SHARE, render(report))
            self.assertIn(NEAR, render(report))
        self.assertIn(NEAR, render(self.scan(settings("WebFetch", PREFIX), settings(write))))

    # Why: #1829
    def test_sharing_advice_starts_with_only_the_applicable_edits(self):
        install = "Limit installs to named packages."
        code = "Remove unrestricted code approvals."
        ask = "Ask before `git push` as written."
        for rules, steps in (((INSTALL,), [install]), (("Bash(python3:*)",), [code]),
                             ((INSTALL, "Bash(python3:*)", PUSH, "WebFetch"), [install, code, ask]),
                             (("WebFetch", PREFIX, PUSH), [ask])):
            report = self.scan(settings(*rules))
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(rules=rules, fmt=fmt):
                    raw = render(report, fmt)
                    if fmt == "json":
                        advice = json.loads(raw)["risks"][0]["advice"]
                    elif fmt == "sarif":
                        advice = json.loads(raw)["runs"][0]["results"][0]["message"]["text"]
                    else:
                        advice = raw.split("What to do:", 1)[1].lstrip("* ")
                    first = " ".join(steps)
                    if fmt == "plain":
                        first = first.replace("`", "")
                    self.assertIn(first, advice)
                    if fmt != "sarif":
                        self.assertTrue(advice.startswith(first), advice)
                    for absent in {install, code, ask} - set(steps):
                        self.assertNotIn(absent.replace("`", ""), advice.replace("`", ""))
                    self.assertLess(advice.index(first), advice.index("could still push"))

    # Why: #1829
    def test_unread_and_unclear_approvals_qualify_only_the_affected_snapshot(self):
        hurt = "A hijacked agent could hurt you."
        for rules in ((INSTALL,), (INSTALL, PUSH)):
            data = settings(*rules)
            path = self.config(json.dumps(data))
            local = claude_report.inspect([path], discovered=True, scopes=["user"], gaps=[PROJECT_LOCAL_GAP],
                                          discovered_files={"settings-1": "~/.claude/settings.json"})
            folder = claude_report.inspect([path], discovered=True, scopes=["user"], gaps=[PROJECT_FOLDER_GAP],
                                           discovered_files={"settings-1": "~/.claude/settings.json"})
            for report, label in ((local, ".claude/settings.local.json"),
                                  (folder, ".claude/settings.json"),
                                  (self.discovery(data, settings(None), {}), "permissions.allow"),
                                  (self.discovery(data, None, {}), "project")):
                self.assertTrue(report["inspection_gaps"])
                for fmt in ("markdown", "plain", "json", "sarif"):
                    with self.subTest(label=label, rules=rules, fmt=fmt):
                        raw = render(report, fmt)
                        self.assertNotIn(hurt, raw)
                        self.assertEqual(SHARE in raw, PUSH in rules)
                        self.assertIn("Limit installs to named packages.", raw)
                        if fmt == "json":
                            first = json.loads(raw)["risks"][0]
                            detail = first["title"] + first["explanation"]
                        elif fmt == "sarif":
                            detail = json.loads(raw)["runs"][0]["results"][0]["message"]["text"]
                        else:
                            detail = raw.split("Claude Code finding 1", 1)[1].split("What to do:")[0]
                        self.assertIn(label, detail)
                        self.assertNotIn(NEAR, raw)
        managed = self.discovery(settings(INSTALL), {}, settings(None))
        self.assertIn("managed settings", managed["risks"][0]["title"])
        report = self.scan(settings(INSTALL, None), settings(INSTALL), settings(PUSH))
        first, second = report["risks"][:2]
        self.assertIn("permissions.allow", first["title"])
        self.assertEqual(second["title"], hurt)
        self.assertNotIn(SHARE, render(report))

        broken = self.config("{", "broken.json")
        readable = self.config(json.dumps(settings(INSTALL)), "install.json")
        for paths, source in (((broken, readable), "settings-2"), ((readable, broken), "settings-1")):
            selected = claude_report.inspect(paths)
            self.assertTrue(selected["inspection_gaps"])
            first = selected["risks"][0]
            self.assertEqual(first["entry"], f"{source}:permissions.allow.1")
            self.assertEqual(first["title"], hurt)


class BrowserSharing(StartupConfigCase):
    # Why: #1879
    def test_chrome_route_requires_startup_and_a_prompt_skipping_mode(self):
        for mode in ("default", "acceptEdits", "plan", "auto", "bypassPermissions"):
            self.write_settings(settings(INSTALL, defaultMode=mode), "user")
            for enabled in (False, True):
                with self.subTest(mode=mode, enabled=enabled):
                    self.write_config({CHROME: enabled})
                    report = json.loads(self.scan().stdout)
                    paths = [r for r in report["risks"] if r.get("title") == SHARE]
                    self.assertEqual(bool(paths), enabled and mode in ("auto", "bypassPermissions"))
                    if paths:
                        self.assertIn("--no-chrome", paths[0]["advice"])
                        self.assertIn("stay-safe logins", paths[0]["advice"])
                        if mode == "auto":
                            self.assertIn("classifier", paths[0]["explanation"])
                            self.assertIn("deny", paths[0]["explanation"])
                        else:
                            self.assertIn("VS Code", paths[0]["explanation"])

        for mode in ("auto", "bypassPermissions"):
            self.write_settings(settings(INSTALL, defaultMode=mode, deny=["mcp__claude-in-chrome"]), "user")
            self.assertNotIn(SHARE, self.scan().stdout)

    # Why: #1879
    def test_whole_chrome_deny_removes_the_warning_and_keeps_other_paths(self):
        self.write_config({CHROME: True})
        for deny, blocked in (("mcp__claude-in-chrome", True), ("mcp__claude-in-chrome__*", True),
                              ("mcp__claude-in-chrome__navigate", False)):
            with self.subTest(deny=deny):
                self.write_settings(settings("Bash(*)", PUSH, defaultMode="default", deny=[deny]), "user")
                short = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--agent", "claude"],
                                       cwd=self.project,
                                       env={"HOME": str(self.home), "USERPROFILE": str(self.home),
                                            "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath()},
                                       text=True, capture_output=True, timeout=hang_guard())
                self.assertEqual("Claude is set to use your signed-in Chrome." in short.stdout, not blocked)
                self.assertIn("Publish code", short.stdout)
                for fmt in ("markdown", "json", "sarif"):
                    with self.subTest(fmt=fmt):
                        run = self.scan(fmt)
                        self.assertIn(SHARE, run.stdout)
                        self.assertEqual("Chrome starts in interactive CLI sessions" in run.stdout, not blocked)
                        self.assertEqual("--no-chrome" in run.stdout, not blocked)

    # Why: #1879
    def test_computer_use_preserves_app_approval_without_assuming_browser_logins(self):
        self.write_settings(settings("Bash(*)"), "user")
        for name in ("computer-use", "browser"):
            self.write_config({"projects": {str(self.project.resolve()): {"enabledMcpServers": [name]}}})
            report = json.loads(self.scan().stdout)
            path, = [r for r in report["risks"] if r.get("title") == SHARE]
            self.assertEqual("computer-use" in path["advice"], name == "computer-use")
            self.assertNotIn("profile", path["advice"])
            self.assertEqual("each app" in json.dumps(report), name == "computer-use")
