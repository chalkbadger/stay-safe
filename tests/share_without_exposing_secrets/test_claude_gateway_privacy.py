import json
from unittest.mock import patch

from stay_safe.claude import SettingsReader
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


class GatewayPrivacyTests(ConfigCase):
    # Why: #998
    def test_public_and_loopback_gateway_addresses_stay_unread_and_out_of_every_format(self):
        for host in ("relay.example.org", "127.0.0.1"):
            with self.subTest(host=host):
                url = f"https://{host}:8443/private-gateway-path"
                settings = self.config(json.dumps({"env": {"ANTHROPIC_BASE_URL": url}}), "settings.json")
                with patch.object(SettingsReader, "environment", autospec=True,
                                  side_effect=check_only_env_names):
                    report = inspect([settings])
                self.assertTrue(any(risk["rule"] == "model_gateway" for risk in report["risks"]),
                                "Gateway finding is missing")
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        for part in (host, "8443", "private-gateway-path"):
                            self.assertNotIn(part, text)


class NamesOnlyEnv(dict):
    def __getitem__(self, key):
        raise AssertionError("read an endpoint value")

    def get(self, key, default=None):
        if key in self:
            raise AssertionError("read an endpoint value")
        return default

    def items(self):
        raise AssertionError("read endpoint items")

    def values(self):
        raise AssertionError("read endpoint values")


read_environment = SettingsReader.environment


def check_only_env_names(reader, data):
    if "env" in data:
        data = {**data, "env": NamesOnlyEnv(data["env"])}
    return read_environment(reader, data)
