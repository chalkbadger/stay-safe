import argparse
import os
from pathlib import Path
import re
import stat
import sys

from .provenance import Inventory
from . import (chalkbadger_data, claude_report, claude_skills, claude_startup, disclosure, expected_repo, launcher_guard,
               mcp_advisories, other_projects, scheduled_launches, selected_file)
from .codex import (REQUIREMENTS_FILE, codex_home_override, public_name, series, read_legacy_requirements,
                    read_system_requirements, user_home)
from .codex_instructions import project_configs, project_folders
from .git_objects import metadata
from .instructions import read_instruction, read_instructions
from .project_launches import ScriptReferences, project_launches
from .report import count, inspect, render_all, report_problems
from .repo_locations import index_entries
from .save import NAME, quote_path, save
from .provenance import INSTALLED
from .claims.secrets import CREDENTIAL_SERVICES
from .startup_summary import summary
from .short_report import command_without_options, options, short_lines, short_report

FEEDBACK = "Report a problem or suggest an idea: https://github.com/chalkbadger/stay-safe/issues/new/choose\n"
SAVE_FOLDER = "the current directory" if INSTALLED else "the stay-safe folder"
NOT_SAVED = f"Could not save {NAME} in {SAVE_FOLDER}; the full report follows.\n"


def open_command(path, platform=None):
    opener = "open" if (platform or sys.platform) == "darwin" else "xdg-open"
    quoted = quote_path(path)
    return f"Saved the formatted report. Open it with: {opener} {quoted}\n"

SYSTEM = Path("/etc/codex")
AGENTS = ("codex", "claude")
PROG = (sys.executable.rsplit("/", 1)[-1] or "python3") + " -m stay_safe"


class Parser(argparse.ArgumentParser):
    def exit(self, status=0, message=None):
        if status:
            message = (message or "") + FEEDBACK
        super().exit(status, message)

    def error(self, message):
        self.exit(1, "Invalid arguments. Use --help.\n")


def codex_home():
    value = codex_home_override()
    if value:
        try:
            if Path(value).is_dir():
                return Path(value), None
        except OSError:
            pass
        return None, ("Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; "
                      "Codex would not start, so no default files were inspected.")
    home = user_home()
    if home is not None:
        return home / ".codex", None
    return None, ("Codex home: CODEX_HOME is unset and the home directory cannot be determined; "
                  "no default files were inspected.")


def hooks_json(home, *, include_unreadable=False, sources=None, label=None):
    try:
        regular = stat.S_ISREG((home / "hooks.json").stat().st_mode)
        if not regular and sources:
            sources.skipped(label, "Not a regular file.")
        return regular
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        if sources and not include_unreadable:
            sources.skipped(label, "Could not check the file.")
        return include_unreadable


def plugins_cache(home):
    def folders(path):
        return [path / name for name in os.listdir(path) if (path / name).is_dir()]
    try:
        if any(folders(plugin) for market in folders(home / "plugins" / "cache") for plugin in folders(market)):
            return "Codex home: plugins/cache holds Codex plugins that were not inspected."
    except FileNotFoundError:
        pass
    except OSError:
        return ("Codex home: Could not check the plugin cache. "
                "Check that you can open plugins/cache in your Codex folder.")
    return None


def skills(root, found_gap, failure_gap):
    failed = False

    def mode(path, follow=True):
        try:
            info = path.stat() if follow else path.lstat()
            return stat.S_IFMT(info.st_mode)
        except (FileNotFoundError, NotADirectoryError):
            return None

    try:
        if mode(root) != stat.S_IFDIR:
            return None
        seen = {root.resolve()}
        queue = [(root, 0)]
        for folder, depth in queue:
            try:
                names = sorted(os.listdir(folder))
            except OSError:
                failed = True
                continue
            for name in names:
                path = folder / name
                try:
                    kind = mode(path)
                    if mode(path, follow=False) == stat.S_IFLNK and kind != stat.S_IFDIR:
                        continue
                    if name == "SKILL.md" and kind == stat.S_IFREG:
                        return found_gap
                    if kind == stat.S_IFDIR and depth < 6 and not name.startswith(".") and path.resolve() not in seen:
                        seen.add(path.resolve())
                        queue.append((path, depth + 1))
                except OSError:
                    failed = True
    except OSError:
        failed = True
    if failed:
        return failure_gap
    return None


def folder_identity(path):
    try:
        info = path.stat()
        return info.st_dev, info.st_ino
    except OSError:
        pass
    try:
        return path.resolve()
    except (OSError, RuntimeError):
        return path.absolute()


USER_SKILLS_UNKNOWN = "Could not check ~/.agents/skills because the home folder could not be determined."


def skill_gaps(home):
    codex_root = (home / "skills").absolute()
    roots = {folder_identity(codex_root): (codex_root, (
        "Codex home: skills holds Codex skills that were not inspected.",
        "Codex home: Could not check the skills folder. Check that you can open skills in your Codex folder.",
    ))}
    user = user_home()
    if user is None:
        yield USER_SKILLS_UNKNOWN
    elif user.is_absolute():
        user_root = user / ".agents" / "skills"
        key = folder_identity(user_root)
        roots[key] = (roots.get(key, (user_root,))[0], (
            "~/.agents/skills holds Codex skills that were not inspected.",
            "Could not check ~/.agents/skills. Check that you can open the folder.",
        ))
    for root, (found_gap, failure_gap) in roots.values():
        gap = skills(root, found_gap, failure_gap)
        if gap:
            yield gap


def environments_toml(home):
    try:
        if not stat.S_ISREG((home / "environments.toml").stat().st_mode):
            return "Codex home: environments.toml is not a file; Codex fails to read it."
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return ("Codex home: Could not check environments.toml. "
                "Check that you can open environments.toml in your Codex folder.")
    return "Codex home: environments.toml exists and was not inspected."


def profile_files(home, sources=None):
    try:
        names = sorted(name for name in os.listdir(home)
                       if name.casefold().endswith(".config.toml") and (home / name).is_file())
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError:
        return ["Codex home: Could not check for profile files. Check that you can open your Codex folder."]
    if sources:
        for number, name in enumerate(names, 1):
            sources.skipped(f"Codex profile {number} (name withheld)", "Discovery excludes profile settings.")
    shown = [f"Codex home: {name} is a profile file that was not inspected." for name in names
             if public_name(name[:-len(".config.toml")]) and not name.startswith(".")]
    if len(shown) < len(names):
        shown.append("Codex home: A profile file whose name was withheld was not inspected.")
    return shown


def legacy_system_config(sources):
    label = "/etc/codex/managed_config.toml"
    try:
        (SYSTEM / "managed_config.toml").stat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        sources.skipped(label, "Could not check the file.")
    else:
        sources.skipped(label, "Only file metadata was checked.")
    return True


def system_config(sources, *, checked_requirements=False):
    label = "/etc/codex"
    try:
        if not SYSTEM.is_dir():
            return False
        names = ["config.toml"]
        if not checked_requirements:
            names.append("requirements.toml")
        for name in names:
            label = f"/etc/codex/{name}"
            if (SYSTEM / name).is_file():
                sources.skipped(label, "Only file metadata was checked.")
                return True
        label = "/etc/codex/rules"
        rules = [name for name in os.listdir(SYSTEM / "rules") if name.endswith(".rules")]
        for number in range(len(rules)):
            sources.skipped(f"System rules file {number + 1} (name withheld)", "Only the directory was listed.")
        return bool(rules)
    except FileNotFoundError:
        return False
    except OSError:
        sources.skipped(label, "Could not check this location.")
        return True


def directory_status(path):
    try:
        return "directory" if stat.S_ISDIR(path.stat().st_mode) else "not a directory"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unreadable"


def claude_home():
    override = os.environ.get("CLAUDE_CONFIG_DIR")
    label = "$CLAUDE_CONFIG_DIR" if override else "~/.claude"
    home = None
    if override:
        home = Path(override)
    elif (account := user_home()) is not None:
        home = account / ".claude"
    status = directory_status(home) if home is not None else "missing"
    return home, label, status


def account_file(config):
    override = os.environ.get("CLAUDE_CONFIG_DIR")
    account = user_home()
    if override:
        return config / ".claude.json", "$CLAUDE_CONFIG_DIR/.claude.json", project_key(), account, config
    return (account / ".claude.json", "~/.claude.json", project_key(), account, config) if account is not None else None


def project_key():
    try:
        start = Path(".").resolve(strict=True)
        checkout = git_checkout(start)
        return str(start if checkout is None else checkout[3])
    except (OSError, ValueError, RuntimeError):
        return None


def git_checkout(start):
    for root in (start, *start.parents):
        marker = root / ".git"
        try:
            mode = marker.lstat().st_mode
        except FileNotFoundError:
            continue
        break
    else:
        return None

    worktree = root
    gitdir = common = marker
    label = "repository root"
    if stat.S_ISREG(mode):
        pointer = os.fsdecode(metadata(marker, 8192, single_link=True)).rstrip("\r\n")
        if not pointer.startswith("gitdir: ") or not pointer[8:]:
            raise ValueError("invalid gitdir pointer")
        gitdir = (root / pointer[8:]).resolve(strict=True)
        common = gitdir
        try:
            common_path = os.fsdecode(metadata(gitdir / "commondir", 8192, single_link=True)).rstrip("\r\n")
        except FileNotFoundError:
            if gitdir.parent.name == "worktrees":
                raise ValueError("worktree without commondir")
            (gitdir / "HEAD").stat()
        else:
            common = (gitdir / common_path).resolve(strict=True)
            if not common_path or common.name != ".git" or not stat.S_ISDIR(common.stat().st_mode):
                raise ValueError("invalid commondir")
            (common / "HEAD").stat()
            root, label = common.parent, "main checkout"
    elif not stat.S_ISDIR(mode):
        raise ValueError("invalid .git entry")
    else:
        (marker / "HEAD").stat()
    return worktree, gitdir, common, root, label


def repository_local_gap(sources=None, *, include_private=False):
    sources = sources or Inventory()
    if sys.platform == "win32":
        return None, None, False
    root = None
    try:
        start = Path(".").resolve(strict=True)
        checkout = git_checkout(start)
        if checkout is None:
            return None, None, False
        root, label = checkout[3:]
        home = user_home()
        if root == start or (home is not None and folder_identity(root) == folder_identity(home)):
            return None, root, False
        try:
            (root / ".claude" / "settings.local.json").lstat()
        except (FileNotFoundError, NotADirectoryError):
            return None, root, False
        if include_private and label == "main checkout":
            worktree, gitdir, common = checkout[:3]
            if gitdir.parent != common / "worktrees":
                raise ValueError
            backlink = os.fsdecode(metadata(gitdir / "gitdir", 8192, single_link=True)).rstrip("\r\n")
            if (gitdir / backlink).resolve(strict=True) != worktree / ".git":
                raise ValueError
        return claude_report.ROOT_LOCAL_GAPS[label], root, True
    except (OSError, ValueError, RuntimeError):
        sources.skipped("Repository local settings", "Could not check the repository location.")
        return claude_report.LOCAL_LOCATION_GAP, root, False


def claude_project(home, sources=None, *, include_private=False):
    sources = sources or Inventory()
    folder = Path(".claude")
    unchecked = claude_report.PROJECT_FOLDER_GAP
    try:
        names = os.listdir(folder)
    except (FileNotFoundError, NotADirectoryError):
        return None, False, None
    except OSError:
        sources.skipped(".claude/settings.json", "Could not check the project settings folder.")
        sources.skipped(".claude/settings.local.json", "Could not check the project settings folder.")
        return None, False, unchecked
    has_local = "settings.local.json" in names
    if has_local and not include_private:
        sources.skipped(".claude/settings.local.json", "Discovery excludes private project settings.")
    if "settings.json" not in names:
        return None, has_local, None
    if home is not None:
        try:
            here, user = folder.stat(), home.stat()
        except (FileNotFoundError, NotADirectoryError):
            return folder / "settings.json", has_local, None
        except OSError:
            sources.skipped(".claude/settings.json", "Could not compare the user and project folders.")
            return None, has_local, unchecked
        if (here.st_dev, here.st_ino) == (user.st_dev, user.st_ino):
            return None, has_local, None
    return folder / "settings.json", has_local, None


def has_mcp_json(sources=None):
    try:
        Path(".mcp.json").lstat()
    except OSError as error:
        if sources:
            sources.outcome(".mcp.json", error)
        return False
    return True


def parent_mcp_files():
    try:
        folders = Path().absolute().parents
    except PermissionError:
        return [], [claude_report.MCP_PARENT_UNCHECKED.format("../" + claude_report.MCP_FILE),
                    claude_report.MCP_HIGHER_PARENTS_UNCHECKED]
    except OSError:
        return [], [claude_report.MCP_PARENTS_UNKNOWN]
    found, gaps = [], []
    for level, folder in enumerate(folders, 1):
        label = "../" * level + claude_report.MCP_FILE
        try:
            (folder / claude_report.MCP_FILE).lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            gaps.append(claude_report.MCP_PARENT_UNCHECKED.format(label))
            continue
        found.append((label, folder / claude_report.MCP_FILE))
    return found, gaps


def unloaded_parent_settings(config_home, root_gap, root):
    try:
        folders = Path().absolute().parents
    except OSError:
        return [], ["Parent settings files: stay-safe couldn't determine the starting folder."]
    home = user_home()
    home_id = folder_identity(home) if home is not None else None
    root_id = folder_identity(root) if root is not None else None
    config_id = folder_identity(config_home) if config_home is not None else None
    unknown_root = root is None and root_gap == claude_report.LOCAL_LOCATION_GAP
    found, gaps = [], []
    for level, folder in enumerate(folders, 1):
        identity = folder_identity(folder)
        if identity == home_id:
            continue
        settings = folder / ".claude"
        names = []
        if config_id is None or folder_identity(settings) != config_id:
            names.append("settings.json")
        if identity != root_id and not unknown_root:
            names.append("settings.local.json")
        for name in names:
            label = "../" * level + ".claude/" + name
            try:
                (settings / name).lstat()
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError:
                gaps.append(f"stay-safe couldn't check whether {label} exists.")
            else:
                found.append(label)
    return found, gaps


def checkout_entry(checkout, path):
    root, gitdir = checkout[:2]
    relative = os.fsencode("/".join(path.relative_to(root).parts))
    index = metadata(gitdir / "index", 64 * 1024 * 1024)
    return index_entries(index, {relative}, sparse=True).get(relative)


def tracked_settings(path):
    try:
        path = Path(path).resolve(strict=True)
        checkout = git_checkout(path.parent)
        if not checkout:
            return False
        entry = checkout_entry(checkout, path)
        return bool(entry and stat.S_ISREG(entry[0]) and not entry[2] & 0x2000)
    except (OSError, ValueError, RuntimeError, IndexError):
        return False


def claude_instruction_project(checkout):
    project, gitdir, common = checkout[:3]
    while project != project.parent and gitdir == common:
        try:
            enclosing = git_checkout(project.parent)
            if enclosing is None:
                break
            entry = checkout_entry(enclosing, project)
        except (OSError, ValueError, RuntimeError, IndexError):
            break
        if entry is None or entry[0] != 0o160000:
            break
        project, gitdir, common = enclosing[:3]
    return project


def claude_instructions(references, sources=None):
    sources = sources or Inventory()
    try:
        start = Path(".").resolve(strict=True)
    except (OSError, RuntimeError):
        read, gaps = read_instructions(Path("."), None, None, sources)
        return read, [*gaps, "Parent instruction files: stay-safe couldn't determine the starting folder. Imports were not checked."], None, []
    home = user_home()
    if home is not None:
        try:
            home = home.resolve()
        except (OSError, RuntimeError):
            home = None
    memory_project = None
    try:
        checkout = git_checkout(start)
        memory_project = start if checkout is None else checkout[0]
        project = start if checkout is None else claude_instruction_project(checkout)
    except (OSError, ValueError, RuntimeError):
        project = None
    read, gaps = read_instructions(start, project, home, sources)
    if project is None and any(record.name.startswith("../") for record in read):
        gaps.append("Parent instruction files: stay-safe couldn't determine which files are above the Git project.")
    launches = []
    launch_project = memory_project
    if launch_project is None:
        try:
            launch_project = next(iter(project_folders()))
        except (OSError, RuntimeError):
            gaps.append("Project launches weren't checked because stay-safe couldn't locate the project root.")
    if launch_project is not None:
        prefix = "../" * len(start.relative_to(launch_project).parts)
        launches, missing = project_launches(launch_project, prefix, read_instruction, references, sources)
        gaps.extend(missing)
    return read, gaps, memory_project, launches


def claude_run(home, label, status, path, local_gaps, project_gap, required, has_mcp=False, has_local=False,
               root_gap=None, root=None, skill_entries=(), skill_commands=(), skill_grants=(), skill_gaps=(), skill_launches=(), references=None,
               check_launcher=True, advisories=None, sources=None, private_starts=None, fixing=False, include_private=False, rerun=None,
               selected=None, others=None):
    sources = sources or Inventory()
    if status not in ("missing", "directory"):
        sources.skipped(label, "Could not open the settings directory.")
    paths, scopes, files, gaps = [], [], {}, list(skill_gaps)
    if status == "directory":
        paths, scopes, files = [home / "settings.json"], ["user"], {"settings-1": f"{label}/settings.json"}
    elif required:
        reason = {"missing": "was not found", "not a directory": "is not a directory",
                  "unreadable": "could not be checked"}[status]
        gaps.append(f"Claude Code home: {label} {reason}; no files in it were inspected.")
    if path is not None:
        paths.append(path)
        scopes.append("project")
        files[f"settings-{len(paths)}"] = ".claude/settings.json"
    private = {}
    if include_private:
        for folder, gap in ((root, root_gap), (Path("."), claude_report.PROJECT_LOCAL_GAP if has_local else None)):
            if gap not in claude_report.LOCAL_COPY_GAPS:
                continue
            paths.append(folder / ".claude/settings.local.json")
            scopes.append("project")
            source = f"settings-{len(paths)}"
            private[source] = gap
            place = claude_report.LOCAL_PLACES[gap]
            files[source] = ("" if folder == Path(".") else place + ": ") + ".claude/settings.local.json"
        has_local = False
    gaps.extend(local_gaps)
    if project_gap:
        gaps.append(project_gap)
    parents, unchecked = parent_mcp_files()
    gaps.extend(unchecked)
    unloaded, unchecked = unloaded_parent_settings(home, root_gap, root)
    gaps.extend(unchecked)
    instructions, unchecked, memory_project, launches = claude_instructions(references, sources)
    launches.extend(skill_launches)
    gaps.extend(unchecked)
    scheduled, unchecked = scheduled_launches.inspect(sources)
    gaps.extend(unchecked)
    mcp_files = [(claude_report.MCP_FILE, Path(claude_report.MCP_FILE))] if has_mcp else []
    return claude_report.inspect(paths, discovered=True, scopes=scopes, gaps=gaps, discovered_files=files, fixing=fixing, private=private, rerun=rerun,
                                 selected=selected, others=others,
                                 private_starts=private_starts, plugin_home=(home if status == "directory" else None, label),
                                 mcp_files=mcp_files + parents, instructions=instructions, account_file=account_file(home),
                                 has_local=has_local, memory_project=memory_project,
                                 unloaded_settings=unloaded, skill_entries=skill_entries, skill_commands=skill_commands, skill_grants=skill_grants,
                                 project_entries=[*launches, *scheduled],
                                 check_launcher=check_launcher, advisories=advisories, launch_references=references, sources=sources), files


def claude_skill_roots(home=None):
    try:
        start = Path(".").resolve(strict=True)
    except (OSError, RuntimeError):
        if home is not None and home.is_absolute():
            yield home, ("skills",), "user"
        return
    try:
        checkout = git_checkout(start)
    except (OSError, ValueError, RuntimeError):
        checkout = None
    if home is not None:
        home = start / home
        yield home, ("skills",), "user"
    project = start if checkout is None else checkout[0]
    for folder in (start, *start.parents):
        if folder / ".claude" != home:
            yield folder, (".claude", "skills"), "project"
        if folder == project:
            break


def claude_skill_scan(home=None, sources=None, *, commands=None, grants=None):
    sources = sources or Inventory()
    roots = list(claude_skill_roots(home))
    project_folders = [base for base, _, scope in roots if scope == "project"]
    references, launches = ScriptReferences(sources.reader(read_instruction, "Referenced script")), []
    if not project_folders:
        entries, gaps = claude_skills.inspect(roots, commands=commands, grants=grants, sources=sources)
    else:
        start, project = project_folders[0], project_folders[-1]
        project_base = project, "../" * len(start.relative_to(project).parts)

        def add_launches(base, parts, position, name, text, gaps):
            prefix = "../" * len(start.relative_to(base).parts)
            claude_skills.launch_skill(base, parts, prefix, position, name, text, references, launches, gaps,
                                       project=project_base)

        entries, gaps = claude_skills.inspect(roots, commands=commands, grants=grants, launch_document=add_launches, sources=sources)
    return entries, gaps, launches, references


def discover_runs(args, agents, *, check_launcher=True, advisories=None, fixing=False, selected=None, others=None):
    runs = discovered_agent_reports(args, agents, check_launcher=check_launcher, advisories=advisories, fixing=fixing,
                                    selected=selected, others=others)
    if check_launcher and os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        shared = Inventory()
        note, gap = launcher_guard.inspect(shared)
        for report, _ in runs:
            report["sources"].extend(shared.entries)
            if note:
                report["catalog"].append(note)
            if gap:
                report["inspection_gaps"].append(gap)
                report["file_inspection"] = "incomplete"
    return runs


def discovered_agent_reports(args, agents, *, check_launcher, advisories, private_starts=None, fixing=False,
                             selected=None, others=None):
    if agents == ["codex"]:
        return [codex_run(args, advisories=advisories, selected=selected, others=others)]
    sources = Inventory()
    skill_commands, skill_grants = [], []
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        path = Path(".claude/settings.json")
        files = {"settings-1": str(path)}
        runs = [codex_run(args, advisories=advisories, selected=selected, others=others)] if "codex" in agents or args.workspace is not None else []
        skill_entries, skill_gaps, launches, references = claude_skill_scan(sources=sources, commands=skill_commands, grants=skill_grants)
        report = claude_report.inspect([path], discovered=True, scopes=["project"], discovered_files=files, cloud=True,
                                       skill_entries=skill_entries, skill_commands=skill_commands, skill_grants=skill_grants,
                                       project_entries=launches, gaps=skill_gaps,
                                       launch_references=references, advisories=advisories, sources=sources,
                                       selected=selected, others=others)
        return [*runs, (report, files)]
    home, label, status = claude_home()
    skill_entries, skill_gaps, skill_launches, references = claude_skill_scan(
        home if status == "directory" else None, sources, commands=skill_commands, grants=skill_grants)
    include_private = fixing or (hasattr(args, "include_private") and args.include_private)
    path, has_local, project_gap = claude_project(home if status == "directory" else None, sources, include_private=include_private)
    local_gaps = [claude_report.PROJECT_LOCAL_GAP] if has_local and not include_private else []
    root_gap, root, has_root_local = repository_local_gap(sources, include_private=include_private)
    if root_gap and not (has_root_local and include_private):
        local_gaps.append(root_gap)
    has_mcp = has_mcp_json(sources)
    configured = bool(os.environ.get("CLAUDE_CONFIG_DIR"))
    if agents:
        include_claude, include_codex = "claude" in agents, "codex" in agents
    else:
        found_project = (path is not None or has_local or has_mcp or has_root_local or include_private and root_gap is not None
                         or bool(skill_entries or skill_grants or skill_gaps or skill_launches or references.locations or references.rejected))
        include_claude = (status != "missing" or configured or found_project or project_gap is not None
                          or os.environ.get(claude_startup.MARKER) == "1")
        include_codex = True
        if args.workspace is None and (status == "directory" or found_project) and not codex_home_override():
            codex, _ = codex_home()
            include_codex = (codex is not None and directory_status(codex) != "missing") or any(project_configs(None))
    runs = []
    managed_bypass_path = None
    if include_claude:
        rerun = None
        if local_gaps and not include_private and hasattr(args, "include_private"):
            flags = options(args)
            if args.format:
                flags.extend(["--format", args.format])
            if args.full:
                flags.append("--full")
            if args.save:
                flags.append("--save")
            rerun = (command_without_options(private=True), " ".join([*flags, "--include-private"]))
        required = bool(agents) or configured or status != "missing"
        claude_scan = claude_run(home, label, status, path, local_gaps, project_gap, required, has_mcp,
                                 private_starts=private_starts, has_local=has_local, root_gap=root_gap, root=root, fixing=fixing,
                                 include_private=include_private, rerun=rerun,
                                 skill_entries=skill_entries, skill_commands=skill_commands, skill_grants=skill_grants, skill_gaps=skill_gaps,
                                 skill_launches=skill_launches, references=references,
                                 check_launcher=check_launcher, advisories=advisories, sources=sources,
                                 selected=selected, others=others)
        runs.append(claude_scan)
        managed_bypass_path = claude_scan[0].get("_managed_bypass_path")
    if include_codex:
        runs.insert(0, codex_run(args, advisories=advisories, managed_bypass_path=managed_bypass_path, selected=selected,
                                 others=others))
        if not agents and not include_claude and args.workspace is None and not codex_home_override():
            codex, _ = codex_home()
            report = runs[0][0]
            if codex and directory_status(codex) == "missing" and not report["sources"] and not any(project_configs(None)):
                report["_no_setup"] = True
    return runs


def credential_service(name):
    if name in CREDENTIAL_SERVICES:
        return CREDENTIAL_SERVICES[name]
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        for known_name, service in CREDENTIAL_SERVICES.items():
            if name.endswith("_" + known_name):
                return service
    return None


def check_environment_names():
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.stderr.write("Run --check-env in an interactive terminal so you can choose who sees the names.\n")
        return 1
    matches = sorted((name, service) for name in os.environ if (service := credential_service(name)))
    print("We checked this command’s environment for variable names commonly used to store API keys and tokens.")
    if not matches:
        print("No matching names found. Credentials stored under other names would go undetected.")
        return 0
    print("Anyone who can read this terminal can see the names you reveal.")
    print("Using Codex? These names will be visible to Codex in this conversation.")
    print("Using Claude Code? These names will be visible to Claude Code in this conversation.")
    print("Type Show matching names to reveal them, or press Enter to stop: ", end="", flush=True)
    if sys.stdin.readline().rstrip("\r\n") != "Show matching names":
        print("Names withheld.")
        return 0
    if len(matches) == 1:
        name, service = matches[0]
        print(f"This command received {name}. Stay-safe checked only the name. "
              f"If your commands don’t need {service} access, "
              "start your session without that variable and run the check again.")
    else:
        print("This command received these variables:")
        for name, service in matches:
            print(f"  {name} — {service}")
        print("Stay-safe checked only the names. For each service your commands don’t need, "
              "start your session without its listed variables and run the check again.")
    return 0


def main(argv=None):
    parser = Parser(prog=PROG, description="Read Codex and Claude Code settings and print a shareable report.")
    parser.add_argument("--check-env", action="store_true",
                        help="Privately check this command’s environment for common API key and token names.")
    parser.add_argument("--include-private", action="store_true",
                        help="Include this project's private Claude Code settings during discovery.")
    parser.add_argument("--config", action="append", metavar="FILE",
                        help="--config reads Codex settings by default. For Claude Code settings, add --agent claude. "
                             "Inspect this file independently; repeat for more files.")
    parser.add_argument("--check-header-credentials", action="store_true",
                        help="Check inline headers of enabled Codex HTTP servers for bearer tokens.")
    parser.add_argument("--workspace", action="append", metavar="DIR",
                        help="Check project MCP declarations and compare Codex extra writable folders with this project's .codex directory.")
    parser.add_argument("--rules", action="append", metavar="FILE", help="Inspect one saved-rules file independently.")
    parser.add_argument("--records", action="append", metavar="FILE",
                        help="Check whether each agent could read this project-relative file and send it out by "
                             "command. The file is never opened.")
    parser.add_argument("--other-project", action="append", metavar="../NAME",
                        help="Check whether code run in this project could read this folder beside it; repeat for "
                             "more. The folder is never opened or listed.")
    parser.add_argument("--agent", action="append", choices=AGENTS,
                        help="Check this coding agent; repeat for both. With no files selected, inspect the agent folders found.")
    parser.add_argument("--fail-on-findings", action="store_true",
                        help="Exit 3 if the report has findings, even when some checks were incomplete.")
    parser.add_argument("--full", action="store_true", help="Show the detailed report instead of the short report.")
    parser.add_argument("--format", choices=("markdown", "json", "sarif"),
                        help="Choose the report format.")
    parser.add_argument("--mcp-advisories", metavar="FILE", help="Check MCP packages against local advisories.")
    parser.add_argument("--expect-repo", action="append", metavar="OWNER/REPO",
                        help="Compare this checkout's GitHub origin with the repository you meant to open.")
    data = parser.add_mutually_exclusive_group()
    data.add_argument("--data", metavar="FILE", help="Match MCP packages against a local signed chalkbadger data file.")
    data.add_argument("--fetch-data", action="store_true",
                      help="Download the signed public chalkbadger data once for this run.")
    parser.add_argument("--save", action="store_true",
                        help=f"Also save the report as a formatted page, {NAME}, in {SAVE_FOLDER}, and end with a command "
                             "that opens it. Use --save with Markdown output only.")
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["fix"]:
        if argv[1:] not in ([], ["--undo"]):
            parser.error("Use fix or fix --undo.")
        if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.environ.get("CLAUDECODE") or os.environ.get("CLAUDE_CODE_REMOTE") == "true":
            print("Run fix in a separate private terminal outside Claude Code.")
            return 1
        if sys.platform not in ("linux", "darwin"):
            print("Change this by hand. Safe settings exchange requires Linux or macOS.")
            return 1
        from .fix import run
        return run(parser.parse_known_args([])[0], bool(argv[1:]))
    if argv[:1] == ["logins"]:
        if len(argv) != 1:
            parser.exit(1, "Run stay-safe logins on its own, without options or paths.\n")
        from .logins import logins
        return logins()
    if argv[:1] == ["activity"]:
        from .activity import activity
        return activity(argv[1:])
    if argv[:1] == ["destination"]:
        from .destination import destination
        return destination(argv[1:])
    args, extra = parser.parse_known_args(argv)
    startup_summary = extra == ["--startup-summary"]
    if args.include_private and "--include-private" not in argv:
        parser.exit(1, "Use the full --include-private option to check saved approvals.\n")
    if args.check_env:
        if argv != ["--check-env"]:
            parser.exit(1, "Use --check-env on its own for a private check.\n")
        return check_environment_names()
    if args.expect_repo:
        if args.config or args.rules or args.workspace or startup_summary:
            parser.exit(1, "--expect-repo checks this checkout. Use it without --config, --rules, --workspace or "
                           "--startup-summary.\n")
        if len(args.expect_repo) > 1:
            parser.exit(1, "Name one repository with --expect-repo.\n")
        args.expect_repo = expected_repo.expected_name(args.expect_repo[0])
        if args.expect_repo is None:
            parser.exit(1, "--expect-repo needs OWNER/REPO, a GitHub owner and repository name.\n")
    if args.save and len(extra) == 1 and not extra[0].startswith("-"):
        parser.exit(1, f"--save takes no path. It saves {NAME} in {SAVE_FOLDER}.\n")
    if extra and not startup_summary:
        parser.error("Unexpected arguments.")
    if args.workspace and len(args.workspace) > 1:
        parser.exit(1, "Select only one directory with --workspace.\n")
    args.workspace = args.workspace[0] if args.workspace else None
    if args.workspace == "":
        parser.exit(1, "--workspace needs a directory. Use --help.\n")
    if args.rules and len(args.rules) != 1:
        parser.error("Only one rules file may be selected.")
    if args.save and args.format in ("json", "sarif"):
        parser.exit(1, f"--save can't be combined with --format {args.format}. Use --help.\n")
    agents = list(dict.fromkeys(args.agent or []))
    if startup_summary and (len(agents) != 1 or args.save or args.format or args.full):
        parser.error("A startup summary requires one agent and no other output format.")
    if args.include_private and (args.config or args.rules or startup_summary or agents == ["codex"]
                                 or os.environ.get("CLAUDE_CODE_REMOTE") == "true"):
        parser.exit(1, "Use --include-private for local Claude Code discovery without --config or --rules.\n")
    if args.config and len(agents) > 1:
        parser.exit(1, "--config needs one --agent: choose codex or claude.\n")
    if args.workspace is not None and agents == ["claude"]:
        parser.exit(1, "--workspace checks Codex settings only.\n")
    if args.rules and "claude" in agents:
        parser.exit(1, "--rules reads Codex files only.\n")
    selected = selected_target(parser, args, argv, agents)
    others = other_targets(parser, args, argv, agents)
    shared = Inventory()
    advisories = mcp_advisories.load(args.mcp_advisories, shared)
    if args.config or args.rules:
        paths = [Path(p) for p in args.config or []]
        if "claude" in agents:
            hosted = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
            report = claude_report.inspect(paths, hosted=hosted, advisories=advisories)
            home, _, _ = claude_home()
            for number, path in enumerate(paths, 1):
                if path.absolute() == Path(".claude/settings.local.json").absolute() or (
                        home and path.absolute() == (home / "settings.json").absolute()):
                    report.setdefault("_screen_scopes", {})[f"settings-{number}"] = "user"
                elif path.absolute() == Path(".claude/settings.json").absolute():
                    report.setdefault("_screen_scopes", {})[f"settings-{number}"] = "project"
            runs = [(report, {})]
        else:
            runs = [codex_run(args, advisories=advisories, selected=selected, others=others)]
    else:
        runs = discover_runs(args, agents, check_launcher=not startup_summary, advisories=advisories, selected=selected,
                             others=others)
    if selected is not None:
        mark_skipped(runs)
    if others is not None:
        other_projects.mark_skipped(runs)
    chalkbadger_data.check(runs, selected=args.data, download=args.fetch_data)
    if args.data is not None or args.fetch_data:
        label = "Selected chalkbadger data" if args.data is not None else "Downloaded chalkbadger data"
        checked = runs[0][0]
        if "published" in checked.get("chalkbadger_data", {}):
            shared.add(label)
        elif not any(gap.startswith(chalkbadger_data.GAP_PREFIX) and gap.endswith(": file is missing. Package matches were not checked.")
                     for gap in checked["inspection_gaps"]):
            shared.skipped(label, "Could not load valid chalkbadger data.")
    if shared.entries:
        for report, _ in runs:
            report["sources"].extend(shared.entries)
    expected = expected_repo.record(runs, args.expect_repo, git_checkout) if args.expect_repo else None
    has_gaps = any(result["inspection_gaps"] for result, _ in runs)
    status = 3 if expected == "mismatch" else 2 if has_gaps else 0
    if args.fail_on_findings and any(
        not claude_startup.is_startup_flag(risk) for result, _ in runs for risk in result["risks"]
    ):
        status = 3
    if startup_summary:
        report, _ = runs[0]
        lead = summary(report, agents[0])
        notice = "\t".join([lead, *short_lines(runs, lead)[0]])
        sys.stdout.buffer.write((notice + "\n").encode("utf-8"))
        return status
    if not (args.full or args.format or args.save):
        sys.stdout.write(short_report(runs, args))
        return status
    path = save(render_all(runs, "html")) if args.save else None
    if args.save and path is None:
        sys.stderr.write(NOT_SAVED)
        sys.stderr.flush()
    terminal = args.format is None and sys.stdout.isatty()
    sys.stdout.write(render_all(runs, args.format or ("plain" if terminal else "markdown")))
    if path is not None:
        sys.stdout.write(open_command(path))
    if terminal and not args.save:
        sys.stdout.flush()
        sys.stderr.write("Use --save to save a formatted HTML report.\n")
    if has_gaps:
        sys.stdout.flush()
        sys.stderr.write(closing_line(runs, args.format))
    return status


def selected_target(parser, args, argv, agents):
    selected_file.GUARD.set(None, None, None)
    if args.records is None:
        return None
    if not selected_file.spelled_out(argv):
        parser.exit(1, selected_file.FULL)
    if len(args.records) != 1:
        parser.exit(1, selected_file.ONE)
    pieces = selected_file.parts(args.records[0])
    if pieces is None:
        parser.exit(1, selected_file.INVALID)
    files = args.config or args.rules
    if args.workspace is None and (files or agents == ["codex"]):
        parser.exit(1, selected_file.NEEDS_ROOT)
    roots = [Path(args.workspace)] if args.workspace is not None else []
    if not files and agents != ["codex"]:
        roots.append(Path("."))
    try:
        separate = len({selected_file.identity(root) for root in roots}) > 1
    except OSError:
        separate = False
    if separate:
        parser.exit(1, selected_file.ROOTS)
    for root in roots:
        if error := selected_file.locate(root, pieces):
            parser.exit(1, error)
    try:
        target = roots[0].joinpath(*pieces)
        info = target.lstat()
        selected_file.GUARD.set((info.st_dev, info.st_ino), selected_file.identity(target.parent), pieces[-1])
    except OSError:
        parser.exit(1, selected_file.UNREADABLE)
    for value in (*(args.config or ()), *(args.rules or ()), args.mcp_advisories, args.data):
        try:
            same = value is not None and selected_file.identity(value) == selected_file.GUARD.target
        except OSError:
            same = False
        if same:
            parser.exit(1, selected_file.INPUT)
    return pieces


def other_targets(parser, args, argv, agents):
    other_projects.FOLDERS.set(())
    if args.other_project is None:
        return None
    if not other_projects.spelled_out(argv, len(args.other_project)):
        parser.exit(1, other_projects.FULL)
    names = [other_projects.folder_name(value) for value in args.other_project]
    if None in names:
        parser.exit(1, other_projects.INVALID)
    if len(set(names)) != len(names):
        parser.exit(1, other_projects.REPEATED)
    files = args.config or args.rules
    if args.workspace is None and (files or agents == ["codex"]):
        parser.exit(1, other_projects.NEEDS_ROOT)
    roots = [Path(args.workspace)] if args.workspace is not None else []
    if not files and agents != ["codex"]:
        roots.append(Path("."))
    inputs = [*(args.config or ()), *(args.rules or ()), *([args.workspace] if args.workspace is not None else ()),
              *([args.mcp_advisories] if args.mcp_advisories else ()), *([args.data] if isinstance(args.data, str) else ()),
              SYSTEM]
    if not files:
        account = user_home()
        inputs += [path for path in (account, os.environ.get("CLAUDE_CONFIG_DIR"), codex_home_override()) if path]
    for root in roots:
        for name in names:
            folder = other_projects.place(root, name)
            if any(other_projects.within(path, folder) for path in inputs):
                parser.exit(1, other_projects.OVERLAP)
    for root in roots:
        for name in names:
            if error := other_projects.locate(root, name):
                parser.exit(1, error)
    other_projects.FOLDERS.set(other_projects.selected_places(roots, names))
    return names


def mark_skipped(runs):
    hits = selected_file.GUARD.hits
    codex = sum(report.get("_selected_hits", 0) for report, _ in runs)
    for report, _ in runs:
        own = report.get("_selected_hits", 0) if report["harness"] == "Codex" else hits - codex
        if own and "selected_file" in report:
            disclosure.skip(report)


def closing_line(runs, format_name):
    problems, unchecked, places = 0, 0, []
    for result, _ in runs:
        found = result["inspection_gaps"]
        if result["harness"] == claude_report.HARNESS:
            renders_text = format_name in (None, "markdown")
            script_note = renders_text and bool(result.get("auto_mode_script_scope"))
            missed = len(found) + script_note
            heading = f"{claude_report.HARNESS} not checked"
        else:
            missed = len(report_problems(found)[1])
            heading = "Not checked"
        if missed < len(found):
            problems += len(found) - missed
            places.append("Problems in your config file")
        if missed:
            unchecked += missed
            places.append(heading)
    parts = []
    if problems:
        parts.append(count(problems, "config problem", "config problems"))
    if unchecked:
        parts.append(count(unchecked, "thing", "things") + " not checked")
    if format_name == "json":
        listed = "inspection_gaps"
    elif format_name == "sarif":
        listed = "toolExecutionNotifications"
    else:
        listed = series(places)
    return f"{' and '.join(parts)}. See {listed} in the report.\n"


def codex_run(args, *, advisories=None, managed_bypass_path=None, selected=None, others=None):
    hits, folder_hits = selected_file.GUARD.hits, other_projects.FOLDERS.hits
    report, files = codex_scan(args, advisories=advisories, managed_bypass_path=managed_bypass_path, selected=selected,
                               others=others)
    report["_selected_hits"] = selected_file.GUARD.hits - hits
    report["_other_hits"] = other_projects.FOLDERS.hits - folder_hits
    return report, files


def codex_scan(args, *, advisories=None, managed_bypass_path=None, selected=None, others=None):
    paths = [Path(p) for p in args.config or []]
    rules = Path(args.rules[0]) if args.rules else None
    defaults = not args.config and not args.rules
    gaps, files = [], {}
    sources = Inventory()
    managed_hooks_source = instruction_home = requirements = mcp_allowlist = None
    legacy_config = False
    system_policy_folder = None
    if args.rules:
        files["rules-1"] = None
    if defaults:
        if sys.platform in ("darwin", "linux"):
            requirements, mcp_allowlist, error = read_system_requirements(
                SYSTEM / "requirements.toml", sources.add(REQUIREMENTS_FILE))
            if error:
                gaps.append(f"{REQUIREMENTS_FILE}: {error}")
            legacy = read_legacy_requirements(SYSTEM / "managed_config.toml", sources.add("/etc/codex/managed_config.toml"))
            legacy_config = legacy is not None
            if legacy:
                requirements.update(legacy)
            system_policy_folder = SYSTEM
        home, gap = codex_home()
        if home is None:
            sources.skipped("Codex home", "Could not locate the configuration directory.")
            paths, rules = [], None
            gaps.append(gap)
        else:
            instruction_home = home
            paths = [home / "config.toml"]
            rules = home / "rules" / "default.rules"

            base = "$CODEX_HOME" if codex_home_override() else "~/.codex"
            files = {"config-1": f"{base}/config.toml", "rules-1": f"{base}/rules/default.rules"}
            if hooks_json(home, sources=sources, label=f"{base}/hooks.json"):
                paths.append(home / "hooks.json")
                files["config-2"] = f"{base}/hooks.json"
            if hooks_json(SYSTEM, include_unreadable=True, sources=sources, label="/etc/codex/hooks.json"):
                paths.append(SYSTEM / "hooks.json")
                managed_hooks_source = f"config-{len(paths)}"
                files[managed_hooks_source] = "/etc/codex/hooks.json"
            cache_gap = plugins_cache(home)
            if cache_gap:
                sources.skipped(f"{base}/plugins/cache", "Cached plugins were not inspected.")
                gaps.append(cache_gap)
            for gap in skill_gaps(home):
                sources.skipped("~/.agents/skills" if "~/.agents" in gap else f"{base}/skills",
                                "Codex home and user skills were not inspected.")
                gaps.append(gap)
            environment_gap = environments_toml(home)
            if environment_gap:
                gaps.append(environment_gap)
                sources.skipped(f"{base}/environments.toml", "Discovery does not inspect environments.")
            gaps.extend(profile_files(home, sources))
            if requirements is None:
                legacy_config = legacy_system_config(sources)
        if legacy_config or (home is not None and system_config(sources, checked_requirements=requirements is not None)):
            gaps.append("System config folder: /etc/codex holds Codex configuration that was not inspected.")
    return inspect(paths, rules_path=rules, discovered=defaults, gaps=gaps, workspace=args.workspace,
                   check_header_credentials=args.check_header_credentials,
                   managed_hooks_source=managed_hooks_source, instruction_home=instruction_home,
                   system_requirements=requirements, mcp_allowlist=mcp_allowlist, legacy_config=legacy_config,
                   system_policy_folder=system_policy_folder, advisories=advisories, discovered_files=files,
                   managed_bypass_path=managed_bypass_path, selected=selected,
                   others=others,
                   sources=sources, launch_sources=scheduled_launches.inspect(sources) if defaults else ((), ())), files
