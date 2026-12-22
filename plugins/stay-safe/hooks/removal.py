import json
import re
import sys

DIRECT_REMOVAL = re.compile(r"[ \t]*git[ \t]+worktree[ \t]+remove(?:[ \t]|$)")
SHELL_BOUNDARY = re.compile(
    r"""\\[\s\S]|'[^']*(?:'|$)|"(?:\\[\s\S]|[^"\\])*(?:"|$)|`(?:\\[\s\S]|[^`\\])*(?:`|$)"""
    r"|(?<![^ \t\n;&|])#[^\n]*|<<|>\||[<>]&|&>>?|\$\{|[(){}]|&&?|\|[|&]?|;;&?|;&|[;\n]"
)
SEPARATORS = {"&", "&&", "||", "|", "|&", ";", "\n"}
NESTED_END = {"(": ")", "${": "}", "{": "}"}

REASON = ("Removing this Git worktree may delete ignored files. Check for files you want to keep before proceeding. "
          "https://github.com/chalkbadger/stay-safe/blob/main/incidents/worktree-cb7c90.md")


def has_direct_removal(command):
    if DIRECT_REMOVAL.match(command):
        return True
    nested = []
    for boundary in SHELL_BOUNDARY.finditer(command):
        token = boundary.group()
        if token in NESTED_END:
            nested.append(NESTED_END[token])
        elif nested and token == nested[-1]:
            nested.pop()
        elif token == "<<":
            return False
        elif not nested and token in SEPARATORS and DIRECT_REMOVAL.match(command, boundary.end()):
            return True
    return False


def main():
    try:
        event = json.load(sys.stdin)
        command = event["tool_input"]["command"]
        if event["hook_event_name"] != "PreToolUse" or event["tool_name"] != "Bash" or not isinstance(command, str):
            return 1
    except (KeyError, TypeError, ValueError):
        return 1

    if has_direct_removal(command):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": REASON,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
