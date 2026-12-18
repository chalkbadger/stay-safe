import json
import re

from tests.support import ConfigCase, agent_home, run_home, section

TRUST = "hasTrustDialogAccepted"
DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/"
        "cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L832-L845")
DEFAULT = {"permissions": {"defaultMode": "default"}}
ALLOW = "settings-2:permissions.allow.1"
DIRECTORIES = "settings-2:permissions.additionalDirectories"
MCP = "mcp-1:mcpServers.project"
MARKED = "A recorded trust mark satisfies the workspace trust requirement"
UNMARKED = "The account file records no trust mark for this project."
UNKNOWN = "stay-safe could not determine this project's recorded trust mark."
HEADLESS = "`claude -p` and SDK sessions skip"
DIALOG = "interactive workspace trust dialog"


class WorkspaceTrustCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude=json.dumps(DEFAULT))
        self.project = self.root / "seed-private-project"
        (self.project / ".claude").mkdir(parents=True)
        self.settings = self.project / ".claude" / "settings.json"
        self.account = self.home / ".claude.json"

    def write_settings(self, **settings):
        self.settings.write_text(json.dumps({**DEFAULT, **settings}), encoding="utf-8")

    def mark(self, value, *, parent=False):
        key = self.project.parent if parent else self.project
        self.account.write_text(json.dumps({"projects": {str(key.resolve()): {TRUST: value}}}), encoding="utf-8")

    def scan(self, format_name, *args):
        return run_home(self.home, "--agent", "claude", "--format", format_name, *args, cwd=self.project,
                        USERPROFILE=str(self.home))

    def reports(self, *args, status=0):
        markdown, machine = (self.scan(fmt, *args) for fmt in ("markdown", "json"))
        self.assertEqual((markdown.returncode, machine.returncode), (status, status),
                         (markdown.stderr, json.loads(machine.stdout)["inspection_gaps"]))
        return markdown.stdout, json.loads(machine.stdout)

    def finding(self, markdown, report, entry):
        risk, = [risk for risk in report["risks"] if risk["entry"] == entry]
        findings = section(markdown, "Claude Code findings")
        block, = [block for block in findings.split("\n\n---\n\n") if re.search(re.escape(f"`{entry}` ="), block)]
        return block, f"{risk['explanation']} {risk['workspace_trust']}"
