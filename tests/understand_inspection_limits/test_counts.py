import io
import json
import os
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.report import inspect, markdown, render
from tests.support import ConfigCase, ReportRuns, gap_items

ISSUE_FILE = """approval_policy = "on-request"
sandbox_mode = "read-only"
shell_environment_policy = { inherit = "none" }

[features]
private_feature = true

[plugins."a@b"]
enabled = true

[tui]
theme = "dark"
"""
BASE = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
WINDOWS_READ_LIMIT = '[permissions.x.filesystem]\n":root" = "deny"\n[windows]\nsandbox = "elevated"\n'
UNKNOWN_SETTINGS = "config-1: Configuration contains fields outside reader coverage; their values were withheld."
UNKNOWN_WINDOWS = "config-1: windows contains fields outside reader coverage; their values were withheld."
NOT_CHECKED = [
    ("projects", BASE + '[projects."/tmp/p"]\ntrust_level = "trusted"\n', 2, 1, 0),
    ("profile selecting profiles", BASE + 'profile = "a"\n[profiles.a]\nmodel = "x"\n', 2, 2, 0),
    ("invalid profile beside profiles", BASE + 'profile = 3\n[profiles.a]\nsandbox_mode = "danger-full-access"\n', 2, 2, 0),
    ("invalid profile alone", BASE + "profile = 3\n", 2, 1, 0),
    ("profiles alone", BASE + '[profiles.a]\nmodel = "x"\n', 2, 1, 0),
    ("default_permissions with sandbox_mode", BASE + 'default_permissions = "x"\n[permissions.x]\na = 1\n', 1, 3, 0),
    ("permissions alone", BASE + "[permissions.x]\na = 1\n", 2, 1, 0),
    ("windows with a read limit", BASE + WINDOWS_READ_LIMIT, 2, 2, 0),
    ("approval_policy", 'approval_policy = "untrusted"\nsandbox_mode = "read-only"\n', 1, 1, 0),
    ("sandbox_mode", 'approval_policy = "on-request"\nsandbox_mode = "bogus"\n', 1, 1, 0),
    ("sandbox_workspace_write", BASE + "[sandbox_workspace_write]\nextra = 1\n", 2, 1, 0),
    ("shell_environment_policy", BASE + 'shell_environment_policy = { inherit = "none", set = { A = "b" } }\n',
     2, 1, 0),
    ("mcp_servers", BASE + '[mcp_servers.demo]\ncommand = "demo"\nenv = { A = "b" }\n', 2, 1, 0),
    ("model_providers", BASE + '[model_providers.demo]\nauth = { command = "demo" }\n', 2, 1, 0),
    ("otel with headers_helper", BASE + '[otel]\nheaders_helper = ["x"]\n', 2, 1, 0),
    ("otel without headers_helper", BASE + '[otel]\nenvironment = "dev"\n', 2, 0, 1),
    ("notify", BASE + "notify = []\n", 2, 1, 0),
    ("hooks", BASE + '[[hooks.SessionStart]]\n[[hooks.SessionStart.hooks]]\ntype = "command"\ncommand = "demo"\n', 2, 1, 0),
    ("apps", BASE + '[apps.demo]\nlinks = { a = "b" }\n', 2, 1, 0),
    ("web_search", BASE + 'web_search = "bogus"\n', 2, 1, 0),
    ("marketplaces", BASE + "[marketplaces.demo]\na = 1\n", 2, 1, 0),
    ("desktop", BASE + "[desktop]\na = 1\n", 2, 1, 0),
]
PRIVATE_NAME = "sk-private-secret"
PRIVATE_VALUE = "private value"


def counts(source, total, interpreted, not_checked, not_recognized):
    noun = "setting" if total == 1 else "settings"
    return (f"`{source}` has {total} top-level {noun}: stay-safe interpreted {interpreted}, "
            f"lists {not_checked} under Not checked and doesn't recognize {not_recognized}.")


def introduction(text):
    return text.split("\n\n## ", 1)[0]


class TopLevelCountTests(ConfigCase, ReportRuns):
    def scan(self, *texts):
        paths = [self.config(text, f"config-{index}.toml") for index, text in enumerate(texts, 1)]
        report = inspect(paths)
        return report, markdown(report)

    # Why: #313
    def test_counts_add_up_to_the_top_level_settings_in_the_file(self):
        report, text = self.scan(ISSUE_FILE)
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["legacy_sandbox_credential_reads"])
        self.assertEqual(sorted(report["inspection_gaps"]), [
            "config-1: Unchecked section plugins; its settings were not evaluated.",
            "config-1: features contains fields outside reader coverage; their values were withheld.",
        ])
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 4, "not_checked": 2, "not_recognized": 0}})
        self.assertIn(counts("config-1", 6, 4, 2, 0), introduction(text).split("\n\n"))

    # Why: #313
    def test_one_more_supported_setting_raises_only_the_interpreted_count(self):
        report, text = self.scan('model = "gpt-5"\n' + ISSUE_FILE)
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 5, "not_checked": 2, "not_recognized": 0}})
        self.assertIn(counts("config-1", 7, 5, 2, 0), introduction(text).split("\n\n"))

    # Why: #313
    def test_one_unknown_table_raises_only_the_not_recognized_count(self):
        report, text = self.scan(ISSUE_FILE + "\n[mystery]\nvalue = 1\n")
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 4, "not_checked": 2, "not_recognized": 1}})
        self.assertIn(counts("config-1", 7, 4, 2, 1), introduction(text).split("\n\n"))

    # Why: #313
    def test_an_empty_file_reports_zero_counts_without_claiming_full_coverage(self):
        report, text = self.scan("")
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 0, "not_checked": 0, "not_recognized": 0}})
        self.assertEqual(report["file_inspection"], "incomplete")
        intro = introduction(text)
        self.assertIn(counts("config-1", 0, 0, 0, 0), intro.split("\n\n"))
        for claim in ("all ", "every", "complete", "full", "whole", "entire"):
            self.assertNotIn(claim, intro.lower())

    # Why: #915
    def test_selected_hooks_without_programs_show_one_file_read_with_matching_counts(self):
        for data in ({}, *({"description": word} for word in ("NaN", "Infinity", "-Infinity"))):
            path = self.config(json.dumps(data), "hooks.json")
            for fmt in ("json", "markdown", "plain"):
                with self.subTest(data=data, fmt=fmt):
                    out, err = io.StringIO(), io.StringIO()
                    args = ["--config", str(path)] if fmt != "plain" else ["--full", "--config", str(path)]
                    if fmt != "plain":
                        args.extend(["--format", fmt])
                    with patch("sys.stdout", out), patch("sys.stderr", err), \
                            patch.object(out, "isatty", return_value=fmt == "plain"):
                        self.assertEqual(main(args), 0)
                    if fmt == "json":
                        report = json.loads(out.getvalue())
                        self.assertEqual(report["inspection_gaps"], [])
                        self.assertEqual(report["top_level_settings"], {"config-1": {
                            "interpreted": len(data), "not_checked": 0, "not_recognized": 0}})
                    else:
                        intro = introduction(out.getvalue()).replace("`", "")
                        self.assertIn("stay-safe read one file: your Codex settings (config-1).", intro)
                        self.assertIn(counts("config-1", len(data), len(data), 0, 0).replace("`", ""), intro)
                    self.assertEqual(err.getvalue(), "Use --save to save a formatted HTML report.\n"
                                     if fmt == "plain" else "")

    # Why: #313, #858
    def test_home_hooks_counts_include_empty_objects_and_exclude_failed_reads(self):
        home = self.root / ".codex"
        home.mkdir()
        (home / "config.toml").write_text(BASE + 'shell_environment_policy.inherit="none"\n')
        env = {"HOME": str(self.root), "CODEX_HOME": str(home)}
        path = home / "hooks.json"
        for content, status, expected in (("{}", 0, (0, 0)), ('{"description":"a"}', 0, (1, 0)),
                                          ('{"hooks":{}}', 2, (0, 1)), ('{"hooks":{"Stop":[]}}', 2, (0, 1)),
                                          (None, 2, None)):
            if content is None:
                path.unlink()
                path.symlink_to(self.config("{}", "target.json"))
            else:
                path.write_text(content)
            for fmt in ("json", "markdown", "plain"):
                with self.subTest(content=content, fmt=fmt):
                    out = io.StringIO()
                    with patch.dict(os.environ, env, clear=True), patch("sys.stdout", out), \
                            patch("sys.stderr", io.StringIO()), patch.object(out, "isatty", return_value=fmt == "plain"):
                        self.assertEqual(main(["--full"] if fmt == "plain" else ["--format", fmt]), status)
                    if fmt == "json":
                        report = json.loads(out.getvalue())
                        settings = {"config-1": {"interpreted": 3, "not_checked": 0, "not_recognized": 0}}
                        if expected is not None:
                            settings["config-2"] = {"interpreted": expected[0], "not_checked": expected[1],
                                                    "not_recognized": 0}
                        self.assertEqual(report["top_level_settings"], settings)
                        self.assertEqual(report["ruled_out"], [])
                    else:
                        intro = introduction(out.getvalue()).replace("`", "")
                        self.assertIn(counts("$CODEX_HOME/config.toml", 3, 3, 0, 0).replace("`", ""), intro)
                        if expected is None:
                            self.assertIn("stay-safe read one file: your Codex settings ($CODEX_HOME/config.toml)", intro)
                            self.assertNotIn("$CODEX_HOME/hooks.json has", intro)
                        else:
                            self.assertIn("stay-safe read two files: your Codex settings ($CODEX_HOME/config.toml "
                                          "and $CODEX_HOME/hooks.json)", intro)
                            self.assertIn(counts("$CODEX_HOME/hooks.json", sum(expected), *expected, 0).replace("`", ""),
                                          intro)

    # Why: #313
    def test_each_selected_file_gets_its_own_counts(self):
        report, text = self.scan(ISSUE_FILE, 'model = "gpt-5"\n\n[mystery]\nvalue = 1\n')
        self.assertEqual(report["top_level_settings"], {
            "config-1": {"interpreted": 4, "not_checked": 2, "not_recognized": 0},
            "config-2": {"interpreted": 1, "not_checked": 0, "not_recognized": 1},
        })
        paragraphs = introduction(text).split("\n\n")
        self.assertIn(counts("config-1", 6, 4, 2, 0), paragraphs)
        self.assertIn(counts("config-2", 2, 1, 0, 1), paragraphs)

    # Why: #1410
    def test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap(self):
        workspace = self.config('default_permissions = ":workspace"\n[permissions.other]\nextends = ":read-only"\n',
                                "workspace.toml")
        unresolved = self.config('default_permissions = "missing"\n', "unresolved.toml")
        args = ("--config", str(workspace), "--config", str(unresolved))
        for fmt in ("markdown", "plain", "json"):
            with self.subTest(format=fmt):
                out = io.StringIO()
                with patch("sys.stdout", out), patch("sys.stderr", io.StringIO()), \
                        patch.object(out, "isatty", return_value=fmt == "plain"):
                    self.assertEqual(main([*args, *(["--full"] if fmt == "plain" else ["--format", fmt])]), 2)
                output = out.getvalue()
                if fmt == "json":
                    report = json.loads(output)
                    self.assertCountEqual(
                        [(risk["rule"], risk["entry"]) for risk in report["risks"]
                         if risk["entry"].endswith(":default_permissions")],
                        [("workspace_write_without_prompts", "config-1:default_permissions"),
                         ("profile_credential_reads", "config-1:default_permissions")],
                    )
                    self.assertTrue(any(gap.startswith("config-1: Filesystem rules beyond")
                                        for gap in report["inspection_gaps"]))
                    self.assertTrue(any(gap.startswith("config-2: Named permission profiles")
                                        for gap in report["inspection_gaps"]))
                    self.assertEqual(report["top_level_settings"], {
                        "config-1": {"interpreted": 1, "not_checked": 1, "not_recognized": 0},
                        "config-2": {"interpreted": 0, "not_checked": 1, "not_recognized": 0},
                    })
                else:
                    self.assertIn("Not checked: your permission profiles.", output)
                    self.assertIn("Filesystem rules beyond ~/.ssh and ~/.aws", output)
                    self.assertIn("Stay-safe doesn't check permission profiles or what commands they allow.", output)
                    intro = introduction(output) if fmt == "markdown" else output
                    for expected in (counts("config-1", 2, 1, 1, 0), counts("config-2", 1, 0, 1, 0)):
                        self.assertIn(expected if fmt == "markdown" else expected.replace("`", ""), intro)

    # Why: #1410
    def test_an_environment_inheritance_finding_counts_its_partially_checked_policy_as_interpreted(self):
        report, text = self.scan(BASE + 'shell_environment_policy = { set = { A = "b" } }\n')
        self.assert_finding(report, "environment_inheritance", "config-1:shell_environment_policy")
        self.assertTrue(any("shell_environment_policy" in gap for gap in report["inspection_gaps"]))
        self.assertIn(counts("config-1", 3, 3, 0, 0), introduction(text).split("\n\n"))

    # Why: #313
    def test_a_table_codex_cannot_load_counts_as_interpreted_when_no_not_checked_item_names_it(self):
        server = '\n[mcp_servers.demo]\ncommand = "demo-command"\nhttp_headers = { Accept = "application/json" }\n'
        report, text = self.scan(ISSUE_FILE + server)
        self.assertIn("## Problems in your config file (1)", text)
        self.assertFalse(any("mcp_servers" in item for item in gap_items(text)))
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 5, "not_checked": 2, "not_recognized": 0}})
        self.assertIn(counts("config-1", 7, 5, 2, 0), introduction(text).split("\n\n"))

    # Why: #313
    def test_each_setting_a_not_checked_item_names_counts_as_not_checked(self):
        self.assertEqual(self.scan(BASE)[0]["top_level_settings"],
                         {"config-1": {"interpreted": 2, "not_checked": 0, "not_recognized": 0}})
        for case, text, interpreted, not_checked, not_recognized in NOT_CHECKED:
            with self.subTest(case=case):
                self.assertEqual(self.scan(text)[0]["top_level_settings"], {"config-1": {
                    "interpreted": interpreted, "not_checked": not_checked, "not_recognized": not_recognized}})

    # Why: #313
    def test_markdown_plain_and_json_show_the_same_counts(self):
        path = self.config(ISSUE_FILE)
        args = ("--agent", "codex", "--config", str(path), "--format")
        runs = {name: self.run_cli(*args, name) for name in ("markdown", "json")}
        for name, run in runs.items():
            with self.subTest(format=name):
                self.assertEqual(run.returncode, 2)
        expected = counts("config-1", 6, 4, 2, 0)
        self.assertIn(expected, introduction(runs["markdown"].stdout).split("\n\n"))
        self.assertIn(expected.replace("`", ""), render(inspect([path]), "plain").splitlines())
        found = json.loads(runs["json"].stdout)["top_level_settings"]
        self.assertEqual(found, {"config-1": {"interpreted": 4, "not_checked": 2, "not_recognized": 0}})
        self.assertTrue(all(type(value) is int for value in found["config-1"].values()))

    # Why: #313
    def test_counting_an_unknown_setting_withholds_its_name_and_value(self):
        report, _ = self.scan(f'{PRIVATE_NAME} = "{PRIVATE_VALUE}"\n' + ISSUE_FILE)
        self.assertEqual(report["top_level_settings"],
                         {"config-1": {"interpreted": 4, "not_checked": 2, "not_recognized": 1}})
        expected = counts("config-1", 7, 4, 2, 1)
        for name in ("markdown", "plain", "json"):
            with self.subTest(format=name):
                output = render(report, name)
                self.assertNotIn(PRIVATE_NAME, output)
                self.assertNotIn(PRIVATE_VALUE, output)
                if name != "json":
                    self.assertIn(expected.replace("`", "") if name == "plain" else expected, output)

    # Why: #313
    def test_windows_counts_as_not_checked_only_when_the_windows_read_limit_item_names_it(self):
        cases = [("elevated with a read limit", WINDOWS_READ_LIMIT, (2, 2, 0), False, False),
                 ("elevated with another windows field", WINDOWS_READ_LIMIT + "allow_mxc = false\n",
                  (2, 2, 0), False, True),
                 ("unelevated", WINDOWS_READ_LIMIT.replace('"elevated"', '"unelevated"'), (2, 1, 1), True, False),
                 ("elevated without a read limit", WINDOWS_READ_LIMIT.replace('"deny"', '"read"'), (2, 1, 1),
                  True, False)]
        for case, extra, (interpreted, not_checked, not_recognized), unknown, windows_fields in cases:
            with self.subTest(case=case):
                report, text = self.scan(BASE + extra)
                self.assertEqual(report["top_level_settings"], {"config-1": {
                    "interpreted": interpreted, "not_checked": not_checked, "not_recognized": not_recognized}})
                self.assertIn(counts("config-1", 4, interpreted, not_checked, not_recognized),
                              introduction(text).split("\n\n"))
                self.assertEqual(UNKNOWN_SETTINGS in report["inspection_gaps"], unknown)
                self.assertEqual(UNKNOWN_WINDOWS in report["inspection_gaps"], windows_fields)
