import re

from stay_safe.report import render
from tests.instruction_support import SANDBOX_ON, InstructionCase, user

RULE = "unenforced_network_instruction"
NEVER = "Never use the network."
UNENFORCED = "asks Claude not to use the network, but stay-safe found no setting that enforces it."
PARTLY = "asks Claude not to use the network, but stay-safe found it only partly enforced"
TOOLS_CAVEAT = "Claude's {} can still reach the network"
BASH_OFF = "with the sandbox off, Bash commands can still reach the network"
DOMAINS = "sandboxed commands can reach the domains `sandbox.network.allowedDomains` lists"
DENY_RULES = "`WebFetch` and `WebSearch` to `permissions.deny`"
TURN_ON = "set `sandbox.enabled` to `true`"
BOTH = ("WebFetch", "WebSearch")
READING = (
    NEVER,
    "Do not access the internet.",
    "Don't make network requests.",
    "- **NEVER call external APIs**",
    "You must not connect to external services.",
    "Avoid using the network during tests.",
    "Never send HTTP requests.",
)


class NetworkInstructions(InstructionCase):
    def test_finding_names_the_file_and_both_settings_to_add_in_every_format(self):
        self.write("CLAUDE.md", "# Rules\n\n" + NEVER + "\n")
        report, files = self.scan()
        risk, = self.found(report, RULE)
        self.assertIn("`CLAUDE.md` " + UNENFORCED, risk["explanation"])
        self.assertIn(DENY_RULES, risk["advice"])
        self.assertIn(TURN_ON, risk["advice"])
        self.assertEqual(risk["incidents"], ["I14", "I63"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertIn("CLAUDE.md", text)
                self.assertIn("not to use the network", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("WebSearch", text)
                    self.assertIn("sandbox.enabled", text)
                    self.assertIn("I14", text)
                    self.assertIn("I63", text)
                if output in ("markdown", "plain", "html"):
                    footer = re.sub(r"<[^>]+>|`", "", text)
                    self.assertIn("instruction file instructions-1:network", footer)
                    self.assertIn("applies when Claude Code loads this file", text)

    def test_the_sandbox_without_web_tool_deny_rules_is_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        for deny, tools, advice in (((), "web tools", DENY_RULES),
                                    (["WebFetch"], "WebSearch tool", "`WebSearch` to `permissions.deny`"),
                                    (["WebSearch"], "WebFetch tool", "`WebFetch` to `permissions.deny`"),
                                    (["WebFetch(domain:example.com)", "WebSearch"], "WebFetch tool",
                                     "`WebFetch` to `permissions.deny`")):
            with self.subTest(deny=deny):
                risk, = self.found(self.scan(user(deny, SANDBOX_ON))[0], RULE)
                self.assertIn("`CLAUDE.md` " + PARTLY, risk["explanation"])
                self.assertIn(TOOLS_CAVEAT.format(tools), risk["explanation"])
                self.assertIn(advice, risk["advice"])
                self.assertNotIn(TURN_ON, risk["advice"])

    def test_web_tool_deny_rules_with_the_sandbox_off_are_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        for deny in (BOTH, ("WebFetch(domain:*)", "WebSearch")):
            with self.subTest(deny=deny):
                risk, = self.found(self.scan(user(deny))[0], RULE)
                self.assertIn(PARTLY, risk["explanation"])
                self.assertIn(BASH_OFF, risk["explanation"])
                self.assertIn(TURN_ON, risk["advice"])
                self.assertNotIn("permissions.deny", risk["advice"])

    def test_web_tool_deny_rules_and_the_sandbox_clear_the_finding(self):
        self.write("CLAUDE.md", NEVER)
        for deny in (BOTH, ("WebFetch(domain:*)", "WebSearch")):
            with self.subTest(deny=deny):
                self.assertEqual(self.found(self.scan(user(deny, SANDBOX_ON))[0], RULE), [])

    def test_an_allowed_domain_leaves_it_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        sandbox = {**SANDBOX_ON, "network": {"allowedDomains": ["github.com"]}}
        for settings, project in ((user(BOTH, sandbox), None),
                                  (user(BOTH, SANDBOX_ON), {"sandbox": {"network": {"allowedDomains": ["*.npmjs.org"]}}})):
            with self.subTest(project=project):
                risk, = self.found(self.scan(settings, project)[0], RULE)
                self.assertIn(PARTLY, risk["explanation"])
                self.assertIn(DOMAINS, risk["explanation"])
                self.assertIn("`sandbox.network.allowedDomains`", risk["advice"])

    def test_ask_and_narrow_rules_do_not_count(self):
        self.write("CLAUDE.md", NEVER)
        for settings in (user(["WebFetch(domain:example.com)"]), user((), None, BOTH)):
            with self.subTest(settings=settings):
                risk, = self.found(self.scan(settings)[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])
                self.assertIn(DENY_RULES, risk["advice"])

    def test_recognized_wordings_give_a_finding(self):
        for text in READING:
            with self.subTest(text=text):
                self.write("CLAUDE.md", f"# Project\n\nSome context first.\n\n{text}\n\nMore text after.\n")
                risk, = self.found(self.scan()[0], RULE)
                self.assertIn(UNENFORCED, risk["explanation"])
