from pathlib import Path
import stat

from . import provenance, toml
from .codex import Reader, outside_codex_home
from .project_launch_sources import project_mode
from .provenance import Inventory
from .instructions import (FENCE, LIST_ITEM, INSTRUCTION_SOURCE, INSTRUCTION_UNREAD, hidden_text, read_instruction, recognize,
                           unreviewed_program_lines)
from .project_launches import instruction_launches, launch_entries, launch_location, project_launches
from .claude_skills import launch_skills
from .rules import HIDDEN_INSTRUCTION, INSTRUCTED_NETWORK, UNREVIEWED_PROGRAM

OVERRIDE = "AGENTS.override.md"
DEFAULT = "AGENTS.md"
PROJECT_BUDGET = 32 * 1024
NETWORK_LIMITS = "Web search, MCP servers and apps were not compared."
SCOPE = ("The instruction comparison covers configured network access for shell commands and "
         f"instructions to run programs while skipping review. {NETWORK_LIMITS}")


def candidate_size(folder, name, sources, label):
    try:
        info = (folder / name).lstat()
    except FileNotFoundError:
        return None
    except OSError:
        return 0
    if stat.S_ISREG(info.st_mode):
        return info.st_size
    if stat.S_ISLNK(info.st_mode):
        return 0
    if sources:
        sources.skipped(f"{label}: {name}", "Not a regular file.")
    return None


def read(folder, name, label, gaps, sources):
    text = read_instruction(name, folder)
    if sources:
        sources.outcome(f"{label}: {name}", text)
    if isinstance(text, Exception):
        gaps.append(INSTRUCTION_UNREAD.format(f"{label}: {name}"))
        return None
    return text


def home_document(home, skipped, gaps, sources):
    label = "Codex home"
    for name in (OVERRIDE, DEFAULT):
        if candidate_size(home, name, sources, label) is None:
            continue
        text = read(home, name, label, gaps, sources)
        if text and text.strip():
            if name == OVERRIDE and candidate_size(home, DEFAULT, sources, label) is not None:
                skipped.append(f"{label}: {DEFAULT}")
                sources.skipped(f"{label}: {DEFAULT}", "AGENTS.override.md takes precedence.")
            return [(f"{label}: {name}", text, None)]
    return []


def project_folders(workspace="."):
    cwd = Path(workspace).resolve(strict=True)
    folders = (cwd, *cwd.parents)
    for depth, folder in enumerate(folders):
        try:
            (folder / ".git").stat()
        except FileNotFoundError:
            continue
        return reversed(folders[:depth + 1])
    return (cwd,)


PROJECT_MCP = ".codex/config.toml"
PROJECT_TRUST = ("Codex uses each folder's project configuration when you trust that folder. "
                 "These MCP declarations don't establish which servers run or what they can access.")


def project_configs(workspace):
    try:
        folders = list(project_folders(workspace or "."))
    except (OSError, RuntimeError):
        return
    for depth, folder in enumerate(reversed(folders)):
        try:
            mode = project_mode(folder, PROJECT_MCP)
        except FileNotFoundError:
            continue
        except OSError:
            mode = None
        try:
            if not outside_codex_home(folder / ".codex"):
                continue
            if mode is None or not stat.S_ISREG(mode):
                raise OSError
        except OSError as error:
            yield depth, folder, error
        else:
            yield depth, folder, None


def project_mcp(workspace, sources, gaps):
    entries = []
    for depth, folder, error in project_configs(workspace):
        source = "../" * depth + PROJECT_MCP
        text = error or read_instruction(PROJECT_MCP, folder, single_link=True)
        try:
            if isinstance(text, Exception):
                reason = provenance.failure(text)
            else:
                data = toml.loads(text)
                reason = None
        except (ValueError, RecursionError):
            reason = "Invalid TOML."
        if reason:
            gaps.append(f"{source}: Could not inspect project MCP declarations. {reason}")
            if not depth:
                sources.skipped(source, reason)
            continue
        if not depth:
            sources.add(source)
        reader = Reader(source)
        servers = reader.table(data.get("mcp_servers", {}), "mcp_servers")
        for name, server in reader.named(servers, "mcp_servers"):
            observations = []
            if "enabled" in server:
                enabled = reader.boolean(server, "enabled", None, f"mcp_servers.{name}.enabled")
                if enabled is not None:
                    observations.append("enabled = " + str(enabled).lower())
            if "command" in server:
                observations.append("command configured")
            if "url" in server:
                observations.append("URL configured")
            reader.add(["mcp_servers", name], "MCP server", observations or ["declared"])
        entries.extend(reader.entries)
        gaps.extend(sorted(reader.gaps))
    return entries


def project_document_gaps(settings):
    names = [key for key in ("project_doc_fallback_filenames", "project_root_markers", "project_doc_max_bytes")
             if key in settings]
    projects = settings.get("projects")
    if isinstance(projects, dict) and any(isinstance(project, dict) and project.get("trust_level") == "untrusted"
                                           for project in projects.values()):
        names.append("untrusted project declarations")
    return [f"Project instructions weren't checked because stay-safe doesn't apply {name}." for name in names]


def budget_gap(label, name):
    return (f"{label}: {name} and any later project instructions were not checked "
            "because the default 32 KiB budget ran out.")


def project_documents(folders, skipped, gaps, sources):
    documents, used = [], 0
    for index, folder in enumerate(folders):
        if index == len(folders) - 1:
            label = "Current folder"
        elif index == 0:
            label = "Repository root"
        else:
            label = "Folder between the repository root and current folder"
        inventory = sources if index == len(folders) - 1 else None
        name = OVERRIDE
        size = candidate_size(folder, name, inventory, label)
        if size is None:
            name = DEFAULT
            size = candidate_size(folder, name, inventory, label)
            if size is None:
                continue
        elif candidate_size(folder, DEFAULT, inventory, label) is not None:
            skipped.append(f"{label}: {DEFAULT}")
            if inventory:
                inventory.skipped(f"{label}: {DEFAULT}", "AGENTS.override.md takes precedence.")
        remaining = PROJECT_BUDGET - used
        if not remaining or size > remaining:
            if inventory:
                inventory.skipped(f"{label}: {name}", "The project instruction budget ran out.")
            gaps.append(budget_gap(label, name))
            break
        text = read(folder, name, label, gaps, inventory)
        if text is None:
            return []
        size = len(text.encode("utf-8"))
        if size > remaining:
            gaps.append(budget_gap(label, name))
            break
        if text.strip():
            used += size
            path = "../" * (len(folders) - index - 1) + name
            documents.append((f"{label}: {name}", text, path))
    return documents


def network_setting(settings):
    if "default_permissions" in settings:
        return None, "default_permissions selects a permission profile"
    mode = settings.get("sandbox_mode")
    if mode == "danger-full-access":
        return "sandbox_mode", 'sandbox_mode = "danger-full-access"'
    if mode == "read-only":
        return None, None
    if mode != "workspace-write":
        return None, "sandbox_mode is missing or unsupported"
    workspace = settings.get("sandbox_workspace_write", {})
    access = workspace.get("network_access", False) if isinstance(workspace, dict) else None
    if access is True:
        return "sandbox_workspace_write.network_access", "sandbox_workspace_write.network_access = true"
    if access is not False:
        return None, "sandbox_workspace_write.network_access is invalid"
    return None, None


def inspect(home, settings, references, sources=None):
    sources = sources or Inventory()
    skipped, gaps, risks, entries = [], [], [], []
    documents = home_document(home, skipped, gaps, sources)
    limits = project_document_gaps(settings)
    gaps.extend(limits)
    try:
        folders = list(project_folders())
    except (OSError, RuntimeError):
        gaps.append("Project instructions weren't checked because stay-safe couldn't locate the repository root.")
        folders = []
    if folders:
        if not limits:
            documents.extend(project_documents(folders, skipped, gaps, sources))
        for index, folder in enumerate(folders):
            prefix = "../" * (len(folders) - index - 1)
            for name in (".agents", ".codex"):
                launch_skills(folder, (name, "skills"), prefix, "Codex project", references, entries, gaps,
                              sources=sources, project=(folders[0], "../" * (len(folders) - 1)))
        prefix = "../" * (len(folders) - 1)
        found, missing = project_launches(folders[0], prefix, read_instruction, references, sources)
        entries.extend(found)
        gaps.extend(missing)

    for position, (label, text, path) in enumerate(documents, 1):
        source = INSTRUCTION_SOURCE.format(position)
        if hidden_text(text):
            entries.append({"id": f"{source}:hidden-text", "source": source, "name": "hidden text",
                            "kind": "instruction file", "observations": [f"{label} contains hidden text"],
                            "facts": {HIDDEN_INSTRUCTION.id: True}})
        scripts = []
        found = list(instruction_launches(text, FENCE, LIST_ITEM, references=scripts))
        if path is not None and path.endswith(DEFAULT):
            entries.extend(launch_entries(source, path, found, instruction=True))
        for line, reference, at_project_root in scripts:
            if folders and not limits and (path is not None or at_project_root):
                depth = len(folders) - 1 if at_project_root else path.count("../")
                root, prefix = folders[-1 - depth], "../" * depth
            else:
                root, prefix = None, ""
            references.add(reference, launch_location(path or label, line, False), root, prefix, scoped=True)
        if path is not None:
            for line in unreviewed_program_lines(text):
                entries.append({"id": f"{source}:unreviewed-program-{line}", "source": source,
                                "name": "unreviewed program", "kind": "instruction file",
                                "observations": [f"{label}, line {line}"],
                                "facts": {UNREVIEWED_PROGRAM.id: True, "path": path, "line": line}})

    sources = [label for label, text, _ in documents if recognize(text)["network"]]
    if sources:
        setting, reason = network_setting(settings)
        if setting:
            labels = "; ".join(sources)
            risks.append({"rule": INSTRUCTED_NETWORK.id, "entry": f"config-1:{setting}",
                          "explanation": (f"Instructions from {labels} ask Codex to avoid the network. Configured "
                                          f"{reason} allows network access for shell commands. {NETWORK_LIMITS}"),
                          "incidents": list(INSTRUCTED_NETWORK.incidents)})
        elif reason:
            gaps.append(f"The network instruction wasn't compared with the configured network setting because {reason}.")
    return {"loaded": [label for label, _, _ in documents], "skipped": skipped}, gaps, risks, entries
