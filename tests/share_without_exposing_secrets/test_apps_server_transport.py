from stay_safe.report import inspect, render_all
from tests.support import ConfigCase


class AppsServerPrivacyTests(ConfigCase):
    # Why: #322
    def test_reserved_server_transport_values_are_withheld_in_each_format(self):
        base = 'approval_policy="on-request"\nsandbox_mode="read-only"\n[mcp_servers.codex_apps]\n'
        first = self.config(base + 'command="private-command-marker"\n', "one.toml")
        second = self.config(base + 'url="https://private-url-marker.invalid"\n', "two.toml")
        report = inspect([first, second])
        for fmt in ("json", "markdown", "plain", "sarif", "html"):
            with self.subTest(fmt=fmt):
                text = render_all([(report, {})], fmt)
                self.assertNotIn("private-command-marker", text)
                self.assertNotIn("private-url-marker", text)
