from unittest.mock import patch

from stay_safe.report import render, render_all
from tests.codex_requirements import LISTS, RequirementsCase


class NetworkPrivacyTests(RequirementsCase):
    # Why: #1099
    def test_domain_patterns_and_unchecked_network_text_stay_private(self):
        for entry, status in (('domains."**.hidden-map.invalid" = "deny"', 0),
                              ('allowed_domains = ["hidden-list.invalid"]\ndenied_domains = ["hidden-deny.invalid"]', 0),
                              ('domains."hidden-map.invalid" = "hidden-value"\nhidden_key = "hidden-text"', 2)):
            with self.subTest(status=status):
                self.requirements.write_text(LISTS + "[experimental_network]\nenabled = true\n" + entry, encoding="utf-8")
                with patch("stay_safe.cli.render_all", wraps=render_all) as output:
                    data = self.scan("json", expected_status=status)
                    report = output.call_args.args[0][0][0]
                self.assertIn("experimental_network", data)
                for fmt in ("markdown", "json", "sarif", "html", "plain"):
                    text = render(report, fmt)
                    self.assertNotIn("hidden-", text)
                    self.assertNotIn("hidden_key", text)
