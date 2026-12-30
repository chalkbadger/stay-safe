import json
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


class ScopeCase(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"{i}.json") for i, data in enumerate(settings)])

    def discovered(self, user=None, project=None, managed=None):
        documents = [] if managed is None else [
            claude.ManagedDocument("file", self.root / "managed-settings.json", managed)]
        paths = [self.config(json.dumps(user or {}), "user.json")]
        files = {"settings-1": "~/.claude/settings.json"}
        if project is not None:
            paths.append(self.config(json.dumps(project), "project.json"))
            files["settings-2"] = ".claude/settings.json"
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=documents):
            return inspect(paths, discovered=True, scopes=["user", "project"], discovered_files=files)

    def check_scope(self, report, once, *words):
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt)
                self.assertNotIn("private-marker", text)
                self.assertEqual(text.count(once), 1, once)
                for word in words:
                    self.assertIn(word, text)

    def absent(self, report, words):
        for fmt in ("markdown", "json", "sarif"):
            self.assertNotIn(words, render(report, fmt))
