import io
import json
import os
import re
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.claude import TOKEN_PREFIXES, UVX_ARCHIVES
from stay_safe.cli import main
from tests.support import REPORT, ROOT, copy_checkout, full_scope, run_checkout
from tests.see_what_plugins_and_mcp_servers_add.test_mcp_packages import (
    ARCHIVES, ARCHIVE_SERVERS, DIGEST, TOKENS, TOKEN_SERVERS, McpPackageCase,
)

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

    # Why: #1042
    def test_images_outside_the_catalog_on_other_registries_stay_withheld(self):
        images = (
            ("private-first", "ghcr.io/seed-team/seed-image", "seed-tag"),
            ("private-similar", "ghcr.io/github/github-mcp-server-seed", "seed-tag"),
            ("private-port", "ghcr.io:443/github/github-mcp-server", "seed-tag"),
            ("private-quay", "quay.io/containers/kubernetes_mcp_server_seed", "seed-tag"),
            ("private-tag", "ghcr.io/github/github-mcp-server", "ghp_seedtag"),
        )
        home, folder = self.project({
            name: {"command": "docker", "args": ["run", f"{image}:{tag}"]}
            for name, image, tag in images
        })
        outputs = []
        for report_format in ("markdown", "json", "sarif"):
            run = self.scan(home, folder, "--format", report_format)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            outputs.append(run.stdout)
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        self.assertEqual((saved.returncode, saved.stderr), (0, ""))
        page = (checkout / REPORT).read_text(encoding="utf-8")
        markdown, raw_json, sarif = outputs
        report = json.loads(raw_json)
        self.assertIn("Docker package is withheld", sarif)
        self.assertIn("Docker package is withheld", page)
        for name, image, tag in images:
            with self.subTest(server=name):
                self.assertIn(f"- MCP server `{name}`: stdio, starts `docker`, Docker package withheld", markdown)
                self.assertEqual(self.entry(report, name)["tool"], {
                    "id": None, "ecosystem": "docker", "package": None, "version": None, "pin": "range or tag",
                })
                for content in (*outputs, page, saved.stdout):
                    self.assertNotIn(image, content)
                    self.assertNotIn(tag, content)

    # Why: #870, #895, #921
    def test_only_the_package_and_version_appear_in_every_format(self):
        contract = (ROOT / "contracts/claims.md").read_text(encoding="utf-8")
        evidence = contract.partition("\n### Claude Code values left out of a shared report\n")[2].partition("\n### ")[0]
        inline_list = r"`[^`\n]+`(?:(?:, (?:or )?| or )`[^`\n]+`)*"
        documented = re.search(
            rf"bare `uvx` filenames with the lowercase suffix ({inline_list}), "
            rf"and package names and tags starting with ({inline_list})\. "
            r"<!-- test_mcp_package_privacy\.py::test_only_the_package_and_version_appear_in_every_format -->",
            evidence,
        )
        self.assertIsNotNone(documented, "Expected the archive suffix and token prefix lists in the cited privacy evidence")
        suffixes = set(re.findall(r"`([^`]+)`", documented[1]))
        prefixes = set(re.findall(r"`([^`]+)`", documented[2].lower()))
        with self.subTest(list="archive suffixes"):
            self.assertSetEqual(suffixes, set(UVX_ARCHIVES),
                                "Archive suffixes differ between the privacy contract (first) and code (second)")
            missing = {suffix for suffix in suffixes if not any(archive.strip().endswith(suffix) for archive in ARCHIVES)}
            self.assertFalse(missing, f"Archive suffixes without a report fixture: {sorted(missing)}")
        with self.subTest(list="token prefixes"):
            self.assertSetEqual(prefixes, {prefix.lower() for prefix in TOKEN_PREFIXES},
                                "Token prefixes differ between the privacy contract (first) and code (second)")
            missing = {prefix for prefix in prefixes if not any(token.lower().startswith(prefix) for token in TOKENS)}
            self.assertFalse(missing, f"Token prefixes without a report fixture: {sorted(missing)}")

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

    # Why: #947
    def test_scoped_npm_names_check_the_prefix_from_the_start_of_the_full_name(self):
        prefixed = "ghp_placeholder"
        packages = {"scoped": f"@scope/{prefixed}", "ordinary": "@scope/server", "bare": prefixed}
        home, folder = self.project({name: {"command": "npx", "args": [f"{package}@1.2.0"]}
                                     for name, package in packages.items()})
        terminal, errors = io.StringIO(), io.StringIO()
        os.chdir(folder)
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True), redirect_stdout(terminal), \
             redirect_stderr(errors), patch.object(terminal, "isatty", return_value=True):
            self.assertEqual(main(["--full", "--agent", "claude"]), 0, errors.getvalue())

        outputs = {"terminal": terminal.getvalue() + errors.getvalue()}
        for output in ("markdown", "json", "sarif"):
            run = self.scan(home, folder, "--format", output)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            outputs[output] = run.stdout
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        self.assertEqual((saved.returncode, saved.stderr), (0, ""))
        outputs["saved page"] = (checkout / REPORT).read_text(encoding="utf-8")
        for output, content in outputs.items():
            with self.subTest(output=output):
                self.assertIn(f"npm:@scope/{prefixed}@1.2.0", content)
                self.assertIn("npm:@scope/server@1.2.0", content)
                self.assertIn("npm package is withheld", content)
                self.assertNotIn(prefixed, content.replace(f"@scope/{prefixed}", ""))
        self.assertNotIn(prefixed, saved.stdout.replace(f"@scope/{prefixed}", ""))

    # Why: #1344
    def test_the_before_sharing_reminder_covers_package_names(self):
        home, folder = self.project({"files": SERVERS["files"]})
        markdown = " ".join(self.scan(home, folder).stdout.split())
        self.assertIn("Plugin, marketplace, MCP server and package names can identify a project or a person, "
                      "so check them before sharing.", markdown)
        scope = json.loads(self.scan(home, folder, "--format", "json").stdout)["scope"]
        for text in (" ".join(scope), " ".join(full_scope().split())):
            self.assertIn("MCP server package names that stay-safe shows", text)
            self.assertIn("Plugin and marketplace names and package names can identify a project, a person or an "
                          "employer, so review them before you share the report.", text)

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
