import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render_all
from tests.support import ConfigCase, agent_home


class SkillCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, codex="", claude="{}")
        self.project = self.root / "private-project"
        self.project.mkdir()
        os.chdir(self.project)
        self.settings = self.home / ".claude" / "settings.json"
        self.skill = self.project / ".claude" / "skills" / "demo" / "SKILL.md"
        self.skill.parent.mkdir(parents=True)

    def reports(self, **overrides):
        with patch.dict(os.environ, {"HOME": str(self.home), **overrides}, clear=True):
            args = SimpleNamespace(workspace=None, config=None, rules=None, check_header_credentials=False)
            runs = discover_runs(args, ["codex", "claude"], check_launcher=False)
        return {(len(selected), fmt): render_all(selected, fmt) for selected in (runs[-1:], runs)
                for fmt in ("markdown", "plain", "html", "json", "sarif")}

    def configure(self, **permissions):
        self.settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
