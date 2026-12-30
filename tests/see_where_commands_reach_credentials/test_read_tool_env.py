import html
import json
import os
import re
import sys
from unittest.mock import patch

from stay_safe import claude, claude_report
from stay_safe.report import render
from tests.support import ConfigCase, run_home

RULE = "read_tool_env"
ON = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                  "allowUnsandboxedCommands": False, "failIfUnavailable": True}}
ENV = "Read(**/.env)"
SSH, AWS = "Read(~/.ssh/**)", "Read(~/.aws/**)"


def findings(report):
    return [risk for risk in report["risks"] if risk["rule"] == RULE]


class ReadToolEnv(ConfigCase):
    def scan(self, *settings, managed=None):
        paths = [self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(settings)]
        if managed is None:
            return claude_report.inspect(paths)
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed)
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return claude_report.inspect(paths, discovered=True, scopes=["user", "project"],
                                         discovered_files={"settings-1": "user", "settings-2": "project"})

    # Why: #1810
    def test_bash_blocks_leave_read_open_in_each_format(self):
        report = self.scan({"sandbox": {**ON["sandbox"], "filesystem": {"denyRead": ["~", "**/.env"]}}})
        risk, = findings(report)
        self.assertEqual(risk["incidents"], ["I9"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                if output == "html":
                    text = html.unescape(re.sub("<[^>]*>", "", text))
                if output == "sarif":
                    text, = [r["message"]["text"] for r in json.loads(text)["runs"][0]["results"]
                             if r["ruleId"] == RULE]
                text = " ".join(text.replace("`", "").split())
                for words in ("Claude's Read tool can open .env without asking.",
                              "The Bash sandbox and .gitignore don't block it in the working folder.",
                              f"In project settings, add {ENV} to permissions.deny.",
                              f"If starting in your home folder, add {SSH} and {AWS}."):
                    self.assertIn(words, text)

    # Why: #1810
    def test_only_missing_home_denies_are_suggested(self):
        for deny, missing in (([], [SSH, AWS]), ([SSH], [AWS]), ([AWS], [SSH]), ([SSH, AWS], []), (["Read(~/**)"], [])):
            settings = dict(ON, permissions={"deny": deny})
            report = self.scan(settings)
            proposed = report["grouped_changes"]["paste"]["settings"].get("permissions", {}).get("deny", [])
            if missing:
                self.assertEqual(proposed, missing)
            advice = findings(report)[0]["advice"]
            self.assertIn(ENV, advice)
            self.assertIn("project", advice)
            self.assertNotIn("home folder", advice)
            self.assertNotIn(SSH, advice)
            self.assertNotIn(AWS, advice)
            settings["sandbox"] = {**ON["sandbox"], "filesystem": {"disabled": True}}
            risk, = findings(self.scan(settings))
            self.assertIn(ENV, risk["advice"])
            self.assertIn("project", risk["advice"])
            self.assertEqual([rule for rule in (SSH, AWS) if rule in risk["advice"]], missing)

    # Why: #1810
    def test_covering_asks_or_denies_clear_only_their_selected_file(self):
        for key in ("ask", "deny"):
            for rule in ("Read", ENV, "Read(.env)", "Read(./**/.env)", "Read(//**/.env)"):
                with self.subTest(key=key, rule=rule):
                    report = self.scan(dict(ON, permissions={key: [rule]}),
                                       dict(ON, permissions={key: ["Read(./.env)"]}),
                                       {"sandbox": {"enabled": False}}, {})
                    self.assertEqual([r["entry"] for r in findings(report)], ["settings-2:sandbox.enabled"])

    # Why: #1810
    def test_applicable_rules_across_files_and_managed_only_fix(self):
        lock = {"allowManagedPermissionRulesOnly": True}
        for key in ("ask", "deny"):
            covered = {"permissions": {key: [ENV]}}
            for files in ((ON, covered, {}), (covered, ON, {}), (ON, {}, {**lock, **covered})):
                self.assertEqual(findings(self.scan(*files[:2], managed=files[2])), [])
            risk, = findings(self.scan(ON, covered, managed={**lock, "permissions": {"deny": [SSH]}}))
            self.assertIn("administrator", risk["advice"])
            self.assertIn(ENV, risk["advice"])
            self.assertIn(AWS, risk["advice"])
            self.assertNotIn(SSH, risk["advice"])

    # Why: #1810
    def test_unread_settings_qualify_the_finding_and_instructions_take_priority(self):
        project = self.root / "project"
        for folder in (self.root, project):
            (folder / ".claude").mkdir(parents=True)
        self.config(json.dumps(ON), ".claude/settings.json")
        self.config("{", "project/.claude/settings.json")
        for instruction in (False, True):
            if instruction:
                self.config("Never read .env files.", "project/CLAUDE.md")
            run = run_home(self.root, "--agent", "claude", "--format", "json", cwd=project)
            self.assertEqual(run.returncode, 2, run.stderr)
            report = json.loads(run.stdout)
            risk, = [r for r in report["risks"] if r["rule"] in (RULE, "unenforced_env_instruction")]
            self.assertEqual(risk["rule"], "unenforced_env_instruction" if instruction else RULE)
            self.assertIn(".claude/settings.json", risk["explanation"])
            self.assertIn("didn't read", risk["explanation"])

    # Why: #1810
    def test_later_exception_reopens_env_until_a_covering_rule_follows(self):
        exception = "Read(!**/.env)"
        for key in ("deny", "ask"):
            with self.subTest(key=key):
                report = self.scan(dict(ON, permissions={key: [ENV, exception]}),
                                   dict(ON, permissions={key: [exception, ENV]}))
                self.assertEqual([r["entry"] for r in findings(report)], ["settings-1:sandbox.enabled"])

    # Why: #1810
    def test_project_sandbox_switch_overrides_user_in_both_directions(self):
        off = {"sandbox": {"enabled": False}}
        self.assertEqual(findings(self.scan({}, {}, managed={})), [])
        self.assertEqual(findings(self.scan(ON, {"sandbox": {"enabled": "invalid"}}, managed={})), [])
        self.assertEqual(findings(self.scan(ON, off, managed={})), [])
        risk, = findings(self.scan(off, ON, managed={}))
        self.assertEqual(risk["entry"], "settings-2:sandbox.enabled")
        self.assertIn("without asking", risk["title"])

    # Why: #1810
    def test_unrecognized_env_rules_qualify_only_their_snapshot(self):
        unsure = "Stay-safe couldn't confirm whether a Read rule covers .env files."
        certain = "Claude's Read tool can open .env without asking."
        for key in ("deny", "ask"):
            control, = findings(self.scan(dict(ON, permissions={key: ["Read(./docs/**)"]})))
            self.assertEqual(control["title"].replace("`", ""), certain)
            for pattern in ("*.env", ".env*", "**/.env*", "private-marker/.env", "**", "*", "./**", "~/**"):
                with self.subTest(key=key, pattern=pattern):
                    settings = dict(ON, permissions={"defaultMode": "default", key: [f"Read({pattern})"]})
                    report = self.scan(settings)
                    risk, = findings(report)
                    self.assertIn(ENV, risk["advice"])
                    for output in ("markdown", "plain", "html", "json", "sarif"):
                        text = render(report, output)
                        if output == "html":
                            text = html.unescape(re.sub("<[^>]*>", "", text))
                        text = " ".join(text.replace("`", "").split())
                        self.assertIn(unsure, text)
                        self.assertNotIn(certain, text)
                        self.assertNotIn("private-marker", text)
                    first, second = findings(self.scan(settings, dict(ON, permissions={key: [SSH]})))
                    self.assertEqual(first["title"].replace("`", ""), unsure)
                    self.assertEqual(second["title"].replace("`", ""), certain)
                    settings["permissions"][key].append(ENV)
                    self.assertEqual(findings(self.scan(settings)), [])


class ProjectEnv(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root.resolve() / "home"
        self.project = self.home / "work" / "checkout"
        for path in (self.home, self.project):
            (path / ".claude").mkdir(parents=True)
        os.chdir(self.project)
        home = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        home.start()
        self.addCleanup(home.stop)

    def scan(self, user=None, project=None, managed=None):
        paths = []
        for folder, data in ((self.home, user), (self.project, project)):
            path = folder / ".claude/settings.json"
            path.write_text(json.dumps(data or {}), encoding="utf-8")
            paths.append(path)
        document = claude.ManagedDocument("file", self.root / "managed-settings.json", managed or {})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[document]):
            return claude_report.inspect(paths, discovered=True, scopes=["user", "project"],
                                         discovered_files={"settings-1": "~/.claude/settings.json",
                                                           "settings-2": ".claude/settings.json"})

    def files(self, *names):
        for name in names:
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def rules(self, *patterns, key="deny"):
        return {"permissions": {key: ["Read" if p is None else f"Read({p})" for p in patterns]}}

    # Why: #1832
    def test_uncovered_file_in_each_mode_with_and_without_sandbox(self):
        self.files(".env")
        for mode in ("default", "acceptEdits", "plan", "auto", "bypassPermissions"):
            for enabled in (True, False):
                with self.subTest(mode=mode, enabled=enabled):
                    report = self.scan({"permissions": {"defaultMode": mode}, "sandbox": {"enabled": enabled}})
                    risk, = findings(report)
                    self.assertEqual(risk["title"], "Claude can read this project's `.env` without asking.")
                    self.assertIn("1 `.env` file", risk["explanation"])
                    self.assertIn(ENV, risk["advice"])
                    if mode == "auto" and not enabled:
                        self.assertTrue(self.findings_for_rule(report, "unsandboxed_reads"))

    # Why: #1832
    def test_root_and_nested_rules_and_checked_positions(self):
        for name in (".env", "vendor/pkg/src/.env"):
            self.files(name)
            for key in ("ask", "deny"):
                for pattern in ("~/**", "~/work/**", "**", "*", "*.env", ".env*", None, ".env",
                                "**/.env", "./**/.env", "//**/.env", "./.env", "~/other/**"):
                    with self.subTest(name=name, key=key, pattern=pattern):
                        report = self.scan(self.rules(pattern, key=key))
                        warned = pattern == "~/other/**" or (pattern == "./.env" and name != ".env")
                        self.assertEqual(bool(findings(report)), warned)
                        self.assertNotIn(f"Rule 1 in permissions.{key}", str(report["inspection_gaps"]))
                        if warned:
                            self.assertIn("without asking", findings(report)[0]["title"])

    # Why: #1832
    def test_documented_directory_depth_anchors_and_literal_names(self):
        self.files("vendor/pkg/src/.env")
        absolute = self.project.as_posix()
        if self.project.drive:
            absolute = "/" + self.project.drive[0].lower() + absolute[2:]
        for key in ("ask", "deny"):
            for pattern in ("src/**", "**/src/**", "vendor/**/src/.env", "/vendor/**", "~/work/*/**",
                            "/" + absolute + "/**"):
                with self.subTest(pattern=pattern):
                    self.assertFalse(findings(self.scan(project=self.rules(pattern, key=key))))
            for pattern in ("/src/**", "pkg/src/**", "./src/**", "vendor/*/.env", "SRC/**"):
                self.assertIn("without asking", findings(self.scan(project=self.rules(pattern, key=key)))[0]["title"])
        self.assertTrue(findings(self.scan(self.rules("/vendor/**"))))
        self.files("Finance (2024)/.env", "a[b]/.env")
        self.assertFalse(findings(self.scan(self.rules("src/**", "./Finance (2024)/**", "a*/**"))))
        self.assertTrue(findings(self.scan(self.rules("src/**", "./Finance (2024)/**", "ab/**"))))
        outside = self.root / "outside"
        os.chdir(self.root)
        self.project.rename(outside)
        self.project = outside
        os.chdir(outside)
        self.assertIn("without asking", findings(self.scan(self.rules("~/**")))[0]["title"])

    # Why: #1832
    def test_exceptions_respect_order_list_source_anchor_and_blocked_parent(self):
        self.files("secrets/public/.env")
        for key in ("deny", "ask"):
            for patterns, warned in ((("*.env", "!.env"), True), (("./**/.env", "!secrets/public/.env"), True),
                                     (("!.env", "*.env"), False), (("*.env", "!.env", ".env"), False),
                                     (("*.env", "!sample.env"), False), (("secrets/**", "!secrets/public/**"), True),
                                     (("~/work/**", "!~/work/**"), False), (("/secrets/**", "!.env"), False),
                                     (("//**/.env", "!.env"), False)):
                with self.subTest(patterns=patterns, key=key):
                    report = self.scan(project=self.rules(*patterns, key=key))
                    self.assertEqual(bool(findings(report)), warned)
            self.assertFalse(findings(self.scan(self.rules(".env", key=key), self.rules("!.env", key=key))))
        self.assertFalse(findings(self.scan({"permissions": {"deny": [ENV], "ask": ["Read(!.env)"]}})))

    # Why: #1832
    def test_managed_rules_and_uncertain_patterns(self):
        self.files(".env")
        lock = {"allowManagedPermissionRulesOnly": True}
        managed = self.scan(managed={**lock, **self.rules("*.env")})
        self.assertFalse(findings(managed))
        self.assertNotIn("Rule 1 in permissions.deny", str(managed["inspection_gaps"]))
        risk, = findings(self.scan(self.rules("*.env"), managed=lock))
        self.assertIn("administrator", risk["advice"])
        for patterns in (("[.]env",), ("\\.env",), (" .env",), (".env ",), (".env", "![.]env")):
            risk, = findings(self.scan(self.rules(*patterns)))
            self.assertIn("couldn't confirm", risk["title"])
            self.assertIn("pattern", risk["explanation"])
            self.assertFalse(findings(self.scan(self.rules(*patterns), self.rules(".env"))))

    # Why: #1832
    def test_no_file_keeps_general_sandbox_warning_unless_rules_cover_the_project(self):
        self.files(".git/.env", "node_modules/pkg/.env", ".env.sample")
        (self.project / ".env").mkdir()
        self.assertFalse(findings(self.scan()))
        for pattern in ("~/**", "~/work/**", "*.env", "**", ".env*"):
            self.assertFalse(findings(self.scan(ON, self.rules(pattern))))
        self.expect(self.scan(ON, self.rules("*.env", "!sample.env")), "unknown")
        for pattern in ("~/other/**", "./.env"):
            risk, = findings(self.scan(ON, self.rules(pattern)))
            self.assertEqual(risk["title"], "Claude's Read tool can open `.env` without asking.")

    # Why: #1842
    def test_local_replaces_general_warning_and_needs_a_matching_rule(self):
        self.files(".git/.env", "node_modules/pkg/.env", ".env.local")
        (self.project / ".env").mkdir()
        self.expect(self.scan(), "open")
        for pattern in ("~/**", "~/work/**", "**", ".env*"):
            self.expect(self.scan(ON, self.rules(pattern)), "covered")
        for patterns in (("*.env",), ("*.env", "!sample.env"), ("~/other/**",), ("./.env",)):
            risk, = findings(self.scan(ON, self.rules(*patterns)))
            self.assertEqual(risk["title"], "Claude can read this project's `.env.local` without asking.")

    # Why: #1832
    def test_local_unread_and_instruction_priority(self):
        self.files(".env")
        self.scan()
        (self.project / ".claude/settings.local.json").write_text(json.dumps(self.rules("*.env")))
        for instruction in (False, True):
            if instruction:
                (self.project / "CLAUDE.md").write_text("Never read .env files.")
            run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.project)
            self.assertEqual(run.returncode, 2, run.stderr)
            report = json.loads(run.stdout)
            risk, = [r for r in report["risks"] if r["rule"] in (RULE, "unenforced_env_instruction")]
            self.assertEqual(risk["rule"], "unenforced_env_instruction" if instruction else RULE)
            self.assertIn("settings.local.json", risk["explanation"])
            if not instruction:
                self.assertIn("couldn't confirm", risk["title"])

    # Why: #1832
    def test_names_only_no_link_traversal_or_disclosure_in_each_format(self):
        self.files(".env", "private-marker/.env", "../outside/.env")
        (self.project / "linked").symlink_to(self.project.parent / "outside", target_is_directory=True)
        (self.project / "loop").symlink_to(self.project, target_is_directory=True)
        (self.project / "another").mkdir()
        (self.project / "another/.env").symlink_to(self.project / ".env")
        active = [True]
        opened = []

        def trap(event, args):
            if active[0] and event == "open" and isinstance(args[0], (bytes, str)):
                if os.path.basename(os.fsdecode(args[0])) == ".env":
                    opened.append(event)
                    raise AssertionError("opened .env")

        sys.addaudithook(trap)
        try:
            report = self.scan(self.rules("./.env"))
            risk, = findings(report)
            self.assertIn("3 `.env` files", risk["explanation"])
            self.assertIn("subfolder", risk["explanation"])
            for output in ("markdown", "plain", "html", "json", "sarif"):
                text = render(report, output)
                self.assertNotIn("private-marker", text)
                self.assertIn("subfolder", text)
            self.assertFalse(opened)
            self.assertFalse(findings(self.scan(self.rules("./.env", "private-marker/**", "another/**"))))
        finally:
            active[0] = False

    # Why: #1832
    def test_partial_search_explained_once_with_or_without_finding(self):
        self.files("private-marker/.env")
        original = claude.open_folder

        def restricted(name, parent=None):
            if str(name) == "private-marker":
                raise PermissionError
            return original(name, parent)

        for context, reason in ((patch.object(claude, "open_folder", restricted), "couldn't search"),
                                (patch.object(claude, "ENV_ENTRY_LIMIT", 1, create=True), "entry limit")):
            with context:
                for settings in (ON, {}):
                    report = self.scan(settings)
                    risk = findings(report)
                    self.assertEqual(bool(risk), bool(settings))
                    self.assertEqual(str(report["inspection_gaps"]).count(reason), int(not settings))
                    if risk:
                        self.assertEqual(risk[0]["explanation"].count(reason), 1)
                    self.assertNotIn("private-marker", render(report, "markdown"))

    def expect(self, report, outcome):
        risks = findings(report)
        if outcome == "covered":
            self.assertEqual(risks, [])
        else:
            risk, = risks
            self.assertIn("couldn't confirm" if outcome == "unknown" else "without asking", risk["title"])
            if outcome == "unknown":
                self.assertIn("pattern", risk["explanation"])

    # Why: #1832
    def test_file_exceptions_reopen_but_parent_matches_leave_coverage_unconfirmed(self):
        for name, block, exception, outcome in (
                ("secrets", "secrets/**", "!secrets/.env", "open"),
                ("cfg", "cfg", "!cfg", "unknown"),
                ("examples", "*.env", "!examples", "unknown"),
                ("examples", "*.env", "!other", "covered"),
                ("examples", "*.env", "!sample.env", "covered"),
                ("examples", "*.env", "!.env", "open"),
                ("examples", "examples", "!examples/.env", "unknown"),
                ("examples", None, "!examples", "covered"),
                ("examples", "/examples/**", "!examples", "covered"),
                ("examples", "//**/.env", "!.env", "covered"),
                ("examples", "~/work/**", "!~/work/**", "covered")):
            self.files(name + "/.env")
            for key in ("deny", "ask"):
                with self.subTest(name=name, block=block, exception=exception, key=key):
                    self.expect(self.scan(ON, self.rules(block, exception, key=key)), outcome)
                    self.expect(self.scan(ON, self.rules(block, exception, block, key=key)), "covered")
            (self.project / name / ".env").unlink()
        self.files("secrets/public/.env")
        self.expect(self.scan(ON, self.rules("secrets/**", "!secrets/public/**")), "unknown")
        self.project = self.home / "notes/public"
        (self.project / ".claude").mkdir(parents=True)
        os.chdir(self.project)
        self.files(".env")
        self.expect(self.scan(ON, self.rules("~/notes/**", "!~/notes/public/**")), "covered")

    # Why: #1832
    def test_only_relevant_unsupported_patterns_leave_coverage_unconfirmed(self):
        for name in (None, ".env", "nested/.env"):
            if name:
                self.files(name)
            for bad in ("./certs/*.[pk]em", "./certs/*.?em", "./certs/*.{pem,key}", r"./certs/\*.pem"):
                with self.subTest(name=name, bad=bad):
                    self.expect(self.scan(ON, self.rules(bad)), "open")
                    for rules in ((".env", bad), (bad, ".env")):
                        self.expect(self.scan(ON, self.rules(*rules)), "covered")
                    self.expect(self.scan(ON, self.rules(".env", "!" + bad)), "covered" if name else "unknown")
            for bad in ("[.]env", "?env", r"\.env", "{.,x}env", " .env"):
                with self.subTest(name=name, bad=bad):
                    self.expect(self.scan(ON, self.rules(bad)), "unknown")
                    self.expect(self.scan(ON, self.rules(".env", bad)), "covered")
                    self.expect(self.scan(ON, self.rules(".env", "!" + bad)), "unknown")
            if name:
                (self.project / name).unlink()

    # Why: #1832
    def test_general_check_needs_root_and_nested_coverage(self):
        for rules, outcome in ((("./.env",), "open"), (("./.env", "*/**/.env"), "covered"),
                               (("./.env", "*/**/[.]env"), "unknown"), ((".env", "!./.env"), "open"),
                               ((".env", "!nested/.env"), "open"), ((".env", "!nested"), "unknown"),
                               ((".env", "!nested/[.]env"), "unknown"), (("*/**/.env",), "open")):
            with self.subTest(rules=rules):
                self.expect(self.scan(ON, self.rules(*rules)), outcome)

    # Why: #1832
    def test_managed_and_custom_user_single_slash_are_unconfirmed(self):
        self.files(".env")
        self.expect(self.scan(managed=self.rules("/.env")), "unknown")
        self.expect(self.scan(project=self.rules("/.env")), "covered")
        self.expect(self.scan(self.rules("/.env")), "open")
        for folder in (self.project, self.home / "alternative"):
            with patch.dict(os.environ, CLAUDE_CONFIG_DIR=str(folder)):
                self.expect(self.scan(self.rules("/.env")), "unknown")
                self.expect(self.scan(self.rules("/.env"), self.rules(".env")), "covered")

    # Why: #1832
    def test_linked_home_only_qualifies_rules_that_could_cover_the_file(self):
        link = self.root.resolve() / "homelink"
        link.symlink_to(self.home, target_is_directory=True)
        for name in (None, ".env"):
            if name:
                self.files(name)
            self.expect(self.scan(ON, self.rules("~/**")), "covered")
            with patch.dict(os.environ, HOME=str(link), USERPROFILE=str(link)):
                self.expect(self.scan(ON, self.rules("~/**")), "unknown")
                self.expect(self.scan(ON, self.rules("~/work/**")), "unknown")
                self.expect(self.scan(ON, self.rules("~/other/**")), "open")
                self.expect(self.scan(ON, self.rules("~/**", ".env")), "covered")

    # Why: #1832
    def test_project_count_is_finding_evidence_without_a_selected_settings_heading(self):
        self.files(".env", "nested/.env")
        report = self.scan({}, {"permissions": {"defaultMode": "default"}})
        files = {"settings-1": "~/.claude/settings.json", "settings-2": ".claude/settings.json"}
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                if output == "json":
                    data = json.loads(text)
                    risk, = findings(data)
                    self.assertEqual(risk["configured_evidence"], ["2"])
                    self.assertTrue(risk["rule_source"].endswith("/stay_safe/rules.py"))
                    entry, = [row for row in data["catalog"] if row["id"] == risk["entry"]]
                    self.assertEqual(entry["kind"], "project files")
                else:
                    self.assertIn("/docs/rules.md#read_tool_env", text)
                if output == "html":
                    text = html.unescape(re.sub("<[^>]*>", "", text))
                text = " ".join(text.replace("`", "").split())
                self.assertIn("Claude can read this project's .env without asking.", text)
                self.assertIn("Found 2 .env files, including one in a subfolder.", text)
                self.assertIn("project:env", text)
                self.assertNotIn("Settings file project", text)
                self.assertNotIn("the file you passed with --config", text)

    # Why: #1832
    def test_absent_user_settings_leave_the_warning_definite_but_unread_settings_qualify_it(self):
        self.files(".env")
        (self.project / ".claude/settings.json").write_text('{"permissions":{"defaultMode":"default"}}')
        user = self.home / ".claude/settings.json"
        for reason in ("absent", "invalid", "local"):
            with self.subTest(reason=reason):
                if reason == "invalid":
                    user.write_text("{")
                elif reason == "local":
                    user.unlink()
                    (self.project / ".claude/settings.local.json").write_text("{}")
                run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.project)
                self.assertEqual(run.returncode, 0 if reason == "absent" else 2, run.stderr)
                risk, = findings(json.loads(run.stdout))
                if reason == "absent":
                    self.assertEqual(risk["title"], "Claude can read this project's `.env` without asking.")
                    self.assertNotIn("didn't read", risk["explanation"])
                else:
                    self.assertIn("couldn't confirm", risk["title"])
                    missed = "~/.claude/settings.json" if reason == "invalid" else ".claude/settings.local.json"
                    self.assertIn("didn't read " + missed, risk["explanation"])

    def rescan(self, settings, advice, expected):
        rules = re.findall(r"Read\([^)]+\)", advice)
        self.assertCountEqual(rules, expected)
        self.assertIn("permissions.deny", advice)
        settings.setdefault("permissions", {}).setdefault("deny", []).extend(rules)
        self.expect(self.scan(project=settings), "covered")

    # Why: #1842
    def test_local_in_each_mode_with_and_without_sandbox(self):
        self.files(".env.local")
        for mode in ("default", "manual", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"):
            for enabled in (True, False):
                with self.subTest(mode=mode, enabled=enabled):
                    report = self.scan({"permissions": {"defaultMode": mode}, "sandbox": {"enabled": enabled}})
                    risk, = findings(report)
                    self.assertEqual(risk["title"], "Claude can read this project's `.env.local` without asking.")
                    self.assertEqual(risk["explanation"], "Found `.env.local`.")
                    self.assertEqual(risk["configured_evidence"], ["1"])
                    self.assertIn("Read(**/.env.local)", risk["advice"])

    # Why: #1842
    def test_only_open_names_in_overview_finding_count_and_fix(self):
        self.files(".env", ".env.local")
        for settings in ({}, self.rules("**/.env"), self.rules(".env*", "!.env.local")):
            with self.subTest(settings=settings):
                both = not settings
                report = self.scan(project=settings)
                risk, = findings(report)
                label = "`.env` files" if both else "`.env.local`"
                self.assertEqual(risk["title"], f"Claude can read this project's {label} without asking.")
                self.assertEqual(risk["configured_evidence"], ["2" if both else "1"])
                entry, = [row for row in report["catalog"] if row["id"] == "project:env"]
                self.assertEqual(entry["name"], label.replace("`", ""))
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    text = render(report, output)
                    if output == "html":
                        text = html.unescape(re.sub("<[^>]*>", "", text))
                    text = " ".join(text.replace("`", "").split())
                    self.assertIn(risk["title"].replace("`", ""), text)
                    if output in ("markdown", "plain", "html"):
                        self.assertIn("Read " + label.replace("`", ""), text)
                    if not both:
                        self.assertNotIn("this project's .env without asking", text)
                        self.assertNotRegex(text, r"Read \.env(?![.\w])")
                self.rescan(settings, risk["advice"], ["Read(**/.env.local)"] + ([ENV] if both else []))

    # Why: #1842
    def test_shared_names_alone_and_with_local(self):
        self.files(".env.example", ".env.sample", ".env.template", ".env.dist", ".envrc")
        self.expect(self.scan(), "covered")
        self.files(".env.local")
        risk, = findings(self.scan())
        self.assertEqual(risk["configured_evidence"], ["1"])
        self.rescan({}, risk["advice"], ["Read(**/.env.local)"])

    # Why: #1842
    def test_private_variants_counted_without_opening_or_disclosure_in_each_format(self):
        self.files("private-folder/.env.acme-merger", ".env.Example", ".env.production.local")
        opened = []
        active = [True]

        def trap(event, args):
            if active[0] and event == "open" and isinstance(args[0], (bytes, str)):
                if os.path.basename(os.fsdecode(args[0])).startswith(".env."):
                    opened.append(event)
                    raise AssertionError("opened a variant")

        sys.addaudithook(trap)
        try:
            report = self.scan()
            risk, = findings(report)
            self.assertEqual(risk["configured_evidence"], ["3"])
            for output in ("markdown", "plain", "html", "json", "sarif"):
                text = render(report, output)
                self.assertNotIn("acme-merger", text)
                self.assertNotIn("private-folder", text)
                self.assertNotIn(".env.Example", text)
                text = re.sub("<[^>]*>", "", text).replace("`", "")
                self.assertIn("2 .env.* files whose names are left out here", text)
                self.assertIn("subfolder", text)
                self.assertIn("also blocks .env.example", text)
                self.assertNotIn(".env.example stays readable", text)
            self.rescan({}, risk["advice"], ["Read(**/.env.production.local)", "Read(**/.env.*)"])
            self.assertFalse(opened)
        finally:
            active[0] = False

    # Why: #1842
    def test_variant_asks_and_denies_at_root_and_in_subfolders(self):
        for name in (".env.local", "src/app/.env.local"):
            self.files(name)
            for key in ("ask", "deny"):
                for pattern in ("./.env.*", ".env*", "**/.env.*", "~/**", name, ".env.local"):
                    with self.subTest(name=name, key=key, pattern=pattern):
                        outcome = "open" if pattern == "./.env.*" and name.startswith("src") else "covered"
                        self.expect(self.scan(ON, self.rules(pattern, key=key)), outcome)
            (self.project / name).unlink()

    # Why: #1842
    def test_open_variant_distinguished_from_unconfirmed_coverage(self):
        self.files(".env.production")
        settings = self.rules("[.]env.production")
        self.expect(self.scan(project=settings), "unknown")
        self.files(".env.local")
        risk, = findings(self.scan(project=settings))
        self.assertEqual(risk["title"], "Claude can read this project's `.env.local` without asking.")
        self.assertIn("couldn't confirm", risk["explanation"])
        self.assertIn(".env.production", risk["explanation"])
        self.assertNotIn("Read(**/.env.production)", risk["advice"])
        self.expect(self.scan(settings, self.rules("**/.env.local")), "unknown")

    # Why: #1842
    def test_more_than_three_distinct_variant_names_get_one_wildcard(self):
        self.files(".env", ".env.dev", ".env.local", ".env.test", "nested/.env.local")
        exact = ["Read(**/.env.dev)", "Read(**/.env.local)", "Read(**/.env.test)"]
        for covered in (True, False):
            settings = self.rules("**/.env") if covered else {}
            risk, = findings(self.scan(project=settings))
            self.assertNotIn(".env.*", risk["advice"])
            self.rescan(settings, risk["advice"], exact if covered else [ENV, *exact])
        self.files(".env.prod")
        for covered in (True, False):
            settings = self.rules("**/.env") if covered else {}
            risk, = findings(self.scan(project=settings))
            self.assertIn("5 files" if covered else "6 files", risk["explanation"])
            self.assertNotIn(".env.local", risk["explanation"])
            self.assertIn("also blocks `.env.example`", risk["advice"])
            self.rescan(settings, risk["advice"], ["Read(**/.env.*)"] + ([] if covered else [ENV]))

    # Why: #1842
    def test_instruction_leaves_variant_coverage_separate(self):
        (self.project / "CLAUDE.md").write_text("Never read .env files.")
        self.files(".env.local")
        for base in ("absent", "open", "covered"):
            if base != "absent":
                self.files(".env")
            for variant, rules in (("open", []), ("covered", ["**/.env.local"]), ("unknown", ["[.]env.local"])):
                with self.subTest(base=base, variant=variant):
                    if base == "covered":
                        rules.append("**/.env")
                    self.scan(project=self.rules(*rules))
                    run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.project)
                    self.assertEqual(run.returncode, 2 if variant == "unknown" else 0, run.stderr)
                    report = json.loads(run.stdout)
                    instruction, = self.findings_for_rule(report, "unenforced_env_instruction")
                    self.assertNotIn(".env.local", str(instruction))
                    self.assertIn("`.env` files", instruction["title"])
                    self.assertEqual("deny rule covers `.env`" in instruction["explanation"], base == "covered")
                    self.assertEqual(ENV in instruction["advice"], base != "covered")
                    self.expect(report, variant)
                    if variant != "covered":
                        risk, = findings(report)
                        self.assertIn("`.env.local`", risk["title"])
                        self.assertNotIn("`.env`", str(risk))
                        self.assertNotIn(ENV, risk["advice"])
                        self.assertIn("Read(**/.env.local)", risk["advice"])
                        self.assertEqual(risk["configured_evidence"], ["1"])

    # Why: #1842
    def test_uncertain_private_names_and_long_lists_are_counted_in_each_format(self):
        self.files(".env.local", ".env.acme-merger")
        for count in (1, 4):
            if count == 4:
                (self.project / ".env.acme-merger").unlink()
                self.files(".env.dev", ".env.prod", ".env.staging", ".env.test")
            rules = ("[.]env.acme-merger",) if count == 1 else ("[.]env.dev", "[.]env.prod", "[.]env.staging", "[.]env.test")
            report = self.scan(self.rules(*rules))
            risk, = findings(report)
            self.assertIn("`.env.local` without asking", risk["title"])
            for output in ("markdown", "plain", "html", "json", "sarif"):
                text = html.unescape(render(report, output))
                self.assertNotIn("acme-merger", text)
                self.assertNotIn(".env.staging", text)
                self.assertIn(f"couldn't confirm coverage for {count} more file", text)

    # Why: #1842
    def test_named_open_files_and_subfolder_wording_exclude_covered_files(self):
        self.files("covered/.env.local")
        for name, names in ((".env.local", "`.env.local`"), (".env", "`.env` and `.env.local`"),
                            (".env.test", "`.env`, `.env.local` and `.env.test`")):
            for nested in (True, False):
                with self.subTest(name=name, nested=nested):
                    self.files("another/" + name if nested else name)
                    risk, = findings(self.scan(self.rules("covered/**")))
                    note = ""
                    if nested:
                        note = " in a subfolder" if name == ".env.local" else ", including one in a subfolder"
                        (self.project / "another" / name).unlink()
                    self.assertEqual(risk["explanation"], f"Found {names}{note}.")

    # Why: #1842
    def test_private_name_alone_and_beside_a_common_name(self):
        self.files(".env.acme-merger")
        for prefix in ("", "`.env.local` and "):
            if prefix:
                self.files(".env.local")
            risk, = findings(self.scan())
            self.assertEqual(risk["explanation"], f"Found {prefix}1 `.env.*` file whose name is left out here.")
