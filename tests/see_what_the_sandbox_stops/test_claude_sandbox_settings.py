import json

from tests.support import ConfigCase


def read_file(*args, **kwargs):
    from stay_safe import claude
    return claude.read_file(*args, **kwargs)


ALLOW = ["Bash", "Bash(*)", "Bash(git push:*)", "Bash(seed-private-command --token sk-seed)",
         "WebFetch", "WebFetch(domain:seed-private-host.example)"]


class ClaudeSandboxSettingsTests(ConfigCase):
    def read(self, settings, discovered=False):
        path = self.config(json.dumps(settings) if not isinstance(settings, str) else settings, "settings.json")
        return read_file(path, "settings-1", discovered=discovered)

    def catalog(self, entries):
        return {entry["name"]: (entry["observations"], {k for k, v in entry["facts"].items() if v}) for entry in entries}

    # Why: #274
    def test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset(self):
        for value in (None, True, False):
            with self.subTest(value=value):
                sandbox = {"enabled": True}
                if value is not None:
                    sandbox["autoAllowBashIfSandboxed"] = value
                entries, gaps = self.read({"permissions": {"defaultMode": "default"}, "sandbox": sandbox})
                self.assertEqual(self.catalog(entries)["sandbox.enabled"], (["true"], set()))
                if value is None:
                    self.assertEqual(len(gaps), 1)
                    self.assertIn("v2.1.324", gaps[0])
                    self.assertIn("sandbox.autoAllowBashIfSandboxed", gaps[0])
                else:
                    self.assertEqual(gaps, [])
                    self.assertEqual(self.catalog(entries)["sandbox.autoAllowBashIfSandboxed"],
                                     ([str(value).lower()], set()))
