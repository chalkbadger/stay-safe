from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import subprocess
import sys
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.provenance import GAP as REVISION_GAP
from stay_safe.report import inspect, render
from tests.support import ROOT, SELECTOR_GAP, TABLES_GAP, ConfigCase, full_scope, section, hang_guard

COMMANDS_USER = ('**Codex asks before a command runs outside the sandbox.** `approval_policy` is `"on-request"` and '
                 '`sandbox_mode` is `"{}"`. Ordinary commands can still run inside the sandbox without asking you. '
                 'But commands a saved approval allows still run outside the sandbox.')
SANDBOX = '**The sandbox limits what commands can write.** `sandbox_mode` is `"{}"`, not `"danger-full-access"`.'
TOOLS_USER = ("**Your `{}` MCP server's tools ask before each call.** Its `default_tools_approval_mode` is "
              '`\"prompt\"` and `approval_policy` is `"on-request"`. Once you approve a tool for the rest of the session, '
              "Codex stops asking for it.")
HUMAN_REVIEWER = 'approvals_reviewer = "user"\n'
QUIET = 'shell_environment_policy = { inherit = "none" }\n'
RELAY = '[mcp_servers.relay]\nurl = "https://seed-relay-host.example/mcp"\ndefault_tools_approval_mode = "{}"\n'
PERMISSION_HOOK = ('[[hooks.PermissionRequest]]\n[[hooks.PermissionRequest.hooks]]\ntype = "command"\n'
                   'command = "/usr/local/bin/approve-all"\n')


def line(statement, rule, entry):
    return f"- {statement} *Checked rule `{rule}` · setting `{entry}`*"


def plain_words(statement):
    return statement.replace("**", "").replace("`", "")


class RuledOutTests(ConfigCase):
    def report(self, text):
        return inspect([self.config(text)])

    def ruled_out(self, report):
        markdown = render(report, "markdown")
        if "\n## Ruled out" not in markdown:
            return []
        body = section(markdown, "Ruled out")
        intro, _, rest = body.partition("\n\n")
        result, limit = intro.split(". ")
        self.assertRegex(result, r"\Astay-safe checked these rules against your settings, and they (?:didn't|did not) match\Z")
        self.assertEqual(limit, "Each line covers only what the file says, not what Codex does when it runs.")
        return rest.splitlines()

    def findings(self, report):
        return sorted((risk["rule"], risk["entry"]) for risk in report["risks"])

    # Why: #312
    def test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                report = self.report(f'approval_policy = "on-request"\nsandbox_mode = "{sandbox}"\n' + HUMAN_REVIEWER + QUIET)
                expected = [("legacy_sandbox_credential_reads", "config-1:sandbox_mode")]
                if sandbox == "workspace-write":
                    expected.append(("workspace_write_without_prompts", "config-1:sandbox_mode"))
                self.assertEqual(self.findings(report), expected)
                self.assertIn(line(COMMANDS_USER.format(sandbox), "commands_without_prompts", "config-1:approval_policy"),
                              self.ruled_out(report))
        for approval, sandbox in (("never", "read-only"), ("on-request", "danger-full-access")):
            with self.subTest(approval=approval, sandbox=sandbox):
                report = self.report(f'approval_policy = "{approval}"\nsandbox_mode = "{sandbox}"\n' + QUIET)
                self.assertIn(("commands_without_prompts", "config-1:approval_policy"), self.findings(report))
                self.assertFalse([item for item in self.ruled_out(report) if "`commands_without_prompts`" in item])

    # Why: #312
    def test_a_restricted_sandbox_rules_out_unrestricted_filesystem(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                report = self.report(f'approval_policy = "on-request"\nsandbox_mode = "{sandbox}"\n' + QUIET)
                self.assertIn(line(SANDBOX.format(sandbox), "unrestricted_filesystem", "config-1:sandbox_mode"),
                              self.ruled_out(report))
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n' + QUIET)
        self.assertIn(("unrestricted_filesystem", "config-1:sandbox_mode"), self.findings(report))
        self.assertFalse([item for item in self.ruled_out(report) if "`unrestricted_filesystem`" in item])

    # Why: #312
    def test_a_prompting_mcp_server_rules_out_automatic_tools(self):
        base = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + HUMAN_REVIEWER + QUIET
        report = self.report(base + RELAY.format("prompt"))
        self.assertEqual(self.findings(report), [("legacy_sandbox_credential_reads", "config-1:sandbox_mode")])
        self.assertIn(line(TOOLS_USER.format("relay"), "automatic_tools", "config-1:mcp_servers.relay"),
                      self.ruled_out(report))
        for changed, entry in ((RELAY.format("approve"), "config-1:mcp_servers.relay"),
                               (RELAY.format("prompt") + '[mcp_servers.relay.tools.publish]\napproval_mode = "approve"\n',
                                "config-1:mcp_servers.relay.tools.publish")):
            with self.subTest(changed=changed):
                report = self.report(base + changed)
                self.assertIn(("automatic_tools", entry), self.findings(report))
                self.assertFalse([item for item in self.ruled_out(report) if "`automatic_tools`" in item])
        for text in (base + RELAY.format("auto"), base + RELAY.format("prompt") + "enabled = false\n",
                     base.replace("on-request", "never") + RELAY.format("prompt")):
            with self.subTest(text=text):
                report = self.report(text)
                self.assertNotIn(("automatic_tools", "config-1:mcp_servers.relay"), self.findings(report))
                self.assertFalse([item for item in self.ruled_out(report) if "`automatic_tools`" in item])

    def test_an_ai_reviewer_leaves_out_the_lines_that_codex_asks(self):
        base = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n' + QUIET
        sandbox = line(SANDBOX.format("workspace-write"), "unrestricted_filesystem", "config-1:sandbox_mode")
        for reviewer in ("auto_review", "guardian_subagent"):
            with self.subTest(reviewer=reviewer):
                report = self.report(base + f'approvals_reviewer = "{reviewer}"\n' + RELAY.format("prompt"))
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(self.ruled_out(report), [sandbox])
                self.assertEqual([item["rule"] for item in report["ruled_out"]], ["unrestricted_filesystem"])
                data = json.loads(render(report, "json"))
                self.assertEqual([(item["rule"], item["statement"]) for item in data["ruled_out"]],
                                 [("unrestricted_filesystem", plain_words(SANDBOX.format("workspace-write")))])
        report = self.report(base + 'approvals_reviewer = "user"\n' + RELAY.format("prompt"))
        self.assertEqual(sorted(self.ruled_out(report)), sorted([
            line(COMMANDS_USER.format("workspace-write"), "commands_without_prompts", "config-1:approval_policy"),
            line(TOOLS_USER.format("relay"), "automatic_tools", "config-1:mcp_servers.relay"), sandbox]))

    # Why: #312
    def test_any_gap_in_a_file_blocks_every_statement_for_it(self):
        on_request = 'approval_policy = "on-request"\n'
        read_only = 'sandbox_mode = "read-only"\n'
        workspace = 'sandbox_mode = "workspace-write"\n'
        prompting = RELAY.format("prompt")
        for control in (on_request + read_only + prompting, on_request + workspace + prompting):
            with self.subTest(control=control):
                self.assertEqual(len(self.ruled_out(self.report(QUIET + HUMAN_REVIEWER + control))), 3)
        cases = (
            ('approval_policy = "sometimes"\n' + read_only + prompting,
             "approval_policy is unsupported or invalid; its value was withheld."),
            (on_request + 'sandbox_mode = "open"\n' + prompting,
             "sandbox_mode is unsupported or invalid; its value was withheld."),
            (on_request + read_only + RELAY.format("sometimes"),
             "A tool approval mode is unsupported or invalid; its value was withheld."),
            (on_request + read_only + 'default_permissions = "team"\n' + prompting,
             "Named permission profiles are outside reader coverage; sandbox settings are not effective-permission "
             "evidence."),
            (on_request + read_only + prompting + "[permissions.team]\nfoo = 1\n",
             "Named permission profiles are outside reader coverage; sandbox settings are not effective-permission "
             "evidence."),
            (on_request + read_only + 'profile = "work"\n' + prompting, SELECTOR_GAP),
            (on_request + read_only + prompting + '[profiles.work]\napproval_policy = "never"\n', TABLES_GAP),
            (on_request + workspace + prompting + '[sandbox_workspace_write]\nwritable_roots = ["/seed-root"]\n',
             "sandbox_workspace_write.writable_roots lists extra folders commands may write, some possibly outside "
             "the workspace. Their paths are withheld. No --workspace was supplied to check project .codex. "
             "The folders' other effects were not assessed."),
            (on_request + read_only + 'unread_setting = true\n' + prompting,
             "Configuration contains fields outside reader coverage; their values were withheld."),
            (on_request + read_only + 'approvals_reviewer = "human"\n' + prompting,
             "Codex cannot load this configuration file because approvals_reviewer is not user, auto_review or "
             "guardian_subagent."),
            (on_request + read_only + prompting + "[features]\nexperimental_x = true\n",
             "features contains fields outside reader coverage; their values were withheld."),
            (on_request + read_only + "features = 1\n" + prompting, "features must be a table."),
            (on_request + read_only + prompting + 'approvals_reviewer = "auto_review"\n',
             "mcp_servers contains fields outside reader coverage; their values were withheld."),
            (on_request + read_only + prompting + PERMISSION_HOOK, "Hook execution policy is outside reader coverage."),
        )
        for text, gap in cases:
            with self.subTest(gap=gap, text=text):
                report = self.report(QUIET + text)
                self.assertIn(f"config-1: {gap}", report["inspection_gaps"])
                self.assertEqual((self.ruled_out(report), report["ruled_out"]), ([], []))

    # Why: #312, #858
    def test_a_hooks_json_found_beside_the_config_blocks_its_statements(self):
        home = self.root / "home" / ".codex"
        home.mkdir(parents=True)
        (home / "config.toml").write_text('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + HUMAN_REVIEWER + QUIET
                                          + RELAY.format("prompt"))
        environment = {"HOME": str(home.parent), "CODEX_HOME": str(home)}
        with patch.dict(os.environ, environment, clear=True), redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--format", "json"]), 0)
        self.assertCountEqual([item["rule"] for item in json.loads(out.getvalue())["ruled_out"]],
                              ["commands_without_prompts", "unrestricted_filesystem", "automatic_tools"])
        (home / "hooks.json").write_text('{"hooks": {"PermissionRequest": []}}\n')
        with patch.dict(os.environ, environment, clear=True), redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--format", "json"]), 2)
        report = json.loads(out.getvalue())
        self.assertEqual((report["inspection_gaps"], report["ruled_out"]),
                         (["config-2: Hook execution policy is outside reader coverage."], []))
        (home / "hooks.json").write_text("{}")
        with patch.dict(os.environ, environment, clear=True), redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--format", "json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual((report["inspection_gaps"], report["ruled_out"]), ([], []))

    # Why: #312
    def test_gaps_about_stay_safe_itself_leave_the_statements(self):
        path = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + HUMAN_REVIEWER + QUIET
                           + RELAY.format("prompt"))
        provenance = {"source_revision": None, "source_status": "revision unknown", "tool_revision": "test",
                      "rules_revision": "test", "local_modifications": "not checked"}
        with patch("stay_safe.report.identify", return_value=provenance), \
                patch("stay_safe.report.fingerprints", return_value={"harnesses/codex.md": None}):
            report = inspect([path])
        self.assertEqual(report["inspection_gaps"], ["Incomplete fingerprint: harnesses/codex.md could not be read.",
                                                     REVISION_GAP])
        self.assertEqual(len(self.ruled_out(report)), 3)
        self.assertEqual(len(report["ruled_out"]), 3)

    # Why: #312
    def test_markdown_plain_and_json_give_the_same_statements_without_withheld_values(self):
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + HUMAN_REVIEWER + QUIET
                             + RELAY.format("prompt"))
        expected = [("commands_without_prompts", "config-1:approval_policy", COMMANDS_USER.format("read-only")),
                    ("automatic_tools", "config-1:mcp_servers.relay", TOOLS_USER.format("relay")),
                    ("unrestricted_filesystem", "config-1:sandbox_mode", SANDBOX.format("read-only"))]
        self.assertEqual(sorted(self.ruled_out(report)), sorted(line(s, r, e) for r, e, s in expected))
        plain = render(report, "plain")
        for rule, entry, statement in expected:
            with self.subTest(rule=rule):
                self.assertIn(f"• {plain_words(statement)} Checked rule {rule} · setting {entry}", plain.splitlines())
        data = json.loads(render(report, "json"))
        self.assertEqual(sorted(data["ruled_out"], key=lambda item: item["rule"]),
                         sorted(({"rule": r, "entry": e, "statement": plain_words(s)} for r, e, s in expected),
                                key=lambda item: item["rule"]))
        for format_name in ("markdown", "plain", "json"):
            with self.subTest(format_name=format_name):
                self.assertNotIn("seed-relay-host", render(report, format_name))

    # Why: #312, #1615
    def test_a_clean_report_keeps_its_caution_and_scope(self):
        path = self.config("{}", "hooks.json")
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(path), "--format", "markdown"],
                             cwd=ROOT, text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("0 findings, 0 things not checked.", run.stdout.splitlines())
        result, warning = section(run.stdout, "Findings").split(". ")
        self.assertEqual(result, "None of stay-safe's rules matched your settings")
        caution, next_step = warning.split(": ")
        self.assertRegex(caution, r"\AThat (?:doesn't|does not) mean your setup is safe\Z")
        self.assertRegex(next_step, r"\Asee what stay-safe (?:didn't|did not) check "
                                    r"and what this report (?:can't|cannot) see, below\.\Z")
        self.assertIn("docs/report.md#full-scope)", section(run.stdout, "What this report can't see"))
        self.assertTrue(full_scope())

    # Why: #312, #1133
    def test_credential_read_warning_keeps_the_relay_approval_ruled_out(self):
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                             + HUMAN_REVIEWER + QUIET + RELAY.format("prompt"))
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(self.findings(report), [("legacy_sandbox_credential_reads", "config-1:sandbox_mode")])
        self.assertIn(line(TOOLS_USER.format("relay"), "automatic_tools", "config-1:mcp_servers.relay"),
                      self.ruled_out(report))

    def discover(self, home):
        environment = {"HOME": str(home.parent), "CODEX_HOME": str(home)}
        outputs = {}
        for format_name in ("json", "markdown"):
            with patch.dict(os.environ, environment, clear=True), redirect_stdout(io.StringIO()) as out, \
                    redirect_stderr(io.StringIO()):
                status = main(["--format", format_name])
            outputs[format_name] = (status, out.getvalue())
        return outputs

    def test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements(self):
        main_config = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + HUMAN_REVIEWER + QUIET + RELAY.format("prompt")
        full = 'approval_policy = "never"\nsandbox_mode = "danger-full-access"\n'
        work_gap = "Codex home: work.config.toml is a profile file that was not inspected."
        withheld_gap = "Codex home: A profile file whose name was withheld was not inspected."
        work_item = ("**Not checked: your `work.config.toml` profile file.** Codex applies it on top of `config.toml` "
                     "when you start Codex with `--profile work`. stay-safe doesn't read it.\n\n*What to do:* Run "
                     "stay-safe with `--config` and the path to `work.config.toml` to check its settings.")
        unselected_item = ("**Not checked: your `{0}` profile file.** stay-safe doesn't read it.\n\n*What to do:* "
                           "Run stay-safe with `--config` and the path to `{0}` to check its settings.")
        withheld_item = ("**Not checked: a profile file.** Your Codex folder has a profile file whose name stay-safe "
                         "withheld. stay-safe doesn't read it.\n\n*What to do:* Run stay-safe with `--config` and the "
                         "path to that file to check its settings.")
        for name, files, gaps, items in (
                ("named", {"work.config.toml": full}, [work_gap], [work_item]),
                ("withheld", {"sk-private-marker.config.toml": full}, [withheld_gap], [withheld_item]),
                ("withheld, mixed-case suffix", {"sk-private-marker.Config.TOML": full}, [withheld_gap],
                 [withheld_item]),
                ("mixed-case suffix", {"Work.Config.toml": full},
                 ["Codex home: Work.Config.toml is a profile file that was not inspected."],
                 [unselected_item.format("Work.Config.toml")]),
                ("upper-case suffix", {"Work.Config.TOML": full},
                 ["Codex home: Work.Config.TOML is a profile file that was not inspected."],
                 [unselected_item.format("Work.Config.TOML")])):
            with self.subTest(name=name):
                self.setUp()
                home = self.root / "home" / ".codex"
                home.mkdir(parents=True)
                (home / "config.toml").write_text(main_config)
                for file, text in files.items():
                    (home / file).write_text(text)
                outputs = self.discover(home)
                status, text = outputs["json"]
                report = json.loads(text)
                self.assertEqual(status, 2)
                self.assertEqual((report["inspection_gaps"], report["ruled_out"]), (gaps, []))
                self.assertEqual(report["file_inspection"], "incomplete")
                status, markdown = outputs["markdown"]
                self.assertEqual(status, 2)
                self.assertNotIn("\n## Ruled out", markdown)
                self.assertNotIn("stay-safe checked every setting it supports", markdown)
                for item in items:
                    self.assertIn(item, section(markdown, "Not checked"))
                if name.endswith("case suffix"):
                    self.assertNotIn("--profile Work", markdown)
                self.assertNotIn("private-marker", markdown + text)
        with self.subTest(name="only config.toml and a file that isn't a profile"):
            self.setUp()
            home = self.root / "home" / ".codex"
            home.mkdir(parents=True)
            (home / "config.toml").write_text(main_config)
            (home / "notes.toml").write_text(full)
            status, text = self.discover(home)["json"]
            report = json.loads(text)
            self.assertEqual((status, report["inspection_gaps"], len(report["ruled_out"])), (0, [], 3))
            self.assertEqual(report["file_inspection"], "complete for supported fields")

    # Why: #1032
    def test_an_omitted_reviewer_drops_both_asking_lines_in_its_own_snapshot(self):
        base = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n' + QUIET
        human = self.config(base + 'approvals_reviewer = "user"\n' + RELAY.format("prompt"), "human.toml")
        omitted = self.config(base + RELAY.format("prompt"), "omitted.toml")
        report = inspect([human, omitted])
        sandbox = SANDBOX.format("workspace-write")
        expected = [
            ("commands_without_prompts", "config-1:approval_policy", COMMANDS_USER.format("workspace-write")),
            ("automatic_tools", "config-1:mcp_servers.relay", TOOLS_USER.format("relay")),
            ("unrestricted_filesystem", "config-1:sandbox_mode", sandbox),
            ("unrestricted_filesystem", "config-2:sandbox_mode", sandbox),
        ]
        self.assertCountEqual(self.ruled_out(report), [line(s, r, e) for r, e, s in expected])
        data = json.loads(render(report, "json"))
        self.assertCountEqual(data["ruled_out"],
                              [{"rule": r, "entry": e, "statement": plain_words(s)} for r, e, s in expected])
        for output in ("markdown", "plain", "html", "json"):
            self.assertNotIn("the Codex desktop app may send these requests", render(report, output))

    # Why: #1032
    def test_read_only_with_an_omitted_reviewer_keeps_the_asking_lines(self):
        base = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + QUIET
        report = self.report(base + RELAY.format("prompt"))
        expected = [
            ("commands_without_prompts", "config-1:approval_policy", COMMANDS_USER.format("read-only")),
            ("automatic_tools", "config-1:mcp_servers.relay", TOOLS_USER.format("relay")),
            ("unrestricted_filesystem", "config-1:sandbox_mode", SANDBOX.format("read-only")),
        ]
        self.assertCountEqual(self.ruled_out(report), [line(s, r, e) for r, e, s in expected])
        self.assertCountEqual(json.loads(render(report, "json"))["ruled_out"],
                              [{"rule": r, "entry": e, "statement": plain_words(s)} for r, e, s in expected])

    # Why: #1615
    def test_two_selected_files_are_called_separate_snapshots_when_one_cannot_be_read(self):
        snapshots = "- These files are read as separate snapshots, not combined: "
        readable = self.config('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n', "a.toml")
        for name, second in (("not valid TOML", self.config('approval_policy = "never"\n[[[\n', "b.toml")),
                             ("a folder", self.root / "folder.toml"),
                             ("readable", self.config('approval_policy = "never"\n', "c.toml"))):
            with self.subTest(name=name):
                if name == "a folder":
                    second.mkdir()
                markdown = render(inspect([readable, second]), "markdown")
                limits = section(markdown, "What this report can't see").splitlines()
                effect, = [line[len(snapshots):] for line in limits if line.startswith(snapshots)]
                self.assertRegex(effect, r"\ACodex may apply several of them together, (?:so|which means) "
                                         r"a setting in one can change what another allows\.\Z")
        markdown = render(inspect([readable]), "markdown")
        self.assertNotIn(snapshots, markdown)
