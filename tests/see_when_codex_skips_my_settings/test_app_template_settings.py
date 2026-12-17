import unittest

from stay_safe.report import inspect, render
from tests.support import CHATGPT_APPS, ConfigCase

TOP = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'


def connection(report):
    return [(e["id"], e["kind"], e["observations"]) for e in report["catalog"] if e["name"] == "features.apps"]


class AppTemplateSettingsTests(ConfigCase):
    # Why: #139
    def test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap(self):
        base = CHATGPT_APPS[:3]
        for template, last, gap in [
            ('[apps._default]\ndestructive_enabled="yes"\n', "apps not named in this file: destructive tools unknown",
             "config-1: Codex cannot load this configuration file because apps._default.destructive_enabled is not a boolean."),
            ('[apps._default]\nopen_world_enabled="yes"\n', "apps not named in this file: settings unknown",
             "config-1: Codex cannot load this configuration file because apps._default.open_world_enabled is not a boolean."),
            ('[apps._default]\nenabled="yes"\n', "apps not named in this file: settings unknown",
             "config-1: apps has an invalid boolean; its behavior is unknown."),
            ("[apps]\n_default=7\n", "apps not named in this file: settings unknown",
             "config-1: apps._default must be a table."),
            ("apps=7\n", "apps not named in this file: settings unknown", "config-1: apps must be a table."),
        ]:
            with self.subTest(template=template):
                report = inspect([self.config(TOP + template)])
                self.assertEqual(connection(report), [("config-1:features.apps", "MCP server", base + [last])])
                self.assertIn(gap, report["inspection_gaps"])
                self.assertNotIn("Codex default", render(report).split("ChatGPT Apps connection")[1].split("\n")[0])


if __name__ == "__main__":
    unittest.main()
