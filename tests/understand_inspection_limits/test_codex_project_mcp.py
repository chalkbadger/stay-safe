import json

from tests.codex_requirements import RequirementsCase
from tests.support import run_home


class ProjectGapTests(RequirementsCase):
    # Why: #1576
    def test_unread_project_config_has_a_relative_gap_and_missing_files_are_silent(self):
        project = self.root / "private-project"
        folder = project / ".codex"
        folder.mkdir(parents=True)
        path = folder / "config.toml"
        (project / ".git").mkdir()
        child = project / "child"
        child.mkdir()
        for content in ("[private-invalid", " " * (1024 * 1024 + 1), None):
            if content is None:
                path.unlink()
                path.mkdir()
            else:
                path.write_text(content, encoding="utf-8")
            for cwd, source in ((project, ".codex/config.toml"), (child, "../.codex/config.toml")):
                for mode in ("json", "markdown", "sarif"):
                    with self.subTest(mode=mode, source=source, size=len(content or "")):
                        run = run_home(self.root, "--agent", "codex", "--format", mode, cwd=cwd)
                        self.assertEqual(run.returncode, 2)
                        self.assertNotIn("private-", run.stdout)
                        self.assertIn(source, run.stdout)
                        if mode == "json":
                            report = json.loads(run.stdout)
                            self.assertTrue(any(g.startswith(source + ": ") for g in report["inspection_gaps"]))
                            rows = [r["status"] for r in report["sources"] if r["source"] == source]
                            self.assertEqual(rows, ["skipped"] if cwd == project else [])
        path.rmdir()
        for mode in ("json", "markdown"):
            output = run_home(self.root, "--agent", "codex", "--format", mode, cwd=child).stdout
            self.assertNotIn(".codex/config.toml", output.replace("~/.codex/config.toml", ""))
            self.assertNotIn("when you trust that folder", output)
            self.assertNotIn("Could not inspect project MCP declarations", output)
