import re
from posixpath import normpath

BUILTINS = (":read-only", ":workspace")
PROFILE_UNRESOLVED = ("Named permission profiles are outside reader coverage; sandbox settings are not "
                      "effective-permission evidence.")
PROFILE_UNCHECKED_SCOPE = ("network domains, Unix socket entries other than Docker socket paths, workspace roots, "
                           "and profile entries in other configuration files are not checked.")
PROFILE_GAP = "Filesystem rules beyond ~/.ssh and ~/.aws, " + PROFILE_UNCHECKED_SCOPE
PROFILE_CREDENTIAL_GAP = "Filesystem rules, including rules for ~/.ssh and ~/.aws, " + PROFILE_UNCHECKED_SCOPE
WORK_MODE = (" This scan covers Codex settings only. An unverified report says ChatGPT Work mode on macOS "
             "ignored read denies.")
PROFILE_LIMITS = {gap + note for gap in (PROFILE_GAP, PROFILE_CREDENTIAL_GAP) for note in ("", WORK_MODE)}
ACCESS_PRIORITY = {"read": 1, "write": 2, "deny": 3, "none": 3}
CREDENTIAL_DIRECTORIES = ("~/.ssh", "~/.aws")
WORKSPACE_ROOTS = (":workspace_roots", ":project_roots")


def merge_tables(parent, child):
    merged = dict(parent)
    for key, value in child.items():
        previous = merged.get(key)
        merged[key] = merge_tables(previous, value) if isinstance(previous, dict) and isinstance(value, dict) else value
    return merged


def proxy_on(data):
    value = data.get("features", {}).get("network_proxy") if isinstance(data.get("features"), dict) else None
    return value is True or isinstance(value, dict) and value.get("enabled") is True


def keeps_workspace_writes(root, table):
    if not isinstance(table, dict):
        return False
    if root == ":workspace_roots":
        return "." not in table
    return bool(table) and all(access in ("deny", "none") for access in table.values())


def selected_profile(data):
    if "sandbox_mode" in data or "profile" in data:
        return None
    name = data.get("default_permissions")
    profiles = data.get("permissions", {})
    if not isinstance(name, str) or not isinstance(profiles, dict):
        return None
    ancestry = []
    seen = set()
    while name not in BUILTINS:
        profile = profiles.get(name)
        if name in seen or name.startswith(":") or not isinstance(profile, dict):
            return None
        seen.add(name)
        ancestry.append({key: profile[key] for key in ("filesystem", "network") if key in profile})
        if "extends" not in profile:
            break
        name = profile["extends"]
        if not isinstance(name, str):
            return None
    resolved = {"filesystem": {":root": "read"}} if name in BUILTINS else {}
    workspace_writes = name == ":workspace"
    for profile in reversed(ancestry):
        filesystem = profile.get("filesystem")
        if isinstance(filesystem, dict) and not all(keeps_workspace_writes(root, filesystem[root])
                                                    for root in WORKSPACE_ROOTS if root in filesystem):
            workspace_writes = False
        resolved = merge_tables(resolved, profile)
    return resolved, workspace_writes


def docker_socket_path(path):
    if path.endswith("/") and not any(char in path for char in "*?[]"):
        path = path.rstrip("/")
    return path.rsplit("/", 1)[-1] == "docker.sock"


def docker_socket_grant(profile):
    network = profile.get("network", {})
    if not isinstance(network, dict):
        return None
    if network.get("dangerously_allow_all_unix_sockets") is True:
        return "dangerously_allow_all_unix_sockets"
    sockets = network.get("unix_sockets", {})
    if isinstance(sockets, dict) and any(value == "allow" and docker_socket_path(path) for path, value in sockets.items()):
        return "network.unix_sockets"
    return None


def scoped_path(base, subpath):
    if subpath == ".":
        return base
    return ("/" if base == ":root" else base.rstrip("/") + "/") + subpath


def filesystem_entries(filesystem):
    for path, entry in filesystem.items():
        if isinstance(entry, dict):
            for subpath, access in entry.items():
                yield scoped_path(path, subpath), access
        elif path != "glob_scan_max_depth":
            yield path, entry


def has_read_deny(profile):
    filesystem = profile.get("filesystem")
    return isinstance(filesystem, dict) and any(
        access in ("deny", "none") for path, access in filesystem_entries(filesystem)
        if path and path.split("/", 1)[0] != "glob_scan_max_depth"
    )


def credential_reads(profile):
    filesystem = profile.get("filesystem", {})
    if not isinstance(filesystem, dict):
        return None
    priorities = {}
    for path, access in filesystem_entries(filesystem):
        if not isinstance(access, str) or access not in ACCESS_PRIORITY:
            return None
        priority = ACCESS_PRIORITY[access]
        if priority == 3 and (path.startswith(("/", "\\")) or re.match(r"[A-Za-z]:", path)
                              or any(char in path for char in "*?[]{}")
                              or path.startswith(":workspace_roots")):
            return None
        if path.startswith("~/") and ".." not in path.split("/"):
            path = normpath(path)
        priorities[path] = max(priorities.get(path, 0), priority)
    home = priorities.get("~", priorities.get(":root", 0))
    return tuple(path for path in CREDENTIAL_DIRECTORIES if priorities.get(path, home) in (1, 2))
