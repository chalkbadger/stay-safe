import errno
import sys
import termios

from . import chalkbadger_data, cli, fix_files, mcp_advisories
from .claude_report_context import HARNESS, LOCAL_PLACES, series
from .claude_report_finding_text import blocked_allowance
from .claude_report_opening import group_claude_findings
from .fix_json import asks, check_home, parse
from .provenance import Inventory
from .report import count
from .short_report import PROJECT_SCRIPT_WARNING, UNRATED_PREFIX, action_list, claude_actions
from .short_report import command_without_options, fix_groups, short_lines


def confirm():
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    print("Make this change? Type yes, or press Enter to skip: ", end="", flush=True)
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


def question(number, total, title, rules, target):
    commands = [rule[5:-1].removesuffix(":*").removesuffix("*").rstrip() for rule in rules]
    print(f"\n{number} of {total}. Your agent can {title.lower()} without asking you.")
    print(f"Change: ask me before {series(commands, ' and ')} commands")
    print(f"        adds {series(rules, ' and ')} to permissions.ask in {target}")


def web_approval(risk):
    return (risk["rule"] == "network_access" and not blocked_allowance(risk)
            and risk.get("configured_evidence", [])[:2] == ["tool: WebFetch", "every address"])


def other_findings(report, actions):
    if report["harness"] != HARNESS:
        covered = {number for _, item in actions for number in item["ids"]}
        return len(report["risks"]) - len(covered)

    def listed(risk):
        if web_approval(risk):
            return True
        source = risk["entry"].partition(":")[0]
        if risk["rule"] == "known_worm_hook":
            return True
        if source in report["_settings_that_may_not_load"] and risk["rule"] != "configured_program":
            return False
        hooks = report["_hooks"].get(risk["entry"], {})
        return (risk.get("_unrated") or risk.get("_project_script")
                or any(claude_actions(risk, hooks, report["_implicit_auto"])))

    _, findings, approvals = group_claude_findings(report["risks"])
    return sum(not any(listed(item) for item in approvals.get(id(risk), (risk,))) for risk in findings)


def outcome(groups, after):
    remaining = {}
    manual = {}
    unread = False
    other = 0
    full = command_without_options()
    for report, files in after:
        claude = report["harness"] == HARNESS
        if claude:
            for line in report.get("_login_warnings", ()):
                print(line)
            if report.get("_private_requested"):
                full += " --include-private"
            unread = any(item["status"] == "skipped" and item["source"].endswith(("settings.json", "settings.local.json"))
                         for item in report["sources"])
            if any(web_approval(risk) for risk in report["risks"]):
                manual["Fetch web pages"] = "fetch any web page (you approved it)"
        actions = action_list([(report, files)])[0]
        other += other_findings(report, actions)
        for (_, title), item in actions:
            if claude:
                matched = [key for key, rules in groups.items() if key == title or set(rules).intersection(item.get("fix", ()))]
                if matched:
                    for key in matched:
                        remaining.setdefault(key, []).append(title)
                    continue
            label = title if claude else "Codex: " + title
            manual.setdefault(label, label + (f" ({item['reason']})" if item["reason"] else ""))
    if groups:
        print(f"\nBefore: {count(len(groups), 'risky thing', 'risky things')} without asking")
        if unread:
            print("Now:    Couldn't check all the original risks.")
        else:
            print(f"Now:    {len(remaining)} of those {len(groups)}")
        for titles in remaining.values():
            print("        " + series(titles, " and "))
    if manual:
        print("Still open, change by hand: " + "\n                            ".join(manual.values()))
    for line in short_lines(after)[0]:
        if (line.startswith(("Not checked:", "Startup flags:", "We can't tell", "Couldn't read", UNRATED_PREFIX))
                or line == PROJECT_SCRIPT_WARNING or "can't tell how risky" in line):
            print(line)
    for report, files in after:
        for gap in report["inspection_gaps"]:
            if gap in LOCAL_PLACES:
                print(f"Not checked: .claude/settings.local.json in the {LOCAL_PLACES[gap]}.")
            else:
                source, separator, detail = gap.partition(": ")
                print("  " + files.get(source, source) + separator + detail)
    if other:
        print(f"{count(other, 'other finding', 'other findings')}: {full} --full")
    elif not groups or manual.keys() - {"Fetch web pages"}:
        print(f"To change this by hand, see {full} --full.")


def review(args, home, label, write):
    original = current(home)
    existing = asks(parse(original[0])[1]) if original else []
    groups = fix_groups(scan(args), existing)
    target = f"{label}/{fix_files.TARGET}"
    approved = []
    if groups:
        print("These changes apply in projects that load your user settings.")
        if original and original[2] & 0o777 != 0o600:
            print("Only you will be able to read the settings file afterward.")
    for number, (title, rules) in enumerate(groups.items(), 1):
        if current(home) != original:
            raise fix_files.Refusal(fix_files.CHANGED)
        question(number, len(groups), title, rules, target)
        reply = confirm()
        if not reply:
            break
        if reply == "yes\n":
            approved.append(rules)
    if approved:
        fix_files.save(home, original, [rule for rules in approved for rule in rules], write)
        print(f"Saved in {target}.")
        backup = "Backed up your settings." if original else "Recorded that you had no settings file."
        print(f"{backup} Made {count(len(approved), 'change', 'changes')}. Checking again...")
    else:
        print("No changes.")
    try:
        after = scan(args)
        outcome(groups, after)
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt, KeyError, AttributeError):
        status = "Your approved changes were saved." if approved else "Nothing was changed."
        print(f"Stopped. {status} The rescan did not finish. Run {command_without_options()} --full.")
        return 1
    if approved:
        print(f"\nUndo:   {command_without_options()} fix --undo")
    return 2 if any(report["inspection_gaps"] for report, _ in after) else 0


def run(args, undo):
    home, label, status = cli.claude_home()
    target = f"{label}/{fix_files.TARGET}"
    write = fix_files.WriteStatus()
    try:
        if home is None or status not in ("missing", "directory"):
            raise fix_files.Refusal("has no accessible settings directory.")
        if home.is_absolute() and home.resolve() != home:
            raise fix_files.Refusal("uses a linked directory. This command only edits a regular file.")
        check_home(home)
        return fix_files.undo(home, label, confirm, write) if undo else review(args, home, label, write)
    except fix_files.UnconfirmedWrite:
        print(f"Stopped during installation. Check {target} and the private backup before retrying.")
        return 1
    except fix_files.Refusal as error:
        reason = str(error)
    except OSError as error:
        if error.errno in (errno.ENOSPC, errno.EDQUOT, errno.EFBIG):
            reason = "could not be saved. Check the available space and file size limits."
        elif error.errno == errno.EROFS:
            reason = "is on a read-only filesystem."
        else:
            reason = "or its private backup could not be read or written safely."
    except KeyboardInterrupt:
        reason = "was left alone after interruption."
    except (ValueError, RuntimeError, KeyError, AttributeError):
        reason = "or its recovery record could not be verified."
    if write.installed:
        result = f"Removed the confirmed rules from {target}." if undo else f"Saved the confirmed rules in {target}."
        print(f"Stopped after installation. {result}")
        return 1
    print(f"Stopped. stay-safe did not change your settings. {target} {reason}")
    print(f"To change it by hand, see {command_without_options()} --full.")
    return 1
