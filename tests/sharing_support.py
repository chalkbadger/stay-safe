import json

from stay_safe import claude_report
from tests.overview_lists_findings_first import test_web_approvals as web
from tests.report_support import OverviewCase


SHARE = "A hijacked agent could reach other people through your account."
SHORT = "Outside text could get Claude to run code."
NEAR = "One approval away: pushing or publishing."
ASK_PUSH = "As written, git push asks first."
DENY_PUSH = "A deny rule blocks git push as written."
PUBLISH_NEAR = "Publishing is one approval away."
SCRIPT = "Bash(python3:*)"
PREFIX = "Bash(python3*)"
PUSH = "Bash(git push *)"
INSTALL = "Bash(npm install *)"


class SharingCase(OverviewCase):
    scan = web.WebApprovals.scan
    discovery = web.WebApprovals.discovery

    def github(self, data, name="github", url="https://api.githubcopilot.com/mcp/", *, alias=None):
        path = self.config(json.dumps(data))
        servers = {name: {"type": "http", "url": url}}
        if alias:
            servers[alias] = servers[name]
        mcp = self.config(json.dumps({"mcpServers": servers}), ".mcp.json")
        return claude_report.inspect([path], discovered=True, scopes=["user"], plugin_home=(self.root, "~/.claude"),
                                     discovered_files={"settings-1": "~/.claude/settings.json"},
                                     mcp_files=[(".mcp.json", mcp)])


GIT_OPTIONS = ["Bash(git -* push)", "Bash(git -* push *)"]
NPM_OPTIONS = ["Bash(npm -* publish)", "Bash(npm -* publish *)"]
PUBLISH = ["Bash(npm publish *)", *NPM_OPTIONS]
