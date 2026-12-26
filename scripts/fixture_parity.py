import json
from pathlib import Path
import re
import sys

from stay_safe.claude_launcher import UNKNOWN as LAUNCHER_NOTE
from stay_safe.claude_report import MANAGED_POLICY_SCOPE, WINDOWS_MANAGED_POLICY_SCOPE, WINDOWS_SANDBOX
from stay_safe.report import OVERRIDE_SCOPE, SYSTEM_REQUIREMENTS_SCOPE


PROJECT = ("package.json", "Makefile", ".vscode/tasks.json", "GEMINI.md", ".gemini/settings.json")
GUARD = ("~/.local/share/agent-launch-guard/agent-launch-guard", "~/.bashrc", "~/.zshrc",
         "~/.profile", "~/.config/fish/conf.d/agent-launch-guard.fish")
LEGACY = "/etc/codex/managed_config.toml"
LAUNCHER = "Claude Code launcher version"
SETTING = "Set `sandbox.enabled`"
WINDOWS_SETTING = "In WSL2, set `sandbox.enabled`"
DETAIL = ("the sandbox applies your `Read` deny rules to commands. Claude can't retry "
          "outside it, and Claude Code stops when the sandbox can't start.")


class FixtureMismatch(Exception):
    pass


def expected_sources(windows, depth):
    hooks = ["~/.codex/hooks.json", "/etc/codex/hooks.json", "~/.codex/environments.toml"]
    codex = [*hooks, LEGACY] if windows else ["/etc/codex/requirements.toml", LEGACY, *hooks]
    codex += ["~/.codex/config.toml", "~/.codex/rules/default.rules", "Codex home: AGENTS.override.md",
              "Codex home: AGENTS.md", "Current folder: AGENTS.override.md", "Current folder: AGENTS.md", *PROJECT]
    parents = ["../" * level for level in range(1, depth + 1)]
    settings = [".claude/settings.json", ".claude/settings.local.json"]
    claude = [*settings, ".mcp.json"]
    claude.extend(parent + ".mcp.json" for parent in parents)
    claude.extend(parent + name for parent in parents for name in settings)
    for parent in ["", *parents]:
        claude.extend(parent + name for name in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md",
                                                 "AGENTS.md", ".claude/AGENTS.md"))
    claude += [*PROJECT, "~/.claude/settings.json", "~/.claude.json", "managed-settings.json"]
    if windows:
        claude += ["HKLM managed settings", "HKCU managed settings"]
    else:
        codex.extend(GUARD)
        claude += ["managed-mcp.json", LAUNCHER, *GUARD]
    return codex, claude


def expected_entry(name):
    if name == LAUNCHER:
        return {"source": name, "status": "skipped", "reason": "Could not identify a native launcher version."}
    status = "read" if name in ("~/.codex/config.toml", "~/.claude/settings.json") else "missing"
    return {"source": name, "status": status}


def align_sources(reports, windows, depths):
    expected = expected_sources(windows, depths[windows])
    other = expected_sources(not windows, depths[not windows])
    for agent, report, names, counterpart in zip(("Codex", "Claude Code"), reports, expected, other):
        if report["sources"] != [expected_entry(name) for name in names]:
            raise FixtureMismatch(f"{agent} source inventory differs")
        entries = {entry["source"]: entry for entry in report["sources"]}
        for name in counterpart:
            if name not in entries:
                entries[name] = expected_entry(name)
        report["sources"] = [entries[name] for name in sorted(entries)]


def section(text, heading):
    parts = ("\n" + text).split("\n" + heading + "\n")
    if len(parts) != 2:
        raise FixtureMismatch("expected one guidance section")
    return re.split(r"^#{1,3} ", parts[1], maxsplit=1, flags=re.M)[0]


def markdown_report(text, windows):
    overview = section(text, "## What to change")
    finding = section(text, "### Claude Code finding 2")
    setting = WINDOWS_SETTING if windows else SETTING
    detail = "*What to do:* " + ("In WSL2, " if windows else "With these settings, ") + DETAIL
    steps = [line for line in overview.splitlines() if line.startswith("2. ")]
    if (len(steps) != 1 or not steps[0].startswith("2. " + setting)
            or not steps[0].endswith("Covers [finding 2](#claude-code-finding-2).")
            or [line for line in finding.splitlines() if line.startswith("*What to do:*")] != [detail]
            or text.count(detail) != 1 or text.count(steps[0]) != 1
            or text.count(WINDOWS_SANDBOX) != int(windows)
            or finding.count(WINDOWS_SANDBOX) != int(windows)):
        raise FixtureMismatch("sandbox guidance differs")
    if windows:
        text = text.replace(steps[0], steps[0].replace(WINDOWS_SETTING, SETTING, 1), 1)
        text = text.replace(detail, "*What to do:* With these settings, " + DETAIL, 1)
        text = text.replace(" " + WINDOWS_SANDBOX, "", 1)
    else:
        launcher_line = f"- {LAUNCHER_NOTE}\n"
        if text.count(launcher_line) != 1:
            raise FixtureMismatch("launcher note differs")
        text = text.replace(launcher_line, "")
    text = re.sub(r"^### System requirements(?: scope)?\n.*?(?=^## )", "", text, flags=re.M | re.S)
    for line in (MANAGED_POLICY_SCOPE, WINDOWS_MANAGED_POLICY_SCOPE, "Managed policies are outside this scan."):
        text = text.replace(f"- {line}\n", "")
    return text


def json_report(data, windows, depths):
    codex, claude = data["reports"]
    align_sources(data["reports"], windows, depths)
    if not windows and claude.pop("launcher_version_note") != LAUNCHER_NOTE:
        raise FixtureMismatch("launcher note differs")
    codex.pop("system_requirements", None)
    codex["scope"] = [line.replace(OVERRIDE_SCOPE + ", managed policies", OVERRIDE_SCOPE)
                      for line in codex["scope"] if line != SYSTEM_REQUIREMENTS_SCOPE]
    claude["scope"] = [line for line in claude["scope"]
                       if line not in (MANAGED_POLICY_SCOPE, WINDOWS_MANAGED_POLICY_SCOPE)]
    risk, = [risk for risk in claude["risks"] if risk["rule"] == "unsandboxed_reads"]
    if (not risk["advice"].startswith(WINDOWS_SETTING if windows else SETTING)
            or risk["explanation"].count(WINDOWS_SANDBOX) != int(windows)):
        raise FixtureMismatch("sandbox guidance differs")
    if windows:
        risk["advice"] = risk["advice"].replace(WINDOWS_SETTING, SETTING, 1)
        risk["explanation"] = risk["explanation"].replace(" " + WINDOWS_SANDBOX, "", 1)
    return json.dumps(data, indent=2) + "\n"


def captured_depth(folder):
    value = (folder / "depth.txt").read_text(encoding="ascii")
    if not re.fullmatch("[1-9][0-9]*", value):
        raise FixtureMismatch("invalid project depth")
    depth = int(value)
    if depth * depth > (folder / "fixture.json").stat().st_size:
        raise FixtureMismatch("invalid project depth")
    return depth


def main():
    failed = False
    folders = {platform: Path("reports") / f"fixture-{platform}" for platform in ("linux", "windows")}
    depths = {}
    for platform, folder in folders.items():
        try:
            depths[platform == "windows"] = captured_depth(folder)
        except (OSError, ValueError, FixtureMismatch):
            print(f"Invalid {platform} project depth", file=sys.stderr)
            failed = True
    for platform, folder in folders.items():
        for extension in ("md", "json"):
            try:
                text = (folder / f"fixture.{extension}").read_text(encoding="utf-8")
                windows = platform == "windows"
                if extension == "md":
                    result = markdown_report(text, windows)
                else:
                    if len(depths) != 2:
                        continue
                    result = json_report(json.loads(text), windows, depths)
                Path(f"{platform}.{extension}").write_text(result, encoding="utf-8")
            except FixtureMismatch as error:
                print(f"{platform} fixture.{extension}: {error}", file=sys.stderr)
                failed = True
            except (OSError, ValueError, TypeError, AttributeError, KeyError):
                print(f"Unexpected {platform} fixture.{extension}", file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
