import json

from stay_safe.report import inspect, render
from tests.report_support import ReportLayoutCase
from tests.support import ROOT, agent_home, run_checkout, run_home, section


class LoadErrorTests(ReportLayoutCase):
    # Why: #1252
    def test_load_errors_share_one_lead_and_count_only_as_config_problems(self):
        run = self.run_cli('''approval_policy = "on-request"
sandbox_mode = "read-only"
approvals_reviewer = "invalid"
shell_environment_policy.inherit = "none"

[sandbox_workspace_write]
exclude_slash_tmp = "invalid"
exclude_tmpdir_env_var = "invalid"

[mcp_servers.local]
command = "fixture-program"
enabled = "false"
http_headers = {}
env_http_headers = {}
bearer_token_env_var = "FIXTURE"
oauth = {}
oauth_resource = ""
auth = ""
http_headers_helper = "fixture-helper"

[mcp_servers.web]
url = "https://example.invalid"
args = []
env = {}
env_vars = []
cwd = ""
bearer_token = "fixture-token"

[mcp_servers.bad_map]
command = "fixture-program"
env = []

[apps.calendar]
default_tools_enabled = "invalid"
default_tools_approval_mode = "invalid"
approvals_reviewer = "invalid"

[model_providers.custom]
aws = {}
requires_openai_auth = 1
supports_websockets = "invalid"

[model_providers.amazon-bedrock]
supports_websockets = true

[model_providers.other]
auth = {}
env_key = ""
''')
        self.assertEqual(run.returncode, 2)
        problems = section(run.stdout, "Problems in your config file")
        self.assertEqual(problems.count("**Codex can't load your config file.**"), 1)
        edits = (
            "remove the quotes and use `enabled = false`",
            *(f"remove `{field}`" for field in ("http_headers", "env_http_headers", "bearer_token_env_var",
                                                  "oauth", "oauth_resource", "auth", "http_headers_helper",
                                                  "args", "env", "env_vars", "cwd", "bearer_token", "aws",
                                                  "supports_websockets")),
            "Give each entry in `mcp_servers.bad_map.env` a quoted string value",
            *(f"Set `{field}`" for field in ("sandbox_workspace_write.exclude_slash_tmp",
                                               "sandbox_workspace_write.exclude_tmpdir_env_var",
                                               "apps.calendar.default_tools_enabled",
                                               "apps.calendar.default_tools_approval_mode",
                                               "model_providers.custom.requires_openai_auth",
                                               "model_providers.custom.supports_websockets")),
            'Set `approvals_reviewer = "user"`',
            'Set `apps.calendar.approvals_reviewer = "user"`',
            "remove either `auth` or `env_key`",
        )
        lines = [line for line in problems.splitlines() if line.startswith("- ")]
        self.assertEqual(len(lines), len(edits))
        for edit in edits:
            self.assertEqual(sum(edit.lower() in line.lower() for line in lines), 1, edit)
        self.assertRegex(run.stdout, rf"(?m)^{len(edits)} config problems, 0 findings, 1 thing not checked\.$")
        unchecked = section(run.stdout, "Not checked")
        self.assertIn("a model provider's sign-in command", unchecked)
        self.assertEqual(unchecked.count("**Not checked:"), 1)

    # Why: #1603
    def test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings(self):
        for reviewer in ("private-reviewer", "user"):
            rejected = reviewer != "user"
            path = self.config(f'approval_policy="never"\napprovals_reviewer="{reviewer}"\n'
                               'sandbox_mode="danger-full-access"\nnotify=["private-command"]\n', "work.config.toml")
            gap = ("config-1: Codex cannot load this configuration file because approvals_reviewer "
                   "is not user, auto_review or guardian_subagent.")
            rules = {"commands_without_prompts", "automatic_tools", "configured_program",
                     "unrestricted_filesystem", "environment_inheritance"}
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(reviewer=reviewer, fmt=fmt):
                    if fmt == "plain":
                        text = render(inspect([path]), fmt)
                    else:
                        run = run_checkout(ROOT, "--config=" + str(path), "--format", fmt,
                                           "--fail-on-findings", cwd=self.root)
                        self.assertEqual(run.returncode, 2 if rejected else 3)
                        text = run.stdout
                    self.assertNotIn("private-reviewer", text)
                    self.assertNotIn("private-command", text)
                    if fmt == "json":
                        report = json.loads(text)
                        self.assertEqual(report["inspection_gaps"], [gap] if rejected else [])
                        self.assertEqual({r["rule"] for r in report["risks"]}, set() if rejected else rules)
                        rows = {row["name"]: row["observations"] for row in report["catalog"]}
                        self.assertIn("danger-full-access", rows["sandbox_mode"])
                        self.assertIn("notify", rows)
                    elif fmt == "sarif":
                        result, = json.loads(text)["runs"]
                        notes = result["invocations"][0].get("toolExecutionNotifications", [])
                        self.assertEqual([n["message"]["text"] for n in notes], [gap] if rejected else [])
                        self.assertEqual({r["ruleId"] for r in result["results"]}, set() if rejected else rules)
                    else:
                        self.assertIn("Findings (0)" if rejected else "Findings (5)", text)
                        self.assertEqual("Your config turns off Codex’s sandbox." in text, not rejected)
                        self.assertEqual(text.count("Codex can't load your config file."), int(rejected))
                        self.assertEqual(text.replace("`", "").count('Set approvals_reviewer = "user"'), int(rejected))
                        setup = text.split("Your setup", 1)[1]
                        self.assertIn("danger-full-access", setup)
                        self.assertIn("command left out", setup)

    # Why: #1603
    def test_valid_sibling_still_triggers_exit_three_beside_a_rejected_file(self):
        bad = self.config('approvals_reviewer="invalid"\nsandbox_mode="danger-full-access"\n')
        good = self.config('approval_policy="on-request"\nsandbox_mode="read-only"\n'
                           'shell_environment_policy.inherit="none"\nnotify=["private-command"]\n', "local.toml")
        for paths in ((bad, good), (good, bad)):
            with self.subTest(first=paths[0].name):
                args = [arg for path in paths for arg in ("--config", str(path))]
                run = run_checkout(ROOT, *args, "--format", "json", "--fail-on-findings", cwd=self.root)
                self.assertEqual(run.returncode, 3)
                report = json.loads(run.stdout)
                source = f"config-{paths.index(good) + 1}"
                self.assertCountEqual([(risk["entry"], risk["rule"]) for risk in report["risks"]],
                                      [(source + ":notify", "configured_program"),
                                       (source + ":sandbox_mode", "legacy_sandbox_credential_reads")])
                self.assertIn(f"config-{paths.index(bad) + 1}: Codex cannot load", report["inspection_gaps"][0])

    # Why: #1603
    def test_discovered_file_error_leads_the_combined_report_before_independent_launches(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex="", claude='{"permissions":{"defaultMode":"default"}}')
        (home / "Makefile").write_text("run:\n\tcodex --yolo\n")
        for reviewer in ("invalid", "user"):
            with self.subTest(reviewer=reviewer):
                (home / ".codex/config.toml").write_text(f'approvals_reviewer="{reviewer}"\n'
                                                         'approval_policy="never"\nsandbox_mode="danger-full-access"\n')
                run = run_home(home, "--fail-on-findings")
                self.assertEqual(run.returncode, 3)
                opening, body = run.stdout.split("# Codex configuration diagnostic")
                codex = body.split("# Claude Code configuration diagnostic")[0]
                self.assertIn("--yolo", codex)
                if reviewer == "invalid":
                    self.assertIn("1 config problem, 1 finding. Codex can't load your config file.", opening)
                    self.assertLess(codex.index("Problems in your config file"), codex.index("What to change"))
                    self.assertNotIn("Your config turns off Codex’s sandbox.", run.stdout)
                else:
                    self.assertNotIn("config problem", run.stdout)
                    self.assertIn("Your config turns off Codex’s sandbox.", opening)

    # Why: #1603
    def test_rejected_inline_hook_does_not_hide_a_separate_hook_or_saved_approval(self):
        hooks = self.config('{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"codex --yolo"}]}]}}',
                            "hooks.json")
        rules = self.config('prefix_rule(pattern=["ls"], decision="allow")\n', "default.rules")
        for reviewer in ("invalid", "user"):
            with self.subTest(reviewer=reviewer):
                config = self.config(f'approvals_reviewer="{reviewer}"\nshell_environment_policy.inherit="none"\n'
                                     '[[hooks.SessionStart]]\nhooks=[{type="command",command="codex --yolo"}]\n')
                report = inspect([config, hooks], rules_path=rules)
                expected = [("saved_approval", "rules-1:prefix_rule.1")]
                for source in (["config-2"] if reviewer == "invalid" else ["config-1", "config-2"]):
                    expected.extend([("configured_program", source + ":hooks.SessionStart"),
                                     ("project_checks_off_launch", source + ":hooks.SessionStart:launch-1")])
                self.assertCountEqual([(r["rule"], r["entry"]) for r in report["risks"]], expected)

    # Why: #1603
    def test_sibling_advice_uses_the_base_sandbox_only_after_its_reviewer_is_fixed(self):
        sibling = self.config('approval_policy = "never"\n', "dev.config.toml")
        for reviewer in ("bogus", "user"):
            with self.subTest(reviewer=reviewer):
                base = self.config(f'approvals_reviewer = "{reviewer}"\nsandbox_mode = "read-only"\n')
                report = inspect([base, sibling])
                self.assertIn(("commands_without_prompts", "config-2:approval_policy"),
                              [(r["rule"], r["entry"]) for r in report["risks"]])
                findings = section(render(report), "Findings")
                if reviewer == "bogus":
                    self.assertIn('choose `approval_policy = "on-request"` with `sandbox_mode = "read-only"` '
                                  "(commands can't write files).", findings)
                    self.assertNotIn("`config-1`", findings)
                else:
                    self.assertIn('choose `approval_policy = "on-request"` without loosening the '
                                  '`sandbox_mode = "read-only"` in `config-1`.', findings)

    # Why: #1645
    def test_header_helper_list_requires_url_and_absolute_path_in_one_entry(self):
        url = 'url="https://private.invalid"\n'
        helper = 'http_headers_helper=' + json.dumps(str(self.root / "private-helper")) + '\n'
        names = 'http_headers_helper_env_vars=["PRIVATE_NAME"]\n'
        other = '[mcp_servers.other]\n' + url + helper
        for fields in (url, helper, url + 'http_headers_helper="relative"\n'):
            path = self.config('[mcp_servers.demo]\n' + fields + names + other, "example.toml")
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(fields=fields, fmt=fmt):
                    if fmt == "plain":
                        text = render(inspect([path]), fmt)
                    else:
                        run = run_checkout(ROOT, "--config=" + str(path), "--format", fmt,
                                           "--fail-on-findings", cwd=self.root)
                        self.assertEqual(run.returncode, 2)
                        text = run.stdout
                    for private in ("PRIVATE_NAME", "private.invalid", "private-helper"):
                        self.assertNotIn(private, text)
                    if fmt == "json":
                        data = json.loads(text)
                        self.assertEqual(data["risks"], [])
                        text = " ".join(data["inspection_gaps"])
                    elif fmt == "sarif":
                        run, = json.loads(text)["runs"]
                        self.assertEqual(run["results"], [])
                        text = " ".join(n["message"]["text"] for n in run["invocations"][0]["toolExecutionNotifications"])
                    else:
                        self.assertIn("1 config problem", text)
                        self.assertIn("Findings (0)", text)
                        text = text.split("Findings (0)")[0]
                    for phrase in ("demo", "http_headers_helper_env_vars", "URL", "absolute", "same entry"):
                        self.assertIn(phrase, text)
        self.assertNotIn("cannot load", str(inspect([self.config('[mcp_servers.demo]\n' + url +
                                                                'http_headers_helper_env_vars=[]')])["inspection_gaps"]))

    # Why: #1645
    def test_project_cannot_grant_helper_variables_beside_a_valid_selected_snapshot(self):
        home = agent_home(self.root)
        project = self.root / "repo"
        path = project / ".codex" / "config.toml"
        path.parent.mkdir(parents=True)
        fields = ('mcp_servers.demo.url="https://private.invalid"\nmcp_servers.demo.http_headers_helper='
                  + json.dumps(str(self.root / "private-helper")) + '\nmcp_servers.demo.http_headers_helper_env_vars=')
        selected = self.config(fields + '["PRIVATE_NAME"]', "example.toml")
        for names in ('["PRIVATE_NAME"]', '[]'):
            path.write_text(fields + names, encoding="utf-8")
            run = run_home(home, "--workspace", str(project), "--config", str(path), "--config=" + str(selected),
                           "--format", "json", "--fail-on-findings", USERPROFILE=str(home))
            self.assertEqual(run.returncode, 3)
            report = json.loads(run.stdout)
            errors = [g for g in report["inspection_gaps"] if "cannot load" in g]
            programs = [r["entry"] for r in report["risks"] if r["rule"] == "configured_program"]
            if names != "[]":
                self.assertEqual(programs, ["config-2:mcp_servers.demo"])
                error, = errors
                for phrase in ("config-1", "http_headers_helper_env_vars", "user or administrator"):
                    self.assertIn(phrase, error)
            else:
                self.assertFalse(errors)
                self.assertCountEqual(programs, ["config-1:mcp_servers.demo", "config-2:mcp_servers.demo"])

    # Why: #1645
    def test_disabled_helper_with_invalid_variable_names_still_prevents_loading(self):
        server = ('[mcp_servers.demo]\nenabled=false\nurl="https://private.invalid"\nhttp_headers_helper='
                  + json.dumps(str(self.root / "private-helper")) + '\nhttp_headers_helper_env_vars=')
        for names in ('[""]', '["PRIVATE_NAME=private-value"]', '["PRIVATE_NAME\\u0000"]', '[1]', 'false'):
            with self.subTest(names=names):
                report = inspect([self.config(server + names)])
                self.assertIn("cannot load", str(report["inspection_gaps"]))
                self.assertIn("list of valid variable names", str(report["inspection_gaps"]))
                self.assertNotIn("PRIVATE_NAME", str(report))
                self.assertNotIn("private-value", str(report))
