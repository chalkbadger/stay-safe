"""Six synthetic regression cases drawn from the pilot. No repository code is executed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def scan(folder, agent, sample):
    home = folder / "home"
    home.mkdir(exist_ok=True)
    path = folder / (".claude/settings.json" if agent == "claude" else ".codex/config.toml")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(sample) if agent == "claude" else sample, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-m", "stay_safe", "--agent", agent, "--config", str(path), "--format", "json"],
        cwd=ROOT, env={"HOME": str(home), "PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, timeout=30, check=False,
    )
    assert proc.returncode in (0, 2), "Scanner crashed or rejected the invocation"
    report = json.loads(proc.stdout)
    assert bool(report["inspection_gaps"]) == (proc.returncode == 2)
    return report


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for event, matcher in [("SessionStart", "startup"), ("PostToolUse", "Edit|Write")]:
            report = scan(folder, "claude", {"hooks": {event: [{
                "matcher": matcher, "hooks": [{"type": "command", "command": "placeholder-never-executed"}]
            }]}})
            programs = [r for r in report["risks"] if r["rule"] == "configured_program"]
            assert len(programs) == 1
            assert any(e.startswith(event + ":") for e in programs[0]["configured_evidence"])
            assert "placeholder-never-executed" not in json.dumps(report)
            print("PASS", event, "command classified and withheld")

        report = scan(folder, "claude", {"permissions": {
            "allow": ["Bash(*)"], "ask": ["Bash(git commit *)"]}})
        approvals = [r for r in report["risks"] if r["rule"] == "saved_approval"]
        assert len(approvals) == 1
        assert {"broad: every command", "ask rules present"} <= set(approvals[0]["configured_evidence"])
        print("PASS broad Bash allow and competing ask both visible")

        report = scan(folder, "claude", {"permissions": {
            "allow": ["Bash(git log *)", "Bash(git add *)"]}})
        approvals = [r for r in report["risks"] if r["rule"] == "saved_approval"]
        assert len(approvals) == 2 and all("program: git" in r["configured_evidence"] for r in approvals)
        print("PASS two Git rules counted without exposing arguments")

        report = scan(folder, "claude", {"permissions": {
            "defaultMode": "plan", "allow": ["mcp__example__read"]}})
        assert any("allow contains rules for tools outside reader coverage" in g for g in report["inspection_gaps"])
        print("PASS unsupported MCP allow is reported as a gap")

        report = scan(folder, "codex", """
[mcp_servers.on]
command = "placeholder-never-executed"
[mcp_servers.off]
command = "placeholder-never-executed"
enabled = false
""")
        programs = [r["entry"].partition(":")[2] for r in report["risks"] if r["rule"] == "configured_program"]
        assert programs == ["mcp_servers.on"]
        print("PASS enabled and disabled stdio servers distinguished")


if __name__ == "__main__":
    main()
