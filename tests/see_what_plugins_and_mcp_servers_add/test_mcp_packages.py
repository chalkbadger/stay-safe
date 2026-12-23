import json

from tests.support import without_bold, with_claude_finding_titles
from tests.support import ConfigCase, agent_home, run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import PluginHookCase

SOURCES = ("https://docs.npmjs.com/cli/v10/configuring-npm/package-json#name",
           "https://github.com/npm/node-semver#ranges",
           "https://docs.npmjs.com/cli/v10/commands/npm-dist-tag",
           "https://docs.npmjs.com/cli/v10/commands/npx", "https://bun.sh/docs/cli/bunx",
           "https://packaging.python.org/en/latest/specifications/name-normalization/",
           "https://packaging.python.org/en/latest/specifications/version-specifiers/",
           "https://docs.astral.sh/uv/guides/tools/#requesting-specific-versions",
           "https://github.com/chalkbadger/stay-safe/issues/895#issuecomment-7821339833",
           "https://pipx.pypa.io/stable/docs/#pipx-run",
           "https://docs.docker.com/reference/cli/docker/image/tag/",
           "https://docs.docker.com/reference/cli/docker/container/run/")
ARCHIVES = ("seed-1.0-py3-none-any.whl", "seed-1.0.zip ", "seed-1.0.zip", "seed-1.0.tar", "seed-1.0.tar.gz",
            "seed-1.0.tgz", "seed-1.0.tar.bz2", "seed-1.0.tar.xz", "seed-1.0.tar.lz", "seed-1.0.tar.lzma",
            "seed-1.0.tbz", "seed-1.0.txz", "seed-1.0.tlz", "seed,backup-1.0.zip", " seed-1.0.zip",
            "seed,backup==1.0+abc.zip")
TOKENS = ("sk_live_seed", "rk_live_seed", "AIzaseed", "sK_Live_seed", "Rk_lIvE_seed", "aIzAseed",
          "sk-seed", "ghp_seed", "gho_seed", "ghs_seed", "ghu_seed", "github_pat_seed", "glpat-seed",
          "xoxseed", "npm_seed", "pypi-seed", "AKIAseed", "ASIAseed")
ARCHIVE_SERVERS = {f"file{i}": {"command": "uvx", "args": [archive]} for i, archive in enumerate(ARCHIVES)}
TOKEN_SERVERS = {f"name{i}": {"command": "uvx", "args": [token + "==1.0"]} for i, token in enumerate(TOKENS)}
TOKEN_SERVERS.update({f"tag{i}": {"command": "npx", "args": ["tool@" + token]} for i, token in enumerate(TOKENS)})
BASE = {"permissions": {"defaultMode": "default"}}
DIGEST = "sha256:" + "0123456789abcdef" * 4


def tool(ecosystem, package, version, pin):
    shown = f"{ecosystem}:{package}" + (f"@{version}" if version else "")
    return {"id": shown, "ecosystem": ecosystem, "package": package, "version": version, "pin": pin}


def withheld(ecosystem, pin):
    return {"id": None, "ecosystem": ecosystem, "package": None, "version": None, "pin": pin}


class McpPackageCase(ConfigCase):
    def project(self, servers, name="project"):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(BASE))
        folder = root / "work"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(BASE), encoding="utf-8")
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments):
        return run_home(home, "--agent", "claude", *arguments, cwd=folder)

    def report(self, home, folder):
        return json.loads(self.scan(home, folder, "--format", "json").stdout)

    def entry(self, report, name):
        found, = [entry for entry in report["catalog"] if entry["name"] == f"mcpServers.{name}"]
        return found

    def explanation(self, report, name, *, rule=None):
        found, = [risk["explanation"] for risk in report["risks"]
                  if risk["entry"].endswith(f":mcpServers.{name}") and (rule is None or risk["rule"] == rule)]
        return found


class McpPackageTests(McpPackageCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def test_an_exact_npx_package_shows_its_tool_id_and_exact_pin_in_markdown_and_json(self):
        home, folder = self.project({"files": {"command": "npx", "args": ["-y", "@scope/server@1.2.0"]}})
        report = self.report(home, folder)
        self.assertEqual(self.entry(report, "files")["tool"], tool("npm", "@scope/server", "1.2.0", "exact"))
        self.assertIn("Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`.", self.explanation(report, "files"))
        markdown = self.scan(home, folder).stdout
        self.assertIn("- MCP server `files`: stdio, starts `npx`, tool ID `npm:@scope/server@1.2.0`, pin `exact`, "
                      "an interactive session asks first\n", markdown)
        self.assertIn("Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`.", markdown)

    def test_an_unversioned_package_has_pin_none_and_latest_or_a_range_is_a_range_or_tag(self):
        servers = {"bare": {"command": "npx", "args": ["-y", "@scope/server"]},
                   "latest": {"command": "npx", "args": ["--yes", "@scope/server@latest"]},
                   "caret": {"command": "npx", "args": ["@scope/server@^1.2"]}}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        self.assertEqual(self.entry(report, "bare")["tool"], tool("npm", "@scope/server", None, "none"))
        self.assertEqual(self.entry(report, "latest")["tool"], tool("npm", "@scope/server", "latest", "range or tag"))
        self.assertEqual(self.entry(report, "caret")["tool"], tool("npm", "@scope/server", "^1.2", "range or tag"))
        self.assertIn("Its tool ID is `npm:@scope/server`, pin `none`, so each session may fetch whatever version "
                      "the registry has.", self.explanation(report, "bare"))
        self.assertIn("Its tool ID is `npm:@scope/server@latest`, pin `range or tag`, so a session may fetch a newer "
                      "version that matches it.", self.explanation(report, "latest"))
        markdown = self.scan(home, folder).stdout
        self.assertIn("- MCP server `bare`: stdio, starts `npx`, tool ID `npm:@scope/server`, pin `none`", markdown)
        self.assertIn("- MCP server `latest`: stdio, starts `npx`, tool ID `npm:@scope/server@latest`, "
                      "pin `range or tag`", markdown)

    def test_each_runner_gets_an_id_and_pin_for_a_pinned_and_an_unpinned_package(self):
        cases = {
            "bunx-pinned": (["bunx"], ["--bun", "mcp-server@2.0.1"], tool("npm", "mcp-server", "2.0.1", "exact")),
            "bunx-bare": (["bunx"], ["mcp-server"], tool("npm", "mcp-server", None, "none")),
            "uvx-pinned": (["uvx"], ["mcp-server-fetch==2025.1.17"],
                           tool("pypi", "mcp-server-fetch", "2025.1.17", "exact")),
            "uvx-at": (["uvx"], ["mcp-server-fetch@2025.1.17"], tool("pypi", "mcp-server-fetch", "2025.1.17", "exact")),
            "uvx-range": (["uvx"], ["mcp-server-fetch>=1,<2"], tool("pypi", "mcp-server-fetch", ">=1,<2", "range or tag")),
            "uvx-bare": (["uvx"], ["mcp-server-fetch"], tool("pypi", "mcp-server-fetch", None, "none")),
            "zip-name": (["uvx"], ["sample.zip==1.0"], tool("pypi", "sample.zip", "1.0", "exact")),
            "zip-at": (["uvx"], ["sample.zip@1.0"], tool("pypi", "sample.zip", "1.0", "exact")),
            "zip-version": (["uvx"], ["pkg==1.0+abc.zip"], tool("pypi", "pkg", "1.0+abc.zip", "exact")),
            "at-version": (["uvx"], ["pkg@1.0+abc.zip"], tool("pypi", "pkg", "1.0+abc.zip", "exact")),
            "upper": (["uvx"], ["sample.ZIP"], tool("pypi", "sample.ZIP", None, "none")),
            "pipx-zip": (["pipx"], ["run", "sample.zip"], tool("pypi", "sample.zip", None, "none")),
            "embedded": (["uvx"], ["not_sk_live_demo"], tool("pypi", "not_sk_live_demo", None, "none")),
            "opaque": (["npx"], ["tool@" + "abcdef12" * 5], tool("npm", "tool", "abcdef12" * 5, "range or tag")),
            "pipx-pinned": (["pipx"], ["run", "mcp-server-git==0.6.2"], tool("pypi", "mcp-server-git", "0.6.2", "exact")),
            "pipx-bare": (["pipx"], ["run", "mcp-server-git"], tool("pypi", "mcp-server-git", None, "none")),
            "docker-digest": (["docker"], ["run", "-i", "--rm", "-e", "API_KEY", f"mcp/github@{DIGEST}"],
                              tool("docker", "mcp/github", DIGEST, "exact")),
            "docker-tag": (["docker"], ["run", "-i", "--rm", "mcp/github:1.4"], tool("docker", "mcp/github", "1.4", "range or tag")),
            "docker-bare": (["docker"], ["run", "-i", "--rm", "mcp/github"], tool("docker", "mcp/github", None, "none")),
        }
        servers = {name: {"command": command[0], "args": args} for name, (command, args, _) in cases.items()}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        markdown = self.scan(home, folder).stdout
        for name, (command, _, expected) in cases.items():
            with self.subTest(server=name):
                self.assertEqual(self.entry(report, name)["tool"], expected)
                self.assertIn(f"- MCP server `{name}`: stdio, starts `{command[0]}`, tool ID `{expected['id']}`, "
                              f"pin `{expected['pin']}`", markdown)
                self.assertIn(f"Its tool ID is `{expected['id']}`, pin `{expected['pin']}`",
                              self.explanation(report, name, rule="configured_program"))

    # Why: #895
    def test_bare_uvx_archives_keep_the_path_entry_without_a_tool_or_pin(self):
        home, folder = self.project(ARCHIVE_SERVERS)
        report = self.report(home, folder)
        markdown = self.scan(home, folder).stdout
        for name in ARCHIVE_SERVERS:
            with self.subTest(server=name):
                entry = self.entry(report, name)
                self.assertNotIn("tool", entry)
                self.assertEqual(entry["observations"], ["transport: stdio", "command withheld",
                                                        "an interactive session asks first"])
                self.assertIn(f"- MCP server `{name}`: stdio, command withheld, an interactive session asks first\n",
                              markdown)
        for output in (json.dumps(report), markdown):
            self.assertNotIn("tool ID", output)
            self.assertNotRegex(output, r"\bpin\b")

    # Why: #895
    def test_token_prefixes_in_names_and_tags_keep_the_ecosystem_and_pin(self):
        home, folder = self.project(TOKEN_SERVERS)
        report = self.report(home, folder)
        markdown = self.scan(home, folder).stdout
        for name in TOKEN_SERVERS:
            with self.subTest(server=name):
                runner, label, pin = ("uvx", "PyPI", "exact") if name.startswith("name") else ("npx", "npm", "range or tag")
                self.assertEqual(self.entry(report, name)["tool"], withheld(label.lower(), pin))
                self.assertIn(f"- MCP server `{name}`: stdio, starts `{runner}`, {label} package withheld, pin `{pin}`",
                              markdown)
                self.assertIn(f"Its {label} package is withheld, pin `{pin}`", self.explanation(report, name))

    def test_path_git_url_and_unrecognized_forms_show_no_package_and_keep_todays_line(self):
        servers = {"local": {"command": "npx", "args": ["-y", "./seed-local"]},
                   "git": {"command": "npx", "args": ["-y", "git+https://seed-host.example/seed.git"]},
                   "github": {"command": "npx", "args": ["seed-org/seed-repo"]},
                   "url": {"command": "npx", "args": ["https://seed-host.example/seed.tgz"]},
                   "python-git": {"command": "uvx", "args": ["git+https://seed-host.example/seed.git"]},
                   "full-path": {"command": "/usr/bin/npx", "args": ["-y", "@scope/server@1.2.0"]},
                   "package-flag": {"command": "npx", "args": ["-p", "seed-package", "seed-bin"]},
                   "with-flag": {"command": "uvx", "args": ["--with", "seed-source", "seed-tool"]},
                   "pipx-install": {"command": "pipx", "args": ["install", "seed-package"]},
                   "docker-pull": {"command": "docker", "args": ["pull", "seed-image"]},
                   "docker-path": {"command": "docker", "args": ["run", "-i", "./seed-image"]}}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        today = {"local": "program: npx", "git": "program: npx", "github": "program: npx", "url": "program: npx",
                 "python-git": "command withheld", "full-path": "command withheld", "package-flag": "program: npx",
                 "with-flag": "command withheld", "pipx-install": "command withheld", "docker-pull": "program: docker",
                 "docker-path": "program: docker"}
        for name, second in today.items():
            with self.subTest(server=name):
                entry = self.entry(report, name)
                self.assertNotIn("tool", entry)
                self.assertEqual(entry["observations"], ["transport: stdio", second, "an interactive session asks first"])
        outputs = [json.dumps(report), self.scan(home, folder).stdout]
        for output in outputs:
            self.assertNotIn("seed", output)
            self.assertNotIn("tool ID", output)
            self.assertNotIn("@scope/server", output)

    def test_a_package_outside_its_registry_form_is_withheld_with_its_pin(self):
        servers = {"host": {"command": "docker", "args": ["run", "-i", "ghcr.io/seed-org/seed-image:1.0"]},
                   "token": {"command": "npx", "args": ["-y", "ghp_seedtoken0123456789@1.0.0"]},
                   "upper": {"command": "npx", "args": ["Seed-Package"]},
                   "python": {"command": "uvx", "args": ["sk-seedsecret==1.0"]},
                   "two-part-host": {"command": "docker", "args": ["run", "-i", "--rm", "ghcr.io/seed-image:1.0"]},
                   "token-version": {"command": "npx", "args": ["-y", "mcp-tool@ghp_seedtoken0123456789"]},
                   "python-token-version": {"command": "uvx", "args": ["mcp-tool@ghp_seedtoken0123456789"]},
                   "python-odd-version": {"command": "uvx", "args": ["mcp-tool@1.0`seed"]},
                   "key-version": {"command": "npx", "args": ["mcp-tool@AKIASEED0123456789"]},
                   "key-name": {"command": "uvx", "args": ["AKIASEED0123456789"]},
                   "python-word-version": {"command": "uvx", "args": ["mcp-tool@seedword"]},
                   "leading": {"command": "uvx", "args": [" seed==2.0+local.zip"]},
                   "trailing": {"command": "uvx", "args": ["seed==2.0+local.zip "]},
                   "padded-at": {"command": "uvx", "args": ["seed@2.0+local.zip "]},
                   "extras": {"command": "uvx", "args": ["seed[extra]==2.0+local.zip"]},
                   "python-newline-spec": {"command": "uvx", "args": ["mcp-tool>=1,\n<2"]}}
        home, folder = self.project(servers)
        report = self.report(home, folder)
        expected = {"host": withheld("docker", "range or tag"), "token": withheld("npm", "exact"),
                    "upper": withheld("npm", "none"), "python": withheld("pypi", "exact"),
                    "two-part-host": withheld("docker", "range or tag"),
                    "token-version": withheld("npm", "range or tag"),
                    "python-token-version": withheld("pypi", "range or tag"),
                    "python-odd-version": withheld("pypi", "range or tag"),
                    "key-version": withheld("npm", "range or tag"), "key-name": withheld("pypi", "none"),
                    "python-word-version": withheld("pypi", "range or tag"),
                    "leading": withheld("pypi", "range or tag"), "trailing": withheld("pypi", "range or tag"),
                    "padded-at": withheld("pypi", "range or tag"), "extras": withheld("pypi", "exact"),
                    "python-newline-spec": withheld("pypi", "range or tag")}
        markdown = self.scan(home, folder).stdout
        words = {"docker": "Docker", "npm": "npm", "pypi": "PyPI"}
        for name, tool_entry in expected.items():
            with self.subTest(server=name):
                self.assertEqual(self.entry(report, name)["tool"], tool_entry)
                word = words[tool_entry["ecosystem"]]
                self.assertIn(f"- MCP server `{name}`: stdio, starts `", markdown)
                self.assertIn(f"`, {word} package withheld, pin `{tool_entry['pin']}`, an interactive session asks first",
                              markdown)
                self.assertIn(f"Its {word} package is withheld, pin `{tool_entry['pin']}`",
                              self.explanation(report, name))
        for output in (json.dumps(report), markdown):
            self.assertNotIn("seed", output.lower())


class UserMcpPackageTests(McpPackageCase):
    def test_a_user_scope_server_gets_the_same_tool_id_as_a_project_server(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude=json.dumps(BASE))
        server = {"files": {"command": "npx", "args": ["-y", "@scope/server@1.2.0", "--seed-flag"]}}
        (home / ".claude.json").write_text(json.dumps({"mcpServers": server}), encoding="utf-8")
        folder = self.root / "work"
        folder.mkdir()
        report = self.report(home, folder)
        self.assertEqual(self.entry(report, "files")["tool"], tool("npm", "@scope/server", "1.2.0", "exact"))
        markdown = self.scan(home, folder).stdout
        self.assertIn("- MCP server `files`: stdio, starts `npx`, tool ID `npm:@scope/server@1.2.0`, pin `exact`, "
                      "user scope\n", markdown)
        self.assertIn(without_bold("in every project.** Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`. "), without_bold(with_claude_finding_titles(markdown)))
        self.assertNotIn("seed", markdown + json.dumps(report))

    def test_a_local_scope_server_gets_the_same_tool_id_as_a_project_server(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude=json.dumps(BASE))
        folder = self.root / "work"
        folder.mkdir()
        server = {"files": {"command": "npx", "args": ["-y", "@scope/server@1.2.0", "--seed-flag"]}}
        projects = {str(folder.resolve()): {"mcpServers": server}}
        (home / ".claude.json").write_text(json.dumps({"projects": projects}), encoding="utf-8")
        report = self.report(home, folder)
        self.assertEqual(self.entry(report, "files")["tool"], tool("npm", "@scope/server", "1.2.0", "exact"))
        markdown = self.scan(home, folder).stdout
        self.assertIn("- MCP server `files`: stdio, starts `npx`, tool ID `npm:@scope/server@1.2.0`, pin `exact`, "
                      "local scope for this project\n", markdown)
        self.assertIn(without_bold("in this project.** Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`. "), without_bold(with_claude_finding_titles(markdown)))
        self.assertNotIn("seed", markdown + json.dumps(report))


class PluginMcpPackageTests(PluginHookCase):
    def plugin_server(self, name, plugin=None):
        extra = {"plugin": plugin} if plugin else {}
        home, folder, install = self.case(name, **extra)
        server = {"files": {"command": "npx", "args": ["-y", "@scope/server@1.2.0", "--seed-flag"]}}
        (install / ".mcp.json").write_text(json.dumps({"mcpServers": server}), encoding="utf-8")
        return home, folder

    def test_a_plugin_server_gets_the_same_tool_id_as_a_project_server(self):
        home, folder = self.plugin_server("plugin")
        _, report, _ = self.scan(home, folder)
        entry, = [entry for entry in report["catalog"] if entry["kind"] == "MCP server"]
        self.assertEqual(entry["tool"], tool("npm", "@scope/server", "1.2.0", "exact"))
        risk, = report["risks"]
        self.assertIn("Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`.", risk["explanation"])
        markdown = run_home(home, "--agent", "claude", cwd=folder).stdout
        self.assertIn("- MCP server `files`: stdio, starts `npx`, tool ID `npm:@scope/server@1.2.0`, pin `exact`",
                      markdown)
        self.assertIn(without_bold("starts `npx` on your computer.** Its tool ID is `npm:@scope/server@1.2.0`, pin `exact`. "
                      "Claude Code starts it automatically"), without_bold(with_claude_finding_titles(markdown)))

    def test_a_withheld_plugin_id_withholds_its_servers_package_names(self):
        home, folder = self.plugin_server("withheld", plugin="seed-private@seed-private@seed-market")
        _, report, _ = self.scan(home, folder)
        entry, = [entry for entry in report["catalog"] if entry["kind"] == "MCP server"]
        self.assertEqual(entry["tool"], withheld("npm", "exact"))
        for arguments in ((), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, "--agent", "claude", *arguments, cwd=folder)
            self.assertNotIn("@scope/server", shown.stdout + shown.stderr)
            self.assertNotIn("seed", shown.stdout + shown.stderr)
