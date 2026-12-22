"""Ask before a directly matched Bash worktree removal."""

import json
import re
import sys

DIRECT_REMOVAL = re.compile(r"[ \t]*git[ \t]+worktree[ \t]+remove(?:[ \t]|$)")
REASON = ("Removing this Git worktree may delete ignored files. Check for files you want to keep before proceeding. "
          "https://github.com/chalkbadger/stay-safe/blob/main/incidents/worktree-cb7c90.md")


def main():
    try:
        event = json.load(sys.stdin)
        command = event["tool_input"]["command"]
        if event["hook_event_name"] != "PreToolUse" or event["tool_name"] != "Bash" or not isinstance(command, str):
            return 1
    except (KeyError, TypeError, ValueError):
        return 1

    # Claude Code's if matcher also considers subcommands. Limit this guard to direct calls.
    if DIRECT_REMOVAL.match(command):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": REASON,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
