import json

from tests.support import ConfigCase, agent_home, run_home

CHROME = "claudeInChromeDefaultEnabled"
IDE = "autoConnectIde"
REMOTE = "remoteControlAtStartup"
DISABLE = "disableRemoteControl"
KEYS = (CHROME, IDE, REMOTE)


class StartupConfigCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.user = {"permissions": {"defaultMode": "default"}, "autoContinueAtUsageLimit": False}
        self.home = agent_home(self.root, claude=json.dumps(self.user))
        self.project = self.root / "work"
        self.project.mkdir()

    def write_config(self, data, root=None):
        (root or self.home).joinpath(".claude.json").write_text(json.dumps(data), encoding="utf-8")

    def write_settings(self, data, scope):
        if scope == "user":
            path = self.home / ".claude" / "settings.json"
            data = {**self.user, **data}
        else:
            filename = "settings.local.json" if scope == "local" else "settings.json"
            path = self.project / ".claude" / filename
            path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def scan(self, fmt="json", *args, **env):
        return run_home(self.home, "--agent", "claude", "--format", fmt, *args, cwd=self.project, **env)

    def findings(self, report):
        return {risk["entry"].partition(":")[2]: risk for risk in report["risks"]}
