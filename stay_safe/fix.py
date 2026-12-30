import json
import sys
import termios

from . import chalkbadger_data, cli, fix_files, mcp_advisories
from .fix_json import asks, check_home, parse
from .provenance import Inventory
from .short_report import command_without_options, fix_rules, short_lines


def confirm():
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    print("Type yes to confirm, or press Enter to skip: ", end="", flush=True)
    return sys.stdin.readline()


def scan(args):
    shared = Inventory()
    advisories = mcp_advisories.load(None, shared)
    runs = cli.discover_runs(args, [], advisories=advisories, fixing=True)
    chalkbadger_data.check(runs)
    for report, _ in runs:
        report["sources"].extend(shared.entries)
    return runs


def current(home):
    check_home(home)
    if not home.is_dir():
        home.parent.stat()
        return None
    with fix_files.directory(None, home) as fd:
        fix_files.check_folder(home, fd)
        return fix_files.snapshot(fd)


def review(args, home):
    original = current(home)
    existing = asks(parse(original[0])[1]) if original else []
    runs = scan(args)
    rules = [rule for rule in fix_rules(runs) if rule not in existing]
    approved = []
    if rules:
        if original and original[2] & 0o777 != 0o600:
            print("Saving changes sets user settings permissions to 0600.")
        print("User rules apply across projects that load them. A saved rule cannot guarantee a live prompt.")
    for number, rule in enumerate(rules, 1):
        if current(home) != original:
            raise ValueError
        print(f"{number} of {len(rules)}: Add {json.dumps(rule)} to permissions.ask in {home / fix_files.TARGET}?")
        reply = confirm()
        if not reply:
            break
        if reply == "yes\n":
            approved.append(rule)
    if approved:
        fix_files.save(home, original, approved)
        print(f"Saved {json.dumps(approved)} in {home / fix_files.TARGET}. Undo: {command_without_options()} fix --undo")
    else:
        print("No changes.")
    after = scan(args)
    print("\n".join(short_lines(after)[0]))
    if any(report["risks"] or report["inspection_gaps"] for report, _ in after):
        print(f"For remaining findings, change this by hand. See {command_without_options()} --full.")
    return 2 if any(report["inspection_gaps"] for report, _ in after) else 0


def run(args, undo):
    try:
        home, _, status = cli.claude_home()
        if home is None or status not in ("missing", "directory"):
            raise ValueError
        check_home(home)
        return fix_files.undo(home, confirm) if undo else review(args, home)
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt, KeyError, AttributeError):
        print("Stopped. Check user settings and any private backup before retrying.")
        return 1
