import json
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


class ClaudeSandboxExceptionPrivacy(ConfigCase):
    # Why: #730
    def test_command_patterns_and_write_paths_stay_out_of_all_formats(self):
        pattern = "private-command-marker *"
        home = self.root / "private-parent-marker" / "private-home-marker"
        data = {"sandbox": {"enabled": True, "excludedCommands": [pattern],
                            "filesystem": {"allowWrite": [str(home)]}},
                "permissions": {"additionalDirectories": [str(home.parent)]}}
        with patch("pathlib.Path.home", return_value=home):
            report = inspect([self.config(json.dumps(data), "settings.json")])
        for output in ("plain", "markdown", "json", "html", "sarif"):
            with self.subTest(output=output):
                content = render(report, output)
                for field in ("sandbox.excludedCommands", "sandbox.filesystem.allowWrite",
                              "permissions.additionalDirectories"):
                    self.assertIn(field, content)
                for hidden in ("private-command-marker", "private-parent-marker", "private-home-marker"):
                    self.assertNotIn(hidden, content)
