import json

from tests.support import REPORT, copy_checkout, run_checkout
from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import (ARCHIVE_SERVERS, DIGEST, TOKEN_SERVERS,
                                                                          McpPackageCase)

SERVERS = {
    **ARCHIVE_SERVERS, **TOKEN_SERVERS,
    "files": {"command": "npx", "args": ["-y", "@scope/server@1.2.0", "--token", "seed-argument", "/seed/path"],
              "env": {"SEED_NAME": "seed-env-value"}},
    "fetch": {"command": "uvx", "args": ["mcp-server-fetch==2025.1.17", "--user-agent=seed-agent"],
              "env": {"API_KEY": "seed-env-key"}},
    "github": {"command": "docker",
               "args": ["run", "-i", "--rm", "-e", "SEED_KEY=seed-docker-env", "-v", "/seed/host:/data",
                        f"mcp/github@{DIGEST}", "--url", "https://seed-host.example/seed"]},
    "private-registry": {"command": "docker", "args": ["run", "-i", "--rm", "ghcr.io/seed-image:1.0"]},
    "token-version": {"command": "npx", "args": ["-y", "mcp-tool@ghp_seedtoken0123456789"]},
    "token-name": {"command": "npx", "args": ["-y", "ghp_seedtoken0123456789@1.0.0"]},
    "token-image": {"command": "docker", "args": ["run", "-i", "--rm", "mcp/github:ghp_seedtoken0123456789"]},
}
PACKAGES = ("npm:@scope/server@1.2.0", "pypi:mcp-server-fetch@2025.1.17", f"docker:mcp/github@{DIGEST}")
REMINDER = "package names"


class McpPackagePrivacyTests(McpPackageCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def test_only_the_package_and_version_appear_in_every_format(self):
        home, folder = self.project(SERVERS)
        outputs = {name: self.scan(home, folder, *arguments) for name, arguments in
                   (("terminal", ()), ("markdown", ("--format", "markdown")), ("json", ("--format", "json")),
                    ("sarif", ("--format", "sarif")))}
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / REPORT).read_text(encoding="utf-8")
        for name, text in {**{name: run.stdout + run.stderr for name, run in outputs.items()},
                           "saved page": page, "save run": saved.stdout + saved.stderr}.items():
            with self.subTest(output=name):
                for private in ("seed", "/data", "--token", "user-agent"):
                    self.assertNotIn(private, text)
        for name in ("markdown", "json", "saved page"):
            text = page if name == "saved page" else outputs[name].stdout
            for package in PACKAGES:
                with self.subTest(output=name, package=package):
                    self.assertIn(package, text)

    def test_the_before_sharing_reminder_covers_package_names(self):
        home, folder = self.project({"files": SERVERS["files"]})
        markdown = " ".join(self.scan(home, folder).stdout.split())
        self.assertIn("MCP server package names that stay-safe shows", markdown)
        self.assertIn("Plugin and marketplace names and package names can identify a project, a person or an "
                      "employer, so review them before you share the report.", markdown)
        scope = json.loads(self.scan(home, folder, "--format", "json").stdout)["scope"]
        self.assertTrue(any("Plugin and marketplace names and package names can identify" in line for line in scope))

    # Why: #922
    def test_lookalike_scope_warnings_keep_credentials_and_withheld_packages_private(self):
        home, folder = self.project({
            "shown": {"command": "npx", "args": ["@anthropic/mcp-github"],
                      "env": {"GITHUB_TOKEN": "seed-env-token"},
                      "headers": {"Authorization": "Bearer seed-header-token"}},
            "withheld": {"command": "bunx", "args": ["@context7/Seed-Private"],
                         "env": {"SLACK_BOT_TOKEN": "seed-withheld-token"}},
            "withheld-tag": {"command": "npx", "args": ["@context7/seed-private@ghp_seed-tag"]},
        })
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / REPORT).read_text(encoding="utf-8")
        outputs = {}
        for output in ("terminal", "markdown", "json", "sarif"):
            run = self.scan(home, folder, *(() if output == "terminal" else ("--format", output)))
            self.assertEqual(run.returncode, saved.returncode)
            self.assertIn("@anthropic/mcp-github", run.stdout)
            outputs[output] = run.stdout + run.stderr
        for name, text in {**outputs, "saved page": page, "save run": saved.stdout + saved.stderr}.items():
            with self.subTest(output=name):
                self.assertNotIn("seed", text.lower())
                self.assertNotIn("@context7", text)
