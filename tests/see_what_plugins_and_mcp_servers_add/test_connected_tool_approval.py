import json
import re

from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items


ORDINARY = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
SERVER = '[mcp_servers.git]\nurl = "https://example.invalid"\n'
TOOL = '[mcp_servers.git.tools.list_issues]\n'
RULES = {"automatic_tools", "self_described_tools"}


class ConnectedToolApprovalTests(ConfigCase):
    def messages(self, text):
        report = inspect([self.config(text)])
        self.assertEqual(report["inspection_gaps"], [])
        human = {}
        for item in finding_items(render(report)):
            match = re.search(r'\*Rule `(\w+)` · setting `config-1:([^`]+)`', item)
            if match and match[1] in RULES:
                human[match[2]] = item.split("*Rule", 1)[0]
        risks = json.loads(render(report, "json"))["risks"]
        alerts = json.loads(render(report, "sarif"))["runs"][0]["results"]
        return {
            "Markdown": human,
            "JSON": {r["entry"].split(":", 1)[1]: f"{r['title']} {r['explanation']}"
                     for r in risks if r["rule"] in RULES},
            "SARIF": {r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"].split(":", 1)[1]:
                      r["message"]["text"] for r in alerts if r["ruleId"] in RULES},
        }

    # Why: #374
    def test_server_modes_explain_their_distinct_approval_conditions_and_edit(self):
        for mode in ("writes", "auto", "approve", "prompt"):
            config = ORDINARY + SERVER + f'default_tools_approval_mode = "{mode}"\n'
            for output, messages in self.messages(config).items():
                with self.subTest(mode=mode, output=output):
                    if mode == "prompt":
                        self.assertEqual(messages, {})
                        continue
                    self.assertEqual(list(messages), ["mcp_servers.git"])
                    message = messages["mcp_servers.git"].replace("`", "")
                    for fragment in ("git", f'default_tools_approval_mode = "{mode}"', "without asking",
                                     'default_tools_approval_mode = "prompt"', "[mcp_servers.git]"):
                        self.assertIn(fragment, message)
                    if mode in {"writes", "auto"}:
                        self.assertIn("server labels", message)
                        self.assertIn("read-only", message)
                    self.assertEqual("open-world" in message, mode == "auto")
                    if mode == "auto":
                        self.assertIn("non-destructive and closed to outside interactions", message)

    # Why: #374
    def test_requesting_approval_for_the_server_keeps_only_the_tool_override_until_edited(self):
        for server, tool, entries in (("writes", "approve", {"mcp_servers.git", "mcp_servers.git.tools.list_issues"}),
                                      ("prompt", "approve", {"mcp_servers.git.tools.list_issues"}),
                                      ("prompt", "prompt", set())):
            config = ORDINARY + SERVER + f'default_tools_approval_mode = "{server}"\n' + TOOL + f'approval_mode = "{tool}"\n'
            for output, messages in self.messages(config).items():
                with self.subTest(server=server, tool=tool, output=output):
                    self.assertEqual(set(messages), entries)
                    if tool == "approve":
                        message = messages["mcp_servers.git.tools.list_issues"].replace("`", "")
                        self.assertRegex(message, r'\bapproval_mode = "approve"')
                        self.assertRegex(message, r'\bapproval_mode = "prompt" under \[mcp_servers\.git\.tools\.list_issues\]')
                        self.assertIn("without asking", message)

    # Why: #374
    def test_global_prompt_exception_names_both_settings_and_clears_when_either_changes(self):
        for policy, sandbox in (("never", "danger-full-access"), ("on-request", "danger-full-access"),
                                ("never", "read-only")):
            config = (f'approval_policy = "{policy}"\nsandbox_mode = "{sandbox}"\n[features]\napps = false\n'
                      + SERVER + 'default_tools_approval_mode = "prompt"\n')
            for output, messages in self.messages(config).items():
                with self.subTest(policy=policy, sandbox=sandbox, output=output):
                    if (policy, sandbox) != ("never", "danger-full-access"):
                        self.assertEqual(messages, {})
                        continue
                    self.assertEqual(list(messages), ["approval_policy"])
                    message = messages["approval_policy"].replace("`", "")
                    for fragment in ('approval_policy = "never"', 'sandbox_mode = "danger-full-access"',
                                     "requests approval", 'approval_policy = "on-request"'):
                        self.assertIn(fragment, message)
                    self.assertNotIn('approval_mode = "approve"', message)

    # Why: #1975
    def test_mcp_auto_keeps_label_conditions_and_distinct_edits_without_live_run_caveat(self):
        report = inspect([self.config(ORDINARY + SERVER + TOOL + 'approval_mode = "auto"\n')])
        for fmt in ("plain", "markdown", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt)
                for condition in ("read-only label", "non-destructive and closed to outside interactions",
                                  "open-world hint false"):
                    self.assertEqual(text.count(condition), 2)
                self.assertNotIn("live run", text)
                self.assertNotIn("source code alone", text)
        for fmt, entries in self.messages(ORDINARY + SERVER + TOOL + 'approval_mode = "auto"\n').items():
            for table, key in (("mcp_servers.git", "default_tools_approval_mode"),
                               ("mcp_servers.git.tools.list_issues", "approval_mode")):
                with self.subTest(fmt=fmt, table=table):
                    self.assertIn(f'{key} = "prompt" under [{table}]', entries[table].replace("`", ""))
        for config in (SERVER + 'default_tools_approval_mode = "writes"', '[apps.drive]\ndefault_tools_approval_mode = "auto"'):
            for messages in self.messages(ORDINARY + config).values():
                self.assertIn("not yet seen in a live run", next(iter(messages.values())))
