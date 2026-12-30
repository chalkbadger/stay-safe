import json
import subprocess

from tests.codex_requirements import RequirementsCase
from tests.support import run_home


class ProjectMcpTests(RequirementsCase):
    def config(self, folder, name):
        path = folder / ".codex" / "config.toml"
        path.parent.mkdir(parents=True)
        path.write_text(f'approval_policy="never"\n[mcp_servers.{name}]\ncommand="demo"\nenabled=false\n',
                        encoding="utf-8")
        return path

    # Why: #1576
    def test_discovery_lists_same_named_declarations_by_folder_with_one_trust_condition(self):
        project = self.root / "private-project"
        child = project / "private-middle" / "private-child"
        self.config(project, "demo")
        (project / ".git").mkdir()
        self.config(child.parent, "middle")
        self.config(child, "demo")
        self.settings.write_text('[mcp_servers.demo]\ncommand="user"', encoding="utf-8")
        expected = [("../../.codex/config.toml", "demo"), ("../.codex/config.toml", "middle"),
                    (".codex/config.toml", "demo")]
        for cwd, args in ((child, ()), (self.root, ("--workspace", str(child))),
                          (self.root, (f"--workspace={child}",))):
            with self.subTest(args=args):
                def scan(mode):
                    return run_home(self.root, "--agent", "codex", *args, "--format", mode, cwd=cwd).stdout

                report = json.loads(scan("json"))
                scope = " ".join(report["scope"])
                self.assertNotIn("trusted project layers", scope)
                self.assertIn("only MCP declarations", scope)
                self.assertIn("trust and precedence", scope)
                servers = [(e["source"], e["name"], e["observations"][0]) for e in report["catalog"]
                           if e["kind"] == "MCP server" and e["name"].startswith("mcp_servers.")]
                self.assertCountEqual(servers, [("config-1", "mcp_servers.demo", "configured enabled"),
                                                *((path, "mcp_servers." + name, "enabled = false")
                                                  for path, name in expected)])
                self.assertEqual([r for r in report["sources"] if r["source"] in dict(expected)],
                                 [{"source": ".codex/config.toml", "status": "read"}])
                markdown = scan("markdown")
                self.assertNotIn("These files are read as separate snapshots", markdown)
                self.assertEqual(markdown.count("https://chalkbadger.com/#tools"), 1)
                setup = markdown.split("## Your setup")[1]
                for path, name in expected:
                    self.assertIn(f"**`{path}`**\n- MCP server `{name}`: enabled = false", setup)
                self.assertEqual(setup.count("MCP server `demo`:"), 3)
                for text in (setup, " ".join(report["scope"])):
                    self.assertEqual(text.count("when you trust that folder"), 1)
                self.assertFalse(any(r["entry"].startswith(".") for r in report["risks"]))

    # Why: #1576
    def test_outside_git_only_the_scanned_folder_contributes_even_without_user_config(self):
        project = self.root / "outer" / "inner"
        self.config(project.parent, "outer")
        self.config(project, "inner")
        (project / ".claude").mkdir()
        (project / ".claude/settings.json").write_text("{}", encoding="utf-8")
        home = self.root / "other-home"
        home.mkdir()
        result = run_home(home, "--format", "json", cwd=project)
        self.assertIn("mcp_servers.inner", result.stdout)
        self.assertNotIn("mcp_servers.outer", result.stdout)

    # Why: #1576
    def test_selected_files_and_codex_home_alias_do_not_add_a_project_layer(self):
        project = self.root / "project"
        path = self.config(project, "project")
        rules = self.root / "default.rules"
        rules.write_text("", encoding="utf-8")
        for args in (("--config", str(self.settings), f"--config={self.settings}"), ("--rules", str(rules))):
            result = run_home(self.root, "--agent", "codex", "--format", "json", *args, cwd=project)
            self.assertIn("catalog", json.loads(result.stdout))
            self.assertNotIn("mcp_servers.project", result.stdout)
        result = run_home(self.root, "--agent", "codex", "--format", "json", cwd=project,
                          CODEX_HOME=str(path.parent / ".." / ".codex"))
        self.assertEqual([e["source"] for e in json.loads(result.stdout)["catalog"]
                          if e["name"] == "mcp_servers.project"], ["config-1"])

    # Why: #1576
    def test_linked_worktree_stops_at_its_own_root(self):
        repo = self.root / "main"
        linked = self.root / "outer" / "linked"
        self.config(repo, "original")
        self.config(linked.parent, "above")
        for args in (("init", "--quiet", "--template="),
                     ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
                      "commit", "--allow-empty", "-qm", "init"),
                     ("worktree", "add", "--quiet", "--detach", str(linked))):
            subprocess.run(["git", *args], cwd=repo, check=True, timeout=30)
        self.config(linked, "worktree")
        child = linked / "app"
        child.mkdir()
        result = run_home(self.root, "--agent", "codex", "--format", "json", cwd=child)
        self.assertEqual([(e["source"], e["name"]) for e in json.loads(result.stdout)["catalog"]
                          if e["name"].startswith("mcp_servers.")], [("../.codex/config.toml", "mcp_servers.worktree")])
