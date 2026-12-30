import json

from tests.support import closing_line, ConfigCase, agent_home, run_home, section


def read_file(*args, **kwargs):
    from stay_safe import claude
    return claude.read_file(*args, **kwargs)


ALLOW = ["Bash", "Bash(*)", "Bash(git push:*)", "Bash(seed-private-command --token sk-seed)",
         "WebFetch", "WebFetch(domain:seed-private-host.example)"]


class ClaudeSettingsTests(ConfigCase):
    # Why: #1506
    def test_numbered_bash_setup_distinguishes_git_prefixes_from_narrower_patterns(self):
        rules = ["Bash(git:*)", "Bash(git *)", "Bash(git push:*)", "Bash(git push *)",
                 "Bash(git push private-remote *)", "Bash(git push*)", "Bash(git push)", "Bash( git push *)"]
        path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        run = run_home(agent_home(self.root), "--agent", "claude", "--config", str(path))
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        labels = ["starts with `git`"] * 2 + ["starts with `git push`"] * 2 + ["narrower set of `git` commands"] * 4
        self.assertEqual([line for line in run.stdout.splitlines() if line.startswith("- Allow rule ")],
                         [f"- Allow rule {i}: `Bash`, {label}" for i, label in enumerate(labels, 1)])

    # Why: #163
    def test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid(self):
        home = agent_home(self.root)
        broken_fields = self.config('{"permissions":{"defaultMode":"unknown"},"sandbox":null}', "fields.json")
        bad_json = self.config("{", "syntax.json")
        good = self.config('{"permissions":{"defaultMode":"default"}}', "valid.json")
        for paths, expected in (
            ([broken_fields], "stay-safe read your Claude Code settings in `settings-1` without starting Claude Code."),
            ([bad_json], "stay-safe read no Claude Code settings file."),
            ([bad_json, broken_fields, good], "stay-safe read your Claude Code settings in `settings-2` and `settings-3` without starting Claude Code."),
        ):
            with self.subTest(paths=paths):
                args = [arg for path in paths for arg in ("--config", str(path))]
                run = run_home(home, "--agent", "claude", *args)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn(expected, run.stdout)
                if broken_fields in paths:
                    self.assertIn("**Not checked: `permissions.defaultMode`.**", run.stdout)
                    self.assertIn("**Not checked: `sandbox`.**", run.stdout)

    def read(self, settings, discovered=False):
        path = self.config(json.dumps(settings) if not isinstance(settings, str) else settings, "settings.json")
        return read_file(path, "settings-1", discovered=discovered)

    def catalog(self, entries):
        return {entry["name"]: (entry["observations"], {k for k, v in entry["facts"].items() if v}) for entry in entries}

    # Why: #163
    def test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking(self):
        for mode in ("default", "manual", "acceptEdits", "plan", "dontAsk", "bypassPermissions", "auto"):
            with self.subTest(mode=mode):
                entries, gaps = self.read({"permissions": {"defaultMode": mode}, "sandbox": {"enabled": False}})
                facts = {"commands_without_prompts"} if mode == "bypassPermissions" else set()
                self.assertEqual(self.catalog(entries)["permissions.defaultMode"], ([mode], facts))
                self.assertEqual(gaps, ["settings-1: permissions.defaultMode is auto. Claude Code ignores auto in project "
                                        "and project-local settings. Where auto applies, the classifier's decisions "
                                        "are not assessed."]
                                 if mode == "auto" else [])

    # Why: #1029
    def test_plan_mode_setup_distinguishes_file_edits_from_shell_commands(self):
        home = agent_home(self.root)
        path = self.config('{"permissions":{"defaultMode":"plan"}}', "settings.json")
        for format_name in ("markdown", "json", "sarif"):
            with self.subTest(format=format_name):
                run = run_home(home, "--agent", "claude", "--config", str(path), "--format", format_name)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                if format_name == "markdown":
                    setup = section(run.stdout, "Claude Code setup")
                    self.assertEqual(
                        [line for line in setup.splitlines() if line.startswith("- Permission mode:")],
                        ["- Permission mode: `plan` (holds file edits until you approve the plan; "
                         "shell commands can still change files)"],
                    )
                self.assertNotIn("doesn't edit files", run.stdout)

    # Why: #163, #499
    def test_absent_modes_are_not_guessed_and_invalid_modes_are_withheld(self):
        invalid = "settings-1: permissions.defaultMode is unsupported or invalid; its value was withheld."
        for settings, gaps in (({}, []), ({"permissions": {}}, []),
                               ({"permissions": {"defaultMode": "yolo"}}, [invalid]),
                               ({"permissions": {"defaultMode": True}}, [invalid]),
                               ({"permissions": {"defaultMode": None}}, [invalid])):
            with self.subTest(settings=settings):
                entries, actual = self.read(settings)
                self.assertNotIn("permissions.defaultMode", self.catalog(entries))
                self.assertEqual(actual, gaps)

    # Why: #273
    def test_project_mode_resolves_the_missing_mode_only_during_discovery(self):
        home = agent_home(self.root, claude="{}")
        project = self.root / "project"
        folder = project / ".claude"
        folder.mkdir(parents=True)
        project_file = folder / "settings.json"
        user_file = home / ".claude" / "settings.json"
        project_file.write_text('{"permissions": {"defaultMode": "plan"}}', encoding="utf-8")
        args = ("--agent", "claude")
        run = run_home(home, *args, "--format", "json", cwd=project)
        report = json.loads(run.stdout)
        modes = [(item["source"], item["observations"]) for item in report["catalog"]
                 if item["name"] == "permissions.defaultMode"]
        self.assertEqual(modes, [("settings-2", ["plan"])])
        self.assertEqual(report["inspection_gaps"], [])
        self.assertNotIn("If you want to choose a mode in this file", run.stdout)
        self.assertEqual((run.returncode, run.stderr), (0, ""))

        markdown = run_home(home, *args, "--format", "markdown", cwd=project)
        self.assertIn(".claude/settings.json", markdown.stdout)
        self.assertIn("Permission mode: `plan`", markdown.stdout)
        self.assertNotIn("which permission mode Claude Code starts in", markdown.stdout)
        self.assertNotIn("set `permissions.defaultMode`", section(markdown.stdout, "Claude Code setup"))
        self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))

        for paths in ((user_file,), (user_file, project_file), ()):
            with self.subTest(paths=paths):
                if not paths:
                    project_file.write_text("{}", encoding="utf-8")
                selected = [arg for path in paths for arg in ("--config", str(path))]
                run = run_home(home, *args, *selected, "--format", "json", cwd=project)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual([item["source"] for item in report["catalog"]
                                  if item["name"] == "permission_mode_omitted"], ["settings-1"])

        for restricted in ("auto", "bypassPermissions"):
            with self.subTest(project_mode=restricted):
                project_file.write_text(json.dumps({"permissions": {"defaultMode": restricted}}), encoding="utf-8")
                run = run_home(home, *args, "--format", "json", cwd=project)
                status = 2 if restricted == "auto" else 0
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                report = json.loads(run.stdout)
                gaps = report["inspection_gaps"]
                if restricted == "auto":
                    gap, = gaps
                    self.assertIn("settings-2: permissions.defaultMode is auto.", gap)
                    self.assertIn("classifier's decisions are not assessed.", gap)
                else:
                    self.assertEqual(gaps, [])
                self.assertIn("This file omits `permissions.defaultMode`", run.stdout)
                self.assertNotIn("If you want to choose a mode in this file", run.stdout)

        project_file.write_text('{"permissions": {"defaultMode": "plan"}, "sandbox": {"enabled": null}}',
                                encoding="utf-8")
        run = run_home(home, *args, "--format", "json", cwd=project)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertEqual(json.loads(run.stdout)["inspection_gaps"],
                         ["settings-2: sandbox.enabled has an invalid boolean; its behavior is unknown."])

    # Why: #273
    def test_missing_mode_advice_offers_an_edit_when_no_mode_is_set(self):
        home = agent_home(self.root, claude="{}")
        folder = self.root / "project" / ".claude"
        folder.mkdir(parents=True)
        project = folder / "settings.json"
        project.write_text("{}", encoding="utf-8")
        for selected in ((), ("--config", str(project))):
            with self.subTest(selected=selected):
                args = ("--agent", "claude", *selected)
                run = run_home(home, *args, cwd=folder.parent)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                setup = section(run.stdout, "Claude Code setup")
                self.assertIn("This file omits `permissions.defaultMode`", setup)
                self.assertIn("If you want to choose a mode in this file", setup)
                self.assertIn("set `permissions.defaultMode`", setup)
                self.assertIn("`default`", setup)
                gaps = section(run.stdout, "Claude Code not checked")
                if selected:
                    self.assertEqual(gaps, "stay-safe checked every Claude Code setting it supports in the files it read.")
                else:
                    self.assertIn("Scripts started in auto mode", gaps)
                data = run_home(home, *args, "--format", "json", cwd=folder.parent)
                self.assertEqual((data.returncode, data.stderr), (0, ""))
                note, = [item for item in json.loads(data.stdout)["catalog"]
                         if item["name"] == "permission_mode_omitted"]
                self.assertEqual(note["source"], "settings-1")
                words = " ".join(note["observations"])
                self.assertIn("This file omits `permissions.defaultMode`", words)
                self.assertIn("If you want to choose a mode in this file, set `permissions.defaultMode`", words)
                self.assertIn("such as `default`", words)
                if selected:
                    limit = "This scan cannot establish your session’s starting mode from the selected file."
                else:
                    limit = "terminal and VS Code sessions start in auto mode from Claude Code 2.1.283."
                self.assertIn(limit, words)
                self.assertIn(limit, setup)
        project.write_text('{"permissions":{"defaultMode":"plan"}}', encoding="utf-8")
        run = run_home(home, "--agent", "claude", cwd=folder.parent)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertNotIn("set `permissions.defaultmode`", run.stdout.lower())

    # Why: #949
    def test_unread_local_settings_leave_startup_uncertain_and_withhold_mode_edit_advice(self):
        home = agent_home(self.root, claude="{}")
        folder = self.root / "project" / ".claude"
        folder.mkdir(parents=True)
        (folder / "settings.json").write_text("{}", encoding="utf-8")
        local = folder / "settings.local.json"
        local.write_text('{"permissions":{"defaultMode":"plan"}}', encoding="utf-8")
        uncertainty = "The built-in mode depends on the version and how you start Claude Code."
        automatic = "terminal and VS Code sessions start in auto mode from Claude Code 2.1.283."
        advice = 'If you want to choose a mode in this file, set `permissions.defaultMode`'
        for has_local in (True, False):
            with self.subTest(local=has_local):
                if not has_local:
                    local.unlink()
                args = ("--agent", "claude")
                markdown = run_home(home, *args, "--format", "markdown", cwd=folder.parent)
                data = run_home(home, *args, "--format", "json", cwd=folder.parent)
                status = 2 if has_local else 0
                for run in (markdown, data):
                    self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if status else ""))
                gaps = section(markdown.stdout, "Claude Code not checked")
                report = json.loads(data.stdout)
                note, = [entry for entry in report["catalog"] if entry["name"] == "permission_mode_omitted"]
                for setup in (section(markdown.stdout, "Claude Code setup"), " ".join(note["observations"])):
                    self.assertEqual(uncertainty in setup, has_local)
                    self.assertEqual(automatic in setup, not has_local)
                    self.assertEqual(advice in setup, not has_local)
                if has_local:
                    self.assertIn("`.claude/settings.local.json`.** This project-local file can override", gaps)
                    gap, = report["inspection_gaps"]
                    self.assertIn("settings.local.json", gap)
                    self.assertIn("override", gap)
                else:
                    self.assertEqual(report["inspection_gaps"], [])
                    self.assertIn("Scripts started in auto mode", gaps)
                self.assertFalse(any(entry["name"] == "permissions.defaultMode" for entry in report["catalog"]))

    # Why: #273, #1422
    def test_absent_discovered_user_file_gets_optional_creation_advice(self):
        home = agent_home(self.root, claude="{}")
        user = home / ".claude" / "settings.json"
        user.unlink()
        folder = self.root / "project" / ".claude"
        folder.mkdir(parents=True)
        project = folder / "settings.json"
        local = folder / "settings.local.json"

        def reports(*args, status):
            selected = ("--agent", "claude", *args)
            data = run_home(home, *selected, "--format", "json", cwd=folder.parent)
            markdown = run_home(home, *selected, cwd=folder.parent)
            for result in (data, markdown):
                self.assertEqual((result.returncode, result.stderr), (status, closing_line(result.stdout) if status else ""))
            return json.loads(data.stdout), markdown.stdout

        report, markdown = reports(status=2)
        self.assertEqual(report["sources_read"], [])
        with self.subTest(missing="json"):
            gap, = report["inspection_gaps"]
            self.assertIn("settings file was not found", gap.lower())
            self.assertIn("mode", gap)
        with self.subTest(missing="markdown"):
            self.assertIn("settings file was not found", markdown.lower())
            self.assertIn("you can create the user settings file", markdown.lower())
            self.assertIn("~/.claude/settings.json", markdown)
            self.assertNotIn("This file omits", markdown)
            self.assertNotIn("mode in this file", markdown)

        local.write_text("{}", encoding="utf-8")
        report, markdown = reports(status=2)
        self.assertEqual(len(report["inspection_gaps"]), 2)
        self.assertTrue(any("settings file was not found" in gap.lower() for gap in report["inspection_gaps"]))
        self.assertTrue(any(".claude/settings.local.json" in gap for gap in report["inspection_gaps"]))
        self.assertIn(".claude/settings.local.json", markdown)
        self.assertNotIn("This file omits", markdown)
        self.assertNotIn("create", markdown.lower())
        project.write_text('{"permissions":{"defaultMode":"plan"}}', encoding="utf-8")
        local.unlink()
        report, markdown = reports(status=0)
        self.assertEqual((report["inspection_gaps"], report["sources_read"]), ([], ["settings-2"]))
        self.assertIn("Permission mode: `plan`", markdown)

        report, markdown = reports("--config", str(user), status=2)
        self.assertEqual(report["inspection_gaps"], ["settings-1: stay-safe couldn't find the file you selected."])
        self.assertNotIn("create", markdown.lower())
        user.write_text("{}", encoding="utf-8")
        report, markdown = reports("--config", str(user), status=0)
        self.assertEqual(report["sources_read"], ["settings-1"])
        self.assertEqual(report["inspection_gaps"], [])
        setup = section(markdown, "Claude Code setup")
        self.assertIn("This file omits", setup)
        self.assertIn("set `permissions.defaultMode`", setup)
        self.assertNotIn("create", markdown.lower().replace("gh pr create", "").replace("gh release create", ""))

    # Why: #273
    def test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode(self):
        home = agent_home(self.root, claude="{}")
        folder = self.root / "project" / ".claude"
        folder.mkdir(parents=True)
        project = folder / "settings.json"
        project.write_text('{"permissions":{"defaultMode":"plan"}}', encoding="utf-8")
        local = folder / "settings.local.json"
        local.write_text('{"permissions":{"defaultMode":"dontAsk"},"private-marker":42}', encoding="utf-8")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder.parent)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        report = json.loads(run.stdout)
        self.assertEqual(report["sources_read"], ["settings-1", "settings-2"])
        self.assertEqual([(entry["source"], entry["observations"]) for entry in report["catalog"]
                          if entry["name"] == "permissions.defaultMode"], [("settings-2", ["plan"])])
        gap, = report["inspection_gaps"]
        self.assertIn(".claude/settings.local.json", gap)
        self.assertIn("was not inspected", gap)
        self.assertIn("override", gap)
        self.assertNotIn("private-marker", run.stdout)
        self.assertNotIn("dontAsk", run.stdout)
        markdown = run_home(home, "--agent", "claude", cwd=folder.parent)
        unchecked = markdown.stdout.split("## Claude Code not checked")[1].split("## Claude Code setup")[0]
        self.assertIn("settings.local.json", unchecked)
        self.assertNotIn("set `permissions.defaultmode`", markdown.stdout.lower())
        explicit = run_home(home, "--agent", "claude", "--config", str(project), "--format", "json", cwd=folder.parent)
        self.assertEqual((explicit.returncode, explicit.stderr), (0, ""))
        self.assertEqual(json.loads(explicit.stdout)["inspection_gaps"], [])

    # Why: #163, #1506, #1502
    def test_allow_rules_for_shell_commands_and_web_fetches(self):
        entries, gaps = self.read({"permissions": {"defaultMode": "default", "allow": ALLOW + ["Read(./src/**)"]},
                                   "sandbox": {"enabled": False}})
        catalog = self.catalog(entries)
        self.assertEqual([catalog[f"permissions.allow.{n}"] for n in range(1, 7)], [
            (["tool: Bash", "broad: every command"], {"saved_approval"}),
            (["tool: Bash", "broad: every command"], {"saved_approval"}),
            (["tool: Bash", "program: git", "prefix: git push"], {"saved_approval"}),
            (["tool: Bash"], {"saved_approval"}),
            (["tool: WebFetch", "every address"], {"network_access"}),
            (["tool: WebFetch", "addresses withheld"], {"network_access"}),
        ])
        self.assertNotIn("permissions.allow.7", catalog)
        self.assertEqual(catalog["sandbox.enabled"], (["false"], set()))
        self.assertEqual(gaps, ["settings-1: Rule 7 in permissions.allow was not checked (Read)."])

    # Why: #459, #1506, #1704
    def test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program(self):
        for rule, observations in (
            ("Bash(git:*)", ["tool: Bash", "program: git"]),
            ("Bash(git push:*)", ["tool: Bash", "program: git", "prefix: git push"]),
            ("Bash(git push *)", ["tool: Bash", "program: git", "prefix: git push"]),
            ("Bash(git log * main)", ["tool: Bash", "program: git", "narrower Git pattern"]),
            ("Bash(git)", ["tool: Bash", "program: git"]),
            ("Bash(curl:*)", ["tool: Bash", "program: curl"]),
            ("Bash(git:* push)", ["tool: Bash", "colon: read as text"]),
            ("Bash(git:* push:*)", ["tool: Bash", "colon: read as text"]),
            ("Bash(git:status)", ["tool: Bash"]),
            ("Bash(curl:* https://seed.example)", ["tool: Bash", "colon: read as text"]),
            ("Bash(git*)", ["tool: Bash"]),
            ("Bash(* --version)", ["tool: Bash"]),
            ("Bash(:*)", ["tool: Bash"]),
        ):
            with self.subTest(rule=rule):
                entries, gaps = self.read({"permissions": {"defaultMode": "default", "allow": [rule]},
                                           "sandbox": {"enabled": False}})
                facts = {"saved_approval", "whole_program"} if rule in ("Bash(git:*)", "Bash(curl:*)") else {"saved_approval"}
                self.assertEqual(self.catalog(entries)["permissions.allow.1"], (observations, facts))
                self.assertEqual(gaps, [])

    # Why: #163
    def test_unrecognized_ask_and_deny_rules_and_uncovered_settings_are_gaps(self):
        for kind in ("ask", "deny"):
            with self.subTest(kind=kind):
                entries, gaps = self.read({"permissions": {"defaultMode": "plan", "allow": ["Bash"], kind: ["Bash(seed-private-rule)"],
                                                           "additionalDirectories": ["/seed-private-path"]},
                                           "hooks": {"PreToolUse": []}, "env": {"TOKEN": "seed-secret"},
                                           "seed-private-key": 1, "theme": "dark", "model": "opus"})
                self.assertEqual(self.catalog(entries)["sandbox.enabled"], (["false (default)"], set()))
                self.assertEqual(gaps, sorted([
                    "settings-1: permissions contains fields outside reader coverage; their values were withheld.",
                    f"settings-1: Rule 1 in permissions.{kind} was not checked.",
                    "settings-1: Settings outside reader coverage were not evaluated: other fields whose "
                    "names were withheld.",
                    "settings-1: env was checked only for credential names stay-safe recognizes; its other names "
                    "were withheld.",
                ]))
                self.assertNotIn("seed-", json.dumps([entries, gaps]))

    # Why: #163
    def test_unreadable_files_give_a_gap_and_no_entries(self):
        bad = ("settings-1: Settings file is missing, unreadable, a symlink, or not a JSON object; "
               "raw errors were withheld.")
        for text, reason in (("{not json", "settings-1: The JSON parser stopped at line 1."),
                             ("[]", "settings-1: This file contains a list. Claude Code settings need a JSON object."),
                             ('"text"', bad)):
            with self.subTest(text=text):
                self.assertEqual(self.read(text), ([], [reason]))
                self.assertEqual(self.read(text, discovered=True), ([], [bad]))
        template = '{"permissions":{"defaultMode":"default","allow":["Bash"]},"cleanupPeriodDays":%s}'
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                self.assertEqual(self.read(template % token), ([], [bad]))
        self.assertEqual(self.read('{"permissions":{"allow":[NaN]}}'), ([], [bad]))
        entries, gaps = self.read(template % "30")
        self.assertEqual(gaps, [])
        self.assertIn("permissions.allow.1", self.catalog(entries))
        link = self.root / "link.json"
        link.symlink_to(self.config("{}", "target.json"))
        self.assertEqual(read_file(link, "settings-1"), ([], [bad]))
        self.assertEqual(read_file(self.root / "missing.json", "settings-1"),
                         ([], ["settings-1: stay-safe couldn't find the file you selected."]))
        entries, gaps = read_file(self.root / "missing.json", "settings-1", discovered=True)
        self.assertEqual(self.catalog(entries)["settings"], (["absent"], set()))


    # Why: #163
    def test_malformed_permission_lists_and_sandbox_fields_name_the_field(self):
        for group, key, value in (("permissions", "ask", False), ("permissions", "deny", {}),
                                  ("permissions", "ask", [None]), ("sandbox", "enabled", None)):
            with self.subTest(key=key, value=value):
                settings = {"permissions": {"defaultMode": "default"}, "sandbox": {}}
                settings[group][key] = value
                entries, gaps = self.read(settings)
                self.assertEqual(len(gaps), 1)
                self.assertIn(f"{group}.{key}", gaps[0])
                self.assertNotIn(f"{group}.{key}", self.catalog(entries))

    # Why: #798
    def test_non_list_deny_read_is_named_under_not_checked_without_its_value(self):
        home = agent_home(self.root)
        for filesystem in ({}, {"denyRead": []}, {"denyRead": None},
                           {"denyRead": "private-deny-marker"}, {"denyRead": {"private-deny-marker": True}}):
            with self.subTest(filesystem=filesystem):
                path = self.config(json.dumps({"sandbox": {"enabled": True, "filesystem": filesystem}}),
                                   "settings.json")
                run = run_home(home, "--agent", "claude", "--config", str(path))
                self.assertIn(run.returncode, (0, 2), run.stderr)
                name = "**Not checked: `sandbox.filesystem.denyRead`.**"
                if "denyRead" in filesystem and not isinstance(filesystem["denyRead"], list):
                    self.assertIn(name, run.stdout)
                    self.assertIn("list of paths", run.stdout)
                else:
                    self.assertNotIn(name, run.stdout)
                self.assertNotIn("private-deny-marker", run.stdout)

    # Why: #940
    def test_non_list_allow_read_exits_2_and_reports_the_field_without_its_value(self):
        home = agent_home(self.root)
        field = "sandbox.filesystem.allowRead"
        for value in ("private-allow-marker", None, {"private-allow-marker": True}, False, 1):
            with self.subTest(value=value):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default"},
                                               "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                                           "filesystem": {"allowRead": value}}}))
                args = ("--agent", "claude", "--config", str(path))
                run = run_home(home, *args)
                notes = section(run.stdout, "Claude Code not checked")
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertIn(f"**Not checked: `{field}`.** It needs a list of paths.", notes)
                self.assertNotIn("private-allow-marker", run.stdout)

    # Why: #297
    def test_sandbox_filesystem_non_lists_get_one_gap_per_field(self):
        fields = ("allowRead", "denyRead", "allowWrite", "denyWrite")
        private = "private-filesystem-value"
        cases = [((), {}), ((), dict.fromkeys(fields, [])), (fields, dict.fromkeys(fields, None))]
        cases.extend(((field,), {**dict.fromkeys(fields, []), field: value})
                     for field in fields for value in (None, private, {}, False, 5))
        home = agent_home(self.root)
        for invalid, filesystem in cases:
            with self.subTest(filesystem=filesystem):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default"},
                                               "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                                           "filesystem": filesystem}}), "settings.json")
                args = ("--agent", "claude", "--config", str(path))
                run = run_home(home, *args, "--format", "json")
                report = json.loads(run.stdout)
                names = [f"sandbox.filesystem.{field}" for field in invalid]
                filesystem_gaps = [gap for gap in report["inspection_gaps"] if "sandbox.filesystem." in gap]
                self.assertEqual(len(filesystem_gaps), len(names), filesystem_gaps)
                if invalid:
                    self.assertEqual(run.returncode, 2)
                    markdown = run_home(home, *args, "--format", "markdown")
                    self.assertEqual((markdown.returncode, markdown.stderr), (2, closing_line(markdown.stdout)))
                    for setting in names:
                        matching = [gap for gap in filesystem_gaps if setting in gap]
                        self.assertEqual(len(matching), 1, report["inspection_gaps"])
                        self.assertIn("list of paths", matching[0])
                        self.assertIn(f"**Not checked: `{setting}`.** It needs a list of paths.", markdown.stdout)
                    self.assertNotIn(private, markdown.stdout)
                self.assertNotIn(private, run.stdout + run.stderr)

    # Why: #297
    def test_malformed_deny_write_keeps_the_broad_allow_write_result(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default"},
                                       "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False,
                                                   "filesystem": {"allowWrite": ["/"], "denyWrite": "not-a-list"}}}),
                           "settings.json")
        run = run_home(agent_home(self.root), "--agent", "claude", "--config", str(path), "--format", "json")
        report = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2)
        self.assertTrue(any("sandbox.filesystem.denyWrite must be a list of paths" in gap
                            for gap in report["inspection_gaps"]))
        entry, = [entry for entry in report["catalog"] if entry["name"] == "sandbox.filesystem.allowWrite"]
        self.assertIn("has a broad directory (withheld)", entry["observations"])
        self.assertTrue(any(risk["rule"] == "sandbox_broad_writes" and risk["entry"] == entry["id"]
                            for risk in report["risks"]))
        self.assertNotIn("not-a-list", run.stdout)

    # Why: #274, #1506, #1502
    def test_allow_list_reports_non_text_positions_and_keeps_valid_rules(self):
        home = agent_home(self.root)
        malformed = "Rule {} in permissions.allow must be written as text."
        repair = "replace each listed rule with a string in the form"
        unsupported = "permissions.allow contains rules for tools outside reader coverage; they were not evaluated."
        for rules, position, diagnosis, markdown in (
            (["Bash(git status)", 7], 1, malformed.format(2), repair),
            (["Bash(git status)", None], 1, malformed.format(2), repair),
            ([{"command": "private-rule-marker"}, "Bash(git status)"], 2, malformed.format(1), repair),
            (["Bash(git status)", "Read(example.txt)"], 1,
             "Rule 2 in permissions.allow was not checked (Read).", "Rule 2 in permissions.allow"),
            (["Bash(git status)", "mcp__plugin_my-plugin_database-tools__get_*"],
             1, unsupported, "allow rules for tools other than"),
        ):
            with self.subTest(rules=rules):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
                args = ("--agent", "claude", "--config", str(path), "--format")
                data = run_home(home, *args, "json")
                rendered = run_home(home, *args, "markdown")
                for run in (data, rendered):
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    self.assertNotIn("private-rule-marker", run.stdout)
                report = json.loads(data.stdout)
                self.assertEqual(report["inspection_gaps"], ["settings-1: " + diagnosis])
                self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                                 [("saved_approval", f"settings-1:permissions.allow.{position}")])
                self.assertIn(markdown, rendered.stdout)
                self.assertIn("Bash can skip prompts for a narrower set of `git` commands "
                              f"when allow rule {position} applies.", rendered.stdout)
                if diagnosis != unsupported:
                    self.assertNotIn("allow rules for tools other than", rendered.stdout)

    # Why: #419, #1502
    def test_file_tool_allowances_are_named_under_not_checked(self):
        home = agent_home(self.root)
        for rule in ("Read", "Write(private-rule-marker/**)", "Edit"):
            with self.subTest(rule=rule):
                path = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}))
                args = ("--agent", "claude", "--config", str(path), "--format")
                data = run_home(home, *args, "json")
                rendered = run_home(home, *args, "markdown")
                for run in (data, rendered):
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    self.assertNotIn("private-rule-marker", run.stdout)
                report = json.loads(data.stdout)
                tool = rule.partition("(")[0]
                gap = f"Rule 1 in permissions.allow was not checked ({tool})."
                self.assertEqual((report["risks"], report["inspection_gaps"]), ([], ["settings-1: " + gap]))
                self.assertIn(f"**Not checked:** {gap}\n\n"
                              "*What to do:* Review this part of your setup yourself.", rendered.stdout)

    # Why: #274, #1502
    def test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file(self):
        home = agent_home(self.root)
        rules = [None, 7, "Bash", "Read(example.txt)", "mcp__github__get_*",
                 "mcp__plugin_my-plugin_database-tools__*", "WebFetch", "Read", "Bash", {}, "  ", "Bash(private-marker"]
        first = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}), "first.json")
        second = self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": [False]}}), "second.json")
        args = ("--agent", "claude", "--config", str(first), "--config", str(second), "--format")
        data = run_home(home, *args, "json")
        markdown = run_home(home, *args, "markdown")
        for run in (data, markdown):
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            self.assertNotIn("private-marker", run.stdout)
        report = json.loads(data.stdout)
        text = "must be written as text."
        self.assertEqual(report["inspection_gaps"], [
            f"settings-1: Rule 1 in permissions.allow {text}",
            f"settings-1: Rule 2 in permissions.allow {text}",
            "settings-1: Rule 4 in permissions.allow was not checked (Read).",
            "settings-1: Rule 8 in permissions.allow was not checked (Read).",
            f"settings-1: Rule 10 in permissions.allow {text}",
            "settings-1: Rule 11 in permissions.allow cannot be blank.",
            "settings-1: Rule 12 in permissions.allow must use Tool or Tool(specifier).",
            "settings-1: permissions.allow contains rules for tools outside reader coverage; they were not evaluated.",
            f"settings-2: Rule 1 in permissions.allow {text}",
        ])
        self.assertCountEqual([r["entry"] for r in report["risks"]],
                              ["settings-1:permissions.allow.3", "settings-1:permissions.allow.6",
                               "settings-1:permissions.allow.7", "settings-1:permissions.allow.9"])
        ordered = [f"Rules 1, 2 and 10 {text}", "Rule 11 cannot be blank.", "Rule 12 must use Tool or Tool(specifier)."]
        offsets = [markdown.stdout.index(line) for line in ordered]
        self.assertEqual(offsets, sorted(offsets))
        self.assertIn(f"Rule 1 {text}", markdown.stdout)
        self.assertEqual(markdown.stdout.count("replace each listed rule with a string in the form"), 2)

    # Why: #1380
    def test_an_unrecognized_mcp_ask_rule_is_listed_by_number_under_not_checked(self):
        home = agent_home(self.root)
        path = self.config('{"permissions":{"ask":["mcp__github__create_pull_request"]}}')
        args = ("--agent", "claude", "--config", str(path))
        markdown = run_home(home, *args)
        data = run_home(home, *args, "--format", "json")
        for run in (markdown, data):
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertEqual(run.stderr, closing_line(run.stdout))
            self.assertNotIn("mcp__github__create_pull_request", run.stdout)
        self.assertEqual(json.loads(data.stdout)["inspection_gaps"],
                         ["settings-1: Rule 1 in permissions.ask was not checked."])
        self.assertIn("Rule 1 in permissions.ask was not checked.", section(markdown.stdout, "Claude Code not checked"))

    # Why: #163
    def test_unrecognized_ask_rules_are_named_by_number_without_a_finding(self):
        entries, gaps = self.read({"permissions": {"defaultMode": "default", "ask": ["Bash(git status)"]}})
        self.assertFalse(any(any(entry["facts"].values()) for entry in entries))
        self.assertEqual(gaps, ["settings-1: Rule 1 in permissions.ask was not checked."])

    # Why: #1057, #1266
    def test_destructive_git_rules_get_a_command_spelling_caveat_in_three_formats(self):
        home = agent_home(self.root)
        for kind, rules, example in (
            ("ask", ["Bash(git reset --hard*)", "Bash(git clean*)"], "reset --hard"),
            ("deny", ["Bash(git clean*)", "Bash(git reset --hard*)"], "clean"),
            ("ask", ["Bash(git reset --hard *)"], "reset --hard"),
            ("deny", ["Bash(git  reset   --hard)"], "reset --hard"),
            ("deny", ["Bash(git clean:*)"], "clean"),
            ("deny", ["Bash(git clean)"], "clean"),
            ("deny", ["Bash(git checkout -- private-path)"], "checkout --"),
            ("ask", ["Bash(git restore private-path)"], "restore"),
            ("deny", ["Bash(git sparse-checkout *)"], "sparse-checkout"),
        ):
            path = self.config(json.dumps({"permissions": {kind: rules}}), "settings.json")
            intro = (f"Rule 1 in permissions.{kind} was not checked." if len(rules) == 1 else
                     f"Rules 1 and 2 in permissions.{kind} were not checked.")
            alternative = (f"`git {example}` written another way, such as `git -C <folder> {example}`, "
                           "or run from a script or a git alias, won't match it.")
            caveat = "Bash rules match the command as written"
            expected = f"{intro} {caveat}, so a {alternative}"
            for format_name in ("markdown", "json", "sarif"):
                with self.subTest(kind=kind, rules=rules, format=format_name):
                    run = run_home(home, "--agent", "claude", "--config", str(path), "--format", format_name)
                    self.assertEqual(run.returncode, 2, run.stderr)
                    for rule in rules:
                        self.assertNotIn(rule, run.stdout)
                    self.assertNotIn("private-path", run.stdout)
                    if format_name == "markdown":
                        self.assertIn(f"{intro} A {alternative}", section(run.stdout, "Claude Code not checked"))
                        self.assertIn(f"{caveat}.", section(run.stdout, "What to change"))
                        self.assertEqual(run.stdout.count(caveat), 1)
                    elif format_name == "json":
                        self.assertEqual(json.loads(run.stdout)["inspection_gaps"], [f"settings-1: {expected}"])
                    else:
                        invocation, = json.loads(run.stdout)["runs"][0]["invocations"]
                        notifications = invocation["toolExecutionNotifications"]
                        notice, = [note for note in notifications if note["level"] == "warning"]
                        self.assertEqual(notice["message"]["text"], f"settings-1: {expected}")
                        note, = [note for note in notifications if note["level"] == "note"]
                        self.assertEqual(note["message"]["text"],
                                         "settings-1: This file omits `permissions.defaultMode`. "
                                         "This scan cannot establish your session’s starting mode from the selected file. "
                                         "The built-in mode depends on the version and how you start Claude Code.")

    # Why: #1057
    def test_only_unrecognized_git_ask_rules_get_a_gap_and_unrelated_rules_get_no_spelling_caveat(self):
        _, gaps = self.read({"permissions": {"ask": ["Bash(git *)"]}})
        self.assertEqual(gaps, [])
        for rule in ("Bash(git)", "Bash(git restore-mtime *)", "Bash(git checkout --ours *)"):
            with self.subTest(rule=rule):
                _, gaps = self.read({"permissions": {"ask": [rule]}})
                self.assertEqual(gaps, ["settings-1: Rule 1 in permissions.ask was not checked."])

    # Why: #1343
    def test_recognized_ask_rules_allow_a_clean_exit_in_both_scan_modes(self):
        home = agent_home(self.root)
        directory = home / ".claude"
        directory.mkdir(exist_ok=True)
        path = directory / "settings.json"
        path.write_text(json.dumps({"permissions": {
            "defaultMode": "default", "ask": ["Bash(rm *)", "Bash(git push *)"],
        }}), encoding="utf-8")
        for args in ([], ["--config", str(path)]):
            with self.subTest(args=args):
                run = run_home(home, "--agent", "claude", "--format", "json", *args, cwd=self.root)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(json.loads(run.stdout)["inspection_gaps"], [])

    # Why: #1343, #1380
    def test_only_unrecognized_ask_and_deny_rules_get_gaps_by_number(self):
        for kind in ("ask", "deny"):
            with self.subTest(kind=kind):
                entries, gaps = self.read({"permissions": {"defaultMode": "default", kind: [
                    "Bash(git *)", "mcp__fixture__query", "Bash(seed-private-rule)", "Edit",
                    "Monitor",
                    *(["Read(**/.env)", "Edit(./src/**)"] if kind == "deny" else ["Agent"]),
                ]}})
                self.assertEqual(gaps, [
                    f"settings-1: Rules 2 and 3 in permissions.{kind} were not checked.",
                ])
                self.assertNotIn("seed-private-rule", json.dumps([entries, gaps]))

    def paired_reports(self, user, shared, status=0, snapshots=False, local=False):
        home = self.root / "home"
        project = self.root / "project"
        args = ["--agent", "claude"]
        for root, settings in ((home, user), (project, shared)):
            path = root / ".claude/settings.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(settings))
            if snapshots:
                args.extend(("--config", str(path)))
        if local:
            (project / ".claude/settings.local.json").write_text("{}")
        data, markdown = (run_home(home, *args, "--format", fmt, cwd=project) for fmt in ("json", "markdown"))
        self.assertEqual((data.returncode, markdown.returncode), (status, status), data.stderr)
        return json.loads(data.stdout), markdown.stdout

    # Why: #1795, #280
    def test_project_plan_scopes_user_bypass_until_the_project_mode_is_removed(self):
        user = {"permissions": {"defaultMode": "bypassPermissions"}}
        plan = {"permissions": {"defaultMode": "plan"}}
        note = "Among files checked, this project supplies `plan` for terminal startup."
        scope = "VS Code or other projects"
        data, md = self.paired_reports(user, plan)
        modes = [(entry["source"], entry["observations"]) for entry in data["catalog"]
                 if entry["name"] == "permissions.defaultMode"]
        self.assertEqual(modes, [("settings-1", ["bypassPermissions"]), ("settings-2", ["plan"])])
        self.assertEqual(data["inspection_gaps"], [])
        project_mode, = [e for e in data["catalog"] if e["id"] == "settings-2:permissions.defaultMode"]
        self.assertEqual(project_mode["state_note"], note)
        self.assertNotIn("defaultMode", data["grouped_changes"]["paste"]["settings"]["permissions"])
        self.assertIn("Permission mode: `plan`", section(md, "Claude Code setup"))
        self.assertNotIn(note, section(md, "Claude Code setup"))
        opening = section(md, "What Claude can do without asking you")
        self.assertIn("Among files checked, `.claude/settings.json` selects Plan for terminal startup", opening)
        self.assertIn(scope, opening)
        self.assertIn(scope, section(md, "What to change"))
        self.assertEqual({r["rule"] for r in data["risks"]},
                         {"commands_without_prompts", "global_instructions_writable", "unsandboxed_reads"})
        for risk in data["risks"]:
            self.assertIn(scope, risk["explanation"])
        broad = {"permissions": {**user["permissions"], "allow": ["Bash"]}}
        approvals, _ = self.paired_reports(broad, plan)
        self.assertIn("saved_approval", [r["rule"] for r in approvals["risks"]])
        invalid, md = self.paired_reports(user, {**plan, "sandbox": {"network": {"httpProxyPort": None}}}, 2)
        self.assertIn("Claude Code may not load this settings file", str(invalid["inspection_gaps"]))
        self.assertNotIn(note, md)
        self.assertNotIn(scope, md)
        for mode in ("default", "manual"):
            changed, md = self.paired_reports({"permissions": {"defaultMode": mode}}, plan)
            self.assertIn(note, md)
            self.assertFalse(changed["risks"])
        for shared, snapshots in (({}, False), (plan, True)):
            data, md = self.paired_reports(user, shared, snapshots=snapshots)
            self.assertIn("commands_without_prompts", [r["rule"] for r in data["risks"]])
            self.assertNotIn(note, md)
            self.assertNotIn(scope, md)
        _, md = self.paired_reports(user, plan, 2, local=True)
        self.assertIn("settings.local.json", md)

    # Why: #1795
    def test_project_manual_names_the_terminal_source_and_limits_user_bypass(self):
        from stay_safe.report import plain_markdown

        home = agent_home(self.root, codex='sandbox_mode="workspace-write"\n')
        user = home / "custom"
        user.mkdir()
        (user / "settings.json").write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)
        shared.write_text('{"permissions":{"defaultMode":"manual"}}')
        scope = "VS Code or other projects"
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(fmt=fmt):
                run = run_home(home, "--format", fmt, cwd=project, CLAUDE_CONFIG_DIR=str(user))
                self.assertEqual(run.returncode, 2, run.stderr)
                if fmt == "markdown":
                    for text in (run.stdout, plain_markdown(run.stdout)):
                        self.assertIn(f"Claude can skip prompts in {scope}.", text.splitlines()[1])
                        self.assertEqual(text.count("for terminal startup"), 1)
                        self.assertIn(".claude/settings.json selects Manual for terminal startup", text.replace("`", ""))
                        self.assertIn("Permission mode: manual", text.replace("`", ""))
                        self.assertIn(f"To stop requesting bypass in {scope}", text)
                        self.assertNotIn("Claude can skip permission prompts.", text)
                elif fmt == "json":
                    data = json.loads(run.stdout)["reports"][1]
                    entry, = [e for e in data["catalog"] if e["id"] == "settings-2:permissions.defaultMode"]
                    self.assertEqual(entry["observations"], ["manual"])
                    self.assertIn("this project supplies `manual` for terminal startup", entry.get("state_note", ""))
                    risk, = [r for r in data["risks"] if r["rule"] == "commands_without_prompts"]
                    self.assertIn(scope, risk["explanation"])
                else:
                    results = json.loads(run.stdout)["runs"][1]["results"]
                    result, = [r for r in results if r["ruleId"] == "commands_without_prompts"]
                    self.assertIn(scope, result["message"]["text"])

    # Why: #1795, #1790, #1788
    def test_project_startup_scopes_user_bypass_in_the_summary_findings_and_edit(self):
        from stay_safe.report import plain_markdown

        home = agent_home(self.root, codex='sandbox_mode="workspace-write"\n')
        user = home / "custom"
        user.mkdir()
        (user / "settings.json").write_text('{"permissions":{"defaultMode":"bypassPermissions"}}')
        project = self.root / "project"
        shared = project / ".claude/settings.json"
        shared.parent.mkdir(parents=True)

        def scan(fmt):
            run = run_home(home, "--format", fmt, cwd=project, CLAUDE_CONFIG_DIR=str(user))
            self.assertEqual(run.returncode, 2, run.stderr)
            return run.stdout

        scope = "VS Code or other projects"
        for mode, label in (("plan", "Plan"), ("default", "Default"), ("acceptEdits", "Accept Edits"),
                            ("dontAsk", "Don't Ask")):
            with self.subTest(mode=mode):
                shared.write_text(json.dumps({"permissions": {"defaultMode": mode}}))
                md = scan("markdown")
                for text in (md, plain_markdown(md)):
                    self.assertIn(f"Claude can skip prompts in {scope}.", text.splitlines()[1])
                    self.assertIn(f".claude/settings.json selects {label} for terminal startup", text.replace("`", ""))
                    self.assertEqual(text.count("for terminal startup"), 1)
                    self.assertIn(f"To stop requesting bypass in {scope}", text)
                    self.assertNotIn("Claude can skip permission prompts.", text)
                data = json.loads(scan("json"))["reports"][1]
                user_mode, project_mode = [e for e in data["catalog"] if e["name"] == "permissions.defaultMode"]
                self.assertEqual(user_mode["observations"], ["bypassPermissions"])
                self.assertEqual(project_mode["observations"], [mode])
                self.assertIn(f"this project supplies `{mode}` for terminal startup", project_mode["state_note"])
                self.assertNotIn(project_mode["state_note"], md)
                self.assertIn(f"Permission mode: `{mode}`", section(md, "Claude Code setup"))
                results = json.loads(scan("sarif"))["runs"][1]["results"]
                for rule in ("commands_without_prompts", "unsandboxed_reads", "global_instructions_writable"):
                    risk, = [r for r in data["risks"] if r["rule"] == rule]
                    self.assertIn(scope, risk["explanation"])
                    result, = [r for r in results if r["ruleId"] == rule]
                    self.assertIn(scope, result["message"]["text"])
        shared.write_text('{"permissions":{}}')
        restored = scan("markdown")
        self.assertIn("Claude can skip permission prompts.", restored.splitlines()[1])
        self.assertNotIn(scope, restored)

    # Why: #290
    def test_discovery_marks_the_project_sandbox_switch_over_the_user_switch(self):
        user = {"permissions": {"defaultMode": "default"},
                "sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False}}
        shared = {"sandbox": {"enabled": False}}
        note = "This file supplies `sandbox.enabled` among files checked."
        data, md = self.paired_reports(user, shared)
        switches = [(e["source"], e["observations"], e.get("state_note")) for e in data["catalog"]
                    if e["name"] == "sandbox.enabled"]
        self.assertEqual(switches, [("settings-1", ["true"], None), ("settings-2", ["false"], note)])
        self.assertIn("Sandbox: on", md)
        self.assertIn(note, md.split("Sandbox: off")[1])
        self.assertFalse(data["risks"])
        data, md = self.paired_reports(user, {})
        self.assertIn("Sandbox: on", md)
        self.assertNotIn("Sandbox: off", md)
        self.assertIn("sandbox_fallback", [r["rule"] for r in data["risks"]])
        invalid, md = self.paired_reports(user, {**shared, "sandbox": {**shared["sandbox"], "network": {"httpProxyPort": None}}}, 2)
        self.assertIn("Claude Code may not load this settings file", str(invalid["inspection_gaps"]))
        self.assertNotIn(note, md)
        _, md = self.paired_reports(user, shared, snapshots=True)
        self.assertNotIn(note, md)
        _, md = self.paired_reports(user, shared, 2, local=True)
        self.assertIn("settings.local.json", md)

    # Why: #285
    def test_project_auto_gap_points_to_the_project_key_even_without_a_read_finding(self):
        shared = {"permissions": {"defaultMode": "auto"}}
        edit = "Remove `permissions.defaultMode` from `.claude/settings.json`"
        data, md = self.paired_reports({}, shared, 2)
        self.assertNotIn(edit, str(data["inspection_gaps"]))
        self.assertNotIn(edit, md)
        for mode in ("plan", "manual", "default"):
            user = {"permissions": {"defaultMode": mode}}
            data, md = self.paired_reports(user, shared, 2)
            gap, = data["inspection_gaps"]
            self.assertIn(edit, gap)
            self.assertIn(edit, section(md, "Claude Code not checked"))
            self.assertNotIn("If this is your user settings file", md)
            self.assertIn("unsandboxed_reads", [r["rule"] for r in data["risks"]])
            data, md = self.paired_reports(user, {})
            self.assertFalse(data["inspection_gaps"])
            self.assertIn(f"Permission mode: `{mode}`", md)
            self.assertNotIn(edit, md)
        data, md = self.paired_reports(user, shared, 2, snapshots=True)
        self.assertNotIn(edit, md)
        data, md = self.paired_reports(user, {**shared, "sandbox": {"enabled": None}}, 2)
        self.assertEqual(len(data["inspection_gaps"]), 2)
        self.assertIn("sandbox.enabled", " ".join(data["inspection_gaps"]))
        self.assertIn(edit, md)
        user["permissions"]["deny"] = ["Bash"]
        data, md = self.paired_reports(user, shared, 2)
        self.assertNotIn("unsandboxed_reads", [r["rule"] for r in data["risks"]])
        self.assertIn(edit, md)

    # Why: #285
    def test_project_auto_edit_preserves_sandbox_approval_guidance(self):
        shared = {"permissions": {"defaultMode": "auto"}}
        for extra, warning in (({}, "v2.1.324"), ({"autoAllowBashIfSandboxed": None}, "invalid boolean"),
                               ({"autoAllowBashIfSandboxed": True}, "eligible sandboxed Bash commands can still run without a prompt")):
            user = {"permissions": {"defaultMode": "plan"}, "sandbox": {"enabled": True, **extra}}
            data, md = self.paired_reports(user, shared, 2)
            for text in (" ".join(data["inspection_gaps"]), section(md, "Claude Code not checked")):
                self.assertIn(warning, text)
                self.assertNotIn("switching to default", text)
                self.assertNotIn("before relying on a prompt for sandboxed Bash commands", text)
