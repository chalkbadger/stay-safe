from contextlib import contextmanager
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.fixture_site import stay_safe_system_fixture
from scripts.report_data import report_bundle

FEEDBACK = "Report a problem or suggest an idea: https://github.com/chalkbadger/stay-safe/issues/new/choose\n"

SUBAGENT_LAUNCH = ("One request can launch many subagents without asking. "
                   "Add `Agent` to `permissions.ask` to request approval for Agent tool calls.")
SUBAGENT_NOTIFICATION = {"level": "note", "message": {"text": "settings-1: " + SUBAGENT_LAUNCH}}

INLINE_OVERRIDE = ("On versions that support inline profiles, settings in the selected table can override "
                   "your top-level settings.")
SELECTOR_GAP = ("Codex 0.172.0 rejects a top-level profile selector in the configuration it uses at startup. "
                f"It ignores this setting in project configuration. {INLINE_OVERRIDE}")
TABLES_GAP = ("Legacy profile tables do not select a profile. If this is the base user config, "
              f"starting Codex 0.172.0 with a matching --profile name stops configuration loading. {INLINE_OVERRIDE}")

ROOT = Path(__file__).resolve().parents[1]
_TEST_HOME = tempfile.TemporaryDirectory()
os.environ["HOME"] = _TEST_HOME.name
_REPORT_DATA = tempfile.TemporaryDirectory()
REPORT_BUNDLE = report_bundle(_REPORT_DATA.name)
REPORT = "stay-safe-report.html"
COPY_REVISION = "0123456789abcdef0123456789abcdef01234567"
HARD_WORDS = ['sk-private-secret', 'ghp_private-secret', 'github_pat_private-secret', 'alice@example.com',
              '/private/path', '--private-flag', 'private value', 'private\nvalue', 'private|value', 'x' * 81, '..', '']
PROGRAMS = ('git gh npm npx pnpm yarn node python python3 pip pip3 uv cargo go make docker kubectl curl wget ssh '
            'bash sh rm mv cp chmod').split()
NEAR_PROGRAMS = ['/usr/bin/git', './git', 'Git', 'GIT', 'gitk', 'git-lfs', 'r', ' git', 'git ', 'python3.12']

FIRST = """approval_policy = "never"
sandbox_mode = "danger-full-access"
notify = ["seed-notify-program", "seed-notify-arg"]

[mcp_servers.github]
command = "seed-github-command"

[mcp_servers.search]
url = "https://seed-search-host.example/mcp"
default_tools_approval_mode = "approve"

[mcp_servers."team.wiki"]
url = "https://seed-wiki-host.example/mcp"

[mcp_servers.docs]
url = "https://seed-docs-host.example/mcp"
default_tools_approval_mode = "prompt"

[mcp_servers.docs.tools.publish]
approval_mode = "approve"

[mcp_servers.docs.tools.lookup]
approval_mode = "writes"

[apps.calendar]
default_tools_approval_mode = "approve"

[apps.drive]

[apps.files]
default_tools_enabled = false
default_tools_approval_mode = "prompt"

[apps.files.tools.delete]
enabled = true
approval_mode = "approve"

[apps.files.tools.read]
enabled = true
approval_mode = "auto"

[[hooks.PreToolUse]]
matcher = "Bash"

[[hooks.PreToolUse.hooks]]
type = "command"
command = "seed-hook-command"
"""
SECOND = """approval_policy = "on-request"
sandbox_mode = "workspace-write"
shell_environment_policy = { inherit = "core" }

[sandbox_workspace_write]
network_access = true
"""


@contextmanager
def chdir(directory):
    previous = Path.cwd()
    os.chdir(directory)
    try:
        yield
    finally:
        os.chdir(previous)


def section(report, heading):
    found = re.search(rf"\n## {re.escape(heading)}(?: \(\d+\))?\n\n", report)
    if not found:
        raise AssertionError(f"The report has no {heading!r} section.")
    return report[found.end():].split("\n\n## ", 1)[0].strip("\n")


def auto_mode_scope(text, sentence, suffix=""):
    match = re.search(rf"{re.escape(sentence)} Findings (\d+(?:–\d+|(?:, \d+)* and \d+)) "
                      rf"depend on that mode\.{re.escape(suffix)}", text)
    if not match:
        raise AssertionError(f"Missing auto-mode condition in:\n{text}")
    numbers = [int(number) for number in re.findall(r"\d+", match[1])]
    if "–" in match[1]:
        return list(range(numbers[0], numbers[1] + 1))
    return numbers


def check_title_link(test, report, title, *, codex=False):
    heading = "Finding" if codex else "Claude Code finding"
    anchor = heading.lower().replace(" ", "-")
    number, = re.findall(rf"(?m)^### {heading} (\d+)\n\n\*\*{re.escape(title)}\*\*", report)
    label, = re.findall(rf"(?m)^{number}\. \[(.+?)\]\(#{anchor}-{number}\)", report)
    test.assertNotIn("**", label)
    test.assertNotEqual(label, title)
    test.assertEqual(report.count(f"**{title}**"), 1)


def with_claude_finding_titles(report):
    for detail in re.split(r"(?m)^### Claude Code finding \d+\n\n", report)[1:]:
        if not detail.startswith("**"):
            raise AssertionError("Expected a title at the start of the Claude Code finding")
    return report


def without_bold(text):
    return re.sub(r"`[^\r\n`]*`|\*\*", lambda match: match[0] if match[0].startswith("`") else "", text)


def full_scope(root=ROOT):
    guide = root / "docs" / "report.md"
    if not guide.is_file():
        raise AssertionError(f"{guide} is missing, so the report's full-scope link has no target.")
    return section(guide.read_text(encoding="utf-8"), "Full scope")


def approval_details(block):
    return re.split(r"(?m)(?<=\*)\n\n(?=\*\*[^\n]*allow rule \d+)", block)


def items(body):
    return [item for item in body.split("\n\n---\n\n") if item]


NOTE_LABEL = "*Before you change anything:*"


FINDING_HEADING = re.compile(r"### Finding \d+\n\n")


def without_rule_links(text):
    url = r'https://github\.com/chalkbadger/stay-safe/blob/[0-9a-f]{40}/docs/rules\.md#[a-z_]+'
    text = re.sub(r'(?<=Rule )\[(`[^`]+`)\]\(' + url + r'\)', r'\1', text)
    return re.sub(r'(?<=Rule )([a-z_]+) \(' + url + r'\)', r'\1', text)


def finding_items(report):
    body = section(without_rule_links(report), "Findings")
    if body.startswith(NOTE_LABEL):
        body = body.split("\n\n", 1)[1]
    found = items(body)
    for item in found:
        if not FINDING_HEADING.match(item):
            raise AssertionError("A finding must open with its numbered heading:\n" + item[:300])
    return [FINDING_HEADING.sub("", item, count=1) for item in found]


NOT_CHECKED_INTRO = ("stay-safe reads only settings whose meaning it has checked against Codex, and it skips anything it "
                     "can't read or check rather than guess. Each item says what to do.")


def gap_items(report):
    body = section(report, "Not checked").partition("\n\n### System requirements scope")[0]
    if not body.startswith(NOT_CHECKED_INTRO + "\n\n"):
        raise AssertionError("The Not checked section must start with its explanation:\n" + body[:300])
    return items(body[len(NOT_CHECKED_INTRO) + 2:])


CHATGPT_APPS = ["ChatGPT Apps", "exists only if Codex is signed in with ChatGPT, which is not checked",
                "features.apps = false turns it off", "apps not named in this file: destructive tools enabled by Codex default"]
REVIEWER_UNSET = ["not set", "from Codex 0.180.0, the CLI defaults to AI review in eligible workspace-write sessions"]
REVIEWER_UNSET_NEVER = ["not set", "with approval_policy never, Codex sends no approval requests"]


class ConfigCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        bundle = patch("stay_safe.chalkbadger_data.FILENAME", REPORT_BUNDLE)
        bundle.start()
        self.addCleanup(bundle.stop)
        system = patch('stay_safe.cli.SYSTEM', self.root / 'no-system-folder')
        system.start()
        self.addCleanup(system.stop)

    def findings_for_rule(self, report, rule):
        return [finding for finding in report["risks"] if finding["rule"] == rule]

    def assert_finding(self, report, rule, entry, **fields):
        findings = [finding for finding in self.findings_for_rule(report, rule) if finding["entry"] == entry]
        self.assertEqual(len(findings), 1, (rule, entry, report["risks"]))
        finding, = findings
        for field, expected in fields.items():
            self.assertEqual(finding[field], expected)
        return finding

    def assert_no_finding(self, report, rule):
        self.assertEqual(self.findings_for_rule(report, rule), [])

    def assert_same_findings_and_status(self, baseline, current):
        self.assertEqual(current.returncode, baseline.returncode, current.stderr)
        self.assertEqual(json.loads(current.stdout)["risks"], json.loads(baseline.stdout)["risks"])

    def require_no_system_folder(self):
        if Path('/etc/codex').exists():
            self.fail('/etc/codex exists and this subprocess default run reads it; run without /etc/codex.')

    def config(self, text, name="config.toml"):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path


def copy_checkout(destination):
    destination.mkdir(parents=True)
    shutil.copytree(ROOT / "stay_safe", destination / "stay_safe", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "incidents", destination / "incidents")
    for name in ("incidents.md", "harnesses/codex.md", "harnesses/claude-code.md"):
        (destination / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination / name)
    (destination / ".git").mkdir()
    (destination / ".git" / "HEAD").write_text(COPY_REVISION + "\n", encoding="utf-8")
    return destination


def fixture_pythonpath(source=ROOT):
    return os.pathsep.join(map(str, (ROOT / "tests" / "fixture_site", source)))


def hang_guard(seconds=10):
    return seconds * 2 if sys.platform in ("darwin", "win32") else seconds


@lru_cache(maxsize=None)
def scan_bytecode_cache(module_name):
    cache_dir = tempfile.TemporaryDirectory(prefix=f"stay-safe-{module_name.rsplit('.', 1)[-1]}-")
    warm_scan_bytecode(ROOT, cache_dir.name)
    return cache_dir


def warm_scan_bytecode(checkout, cache_directory):
    warm_imports = "import sys; sys.path.append(sys.argv[1]); import unittest.mock; import stay_safe.cli"
    subprocess.run(
        [sys.executable, "-I", "-S", "-X", f"pycache_prefix={cache_directory}", "-c", warm_imports, str(checkout)],
        cwd=cache_directory, check=True, timeout=hang_guard(60),
    )


@lru_cache(maxsize=None)
def checkout_bytecode_cache():
    directory = tempfile.TemporaryDirectory(prefix="stay-safe-checkout-bytecode-")
    warm_scan_bytecode(ROOT, directory.name)
    subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={directory.name}",
         "-m", "compileall", "-q", "-f", "--invalidation-mode", "checked-hash", str(ROOT / "stay_safe")],
        cwd=directory.name, check=True, timeout=hang_guard(60),
    )
    return directory


def cached_checkout_package(cache_directory, checkout):
    path = str(checkout.absolute())
    if checkout.drive.endswith(":"):
        path = path[len(checkout.drive):]
    return Path(cache_directory) / path.lstrip(os.sep) / "stay_safe"


def scan_can_fork(cwd, overrides):
    if (not hasattr(os, "fork") or os.environ.get("STAY_SAFE_TEST_REAL_SUBPROCESS") == "1"
            or any(key.startswith(("PYTHON", "LC_", "LD_", "DYLD_")) for key in overrides)
            or {"LANG", "__PYVENV_LAUNCHER__", "CLAUDECODE", "STAY_SAFE_TEST_NO_NETWORK",
                "STAY_SAFE_TEST_SIGNED_CATALOG"} & overrides.keys()):
        return False
    directory = Path(cwd)
    return directory.is_dir() and not any((directory / name).exists() for name in ("stay_safe", "stay_safe.py"))


def run_checkout(checkout, *args, cwd, env=None, user=None):
    args = full_report_args(args)
    overrides = env or {}
    environment = {"HOME": _TEST_HOME.name, **overrides, "PYTHONPATH": fixture_pythonpath(checkout)}
    if checkout == ROOT:
        environment["STAY_SAFE_TEST_BUNDLE"] = REPORT_BUNDLE
    python = [sys.executable, "-B"]
    if checkout == ROOT and user is None and scan_can_fork(cwd, overrides):
        from tests.scan_worker import scan
        return scan([*python, "-m", "stay_safe", *args], cwd, environment, hang_guard())
    if user is None:
        directory = checkout_bytecode_cache().name
        package = cached_checkout_package(directory, checkout)
        if not package.is_dir():
            shutil.copytree(cached_checkout_package(directory, ROOT), package)
        python.extend(("-X", f"pycache_prefix={directory}"))
    return subprocess.run([*python, "-m", "stay_safe", *args], cwd=cwd,
                          env=environment, user=user, text=True, capture_output=True, timeout=hang_guard())


def tree_state(*roots):
    state = {}
    for root in roots:
        for path in [root, *root.rglob("*")]:
            info = os.stat(path, follow_symlinks=False)
            data = path.read_bytes() if path.is_file() and not path.is_symlink() else None
            state[str(path)] = (info.st_mode, data)
    return state


SEEDS = {
    "provider name": "seed-provider-name <Alice's & Bob's>",
    "MCP host": "seed-mcp-host.example",
    "command": "seed-command-<&>",
    "args": "seed-args-'&'",
    "env key": "PrivateInlineEnvKey",
    "header key": "PrivateInlineHeaderKey",
    "env": "seed-env-<'&'>",
    "headers": "seed-headers-<&>",
    "URL credentials": "seed-url-user",
    "URL query": "seed-url-query",
    "provider endpoint": "seed-provider-host.example",
    "provider token": "seed-provider-token-<&>",
    "notify": "seed-notify-<&>",
    "notify args": "seed-notify-args/private-helper.py-<'&'>",
    "disabled server URL": "seed-disabled-host.example",
    "disabled server headers": "seed-disabled-headers-<&>",
}

SEEDED = f"""approval_policy = "never"
sandbox_mode = "read-only"
notify = ["{SEEDS['notify']}", "{SEEDS['notify args']}"]

[mcp_servers.local]
command = "{SEEDS['command']}"
args = ["{SEEDS['args']}"]
env = {{ {SEEDS['env key']} = "{SEEDS['env']}" }}

[mcp_servers.remote]
url = "https://{SEEDS['URL credentials']}@{SEEDS['MCP host']}/mcp?token={SEEDS['URL query']}"
http_headers = {{ {SEEDS['header key']} = "{SEEDS['headers']}" }}

[mcp_servers.disabled]
url = "https://{SEEDS['disabled server URL']}/mcp"
enabled = false
http_headers = {{ {SEEDS['header key']} = "{SEEDS['disabled server headers']}" }}

[model_providers.internal]
name = "{SEEDS['provider name']}"
base_url = "https://{SEEDS['provider endpoint']}"
experimental_bearer_token = "{SEEDS['provider token']}"
"""


class ReportRuns:
    def run_cli(self, *args, env=None):
        return run_checkout(ROOT, *args, cwd=self.root, env=env)

    def scope_and_setup(self, run, format_name):
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        if format_name == "json":
            report = json.loads(run.stdout)
            groups = {}
            for entry in report["catalog"]:
                groups.setdefault(entry["source"], []).append(entry["id"])
            return report["scope"], groups
        cant_see = [line.removeprefix("- ") for line in section(run.stdout, "What this report can't see").splitlines()
                    if line.startswith("- ")]
        groups = {}
        for group in section(run.stdout, "Your setup").split("\n\n"):
            heading, *lines = group.splitlines()
            if heading.startswith(("**Config file `", "**Rules file `")):
                groups[heading.split("`")[1]] = [line.removeprefix("- ") for line in lines]
        return cant_see, groups

def _count(number, one, many):
    return f"{number} {one if number == 1 else many}"


CONFIG_PROBLEM = re.compile(r"config-\d+: Codex cannot load this configuration")
REPORT_TITLE = re.compile(
    r"^(?:# )?(?:(Codex|Claude Code) configuration diagnostic|(Claude Code): not assessed\.)$", re.M)
REPORT_SUMMARY = re.compile(r"^(?:(\d+) config problems?, )?\d+ findings?, (\d+) things? not checked\.$", re.M)
UNCHECKED_SUMMARY = re.compile(
    r"^(\d+) things? not checked: see (?:\[Not checked\]\(#claude-code-not-checked\)|Not checked)\.$", re.M)


def closing_line(report):
    try:
        data = json.loads(report)
    except ValueError:
        data = None
    if isinstance(data, dict):
        if "runs" in data:
            gaps = [note["message"]["text"] for run in data["runs"]
                    for note in run["invocations"][0]["toolExecutionNotifications"] if note["level"] == "warning"]
            place = "toolExecutionNotifications"
        else:
            gaps = [gap for one in data.get("reports", [data]) for gap in one["inspection_gaps"]]
            place = "inspection_gaps"
        problems = sum(1 for gap in gaps if CONFIG_PROBLEM.match(gap))
        parts = [_count(problems, "config problem", "config problems")] if problems else []
        parts += [_count(len(gaps) - problems, "thing", "things") + " not checked"] if len(gaps) > problems else []
        if not parts:
            raise AssertionError("The report lists nothing as not checked or as a config problem.")
        return f"{' and '.join(parts)}. See {place} in the report.\n"
    titles = list(REPORT_TITLE.finditer(report))
    if not titles:
        raise AssertionError("The output has no report title.")
    problems, unchecked, places = 0, 0, []
    for title, following in zip(titles, titles[1:] + [None]):
        body = report[title.end():following.start() if following else len(report)]
        harness = title[1] or title[2]
        if title[2]:
            summary = UNCHECKED_SUMMARY.search(body)
            found = [(0, "Problems in your config file"), (int(summary[1]) if summary else 0, "Claude Code not checked")]
        else:
            summary = REPORT_SUMMARY.search(body)
            if not summary:
                raise AssertionError(f"The {harness} report has no summary line.")
            found = [(int(summary[1] or 0), "Problems in your config file"),
                     (int(summary[2]), "Not checked" if harness == "Codex" else "Claude Code not checked")]
        for number, heading in found:
            if number:
                if not re.search(rf"^(?:## )?{heading}(?: \({number}\))?$", body, re.M):
                    raise AssertionError(f"The {harness} report has no {heading!r} section for {number} items.")
                places.append(heading)
        problems += found[0][0]
        unchecked += found[1][0]
    if not places:
        raise AssertionError("The report lists nothing as not checked or as a config problem.")
    parts = [_count(problems, "config problem", "config problems")] if problems else []
    parts += [_count(unchecked, "thing", "things") + " not checked"] if unchecked else []
    listed = ", ".join(places[:-1]) + (" and " if places[:-1] else "") + places[-1]
    return f"{' and '.join(parts)}. See {listed} in the report.\n"


def agent_home(root, codex=None, claude=None):
    home = root / "home"
    home.mkdir(exist_ok=True)
    if codex is not None:
        (home / ".codex").mkdir()
        (home / ".codex" / "config.toml").write_text(codex, encoding="utf-8")
    if claude is not None:
        (home / ".claude").mkdir()
        (home / ".claude" / "settings.json").write_text(claude, encoding="utf-8")
    return home


def plugin_home(root, settings, hooks, plugin="convex@seed-market"):
    home = agent_home(root, claude=json.dumps({**settings, "enabledPlugins": {plugin: True}}))
    plugins = home / ".claude" / "plugins"
    install = plugins / "cache" / "seed-market" / "convex" / "1.0.0"
    (install / "hooks").mkdir(parents=True)
    (install / "hooks" / "hooks.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    (plugins / "installed_plugins.json").write_text(
        json.dumps({"plugins": {plugin: [{"scope": "user", "installPath": str(install)}]}}), encoding="utf-8")
    return home


def full_report_args(args):
    if any(flag in args for flag in ("--format", "--full", "--save", "--check-env", "--help", "--startup-summary", "activity")):
        return args
    return ("--full", *args)


def run_home(home, *args, cwd=None, **env):
    args = full_report_args(args)
    cwd = cwd or home
    command = [sys.executable, "-B", "-m", "stay_safe", *args]
    environment = {"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                   "STAY_SAFE_TEST_BUNDLE": REPORT_BUNDLE, **env}
    if scan_can_fork(cwd, env):
        from tests.scan_worker import scan
        return scan(command, cwd, environment, hang_guard())
    return subprocess.run(command, cwd=cwd, env=environment, text=True, capture_output=True, timeout=hang_guard())


def cached_installs(home, plugins):
    cache = home / ".claude" / "plugins" / "cache"
    for records in plugins.values():
        for record in records if isinstance(records, list) else []:
            path = record.get("installPath") if isinstance(record, dict) else None
            if isinstance(path, str) and path.startswith("/seed-install-home/"):
                folder = cache / path.lstrip("/")
                folder.mkdir(parents=True, exist_ok=True)
                record["installPath"] = str(folder)
    return plugins


def remote_mcp_configs(root, servers, *, claude_fields=None, codex_fields=None):
    claude_fields = claude_fields or {}
    codex_fields = codex_fields or {}
    project = root / "project"
    project.mkdir()
    (project / ".mcp.json").write_text(json.dumps({"mcpServers": {
        name: {"type": transport, "url": url, **({"headers": headers} if headers else {}), **claude_fields.get(name, {})}
        for name, (url, headers, transport) in servers.items()
    }}), encoding="utf-8")
    codex = root / "config.toml"
    tables = []
    for name, (url, headers, _) in servers.items():
        table = f"[mcp_servers.{name}]\nurl = {json.dumps(url)}\n"
        settings = {**({"http_headers": headers} if headers else {}), **codex_fields.get(name, {})}
        for field, value in settings.items():
            if isinstance(value, dict):
                fields = ", ".join(f"{json.dumps(key)} = {json.dumps(item)}" for key, item in value.items())
                table += f"{field} = {{ {fields} }}\n"
            else:
                table += f"{field} = {json.dumps(value)}\n"
        tables.append(table)
    codex.write_text("\n".join(tables), encoding="utf-8")
    env = {"HOME": str(agent_home(root, claude="{}")), "STAY_SAFE_TEST_NO_NETWORK": "1"}
    return project, {"claude": ("--agent", "claude"), "codex": ("--config", str(codex))}, env
