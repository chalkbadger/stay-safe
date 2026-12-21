import json

from tests.see_what_plugins_and_mcp_servers_add.test_plugin_mcp_servers import PluginMcpCase
from tests.support import COPY_REVISION, ConfigCase, copy_checkout, remote_mcp_configs, run_checkout, run_home, section

REPO = "https://github.com/chalkbadger/stay-safe"
LIST = f"{REPO}/blob/{COPY_REVISION}/docs/known-mcp-servers.md"
FORM = f"{REPO}/issues/new?template=add-mcp-server.yml"
NOTE = "Stay-safe keeps unlisted MCP hosts and unlisted images from registries other than Docker Hub private."
HEADINGS = {"claude": "Claude Code setup", "codex": "Your setup"}
KNOWN_IMAGE = "ghcr.io/github/github-mcp-server"
KNOWN_HOST = "api.githubcopilot.com"
PRIVATE_IMAGE = "registry.example.invalid/team/private-image"
PRIVATE_HOST = "private-mcp.example.invalid"


class KnownServerNoticeTests(ConfigCase):
    def scan(self, name, images, hosts):
        root = self.root / name
        root.mkdir()
        project, agents, env = remote_mcp_configs(root, {
            f"host{index}": (f"https://{host}/fixture", {}, "http") for index, host in enumerate(hosts)
        })
        mcp = project / ".mcp.json"
        claude = json.loads(mcp.read_text(encoding="utf-8"))
        with (root / "config.toml").open("a", encoding="utf-8") as config:
            for index, image in enumerate(images):
                name = f"image{index}"
                args = ["run", image]
                claude["mcpServers"][name] = {"command": "docker", "args": args}
                config.write(f'\n[mcp_servers.{name}]\ncommand = "docker"\nargs = {json.dumps(args)}\n')
        mcp.write_text(json.dumps(claude), encoding="utf-8")
        checkout = copy_checkout(root / "checkout")
        for agent, args in agents.items():
            markdown = run_checkout(checkout, *args, "--format", "markdown", cwd=project, env=env)
            exported = run_checkout(checkout, *args, "--format", "json", cwd=project, env=env)
            expected_exit = 0 if agent == "claude" else 2
            self.assertEqual((markdown.returncode, exported.returncode), (expected_exit, expected_exit))
            yield agent, markdown.stdout, exported.stdout

    # Why: #1078
    def test_withheld_images_and_hosts_link_the_list_and_form_once_in_markdown_and_json(self):
        cases = {
            "images": ([PRIVATE_IMAGE], [KNOWN_HOST]),
            "hosts": ([KNOWN_IMAGE], [PRIVATE_HOST]),
            "both": ([PRIVATE_IMAGE], [PRIVATE_HOST]),
        }
        for case, (images, hosts) in cases.items():
            for agent, markdown, exported in self.scan(case, images, hosts):
                with self.subTest(case=case, agent=agent, format="markdown"):
                    setup = section(markdown, HEADINGS[agent]).splitlines()
                    notices = [line for line in setup if NOTE in line]
                    self.assertEqual(len(notices), 1, "Expected one withholding notice in the setup section.")
                    notice = notices[0]
                    self.assertIn(f"[known-server list]({LIST})", notice)
                    self.assertIn(f"[Request a public server]({FORM})", notice)
                    server_lines = [index for index, line in enumerate(setup) if line.startswith("- MCP server ")]
                    self.assertEqual(len(server_lines), 2)
                    self.assertGreater(setup.index(notice), max(server_lines))
                    self.assertEqual(markdown.count(LIST), 1)
                    self.assertEqual(markdown.count(FORM), 1)
                    self.assertNotIn(PRIVATE_IMAGE, markdown)
                    self.assertNotIn(PRIVATE_HOST, markdown)
                with self.subTest(case=case, agent=agent, format="json"):
                    self.assertEqual(json.loads(exported).get("mcp_server_withholding"), {
                        "note": NOTE, "list_url": LIST, "request_url": FORM,
                    })
                    self.assertEqual(exported.count(LIST), 1)
                    self.assertEqual(exported.count(FORM), 1)
                    self.assertNotIn(PRIVATE_IMAGE, exported)
                    self.assertNotIn(PRIVATE_HOST, exported)

    # Why: #1078
    def test_catalog_images_and_hosts_alone_do_not_get_the_notice(self):
        for agent, markdown, exported in self.scan("catalog", [KNOWN_IMAGE], [KNOWN_HOST]):
            with self.subTest(agent=agent):
                self.assertNotIn(FORM, markdown)
                self.assertNotIn(LIST, markdown)
                self.assertNotIn("mcp_server_withholding", json.loads(exported))

    # Why: #1078
    def test_websocket_hosts_stay_withheld_without_a_catalog_request(self):
        project, agents, env = remote_mcp_configs(self.root, {
            "catalog_ws": (f"wss://{KNOWN_HOST}/fixture", {}, "ws"),
            "unlisted_ws": (f"wss://{PRIVATE_HOST}/fixture", {}, "ws"),
        })
        checkout = copy_checkout(self.root / "checkout")
        markdown = run_checkout(checkout, *agents["claude"], "--format", "markdown", cwd=project, env=env)
        exported = run_checkout(checkout, *agents["claude"], "--format", "json", cwd=project, env=env)
        self.assertEqual((markdown.returncode, exported.returncode), (0, 0))
        report = json.loads(exported.stdout)
        for name in ("catalog_ws", "unlisted_ws"):
            self.assertIn(f"- MCP server `{name}`: ws, address withheld", markdown.stdout)
            entry, = [entry for entry in report["catalog"] if entry["name"] == f"mcpServers.{name}"]
            self.assertIn("address withheld", entry["observations"])
        self.assertNotIn(FORM, markdown.stdout)
        self.assertNotIn("mcp_server_withholding", report)

    # Why: #1078
    def test_a_catalog_image_with_a_private_tag_does_not_get_the_notice(self):
        for agent, markdown, exported in self.scan("private-tag", [f"{KNOWN_IMAGE}:ghp_seedtag"], [KNOWN_HOST]):
            with self.subTest(agent=agent):
                self.assertIn("Docker package withheld", markdown)
                self.assertNotIn(FORM, markdown)
                self.assertNotIn("mcp_server_withholding", json.loads(exported))


class KnownServerPluginNoticeTests(PluginMcpCase):
    # Why: #1078
    def test_images_withheld_with_the_plugin_id_do_not_get_a_catalog_request(self):
        for image in (KNOWN_IMAGE, "mcp/github", PRIVATE_IMAGE):
            with self.subTest(image=image):
                servers = {"mcpServers": {"seed-image": {"command": "docker", "args": ["run", image]}}}
                name = "withheld-" + image.replace("/", "-")
                home, folder, _ = self.mcp_case(name, servers, plugin="seed-private@seed-private@seed-market")
                markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder)
                exported = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
                self.assertEqual((markdown.returncode, exported.returncode), (2, 2))
                self.assertIn("MCP server 1 (name withheld): stdio, starts `docker`, Docker package withheld", markdown.stdout)
                report = json.loads(exported.stdout)
                entry, = [entry for entry in report["catalog"] if entry["kind"] == "MCP server"]
                self.assertIsNone(entry["tool"]["id"])
                self.assertNotIn(FORM, markdown.stdout)
                self.assertNotIn("mcp_server_withholding", report)
