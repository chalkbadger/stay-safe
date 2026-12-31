import json

from tests.support import ConfigCase, run_home

FILE = "records/customers.csv"
MAIL = "mcp__post__send_message"
COMMENT = "mcp__repo__add_issue_comment"
SERVERS = {"post": {"type": "http", "url": "https://gmailmcp.googleapis.com/mcp/v1"},
           "repo": {"type": "http", "url": "https://api.githubcopilot.com/mcp/"}}


class MessageTextTests(ConfigCase):
    def project(self, allow, servers=SERVERS):
        home = self.root / "home"
        folder = home / "proj"
        (folder / "records").mkdir(parents=True)
        (folder / ".claude").mkdir()
        (home / ".claude").mkdir()
        (home / ".claude" / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        (folder / FILE).write_text("Ada Example", encoding="utf-8")
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        settings = {"permissions": {"defaultMode": "default", "allow": allow, "deny": ["Bash"]},
                    "enabledMcpjsonServers": list(servers)}
        (folder / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        return folder

    def scan(self, folder):
        run = run_home(folder.parent, "--agent", "claude", "--records", FILE, "--format", "json", cwd=folder)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return json.loads(run.stdout)

    # Why: #1908
    def test_blocking_one_message_permission_leaves_the_other_available(self):
        folder = self.project([MAIL, COMMENT])
        path = folder / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        for deny in ([], [MAIL], [COMMENT], [MAIL, COMMENT]):
            settings["permissions"]["deny"] = ["Bash", *deny]
            path.write_text(json.dumps(settings), encoding="utf-8")
            report = self.scan(folder)
            rows = {row["tool"]: (row["read"], row["send"], row["decision"])
                    for row in report["selected_file"] if "tool" in row}
            expected = {tool.split("__")[-1]: ("allowed", "blocked", "Blocked.") if tool in deny else
                        ("allowed", "allowed", "Already approved.") for tool in (MAIL, COMMENT)}
            self.assertEqual(rows, expected)

    # Why: #1908
    def test_replies_and_forward_have_separate_text_routes_with_prerequisites(self):
        folder = self.project(["mcp__post__reply", "mcp__post__forward", "mcp__repo__add_reply_to_pull_request_comment"])
        report = self.scan(folder)
        summaries = {row["tool"]: row["summary"] for row in report["selected_file"] if "tool" in row}
        for tool, needs in (("reply", "existing message"), ("forward", "existing message"),
                            ("add_reply_to_pull_request_comment", "existing comment")):
            self.assertIn(needs, summaries.get(tool, ""))
