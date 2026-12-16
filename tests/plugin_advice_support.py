import json

from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import HOOKS, PluginHookCase

SHOWN = "convex@seed-market"
HIDDEN = "seed-private@seed-private@seed-market"


class PluginSwitchCase(PluginHookCase):
    def run_case(self, name, plugin, place, project=None):
        settings = {"enabledPlugins": {plugin: True}}
        user = settings if place == "user" else {"enabledPlugins": {}}
        home, folder, install = self.case(name, hooks={"hooks": {"PreToolUse": HOOKS["PreToolUse"]}}, user=user)
        record = home / ".claude" / "plugins" / "installed_plugins.json"
        record.write_text(json.dumps({"plugins": {plugin: [{"scope": "user", "installPath": str(install)}]}}),
                          encoding="utf-8")
        project = settings if place == "project" else project
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        run, report, _ = self.scan(home, folder)
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        risk, = report["risks"]
        return risk, markdown
