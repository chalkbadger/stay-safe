import os
from pathlib import Path
import stat

from . import approval_decision as answers, claude, claude_asks, claude_decisions, codex_permissions, disclosure
from .disclosure import ALLOWED, BLOCKED, UNDECIDED
from .rules import OTHER_PROJECTS
from .selected_file import WILDCARDS, SelectedInput, absolute, covers, glob_match, parts

OPTION = "--other-project"
PLACEHOLDER = "../NAME"
SOURCE = "other-projects"
KIND = "other projects"
INVALID = f"{OPTION} needs one folder beside the project, as ../NAME. Use --help.\n"
FULL = f"Use the full {OPTION} option.\n"
REPEATED = "Select each other project once.\n"
LINK = "A selected other project is a link. Select the folder it points to.\n"
MISSING = "Each other project must be an existing folder beside the project.\n"
UNREADABLE = "A selected other project couldn't be checked.\n"
NEEDS_ROOT = f"{OPTION} needs Claude Code discovery or --workspace DIR for Codex.\n"
OVERLAP = "A file the scan would read is inside a selected other project. Keep scan inputs outside it.\n"
SKIPPED = "A scan input is inside a selected other project, so stay-safe skipped it."
NO_WORKSPACE = "Codex: other projects need --workspace DIR and weren't checked."
TITLE = "Code you run in this project could read your other projects."
COMMANDS, FILE_TOOLS = "commands", "file_tools"
ROUTES = {COMMANDS: ("Commands", "by command"), FILE_TOOLS: ("File tools", "with file tools")}
CAUSES = {
    "sandbox.enabled": "`sandbox.enabled` isn't `true`",
    "sandbox.allowUnsandboxedCommands": "`sandbox.allowUnsandboxedCommands` isn't `false`",
    "sandbox.filesystem.disabled": "`sandbox.filesystem.disabled` is `true`",
    "sandbox.filesystem.disabled+denyRead": "`sandbox.filesystem.disabled` is `true` and `sandbox.filesystem.denyRead` "
                                            "doesn't cover {them}",
    "sandbox.filesystem.allowRead": "`sandbox.filesystem.allowRead` reopens {them}",
    "sandbox.filesystem.denyRead": "`sandbox.filesystem.denyRead` doesn't cover {them}",
    "permissions.deny": "no `permissions.deny` rule covers {them}",
    "sandbox_mode": "`sandbox_mode` lets them read outside this project",
    "default_permissions": "`default_permissions` lets them read outside this project",
}
SWITCHES = ("set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
            "`sandbox.allowUnsandboxedCommands` to `false`.")
FOLDER = "with FOLDER the other project's absolute path"
ADVICE = {
    frozenset({COMMANDS, FILE_TOOLS}): f"To block both routes, add `Read(//FOLDER/**)` to `permissions.deny`, {FOLDER}, "
                                       f"and {SWITCHES}",
    frozenset({FILE_TOOLS}): f"To block file tools, add `Read(//FOLDER/**)` to `permissions.deny`, {FOLDER}.",
    frozenset({COMMANDS}): f"To block commands, add `//FOLDER` to `sandbox.filesystem.denyRead`, {FOLDER}, and {SWITCHES}",
}
REOPENED = ("To block commands, remove or narrow the `sandbox.filesystem.allowRead` entry that reopens the other "
            "project.")
DISABLED = "To block commands, remove `sandbox.filesystem.disabled` from your user or managed settings."
DISABLED_DENY = (f"To block commands, remove `sandbox.filesystem.disabled` from your user or managed settings and add "
                 f"`//FOLDER` to `sandbox.filesystem.denyRead`, {FOLDER}.")
CODEX_ADVICE = "Run this project where commands can't read your other projects, such as under a separate account."
INSIDE = "\0"


def spelled_out(argv, count):
    return sum(item == OPTION or item.startswith(OPTION + "=") for item in argv) >= count


def folder_name(value):
    if not isinstance(value, str) or not value.startswith("../"):
        return None
    pieces = parts(value[3:])
    return pieces[0] if pieces and len(pieces) == 1 else None


def locate(root, name):
    project = normal(root)
    if project.parent == project or project.name == name:
        return INVALID if project.name == name else MISSING
    try:
        info = (project.parent / name).lstat()
    except FileNotFoundError:
        return MISSING
    except OSError:
        return UNREADABLE
    if stat.S_ISLNK(info.st_mode) or (os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return LINK
    return None if stat.S_ISDIR(info.st_mode) else MISSING


def place(root, name):
    project = absolute(normal(root))
    return project[:-1] + (name,) if project and len(project) > 1 else None


def normal(path):
    pieces = []
    for piece in Path(path).absolute().parts:
        if piece == "..":
            if len(pieces) > 1:
                pieces.pop()
        elif piece != ".":
            pieces.append(piece)
    return Path(*pieces)


def _identity(path):
    try:
        info = Path(path).lstat()
    except (OSError, ValueError):
        return None
    return info.st_dev, info.st_ino


class Folders:
    def __init__(self):
        self.set(())

    def set(self, places):
        self.places, self.ids, self.hits = tuple(places), {place[0] for place in places}, 0

    def check(self, path, dir_fd=None):
        if not self.places:
            return
        if dir_fd is not None and not isinstance(dir_fd, int):
            path, dir_fd = Path(dir_fd) / path, None
        if self._inside(path) if dir_fd is None else self._inside_folder(path, dir_fd):
            self.hits += 1
            raise SelectedInput(SKIPPED)

    def _inside(self, path):
        try:
            written = normal(path)
        except (OSError, ValueError):
            return False
        chain = [written, *written.parents]
        try:
            resolved = written.resolve()
            chain += [resolved, *resolved.parents]
        except (OSError, RuntimeError):
            pass
        return any(_identity(place) in self.ids for place in chain)

    def _inside_folder(self, path, dir_fd):
        first = Path(os.fsdecode(path)).parts[:1]
        try:
            info = os.fstat(dir_fd)
        except OSError:
            return False
        here = (info.st_dev, info.st_ino)
        if first and any(here == parent and first[0].casefold() == name.casefold() for _, parent, name in self.places):
            return True
        held = []
        try:
            current = dir_fd
            for _ in range(256):
                if here in self.ids:
                    return True
                held.append(os.open("..", os.O_RDONLY | os.O_DIRECTORY, dir_fd=current))
                current = held[-1]
                info = os.fstat(current)
                if (info.st_dev, info.st_ino) == here:
                    return False
                here = (info.st_dev, info.st_ino)
        except OSError:
            return False
        finally:
            for descriptor in held:
                os.close(descriptor)
        return False


FOLDERS = Folders()


def selected_places(roots, names):
    places = []
    for root in roots:
        for name in names:
            folder = Path(*place(root, name))
            identity, parent = _identity(folder), _identity(folder.parent)
            if identity and parent:
                places.append((identity, parent, name))
    return places


def mark_skipped(runs):
    hits = FOLDERS.hits
    codex = sum(report.get("_other_hits", 0) for report, _ in runs)
    for report, _ in runs:
        own = report.get("_other_hits", 0) if report["harness"] == "Codex" else hits - codex
        if own and "other_projects" in report and SKIPPED not in report["inspection_gaps"]:
            report["inspection_gaps"].append(SKIPPED)
            report["file_inspection"] = "incomplete"


def within(path, folder):
    if folder is None:
        return False
    try:
        written = normal(path)
        linked = written.resolve()
    except (OSError, RuntimeError, ValueError):
        return True
    size = len(folder)
    return any(len(inner) >= size and [piece.casefold() for piece in inner[:size]] == [piece.casefold() for piece in folder]
               for inner in (Path(written).parts, Path(linked).parts))


def numbers(projects):
    if len(projects) == 1:
        return f"other project {projects[0]}"
    return f"other projects {', '.join(map(str, projects[:-1]))} and {projects[-1]}"


def claude_item(number, layers, possible, locked, folder, cwd, user, home, unread, mode, hooks, release):
    variants = [layers] if len(possible) == len(layers) else [layers, possible]
    if len(possible) > len(layers) + 1:
        variants.extend([pair for pair in possible if pair in layers or pair is chosen]
                        for chosen in possible if chosen not in layers)

    def reads(extra=()):
        results = [claude_routes([*group, *extra], locked, folder, cwd, user, home, unread=unread, placed=[])
                   for group in variants]
        exposure = (BLOCKED, UNDECIDED, ALLOWED)
        return {route: max((row[route] for row in results), key=lambda entry: exposure.index(entry[0]))
                for route in (COMMANDS, FILE_TOOLS)}

    routes = reads()
    rules = [(scope, data) for scope, data in layers if not locked or scope == "managed"]
    switches = [disclosure.sandbox_switches(group) for group in variants]
    decisions = {}

    def decide(label, tool, state, approved, ask):
        if state != ALLOWED:
            decisions[label] = answers.BLOCKED if state == BLOCKED else answers.UNKNOWN
            return
        ordinary = answers.AI if mode == "auto" else answers.YOU
        base = answers.ALREADY_APPROVED if mode == "bypassPermissions" or approved else ordinary
        if ask:
            base = answers.YOU
        elif type(approved) is not bool and mode != "bypassPermissions":
            base = answers.UNKNOWN
        decisions[label] = claude_decisions.settle(base, [tool], hooks, mode)[0]

    bash = mode != "auto" and disclosure.whole_bash_denied(rules, "allow")
    permissions = [data for _, data in rules]
    ask = claude_decisions.limiting("Bash(*)", permissions) == "ask"
    scoped = next((n for data in permissions for n, rule in claude_decisions.approvals(data)
                   if rule.startswith("Bash(") and rule != "Bash(*)" and not claude_decisions.limiting(rule, permissions)), None)
    if scoped and not bash:
        bash = None
    if any(s.get("enabled") is True for s in switches):
        required = {"sandbox": {"allowUnsandboxedCommands": False, "failIfUnavailable": True}}
        inside = reads([("project", required)])
        auto = next((data["sandbox"]["autoAllowBashIfSandboxed"] for _, data in reversed(layers)
                     if "autoAllowBashIfSandboxed" in disclosure.table(data.get("sandbox"))),
                    claude_asks.sandbox_auto(layers, release) if release else None)
        approved = bash if auto is False else bash or auto
        decide("Commands in the sandbox", "Bash", inside[COMMANDS][0], approved, ask)
        if ask and auto is not False and inside[COMMANDS][0] == ALLOWED:
            decisions["Commands in the sandbox"] = answers.UNKNOWN
    if any(s.get("enabled") is not True or s.get("allowUnsandboxedCommands") is not False for s in switches):
        decide("Commands outside the sandbox", "Bash", routes[COMMANDS][0], bash, ask)

    if mode == "dontAsk" and set(decisions.values()) == {answers.BLOCKED}:
        routes[COMMANDS] = BLOCKED, None

    def read(key):
        return disclosure.read_rules(rules, key, "Read", disclosure.bases(cwd, user), folder + (INSIDE,), home, [])[0]
    decide("Read tool", "Read", routes[FILE_TOOLS][0], folder and read("allow"), folder and read("ask"))
    if decisions["Read tool"] == answers.BLOCKED:
        routes[FILE_TOOLS] = BLOCKED, None
    row = item("Claude Code", number, routes, decisions)
    if bash is None and any(value == answers.UNKNOWN for key, value in decisions.items() if key != "Read tool"):
        row["bash_rule"] = scoped
        row["summary"] += f" Check Bash rule {scoped} in permissions.allow."
    return row


def item(agent, number, routes, decisions, source=None):
    label = f"{agent} {source}" if source else agent
    summary = " ".join(f"{route}: {answer}" for route, answer in decisions.items())
    commands, file_tools = routes[COMMANDS][0], routes.get(FILE_TOOLS, (None,))[0]
    return {"agent": agent, **({"source": source} if source else {}), "project": number, COMMANDS: commands,
            **({FILE_TOOLS: file_tools} if file_tools is not None else {}),
            "summary": f"Other project {number}, {label}: {summary}", "decisions": decisions, "_routes": routes}


def screen(row):
    label = f"Other project {row['project']}"
    choices = row["decisions"]
    if "Commands" in choices:
        source = "Codex " + row["source"] if "source" in row else "Codex"
        if choices["Commands"] == answers.UNKNOWN:
            return f"{source}, project {row['project']}: {answers.UNKNOWN} Check read rules."
        return f"{label}: {source} commands can read it without asking you."
    if set(choices.values()) == {answers.BLOCKED}:
        return f"{label}: blocked for Claude's commands and its Read tool."
    inside = choices.get("Commands in the sandbox")
    outside = choices.get("Commands outside the sandbox")
    if choices["Read tool"] == outside == answers.YOU and inside in (answers.ALREADY_APPROVED, answers.BLOCKED):
        action = "can read it without asking you" if inside == answers.ALREADY_APPROVED else "can't read it in the sandbox"
        return f"{label}: Claude's commands {action}. Outside the sandbox they ask first, and so does its Read tool."
    if answers.UNKNOWN in choices.values() and "bash_rule" not in row:
        return row["summary"] + " Check Claude's permissions and sandbox settings."
    return row["summary"]


def entry_id(snapshot=None):
    return f"{SOURCE}:{snapshot}" if snapshot else SOURCE


def evidence(one):
    routes = [f"command {one[COMMANDS]}"] + ([f"file tools {one[FILE_TOOLS]}"] if FILE_TOOLS in one else [])
    return f"{one['project']}: {', '.join(routes)}"


def gaps(items, prefix=""):
    return [f"{prefix}Reading other project {one['project']} {ROUTES[route][1]} wasn't decided."
            for one in items for route in (COMMANDS, FILE_TOOLS) if one.get(route) == UNDECIDED]


def finding(items, entry):
    if not any(state == ALLOWED for one in items for state, _ in one["_routes"].values()):
        return None
    lines, open_routes, causes_seen = [], set(), set()
    for route in (COMMANDS, FILE_TOOLS):
        causes = {}
        for one in items:
            state, cause = one["_routes"].get(route, (None, None))
            if state == ALLOWED:
                causes.setdefault(cause, []).append(one["project"])
                causes_seen.add(cause)
                if cause not in ("sandbox.filesystem.allowRead", "sandbox.filesystem.disabled",
                                 "sandbox.filesystem.disabled+denyRead"):
                    open_routes.add(route)
        for cause, projects in causes.items():
            access = " with your account's access" if route == COMMANDS else ""
            reason = CAUSES[cause].format(them="it" if len(projects) == 1 else "them")
            lines.append(f"{ROUTES[route][0]} can read {numbers(projects)}{access}: {reason}.")
    agent = items[0]["agent"]
    return {"rule": OTHER_PROJECTS.id, "entry": entry, "title": TITLE, "explanation": " ".join(lines),
            "configured_evidence": [evidence(one) for one in items], "_footer": "your other projects",
            "incidents": list(OTHER_PROJECTS.incidents),
            "advice": claude_advice(open_routes, causes_seen) if agent == "Claude Code" else CODEX_ADVICE}


def claude_advice(open_routes, causes):
    parts = [ADVICE[frozenset(open_routes)]] if open_routes else []
    parts += [REOPENED] if "sandbox.filesystem.allowRead" in causes else []
    parts += [DISABLED] if "sandbox.filesystem.disabled" in causes else []
    parts += [DISABLED_DENY] if "sandbox.filesystem.disabled+denyRead" in causes else []
    return " ".join(parts)


def public(items):
    for one in items:
        one.pop("_routes", None)
    return items


def _anchored(text, kind, base, home):
    if not isinstance(text, str) or text != text.strip() or "\\" in text or text.startswith("!"):
        return None
    if text.startswith("//"):
        anchor, rest = ("/",), text[2:]
    elif text.startswith("~/"):
        if home is None:
            return None
        anchor, rest = tuple(home), text[2:]
    elif text.startswith("/") and kind == "sandbox":
        anchor, rest = ("/",), text[1:]
    else:
        if base is None:
            return None
        anchor, rest = tuple(base), (text.removeprefix("/") if kind == "rule" else text).removeprefix("./")
    pieces = [piece for piece in rest.split("/") if piece not in ("", ".")]
    return None if ".." in pieces else anchor + tuple(pieces)


def inside(text, kind, base, folder, home):
    path = _anchored(text, kind, base, home)
    if path is None or len(path) <= len(folder):
        return False
    return all(glob_match(name, piece) if WILDCARDS.intersection(piece) else name.casefold() == piece.casefold()
               for name, piece in zip(folder, path))


def _read_patterns(layers):
    for scope, data in layers:
        for rule in disclosure.strings(disclosure.table(data.get("permissions")).get("deny")) or []:
            match = claude.RULE.fullmatch(rule.strip()) if isinstance(rule, str) else None
            if match and match[1] == "Read":
                yield scope, match[2]


def _sandbox_entries(layers, key):
    for scope, data in layers:
        filesystem = disclosure.table(disclosure.table(data.get("sandbox")).get("filesystem"))
        for entry in disclosure.strings(filesystem.get(key)) or []:
            yield scope, entry


def _outside_block(layers):
    return any(disclosure.table(data.get("permissions")).get("blockReadsOutsideWorkingDirectories") is True
               for _, data in layers)


def _length(path):
    pieces = list(path)
    while pieces and pieces[-1] == "**":
        pieces.pop()
    return len(pieces)


def _without(layers, keys):
    stripped = []
    for scope, data in layers:
        sandbox = disclosure.table(data.get("sandbox"))
        filesystem = disclosure.table(sandbox.get("filesystem"))
        if any(key in filesystem for key in keys):
            data = {**data, "sandbox": {**sandbox, "filesystem": {
                key: value for key, value in filesystem.items() if key not in keys}}}
        stripped.append((scope, data))
    return stripped


def _filesystem_off(layers):
    managed = [data for scope, data in layers if scope == "managed"]
    managed_only = any("filesystem" in disclosure.table(data.get("sandbox")) or any(
        isinstance(entry, dict) and entry.get("mode") == "deny"
        for entry in disclosure.strings(disclosure.table(disclosure.table(data.get("sandbox")).get("credentials")).get(
            "files")) or []) for data in managed)
    allowed = ("managed",) if managed_only else ("user", "managed")
    value = None
    for scope, data in layers:
        if scope in allowed:
            setting = disclosure.table(disclosure.table(data.get("sandbox")).get("filesystem")).get("disabled")
            value = setting if setting is not None else value
    return value


def _reopening(layers, rule_layers, base, target, folder, home):
    denies = [_anchored(entry, "sandbox", base(scope), home) for scope, entry in _sandbox_entries(layers, "denyRead")
              if covers(entry, kind="sandbox", base=base(scope), target=target, home=home) is True]
    denies += [_anchored(text, "rule", base(scope), home) for scope, text in _read_patterns(rule_layers)
               if covers(text, kind="rule", base=base(scope), target=target, home=home) is True]
    narrowest = max((_length(path) for path in denies if path is not None), default=None)
    state = BLOCKED
    if any("allowRead" in (filesystem := disclosure.table(disclosure.table(data.get("sandbox")).get("filesystem")))
           and disclosure.strings(filesystem["allowRead"]) is None for _, data in layers):
        return UNDECIDED
    for scope, entry in _sandbox_entries(layers, "allowRead"):
        if inside(entry, "sandbox", base(scope), folder, home):
            return ALLOWED
        hit = covers(entry, kind="sandbox", base=base(scope), target=target, home=home)
        path = _anchored(entry, "sandbox", base(scope), home)
        if hit is None or (hit and (path is None or narrowest is None or WILDCARDS.intersection("".join(path)))):
            state = UNDECIDED
        elif hit and _length(path) > narrowest:
            return ALLOWED
        elif hit and _length(path) == narrowest:
            state = UNDECIDED
    return state


def _command_cause(layers, base, target, folder, home):
    switches = disclosure.sandbox_switches(layers)
    if switches.get("enabled") is not True:
        return "sandbox.enabled"
    if switches.get("allowUnsandboxedCommands") is not False:
        return "sandbox.allowUnsandboxedCommands"
    return "sandbox.filesystem.denyRead"


def claude_routes(layers, locked, folder, cwd, user_base, home, *, unread, placed):
    if folder is None or unread:
        return {COMMANDS: (UNDECIDED, None), FILE_TOOLS: (UNDECIDED, None)}
    rule_layers = [(scope, data) for scope, data in layers if not locked or scope == "managed"]
    base = disclosure.bases(cwd, user_base)
    target = folder + (INSIDE,)
    covered, unsure = disclosure.read_rules(rule_layers, "deny", "Read", base, target, home, placed)
    unsure |= any(inside(text, "rule", base(scope), folder, home) for scope, text in _read_patterns(rule_layers))
    tool = BLOCKED if covered else UNDECIDED if unsure else ALLOWED
    block = _outside_block(layers)
    if tool == ALLOWED and block:
        tool = UNDECIDED
    sandbox_unsure = any(inside(entry, "sandbox", base(scope), folder, home)
                         for scope, entry in _sandbox_entries(layers, "denyRead"))
    cause = None
    if disclosure.whole_bash_denied(rule_layers):
        commands = BLOCKED
    else:
        plain = _without(layers, ("allowRead", "disabled"))
        commands = disclosure.command_reads(plain, base, target, home, covered, unsure or sandbox_unsure)
        switches = disclosure.sandbox_switches(plain)
        sandboxed = switches.get("enabled") is True and switches.get("allowUnsandboxedCommands") is False
        off = _filesystem_off(layers)
        if sandboxed and off is True:
            cause = "sandbox.filesystem.disabled" if commands != ALLOWED else "sandbox.filesystem.disabled+denyRead"
            commands = ALLOWED
        elif sandboxed and off is not None and off is not False:
            commands = UNDECIDED
        elif commands == BLOCKED:
            commands = _reopening(layers, rule_layers, base, target, folder, home)
            cause = "sandbox.filesystem.allowRead" if commands == ALLOWED else None
        if commands == ALLOWED and cause is None:
            cause = _command_cause(plain, base, target, folder, home)
    if block and cause in ("sandbox.filesystem.denyRead", "sandbox.filesystem.allowRead"):
        commands, cause = UNDECIDED, None
    return {COMMANDS: (commands, cause),
            FILE_TOOLS: (tool, "permissions.deny" if tool == ALLOWED else None)}


def _touches(path, folder, home):
    if WILDCARDS.intersection(path):
        return True
    if path.startswith(":"):
        root, _, sub = path.partition("/")
        if root in codex_permissions.WORKSPACE_ROOTS:
            return ".." in sub.split("/")
        return root not in (":tmpdir", ":minimal")
    if path == "~" or path.startswith("~/"):
        if home is None:
            return True
        pieces = tuple(home) + tuple(piece for piece in path[2:].split("/") if piece)
    elif path.startswith("/") and "\\" not in path:
        pieces = ("/",) + tuple(piece for piece in path.split("/") if piece)
    else:
        return True
    if any(piece in (".", "..") for piece in pieces):
        return True
    size = min(len(pieces), len(folder))
    return [piece.casefold() for piece in pieces[:size]] == [piece.casefold() for piece in folder[:size]]


def codex_read(data, folder, home):
    from .codex import SANDBOXES, full_access_profile
    profile = "default_permissions" in data
    if full_access_profile(data) or (not profile and data.get("sandbox_mode") == "danger-full-access"):
        return ALLOWED, "default_permissions" if profile else "sandbox_mode"
    if (profile and "sandbox_mode" in data) or "profile" in data or folder is None:
        return UNDECIDED, None
    if not profile:
        mode = data.get("sandbox_mode")
        return (ALLOWED, "sandbox_mode") if isinstance(mode, str) and mode in SANDBOXES else (UNDECIDED, None)
    resolved = codex_permissions.selected_profile(data)
    filesystem = resolved[0].get("filesystem", {}) if resolved else None
    if not isinstance(filesystem, dict):
        return UNDECIDED, None
    root = None
    for path, access in codex_permissions.filesystem_entries(filesystem):
        if not isinstance(access, str) or access not in codex_permissions.ACCESS_PRIORITY or not isinstance(path, str):
            return UNDECIDED, None
        if path == ":root":
            root = access
        elif access in ("deny", "none") and _touches(path, folder, home):
            return UNDECIDED, None
    return (ALLOWED, "default_permissions") if root in ("read", "write") else (UNDECIDED, None)


def codex_routes(data, names, workspace, home):
    home_parts = absolute(home) if home else None
    return [{COMMANDS: codex_read(data, place(workspace, name), home_parts)} for name in names]
