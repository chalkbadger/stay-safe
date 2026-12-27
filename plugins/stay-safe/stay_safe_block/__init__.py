import argparse
import json
import os
import re
import sys
import tempfile

from stay_safe import chalkbadger_data, cli
from stay_safe.codex import MAX_BYTES, bounded_descriptor, invalid_json_constant, open_input
from stay_safe.mcp_advisories import unique_object


KEY = "deniedMcpServers"


def settings(path):
    try:
        raw, _, reason = bounded_descriptor(open_input(path), MAX_BYTES, single_link=True)
    except FileNotFoundError:
        return None, {}
    if reason:
        raise ValueError
    text = raw.decode("utf-8")
    data = json.loads(text, parse_constant=invalid_json_constant, object_pairs_hook=unique_object)
    if not isinstance(data, dict) or not isinstance(data.get(KEY, []), list):
        raise ValueError
    return text, data


def append(text, data, entry):
    text = text or "{}"
    value = json.dumps(entry)
    if KEY not in data:
        offset = text.rindex("}")
        addition = ("," if data else "") + json.dumps(KEY) + ": [" + value + "]"
    else:
        decoder = json.JSONDecoder()
        whitespace = re.compile(r"\s*")
        offset = text.index("{") + 1
        while True:
            key, end = decoder.raw_decode(text, whitespace.match(text, offset).end())
            start = text.index(":", end) + 1
            _, end = decoder.raw_decode(text, whitespace.match(text, start).end())
            if key == KEY:
                offset = end - 1
                break
            offset = text.index(",", end) + 1
        addition = ("," if data[KEY] else "") + value
    result = (text[:offset] + addition + text[offset:]).encode("utf-8")
    if len(result) > MAX_BYTES:
        raise ValueError
    return result


def save(path, original, updated):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(updated)
        if settings(path)[0] != original:
            raise ValueError
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def confirm():
    if os.name == "nt":
        import msvcrt
        while msvcrt.kbhit():
            msvcrt.getwch()
    else:
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    print("Type yes to add this entry, or press Enter to skip: ", end="", flush=True)
    return sys.stdin.readline() == "yes\n"


def review(offline):
    home, label, status = cli.claude_home()
    if status != "directory" or not home.is_absolute() or home.is_symlink():
        raise ValueError
    path = home / "settings.json"
    starts = {}
    runs = cli.discovered_agent_reports(argparse.Namespace(workspace=None), ["claude"], check_launcher=False,
                                        advisories=None, private_starts=starts)
    chalkbadger_data.check(runs, download=not offline)
    report, _ = runs[0]
    if any(gap.startswith(chalkbadger_data.GAP_PREFIX) for gap in report["inspection_gaps"]):
        print("Could not check public data. No changes.")
        return 1
    offered = False
    for server in chalkbadger_data.package_servers(report):
        warning = chalkbadger_data.block_warning(server)
        entry = starts.get(server["id"])
        if not warning or not entry:
            continue
        original, data = settings(path)
        if entry in data.get(KEY, []):
            continue
        updated = append(original, data, entry)
        offered = True
        print(f'{warning["id"]} ({report["chalkbadger_data"]["published"]}). '
              f'Add to {KEY} in {label}/settings.json for all projects?')
        print(json.dumps(entry), flush=True)
        print("Starts next session. This cannot undo code that already ran. A changed command or argument gets past it.", flush=True)
        if not confirm():
            print("Skipped.")
            continue
        save(path, original, updated)
        print(f"Added. To undo, remove only the entry above from {KEY} in {label}/settings.json.")
    if not offered:
        print("No new exact blocks for open warnings.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Privately review Claude Code MCP blocks.")
    parser.add_argument("--offline", action="store_true", help="Use the bundled warning data.")
    args = parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.environ.get("CLAUDECODE"):
        print("Run stay-safe-block in a separate private terminal outside Claude Code.")
        return 1
    try:
        return review(args.offline)
    except (OSError, ValueError, RecursionError, KeyboardInterrupt):
        print("Stopped. Check the Claude Code configuration directory and user settings before retrying.")
        return 1
