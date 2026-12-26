import json
import os
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from tests.support import ConfigCase

MARKER = "private-marker-folder"
DEFAULT = {"permissions": {"defaultMode": "default"}}
SANDBOX_ON = {"enabled": True, "autoAllowBashIfSandboxed": False}
INSTRUCTION_RULES = ("unenforced_push_instruction", "unenforced_env_instruction", "unenforced_edit_instruction",
                     "unenforced_delete_instruction", "unenforced_network_instruction", "unenforced_database_instruction")
NOTE = ("for instructions not to push, read `.env` files, edit a folder, delete outside the project or use the "
        "network, instructions to run programs while skipping review, and instructions restricting direct "
        "database changes, as well as instructions to ask before committing, approving a pull request or acting. "
        "It didn't check what else")


def user(deny=(), sandbox=None, ask=(), allow=()):
    permissions = {"defaultMode": "default", "deny": list(deny), "ask": list(ask), "allow": list(allow)}
    return {"permissions": permissions, **({"sandbox": sandbox} if sandbox is not None else {})}


class InstructionCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.home / MARKER / "app"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)
        os.chdir(self.project)

    def scan(self, user_settings=DEFAULT, project=None, **environment_overrides):
        (self.home / ".claude" / "settings.json").write_text(json.dumps(user_settings), encoding="utf-8")
        path = self.project / ".claude" / "settings.json"
        if project is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps(project), encoding="utf-8")
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR")}
        with patch.dict(os.environ, {**environment, "HOME": str(self.home), **environment_overrides}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        return report, files

    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def found(self, report, rule):
        return [risk for risk in report["risks"] if risk["rule"] == rule]

    def scan_before_and_after_removing_unquoted_import(self):
        (self.home / "h.md").write_text("Short\u200d headings.\n", encoding="utf-8")
        examples = "\"@~/h.md\" and '@~/h.md'\n"
        self.write("CLAUDE.md", examples + "@~/h.md\n")
        before, _ = self.scan()
        self.write("CLAUDE.md", examples)
        after, _ = self.scan()
        return before, after
