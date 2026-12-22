import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, closing_line, run_home, section


FIELD = "sandbox.network.allowedDomains"
RULE = "sandbox_allowed_domains"
HOSTS = ["one-private.invalid", "*.two-private.invalid", "three-private.invalid"]
FORMATS = ("markdown", "plain", "html", "json", "sarif")


def settings(network, enabled=True):
    sandbox = {"network": network, "failIfUnavailable": True, "autoAllowBashIfSandboxed": False}
    if enabled is not None:
        sandbox["enabled"] = enabled
    return {"permissions": {"defaultMode": "default"}, "sandbox": sandbox}


class ClaudeAllowedDomains(ConfigCase):
    def write_settings(self, data, name="settings.json"):
        return self.config(json.dumps(data), name)

    def scan(self, home, *args):
        result = run_home(home, "--agent", "claude", *args, cwd=self.root, STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
        return result.stdout

    # Why: #1122
    def test_count_warns_without_an_instruction_and_withholds_hosts(self):
        path = self.write_settings(settings({"allowedDomains": HOSTS}))
        report = inspect([path])
        gaps = section(render(report), "Claude Code not checked")
        self.assertIn("Effective network access remains unchecked", gaps)
        self.assertNotIn("other `sandbox` settings", gaps)
        risk, = [risk for risk in report["risks"] if risk["rule"] == RULE]
        self.assertEqual(risk["entry"], f"settings-1:{FIELD}")
        self.assertEqual(risk["incidents"], ["sandbox-faadcd"])
        self.assertIn("Remove entries this task doesn't need", risk["advice"])
        for output in FORMATS:
            with self.subTest(output=output):
                rendered = render(report, output)
                self.assertIn("3 configured entries", rendered)
                self.assertIn("An allowed service may store or forward data", rendered)
                if output != "sarif":
                    self.assertIn("Remove entries this task doesn't need", rendered)
                self.assertIn("Effective network access remains unchecked", rendered)
                self.assertIn("sandbox-faadcd", rendered)
                for host in HOSTS:
                    self.assertNotIn(host.lstrip("*."), rendered)

    # Why: #1122
    def test_discovery_attributes_each_count_to_the_file_that_lists_it(self):
        home = agent_home(self.root, claude=json.dumps(settings({"allowedDomains": HOSTS})))
        (self.root / ".claude").mkdir()
        self.write_settings(settings({"allowedDomains": HOSTS[:1]}, enabled=None), ".claude/settings.json")
        findings = section(self.scan(home), "Claude Code findings")
        domain_findings = [finding for finding in findings.split("### Claude Code finding ") if RULE in finding]
        self.assertEqual(len(domain_findings), 2)
        for filename, count in (("~/.claude/settings.json", "3 configured entries"),
                                (".claude/settings.json", "1 configured entry")):
            with self.subTest(filename=filename):
                finding, = [finding for finding in domain_findings if f"`{filename}`" in finding]
                self.assertIn(count, finding)

    # Why: #1122
    def test_explicit_configs_report_separate_snapshots(self):
        first = self.write_settings(settings({"allowedDomains": HOSTS}), "first.json")
        second = self.write_settings(settings({"allowedDomains": HOSTS[:2]}), "second.json")
        off = self.write_settings(settings({"allowedDomains": HOSTS}, enabled=False), "off.json")
        report = json.loads(self.scan(self.root, "--config", str(first), "--config", str(second),
                                      "--config", str(off), "--format", "json"))
        findings = {risk["entry"]: risk["explanation"] for risk in report["risks"] if risk["rule"] == RULE}
        self.assertEqual(set(findings), {f"settings-1:{FIELD}", f"settings-2:{FIELD}"})
        self.assertIn("3 configured entries", findings[f"settings-1:{FIELD}"])
        self.assertIn("2 configured entries", findings[f"settings-2:{FIELD}"])

    # Why: #1122
    def test_off_absent_and_empty_omit_the_notice(self):
        for network, enabled in (({"allowedDomains": HOSTS}, False),
                                 ({"allowedDomains": HOSTS}, None), ({}, True), ({"allowedDomains": []}, True)):
            with self.subTest(network=network, enabled=enabled):
                report = inspect([self.write_settings(settings(network, enabled))])
                self.assertFalse(any(risk["rule"] == RULE for risk in report["risks"]))

    # Why: #1122
    def test_malformed_lists_and_other_fields_remain_unchecked(self):
        for malformed in (HOSTS[0], [HOSTS[1], 5], [HOSTS[2], " "], None):
            with self.subTest(malformed=malformed):
                path = self.write_settings(settings({"allowedDomains": malformed, "otherField": "other-private-value"}))
                report = inspect([path])
                self.assertFalse(any(risk["rule"] == RULE for risk in report["risks"]))
                gaps = section(render(report), "Claude Code not checked")
                self.assertIn(f"**Not checked: `{FIELD}`.** It needs a list of domain entries.", gaps)
                self.assertIn("Not checked: other `sandbox` settings", gaps)
                for output in FORMATS:
                    with self.subTest(output=output):
                        rendered = render(report, output)
                        for private in (*HOSTS, "other-private-value"):
                            self.assertNotIn(private.lstrip("*."), rendered)
