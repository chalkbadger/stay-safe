import os

from . import claude
from .claude import SANDBOX_PRECEDENCE_START, DOTTED, ADDITIONAL_DIRECTORIES, ALLOW_WRITE, EXCLUDED_COMMANDS_FIELD, PADDED_DENY_PATH
from .rules import ALLOWED_DOMAINS, BROAD_WRITES, EXCLUDED_COMMANDS, SOCKETS, UNIX_SOCKET
from pathlib import Path, PurePosixPath
from .claude_report_context import LOCAL_GAPS, series
from .claude_report_finding_text import NO_UNSANDBOXED, WHY


def bash_write_fixes(sandbox, has_deny_write):
    conditions = ((not has_deny_write, DENY_WRITE_ADVICE),
                  (not sandbox.get("on"), TURN_ON),
                  (not sandbox.get("retries_off"), f"set {NO_UNSANDBOXED}"),
                  (sandbox.get("files_off"), FILES_ON))
    return [advice for missing, advice in conditions if missing]


def whole_bash_deny(sources, entries):
    for source in sources:
        for entry in entries.values():
            if entry["source"] == source and entry["kind"] == "deny rule" and "tool: Bash" in entry["observations"]:
                return source, entry["name"].rsplit(".", 1)[1]
    return None


def sandbox_setting(name, sources, entries, gaps):
    field = f"sandbox.{name}"
    for source in reversed(sources):
        entry = entries.get(f"{source}:{field}")
        if entry:
            return entry["observations"][0], source
        if (f"{source}: {field} has an invalid boolean; its behavior is unknown." in gaps
                or f"{source}: sandbox must be a table." in gaps):
            return "invalid", source
    return "unset", None


def sandbox_switch_edit(name, wanted, sources, entries, gaps):
    value, source = sandbox_setting(name, sources, entries, gaps)
    if value == wanted:
        return None
    entry = entries.get(f"{source}:sandbox.{name}", {})
    if source is None:
        _, enabled_source = sandbox_setting("enabled", sources, entries, gaps)
        entry = entries.get(f"{enabled_source}:sandbox.enabled", {})
    if path := entry.get("configured_in"):
        return f"ask your administrator to set `sandbox.{name}` to `{wanted}` in `{path}`"
    return None


def sandbox_off_sources(snapshots, discovered, entries, gaps, sources_read):
    summaries = []
    for sources in snapshots:
        enabled, source = sandbox_setting("enabled", sources, entries, gaps)
        if enabled == "false" or (discovered and enabled == "false (default)" and source in sources_read):
            summaries.append((None if discovered else sources[0], source if enabled == "false" else None))
    return summaries


READ_KINDS = (("ssh", "`~/.ssh`", "~/.ssh"), ("aws", "`~/.aws`", "~/.aws"),
              ("env", "`.env` files in your home folder", "~/**/.env"),
              ("project", "`.env` files in this project", "**/.env"))
PROJECT_PATTERN_ADVICE = ("A wildcard character in the project path can change what the sandbox matches. "
                          "Rename the affected folder or move the project to a path without wildcards, then rescan.")
READ_EXCEPTION_ADVICE = ("Remove or narrow the later `Read(!…)` exception in your project's `permissions.deny` "
                         "if it allows reads of `.env` files.")
OUTSIDE_READS = ("stay-safe doesn't count `permissions.blockReadsOutsideWorkingDirectories` as blocking these reads: "
                 "a user reported that on macOS it didn't stop a sandboxed program from reading outside the project.")


def project_place():
    try:
        if os.environ.get("HOME") == "":
            return "?"
        home, folder = Path.home().resolve(), Path(".").resolve()
    except (OSError, RuntimeError):
        return "?"
    if folder == home or home not in folder.parents:
        return "outside"
    return "~/" + "/".join(folder.relative_to(home).parts)


def sandbox_read_blocks(snapshots, discovered, entries, gaps, proposal, place=None, *, settings_that_may_not_load=()):
    if not discovered:
        place = None
    sentences = []
    wildcard = False
    advice = []
    for sources in snapshots:
        enabled, origin = sandbox_setting("enabled", sources, entries, gaps)
        facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources
                 if f"{source}:sandbox_reads" in entries]
        if enabled != "true":
            for source in sources:
                if edit := proposal.enabling.get(source):
                    advice.extend(enabling_advice(proposal, source, edit, facts, place))
            continue
        subject = "These settings turn" if discovered else f"`{sources[0]}` turns"
        if origin.startswith(claude.MANAGED_POLICY_SOURCE) and any(
                entries.get(f"{source}:sandbox.enabled", {}).get("observations") == ["false"] for source in sources):
            subject = "Managed policy turns"
        dependencies = {origin, *(source for source in sources if f"{source}:sandbox_reads" in entries)}
        wildcard |= any(fact["wildcard"] or ("project_pattern", False) in fact["deny"] + fact["credential_deny"]
                        for fact in facts)
        sentence = read_block_sentence(subject, facts, place or None, proposal, sources, origin)
        if (dependencies.intersection(settings_that_may_not_load)
                or any(source and source.startswith(claude.MANAGED_POLICY_SOURCE) for source in dependencies)):
            sentence = f"As configured, {sentence[0].lower()}{sentence[1:]}"
        sentences.append(sentence)
    if sentences:
        sentences[-1] += (" Claude Code v2.1.341+ hides SSH and AWS credentials from sandboxed commands by default "
                          "[with exceptions](https://code.claude.com/docs/en/sandbox-reference.md#credentials-hidden-by-default).")
        if wildcard:
            sentences[-1] += (" On [Linux and WSL2](https://code.claude.com/docs/en/settings-reference.md"
                              "#where-wildcards-work-in-sandbox-paths), wildcards except a trailing `/**` must "
                              "follow the first directory of the full path.")
    return sentences + advice


def enabling_advice(proposal, source, edit, facts, place):
    if any(fact["disabled"] is not False and not fact["project"] for fact in facts):
        return ["Check `sandbox.filesystem.disabled` manually before relying on sandbox file limits."]
    status, missing, tools, project = read_recommendations(facts, place, READ_KINDS if place else READ_KINDS[:3])
    rules = eligible_reads(facts, place, missing + tools + ([claude.ENV_READ] if project else []))
    notes = []
    if proposal.locked and rules:
        notes.append(managed_read_advice(rules))
    elif rules:
        if claude.ENV_READ in rules and proposal.scopes.get(source) != "project":
            rules.remove(claude.ENV_READ)
            notes.append("Add `Read(**/.env)` to `permissions.deny` in the project's `.claude/settings.json`.")
        if rules:
            edit["add_examples"]["permissions.deny"] = rules
            proposal.permissions(source, "deny", rules)
    _, placed, unplaced, invalid = read_lists(facts)
    if recommend_home_env(status, placed, unplaced, invalid):
        if not proposal.home_env(source):
            edit["add_examples"]["sandbox.filesystem.denyRead"] = ["~/**/.env"]
    if any(fact["read_exception"] for fact in facts):
        notes.append(READ_EXCEPTION_ADVICE)
    if invalid or placed or unplaced:
        notes.append("Check `sandbox.filesystem.allowRead` manually for exceptions.")
    return notes


def recommend_home_env(status, placed, unplaced, invalid):
    return (status["env"][0] == "missing" and not invalid
            and read_kind("env", [("~/**/.env", False)], placed, unplaced)[0] == "blocked")


def managed_read_advice(rules):
    examples = series([f"`{rule}`" for rule in rules], " and ")
    return f"Ask your administrator about {examples} in managed permissions. Local rules do not apply."


def eligible_reads(facts, place, rules):
    _, placed, unplaced, invalid = read_lists(facts)
    if invalid or any(fact["disabled"] is not False and not fact["project"] for fact in facts):
        return []
    result = []
    for kind, _, path in READ_KINDS:
        rule = f"Read({path}/**)" if kind in ("ssh", "aws") else claude.ENV_READ
        if kind == "env" or rule not in rules:
            continue
        deny = "project" if kind == "project" else path
        if read_status(kind, facts, place, [(deny, False)], placed, unplaced)[0] == "blocked":
            result.append(rule)
    return result


def read_depth(path):
    return 0 if path == "/" else 1 if path == "~" else 2


def deny_covers(path, kind):
    return path in ("/", "~") or path == {"ssh": "~/.ssh", "aws": "~/.aws", "env": "~/**/.env"}[kind]


def reopens(allow, deny, kind):
    if allow in ("/", "~"):
        return read_depth(allow) >= read_depth(deny)
    if kind == "env":
        return True
    return matches_read_folder(allow, kind)


def matches_read_folder(allow, kind, *, fold_case=False):
    folder = allow[2:].partition("/")[0]
    if fold_case:
        folder = folder.casefold()
    return bool(folder and folder != "." and PurePosixPath(f".{kind}").match(folder))


def fixed_folder(allow):
    wild = min((allow.find(char) for char in "*?[" if char in allow), default=-1)
    return allow if wild < 0 else allow[:wild].rpartition("/")[0]


def within(path, folder):
    return folder == "~" or path == folder or path.startswith(folder + "/")


def reopens_project(allow, extent, place):
    if allow in ("/", "~"):
        return read_depth(allow) >= read_depth(extent) and (allow == "/" or place != "outside")
    if place in ("outside", "?"):
        return place == "?"
    folder = fixed_folder(allow)
    if not (within(place, folder) or within(folder, place)):
        return False
    return not (extent == "project" and folder == allow and folder != place and within(place, folder))


def project_kind(facts, place, denies, placed, unplaced):
    covering = [(deny, slash) for deny, slash in denies
                if deny in ("/", "project") or (deny in ("~", "~/**/.env") and place not in ("outside", "?"))]
    if not covering:
        if ("project_pattern", False) in denies:
            return "project_pattern", False, False
        return "bare" if "?a bare `~`" in [deny for deny, _ in denies] else "missing", False, False
    inside = any(fact["project"] and "?a relative path" in fact["allow"] for fact in facts)
    kept = [(slash, extent in ("project", "~/**/.env") and any(covers_project(allow, place) for allow in placed))
            for extent, slash in covering
            if not inside and not any(reopens_project(allow, extent, place) for allow in placed)]
    if not kept:
        return "reopened", False, False
    if [label for label in unplaced if label != "a relative path"]:
        return "allow", False, False
    return "blocked", all(slash for slash, _ in kept), all(wider for _, wider in kept)


def covers_project(allow, place):
    return allow == "/" or (place not in ("outside", "?") and fixed_folder(allow) == allow and within(place, allow))


def them(items):
    return "it" if len(items) == 1 else "them"


def read_kind(kind, denies, placed, unplaced):
    covering = [(deny, slash) for deny, slash in denies if deny_covers(deny, kind)]
    if not covering:
        return "bare" if "?a bare `~`" in [deny for deny, _ in denies] else "missing", False, False
    kept = [(slash, deny == "~/**/.env" and any(allow in ("/", "~") for allow in placed))
            for deny, slash in covering if not any(reopens(allow, deny, kind) for allow in placed)]
    if not kept:
        return "reopened", False, False
    if unplaced:
        return "allow", False, False
    if kind in ("ssh", "aws") and any(
        matches_read_folder(allow, kind, fold_case=True) for allow in placed
    ):
        return "allow_case", False, False
    return "blocked", all(slash for slash, _ in kept), all(wider for _, wider in kept)


DENY_FIELDS = {"deny": "sandbox.filesystem.denyRead", "credential_deny": claude.CREDENTIAL_FILES,
               "read_deny": "permissions.deny"}


def read_lists(facts):
    denies = [deny for fact in facts for field in DENY_FIELDS for deny in fact[field]]
    allows = [path for fact in facts for path in fact["allow"]]
    placed = [path for path in allows if not path.startswith("?")]
    unplaced = list(dict.fromkeys(path[1:] for path in allows if path.startswith("?")))
    return denies, placed, unplaced, any(fact["invalid_allow"] for fact in facts)


def unread_settings(discovered_files, gaps, sources_read):
    unread = [discovered_files[source] for source in discovered_files if source not in sources_read
              and not any(gap.startswith(f"{source}: Settings file was not found") for gap in gaps)]
    if any(gap in LOCAL_GAPS for gap in gaps) and not any(name.endswith("settings.local.json") for name in unread):
        unread.append(".claude/settings.local.json")
    return unread


def sandbox_project_env(discovered_files, entries, gaps, sources_read):
    if not discovered_files:
        return "open"
    sources = [source for source in discovered_files if source in sources_read]
    facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources if f"{source}:sandbox_reads" in entries]
    denies, placed, unplaced, invalid_allow = read_lists(facts)
    status = project_kind(facts, project_place(), denies, placed, unplaced)[0]
    if any(fact["disabled"] is not False and not fact["project"] for fact in facts):
        return "disabled" if status == "blocked" else "disabled_open"
    if sandbox_setting("enabled", sources, entries, gaps)[0] != "true" and status == "blocked":
        return "off"
    if invalid_allow and status in ("blocked", "allow"):
        return "invalid_allow"
    return status if status in ("blocked", "reopened", "allow", "project_pattern") else "open"


def instruction_sandbox(discovered_files, entries, gaps, sources_read):
    sources = [source for source in discovered_files or () if source in sources_read]
    facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources if f"{source}:sandbox_reads" in entries]
    return {"on": sandbox_setting("enabled", sources, entries, gaps)[0] == "true",
            "files_off": any(fact["disabled"] is not False and not fact["project"] for fact in facts),
            "retries_off": sandbox_setting("allowUnsandboxedCommands", sources, entries, gaps)[0] == "false",
            "deny_write": [path for fact in facts for path in fact.get("deny_write", ())],
            "has_deny_write": any(fact["has_deny_write"] for fact in facts),
            "allow_write": any(fact.get("allow_write") for fact in facts),
            "invalid_allow_write": any(fact.get("invalid_allow_write") for fact in facts),
            "domains": any(fact.get("domains") for fact in facts)}


def read_status(kind, facts, place, denies, placed, unplaced):
    if kind == "project":
        return project_kind(facts, place, denies, placed, unplaced)
    return read_kind(kind, denies, placed, unplaced)


def deny_status_by_field(facts, place, kinds, placed, unplaced):
    by_field = {}
    for key, field in DENY_FIELDS.items():
        paths = [path for fact in facts for path in fact[key]]
        if paths:
            by_field[field] = {kind: read_status(kind, facts, place, paths, placed, unplaced)
                               for kind, _, _ in kinds}
    return by_field


def status_fields(by_field, kinds, matches):
    return [field for field, results in by_field.items() if any(matches(results[kind]) for kind in kinds)]


def setting_names(fields, *, short=False):
    names = [f"`{'denyRead' if short and field == DENY_FIELDS['deny'] else field}`" for field in fields]
    return series(names, " and ") if names else ""


def deny_entry_fields(facts, matches, *, short=False):
    fields = [field for key, field in DENY_FIELDS.items()
              if any(matches(path) for fact in facts for path in fact[key])]
    return setting_names(fields, short=short)


def read_recommendations(facts, place, kinds):
    denies, placed, unplaced, invalid_allow = read_lists(facts)
    status = {kind: read_status(kind, facts, place, denies, placed, unplaced) for kind, _, _ in kinds}
    unchecked = [path for fact in facts for path in fact["credential_unchecked"]]
    for kind, result in status.items():
        if (result[0] == "missing"
                and read_status(kind, (), place, unchecked, (), ())[0] == "blocked"):
            status[kind] = "credential_unchecked", False, False
    if place and status["project"][0] == "missing" and any(fact["read_exception"] for fact in facts):
        status["project"] = "exception", False, False
    if invalid_allow:
        status = {kind: ("invalid_allow", False, False) if result[0] == "blocked" else result
                  for kind, result in status.items()}
    missing = [f"Read({entry}/**)" for kind, _, entry in kinds
               if status[kind][0] == "missing" and kind in ("ssh", "aws")]
    tools = [f"Read({path}/**)" for kind, _, path in kinds if kind in ("ssh", "aws")
             and status[kind][0] == "blocked" and not any(fact["home_read_rule"] or
             (path, False) in fact["read_deny"] for fact in facts)]
    project = place and status["project"][0] == "missing" and not claude.project_wildcard_limit()
    return status, missing, tools, project


def read_block_sentence(subject, facts, place, proposal, sources, origin):
    kinds = READ_KINDS if place else READ_KINDS[:3]
    denies, placed, unplaced, invalid_allow = read_lists(facts)
    disabled = [fact["disabled"] for fact in facts if fact["disabled"] is not False and not fact["project"]]
    names = [label for _, label, _ in kinds]
    start = f"{subject} the Bash sandbox on, "
    if disabled:
        if True in disabled:
            text = (start + "but `sandbox.filesystem.disabled` turns off its read blocks, so sandboxed commands can "
                    f"read {series(names, ' and ')}.")
        else:
            text = (start + "but `sandbox.filesystem.disabled` isn't `false`, so stay-safe counts none of "
                    f"{series(names, ' and ')} as blocked for sandboxed commands.")
    else:
        status, missing, tools, project = read_recommendations(facts, place, kinds)
        pick = lambda *wanted: [label for kind, label, _ in kinds if status[kind][0] in wanted]
        blocked, open_kinds = pick("blocked"), pick("missing", "reopened")
        by_field = deny_status_by_field(facts, place, kinds, placed, unplaced)
        unsure = pick("allow", "allow_case", "bare", "invalid_allow", "credential_unchecked", "exception", "project_pattern")
        reopened = pick("reopened")
        if blocked:
            groups = {}
            for kind, label, _ in kinds:
                if status[kind][0] == "blocked":
                    fields = status_fields(by_field, [kind], lambda result: result[0] == "blocked")
                    groups.setdefault(tuple(fields), []).append(label)
            clauses = []
            for fields, labels in groups.items():
                verb = "block" if len(fields) > 1 else "blocks"
                action = "" if clauses else " sandboxed commands from reading"
                clauses.append(f"{setting_names(fields)} {verb}{action} {series(labels, ' and ')}")
            remaining = f", but not {series(open_kinds, ' or ')}" if open_kinds else ""
            text = start + "and " + series(clauses, ", and ") + remaining + "."
        elif open_kinds:
            text = (start + "but `sandbox.filesystem.denyRead` doesn't block sandboxed commands from reading "
                    f"{series(open_kinds, ' or ')}.")
        elif pick("credential_unchecked", "exception", "project_pattern"):
            text = start + f"but stay-safe couldn't confirm that it blocks {series(unsure, ' or ')}."
        else:
            fields = status_fields(by_field, status, lambda result: result[0] != "missing")
            source = setting_names(fields) or "`sandbox.filesystem.denyRead`"
            verb = "block" if len(fields) > 1 else "blocks"
            text = (start + f"but stay-safe couldn't confirm that {source} {verb} sandboxed "
                    f"commands from reading {series(unsure, ' or ')}.")
        if unsure and (blocked or open_kinds):
            text += f" stay-safe couldn't confirm that it blocks {series(unsure, ' or ')}."
        if invalid_allow and pick("invalid_allow", "allow", "allow_case"):
            text += " stay-safe couldn't check `sandbox.filesystem.allowRead` because it needs a list of paths."
        if pick("allow"):
            text += (f" `sandbox.filesystem.allowRead` has {series(unplaced, ' and ')}, which stay-safe can't place, "
                     f"so it may re-open {them(pick('allow'))}.")
        if pick("allow_case"):
            text += (" `sandbox.filesystem.allowRead` has a path with a different folder name case, "
                     f"which stay-safe can't place, so it may re-open {them(pick('allow_case'))}.")
        if pick("bare"):
            fields = deny_entry_fields(facts, lambda path: path[0] == "?a bare `~`", short=True)
            text += f" A {fields} entry of `~` alone has no documented meaning. Write `~/` for your home folder."
        if any(path == PADDED_DENY_PATH for path, _ in denies):
            fields = deny_entry_fields(facts, lambda path: path[0] == PADDED_DENY_PATH)
            text += f" Check {fields} entries for spaces around paths."
        if reopened:
            text += f" `sandbox.filesystem.allowRead` can re-open part of {series(reopened, ' and ')}."
            text += f" Check its entries for paths inside {them(reopened)}."
        rules = missing + tools + ([claude.ENV_READ] if project else [])
        shown = proposal.reads(sources, eligible_reads(facts, place, rules))
        if rules and proposal.locked:
            text += " " + managed_read_advice(rules)
            missing, tools, project = [], [], False
        additions = []
        remaining = [f"`{rule}`" for rule in missing if rule not in shown]
        if remaining:
            additions.append(f"{series(remaining, ' and ')} to `permissions.deny`")
        home_in_block = (proposal.changes.get("paste", {}).get("file") == origin
                         and recommend_home_env(status, placed, unplaced, invalid_allow)
                         and proposal.home_env(origin))
        if status["env"][0] == "missing" and not home_in_block:
            additions.append("`~/**/.env` to `sandbox.filesystem.denyRead`")
        if project and claude.ENV_READ not in shown:
            target = "it" if remaining and len(additions) == 1 else "`permissions.deny`"
            additions.append(f"`Read(**/.env)` to {target} in the project's `.claude/settings.json`")
        if additions:
            every = all(status[kind][0] == "missing" for kind, _, _ in kinds)
            action = "Also add" if shown or proposal.locked else "To block them, add" if every else "To block them too, add"
            text += f" {action} {', and '.join(additions)}."
        if pick("exception"):
            text += " " + READ_EXCEPTION_ADVICE
        if pick("project_pattern"):
            text += " " + PROJECT_PATTERN_ADVICE
        remaining = [f"`{rule}`" for rule in tools if rule not in shown]
        if remaining:
            text += f" For Claude's Read tool, add {series(remaining, ' and ')} to `permissions.deny`."
        slashed = {kind: label for kind, label, _ in kinds if status[kind][:2] == ("blocked", True)}
        if slashed:
            fields = status_fields(by_field, slashed, lambda result: result[:2] == ("blocked", True))
            text += (f" {setting_names(fields, short=True)} entries ending in `/` block reads only from "
                     f"Claude Code v2.1.224, so on earlier versions sandboxed commands can still read "
                     f"{series(list(slashed.values()), ' and ')}.")
        widened = {kind: label for kind, label, _ in kinds if status[kind][0] == "blocked" and status[kind][2]}
        if widened:
            fields = status_fields(by_field, widened, lambda result: result[0] == "blocked" and result[2])
            entry = ("`denyRead` entry" if fields == [DENY_FIELDS["deny"]]
                     else f"entry in {setting_names(fields, short=True)}")
            text += (" On macOS before Claude Code v2.1.236, a wider `allowRead` entry re-opened what a wildcard "
                     f"{entry} matched, so on those versions sandboxed commands can still read "
                     f"{series(list(widened.values()), ' and ')}.")
    if any(fact["project"] and fact["disabled"] is not False for fact in facts):
        text += " `sandbox.filesystem.disabled` has no effect in project settings, so stay-safe ignored it there."
    if any(fact["block_reads"] for fact in facts):
        text += " " + OUTSIDE_READS
    return text


def unsandboxed(sources, entries, gaps):
    enabled, _ = sandbox_setting("enabled", sources, entries, gaps)
    retry, source = sandbox_setting("allowUnsandboxedCommands", sources, entries, gaps)
    managed = source and source.startswith(claude.MANAGED_POLICY_SOURCE)
    retries = ([retry] if managed else
               [sandbox_setting("allowUnsandboxedCommands", (item,), entries, gaps)[0] for item in sources])
    if enabled == "invalid" or "invalid" in retries or whole_bash_deny(sources, entries):
        return None
    if enabled != "true":
        return "off"
    if "false" not in retries:
        return "retry"
    last = len(retries) - 1 - retries[::-1].index("false")
    return "older retry" if "true" in retries[last + 1:] else None


EXCEPTIONS = "with exceptions in "
SOCKET_SETTINGS = {
    "allowAllUnixSockets": (
        "Sandboxed commands can reach your whole machine through the Docker daemon when it runs.",
        "`sandbox.network.allowAllUnixSockets` {access} sandboxed commands connect to every Unix socket, including the "
        "Docker socket when Docker runs.",
        "Set `sandbox.network.allowAllUnixSockets` to `false`, or remove it. On macOS, list only the sockets you "
        "need in `sandbox.network.allowUnixSockets`, leaving out Docker's. On Linux and WSL2, `false` blocks Unix "
        "sockets for sandboxed commands when the sandbox's seccomp filter is installed."),
    "allowUnixSockets": (
        "On macOS, sandboxed commands can control the Docker daemon and reach your whole machine.",
        "On macOS, `sandbox.network.allowUnixSockets` {access} sandboxed commands connect to a Docker socket. "
        "Claude Code ignores this list on Linux and WSL2.",
        "Remove the Docker socket's path from `sandbox.network.allowUnixSockets` and keep the entries for other "
        "sockets you use. Sandboxed commands that need Docker will then stop working inside the sandbox."),
}
UNIX_SOCKET_TEXT = (
    "On macOS, sandboxed commands can reach programs outside the sandbox through listed sockets.",
    "On macOS, `sandbox.network.allowUnixSockets` {access} sandboxed commands reach the listening program. "
    "Claude Code ignores this list on Linux and WSL2.",
)
UNIX_SOCKET_ADVICE = ("Remove entries you don't need from `sandbox.network.allowUnixSockets`. "
                      "Keep only sockets for programs you trust to accept requests from sandboxed commands.")


def socket_risks(entries, gaps, discovered_files, sources_read, scopes):
    risks = []
    for sources in [list(discovered_files)] if discovered_files else [[source] for source in sources_read]:
        enabled, sandbox_source = sandbox_setting("enabled", sources, entries, gaps)
        if enabled != "true":
            continue
        every, origin = sandbox_setting("network.allowAllUnixSockets", sources, entries, gaps)
        lists = [entry for source in sources if (entry := entries.get(f"{source}:sandbox.network.allowUnixSockets"))
                 and entry["observations"][0] != "no paths"]
        docker = [entry["source"] for entry in lists if entry["facts"]["docker_socket"]]
        rule = SOCKETS
        if every == "true":
            key, source = "allowAllUnixSockets", origin
        elif docker:
            key, source = "allowUnixSockets", docker[0]
        elif lists:
            rule = UNIX_SOCKET
            key, source = "allowUnixSockets", lists[0]["source"]
        else:
            continue
        title, explanation, advice = SOCKET_SETTINGS[key] if rule == SOCKETS else (*UNIX_SOCKET_TEXT, UNIX_SOCKET_ADVICE)
        repository = (discovered_files or {}).get(source) in (".claude/settings.json", ".claude/settings.local.json")
        explanation = explanation.format(access="can let" if repository else "lets")
        if repository:
            ignored = "the grant of all sockets" if key == "allowAllUnixSockets" else "the listed sockets"
            explanation += f" Claude Code v{DOTTED % SANDBOX_PRECEDENCE_START} or later ignores {ignored} from this file when the sandbox is admin-required."
            users = [candidate for candidate in sources if scopes.get(candidate) == "user"]
            if sandbox_setting("network.allowAllUnixSockets", users, entries, gaps)[0] == "true":
                explanation += (" Your user settings still allow every Unix socket, including Docker's, through "
                                "`sandbox.network.allowAllUnixSockets`.")
            elif any(candidate in docker for candidate in users):
                explanation += (" On macOS, your user settings still allow a Docker socket through "
                                "`sandbox.network.allowUnixSockets`.")
        risks.append({"rule": rule.id, "entry": f"{source}:sandbox.network.{key}",
                      "_settings_dependencies": [sandbox_source, *(entry["source"] for entry in lists)],
                      "incidents": list(rule.incidents), "title": title, "explanation": f"{explanation} {WHY[rule.id]}", "advice": advice})
    return risks


def allowed_domain_risks(entries, gaps, discovered_files, sources_read):
    field = claude.ALLOWED_DOMAINS_FIELD
    risks = []
    for sources in [list(discovered_files)] if discovered_files else [[source] for source in sources_read]:
        enabled, sandbox_source = sandbox_setting("enabled", sources, entries, gaps)
        if enabled != "true":
            continue
        for source in sources:
            if entry := entries.get(f"{source}:{field}"):
                risks.append({"rule": ALLOWED_DOMAINS.id, "entry": entry["id"],
                              "_settings_dependencies": [sandbox_source],
                              "incidents": list(ALLOWED_DOMAINS.incidents),
                              "explanation": f"`{field}` has {entry['observations'][0]}. {ALLOWED_DOMAINS.explanation}",
                              "advice": f"Review `{field}` in this settings file. Remove entries this task doesn't need."})
    return risks


def configured_sandbox_exceptions(discovered_files, sources_read, entries, gaps, project_unread):
    risks = []
    for sources in known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread):
        enabled, origin = sandbox_setting("enabled", sources, entries, gaps)
        if enabled != "true":
            continue
        opened = []
        for rule, fields in ((EXCLUDED_COMMANDS, (EXCLUDED_COMMANDS_FIELD,)),
                             (BROAD_WRITES, (ALLOW_WRITE, ADDITIONAL_DIRECTORIES))):
            matches = [(source, field) for field in fields for source in sources if f"{source}:{field}" in entries]
            if not matches:
                continue
            names = list(dict.fromkeys(field for _, field in matches))
            opened.extend(names)
            settings = series([f"`{field}`" for field in names], " and ")
            locations = series([f"`{field}` in `{source}`" for source, field in matches], " and ")
            advice = (f"Remove patterns you don't need from {settings}." if rule == EXCLUDED_COMMANDS else
                      f"Replace broad entries in {settings} with the specific directories the command needs. "
                      "When you run Claude Code in an external sandbox, keep its `~/.claude.json` separate "
                      "from the copy used by unsandboxed sessions.")
            source, field = matches[0]
            title = ("Commands matching `sandbox.excludedCommands` can run unsandboxed with your account's access."
                     if rule == EXCLUDED_COMMANDS else
                     f"{settings} can let sandboxed commands write across your home directory.")
            explanation = ("Claude Code still applies its normal permission rules." if rule == EXCLUDED_COMMANDS else
                           "Sandbox deny rules and protected paths can still limit writes.")
            broad = any(entries[f"{name}:{key}"]["facts"].get("broad_launcher") for name, key in matches)
            why = WHY[rule.id]
            if broad:
                why = "When excluded, Git or SSH can start other programs outside the sandbox."
                advice = f"Remove broad Git or SSH patterns from {settings}."
            risks.append({"rule": rule.id, "entry": f"{source}:{field}", "incidents": list(rule.incidents),
                          "_broad_launcher": broad,
                          "_settings_dependencies": [origin, *(setting_source for setting_source, _ in matches)],
                          "title": title, "explanation": f"{explanation} {why}", "advice": advice,
                          "exception_locations": locations})
        if opened:
            state = entries[f"{origin}:sandbox.enabled"]["observations"]
            fields = socket_exception_fields(sources, entries, gaps) + opened
            state[1:] = [EXCEPTIONS + series(fields, " and ")]
    return risks


def socket_exception_fields(sources, entries, gaps):
    fields = []
    listed = "sandbox.network.allowUnixSockets"
    if any((entry := entries.get(f"{source}:{listed}")) and entry["observations"][0] != "no paths"
           for source in sources):
        fields.append(listed)
    if sandbox_setting("network.allowAllUnixSockets", sources, entries, gaps)[0] == "true":
        fields.append("sandbox.network.allowAllUnixSockets")
    return fields


TURN_ON = "set `sandbox.enabled` to `true`"
FILES_ON = "remove `sandbox.filesystem.disabled`, which turns off the sandbox's file limits"
DENY_WRITE_ADVICE = "Add `./<folder>` to `sandbox.filesystem.denyWrite` in the project's `.claude/settings.json`"


def protection_notes(snapshots, readers, entries, gaps):
    notes = []
    enabled = any(sandbox_setting("enabled", sources, entries, gaps)[0] == "true" for sources in snapshots)
    if enabled:
        notes.append("Sandboxed commands can change writable package scripts you later run outside the sandbox. "
                     "Protect them with `sandbox.filesystem.denyWrite` and isolate untrusted code.")
    if enabled or any(reader.has_deny for reader in readers.values()):
        notes.append("Desktop Code tab uses its own build. Check enforcement there "
                     "(unchecked here, [reported gap in 2.1.352 on macOS](https://github.com/anthropics/claude-code/issues/118466)).")
    if any(reader.scoped_write for reader in readers.values()):
        notes.append("Use `Edit(path)` for file edits. `Write(path)` does not match them.")
    if any(reader.drive_path for reader in readers.values()):
        notes.append("For Windows drive paths use a lowercase drive as in `//c/**/.env`.")
    for sources in snapshots:
        rules = [readers[source] for source in sources if source in readers]
        if not any(reader.write_deny for reader in rules) or any(reader.bash_denied for reader in rules):
            continue
        if (unsandboxed(sources, entries, gaps)
                or any(f"{source}:{EXCLUDED_COMMANDS_FIELD}" in entries for source in sources)
                or any(entries.get(f"{source}:sandbox_reads", {}).get("facts", {}).get("disabled")
                       for source in sources)):
            notes.append("Claude's check for Bash may miss writes despite Edit or Write denies. Use `sandbox.filesystem.denyWrite` "
                         "for OS limits on sandboxed commands.")
            break
    return notes


def known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread):
    if discovered_files:
        user = next(iter(discovered_files))
        fresh = entries.get(f"{user}:settings", {}).get("observations") == ["absent"]
        if project_unread or any(gap in LOCAL_GAPS for gap in gaps) or any(
                source not in sources_read and not (fresh and source == user) for source in discovered_files):
            return []
        return [list(discovered_files)]
    return [[source] for source in sources_read]
