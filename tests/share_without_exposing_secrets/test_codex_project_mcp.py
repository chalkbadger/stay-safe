from tests.support import ConfigCase, REPORT, copy_checkout, run_checkout


class ProjectPrivacyTests(ConfigCase):
    # Why: #1576
    def test_project_mcp_setup_withholds_commands_arguments_addresses_and_credentials(self):
        project = self.root / "seed-private"
        folder = project / ".codex"
        folder.mkdir(parents=True)
        (folder / "config.toml").write_text(
            '[mcp_servers.localdemo]\ncommand="/seed-command"\nargs=["seed-argument"]\nenv.KEY="seed-value"\n'
            '[mcp_servers.webdemo]\nurl="https://seed.example"\nhttp_headers.Authorization="seed-token"\n',
            encoding="utf-8")
        checkout = copy_checkout(self.root / "checkout")
        for mode in ("markdown", "json", "sarif", "saved"):
            with self.subTest(mode=mode):
                args = ("--save",) if mode == "saved" else ("--format", mode)
                run = run_checkout(checkout, "--agent", "codex", *args, cwd=project, env={"HOME": str(self.root)})
                output = (checkout / REPORT).read_text(encoding="utf-8") if mode == "saved" else run.stdout
                self.assertEqual(run.returncode, 2)
                self.assertNotIn("seed", output + run.stdout + run.stderr)
                if mode != "sarif":
                    for label in ("localdemo", "webdemo", ".codex/config.toml", "when you trust that folder"):
                        self.assertIn(label, output)
