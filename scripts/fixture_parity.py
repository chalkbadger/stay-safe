import json
from pathlib import Path
import re
import sys

from stay_safe.claude_launcher import UNKNOWN as LAUNCHER_NOTE
from stay_safe.claude_report import MANAGED_POLICY_SCOPE, WINDOWS_MANAGED_POLICY_SCOPE, WINDOWS_SANDBOX
from stay_safe.report import OVERRIDE_SCOPE, SYSTEM_REQUIREMENTS_SCOPE


LAUNCHER = "Claude Code launcher version"
SETTING = "Set `sandbox.enabled`"
WINDOWS_SETTING = "In WSL2, set `sandbox.enabled`"
DETAIL = ("With this fix, the sandbox applies `Read` deny rules to commands (Windows: WSL2 only), "
          "and Claude Code can't retry outside it or start without it.")


class FixtureMismatch(Exception):
    pass


def section(text, heading):
    parts = ("\n" + text).split("\n" + heading + "\n")
    if len(parts) != 2:
        raise FixtureMismatch("expected one guidance section")
    return re.split(r"^#{1,3} ", parts[1], maxsplit=1, flags=re.M)[0]


def markdown_report(text, windows):
    overview = section(text, "## What to change")
    finding = section(text, "### Claude Code finding 2")
    setting = ("In WSL2, use" if windows else "Use") + " the sandbox settings below in `~/.claude/settings.json`"
    detail = "*What to do:* " + DETAIL
    steps = [line for line in overview.splitlines() if line.startswith("2. ")]
    if (len(steps) != 1 or not steps[0].startswith("2. " + setting)
            or not steps[0].endswith("Covers [finding 2](#claude-code-finding-2).")
            or [line for line in finding.splitlines() if line.startswith("*What to do:*")] != [detail]
            or text.count(detail) != 1 or text.count(steps[0]) != 1
            or text.count(WINDOWS_SANDBOX) != int(windows)
            or finding.count(WINDOWS_SANDBOX) != int(windows)):
        raise FixtureMismatch("sandbox guidance differs")
    if windows:
        text = text.replace(steps[0], steps[0].replace("In WSL2, use", "Use", 1), 1)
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


def json_report(data, windows):
    codex, claude = data["reports"]
    if codex["sources"] != [{"source": "~/.codex/config.toml", "status": "read"}]:
        raise FixtureMismatch("Codex source inventory differs")
    if not windows:
        launcher = {"source": LAUNCHER, "status": "skipped", "reason": "Could not identify a native launcher version."}
        if not claude["sources"] or claude["sources"].pop() != launcher:
            raise FixtureMismatch("Claude Code source inventory differs")
    if claude["sources"] != [{"source": "~/.claude/settings.json", "status": "read"}]:
        raise FixtureMismatch("Claude Code source inventory differs")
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


def main():
    failed = False
    folders = {platform: Path("reports") / f"fixture-{platform}" for platform in ("linux", "windows")}
    for platform, folder in folders.items():
        for extension in ("md", "json"):
            try:
                text = (folder / f"fixture.{extension}").read_text(encoding="utf-8")
                windows = platform == "windows"
                if extension == "md":
                    result = markdown_report(text, windows)
                else:
                    result = json_report(json.loads(text), windows)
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
