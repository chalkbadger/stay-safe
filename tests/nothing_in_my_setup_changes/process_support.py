import json
import subprocess
import sys

from tests.support import FIRST, agent_home, copy_checkout, fixture_pythonpath, full_report_args, hang_guard

STARTS = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
          "os.startfile")
NETWORK = ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
           "socket.getnameinfo", "socket.sendto", "socket.bind")
TRAP = """
import io
import json
import sys

STARTS = %r
record = {"started": [], "status": None}


def trap(event, args):
    if event in STARTS:
        record["started"].append(event)
        raise RuntimeError(event)


if sys.argv[2:] == ["--check-env"]:
    sys.stdin = io.StringIO("Show matching names\\n")
    sys.stdin.isatty = sys.stdout.isatty = lambda: True
sys.addaudithook(trap)
from stay_safe.cli import main
try:
    record["status"] = main(sys.argv[2:])
except SystemExit as error:
    record["status"] = error.code
finally:
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(json.dumps(record))
"""
CLAUDE_USER = {
    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "seed-user-hook"}]}]},
    "statusLine": {"type": "command", "command": "seed-status-line"},
}
CLAUDE_PROJECT = {
    "enableAllProjectMcpServers": True,
    "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "seed-project-hook"}]}]},
}
MCP_JSON = {"mcpServers": {"files": {"command": "seed-mcp-server", "args": ["--root", "."]}}}
RULES = 'prefix_rule(pattern=["seed-rule-program"], decision="allow")\n'


def setup_with_programs(root):
    home = agent_home(root, codex=FIRST, claude=json.dumps(CLAUDE_USER))
    project = root / "project"
    (project / ".claude").mkdir(parents=True)
    (project / ".claude" / "settings.json").write_text(json.dumps(CLAUDE_PROJECT), encoding="utf-8")
    (project / ".mcp.json").write_text(json.dumps(MCP_JSON), encoding="utf-8")
    rules = home / ".codex" / "rules" / "default.rules"
    rules.parent.mkdir()
    rules.write_text(RULES, encoding="utf-8")
    return home, project, rules, copy_checkout(root / "checkout")


def trapped_run(checkout, home, project, record, *args, env=None, forbid_network=False):
    trap = TRAP % (STARTS + NETWORK if forbid_network else STARTS,)
    run = subprocess.run([sys.executable, "-B", "-c", trap, str(record), *full_report_args(args)], cwd=project,
                         env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(checkout), "BROWSER": "seed-browser", **(env or {})},
                         capture_output=True, text=True, timeout=hang_guard())
    return run, json.loads(record.read_text(encoding="utf-8"))
