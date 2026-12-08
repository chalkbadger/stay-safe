import json
import subprocess
import sys

from stay_safe.report import inspect, render
from tests.support import ROOT, ConfigCase, full_scope, section

COMMANDS = ('**Codex asks before a command runs outside the sandbox.** `approval_policy` is `"on-request"` and '
            '`sandbox_mode` is `"{}"`. Ordinary commands can still run inside the sandbox without asking you. '
            'But commands a saved approval allows still run outside the sandbox.')
SANDBOX = '**The sandbox limits what commands can write.** `sandbox_mode` is `"{}"`, not `"danger-full-access"`.'
TOOLS = ("**Your `{}` MCP server's tools ask before each call.** Its `default_tools_approval_mode` is `\"prompt\"` "
         'and `approval_policy` is `"on-request"`. Once you approve a tool for the rest of the session, Codex stops '
         "asking for it.")
INTRO = ("stay-safe checked these rules against your settings, and they didn't match. Each line covers only what the "
         "file says, not what Codex does when it runs.")
QUIET = 'shell_environment_policy = { inherit = "none" }\n'
RELAY = '[mcp_servers.relay]\nurl = "https://seed-relay-host.example/mcp"\ndefault_tools_approval_mode = "{}"\n'
EMPTY_FINDINGS = ("None of stay-safe's rules matched your settings. That doesn't mean your setup is safe: "
                  "see what stay-safe didn't check and what this report can't see, below.")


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
        self.assertEqual(intro, INTRO)
        return rest.splitlines()

    def findings(self, report):
        return sorted((risk["rule"], risk["entry"]) for risk in report["risks"])

    def test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                report = self.report(f'approval_policy = "on-request"\nsandbox_mode = "{sandbox}"\n' + QUIET)
                self.assertEqual(self.findings(report), [])
                self.assertIn(line(COMMANDS.format(sandbox), "commands_without_prompts", "config-1:approval_policy"),
                              self.ruled_out(report))
        for approval, sandbox in (("never", "read-only"), ("on-request", "danger-full-access")):
            with self.subTest(approval=approval, sandbox=sandbox):
                report = self.report(f'approval_policy = "{approval}"\nsandbox_mode = "{sandbox}"\n' + QUIET)
                self.assertIn(("commands_without_prompts", "config-1:approval_policy"), self.findings(report))
                self.assertFalse([item for item in self.ruled_out(report) if "`commands_without_prompts`" in item])

    def test_a_restricted_sandbox_rules_out_unrestricted_filesystem(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                report = self.report(f'approval_policy = "on-request"\nsandbox_mode = "{sandbox}"\n' + QUIET)
                self.assertIn(line(SANDBOX.format(sandbox), "unrestricted_filesystem", "config-1:sandbox_mode"),
                              self.ruled_out(report))
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "danger-full-access"\n' + QUIET)
        self.assertIn(("unrestricted_filesystem", "config-1:sandbox_mode"), self.findings(report))
        self.assertFalse([item for item in self.ruled_out(report) if "`unrestricted_filesystem`" in item])

    def test_a_prompting_mcp_server_rules_out_automatic_tools(self):
        base = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + QUIET
        report = self.report(base + RELAY.format("prompt"))
        self.assertEqual(self.findings(report), [])
        self.assertIn(line(TOOLS.format("relay"), "automatic_tools", "config-1:mcp_servers.relay"),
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

    def test_a_rule_that_could_not_be_evaluated_gives_its_gap_and_no_statement(self):
        on_request = 'approval_policy = "on-request"\n'
        read_only = 'sandbox_mode = "read-only"\n'
        cases = (
            ('approval_policy = "sometimes"\n' + read_only + RELAY.format("prompt"),
             "approval_policy is unsupported or invalid; its value was withheld.",
             ("commands_without_prompts", "automatic_tools"), ("unrestricted_filesystem",)),
            (on_request + 'sandbox_mode = "open"\n' + RELAY.format("prompt"),
             "sandbox_mode is unsupported or invalid; its value was withheld.",
             ("commands_without_prompts", "unrestricted_filesystem"), ("automatic_tools",)),
            (on_request + read_only + RELAY.format("sometimes"),
             "A tool approval mode is unsupported or invalid; its value was withheld.",
             ("automatic_tools",), ("commands_without_prompts", "unrestricted_filesystem")),
            (on_request + read_only + 'default_permissions = "team"\n' + RELAY.format("prompt"),
             "Named permission profiles are outside reader coverage; sandbox settings are not effective-permission "
             "evidence.",
             ("commands_without_prompts", "unrestricted_filesystem", "automatic_tools"), ()),
            (on_request + read_only + 'profile = "work"\n' + RELAY.format("prompt"),
             "Codex 0.172.0 rejects a top-level profile selector in the configuration it uses at startup. It ignores "
             "this setting in project configuration. On versions that support inline profiles, settings in the "
             "selected table can override your top-level settings.",
             ("commands_without_prompts", "unrestricted_filesystem", "automatic_tools"), ()),
            (on_request + 'sandbox_mode = "workspace-write"\n[sandbox_workspace_write]\nwritable_roots = ["/seed-root"]\n',
             "sandbox_workspace_write.writable_roots lists extra folders commands may write, some possibly outside "
             "the workspace. Their paths are withheld. No --workspace was supplied to check project .codex. "
             "The folders' other effects were not assessed.",
             ("unrestricted_filesystem",), ("commands_without_prompts",)),
            (on_request + read_only + 'approvals_reviewer = "auto_review"\n' + RELAY.format("prompt"),
             "Configuration contains fields outside reader coverage; their values were withheld.",
             ("commands_without_prompts", "unrestricted_filesystem", "automatic_tools"), ()),
            (on_request + read_only + RELAY.format("prompt") + 'approvals_reviewer = "auto_review"\n',
             "mcp_servers contains fields outside reader coverage; their values were withheld.",
             ("automatic_tools",), ("commands_without_prompts", "unrestricted_filesystem")),
        )
        for text, gap, absent, present in cases:
            with self.subTest(gap=gap):
                report = self.report(QUIET + text)
                self.assertIn(f"config-1: {gap}", report["inspection_gaps"])
                statements = self.ruled_out(report)
                for rule in absent:
                    self.assertFalse([item for item in statements if f"`{rule}`" in item], rule)
                    self.assertFalse([item for item in report.get("ruled_out", []) if item["rule"] == rule], rule)
                for rule in present:
                    self.assertTrue([item for item in statements if f"`{rule}`" in item], rule)

    def test_markdown_plain_and_json_give_the_same_statements_without_withheld_values(self):
        report = self.report('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + QUIET
                             + RELAY.format("prompt"))
        expected = [("commands_without_prompts", "config-1:approval_policy", COMMANDS.format("read-only")),
                    ("automatic_tools", "config-1:mcp_servers.relay", TOOLS.format("relay")),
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

    def test_a_clean_report_keeps_its_caution_and_scope(self):
        path = self.config('approval_policy = "on-request"\nsandbox_mode = "read-only"\n' + QUIET
                           + RELAY.format("prompt"))
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(path), "--format", "markdown"],
                             cwd=ROOT, text=True, capture_output=True, timeout=10)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("0 findings, 0 things not checked.", run.stdout.splitlines())
        self.assertEqual(section(run.stdout, "Findings"), EMPTY_FINDINGS)
        self.assertIn(line(TOOLS.format("relay"), "automatic_tools", "config-1:mcp_servers.relay"),
                      section(run.stdout, "Ruled out").splitlines())
        self.assertIn("docs/report.md#full-scope)", section(run.stdout, "What this report can't see"))
        self.assertTrue(full_scope())
