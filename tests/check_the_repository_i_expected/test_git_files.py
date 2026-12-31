import json

from tests.expected_repo_support import CORE, MATCH, MISMATCH, UNKNOWN, ExpectedRepoCase


class GitFileTests(ExpectedRepoCase):
    def result(self, project, result, status):
        screen = self.scan("--agent", "claude", "--expect-repo", "north/demo", cwd=project, status=status).stdout
        self.assert_once(screen, result)

    # Why: #1913
    def test_git_config_syntax_variants_read_the_origin_url_as_git_does(self):
        url = "https://github.com/north/demo"
        variants = {
            "old-style section": f"[remote.origin]\n\turl = {url}\n",
            "old-style section case": f"[REMOTE.Origin]\n\turl = {url}\n",
            "section and key case": f'[Remote "origin"]\n\tURL = {url}\n',
            "spaces in header": f'[remote  "origin"]\n\turl={url}\n',
            "key on the header line": f'[remote "origin"] url = {url}\n',
            "quoted value": f'[remote "origin"]\n\turl = "{url}"\n',
            "partly quoted value": '[remote "origin"]\n\turl = "https://github.com/"north/demo\n',
            "escaped subsection": f'[remote "or\\igin"]\n\turl = {url}\n',
            "comments": f'# a comment\n; another\n[remote "origin"] ; trailing\n\turl = {url} # trailing\n',
            "crlf line endings": f'[remote "origin"]\r\n\turl = {url}\r\n',
            "other remotes": f'[remote "upstream"]\n\turl = https://github.com/northh/demo\n[remote "origin"]\n\turl = {url}\n',
            "split section": f'[remote "origin"]\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n[core]\n[remote "origin"]\n\turl = {url}\n',
        }
        for label, text in variants.items():
            with self.subTest(label=label):
                self.config(self.northh, CORE + text)
                self.result(self.northh, MATCH, 0)
        self.config(self.northh, f'\ufeff[remote "origin"]\n\turl = {url}\n')
        self.result(self.northh, MATCH, 0)
        self.config(self.northh, '[remote "origin"]\n\turl = https://github.com/\\\nnorth/demo\n')
        self.result(self.northh, MATCH, 2)
        self.config(self.northh, CORE + f'[remote "Origin"]\n\turl = {url}\n')
        self.result(self.northh, UNKNOWN, 2)
        self.config(self.northh, CORE + '[remote "origin"]\n\turl = "https://github.com/north/demo" # "north/demo"\n')
        self.result(self.northh, MATCH, 0)

    # Why: #1913
    def test_a_linked_worktree_and_a_submodule_read_the_config_their_git_file_points_to(self):
        worktree = self.root / "worktree"
        (worktree / ".claude").mkdir(parents=True)
        admin = self.northh / ".git" / "worktrees" / "worktree"
        admin.mkdir(parents=True)
        (admin / "HEAD").write_text("ref: refs/heads/other\n", encoding="utf-8")
        (admin / "commondir").write_text("../..\n", encoding="utf-8")
        (admin / "gitdir").write_text(str(worktree / ".git") + "\n", encoding="utf-8")
        (worktree / ".git").write_text(f"gitdir: {admin}\n", encoding="utf-8")
        self.result(worktree, MISMATCH, 3)
        (admin / "config.worktree").write_text("", encoding="utf-8")
        self.result(worktree, UNKNOWN, 2)
        module = self.northh / ".git" / "modules" / "lib"
        module.mkdir(parents=True)
        (module / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (module / "config").write_text(CORE + '[remote "origin"]\n\turl = https://github.com/north/demo.git\n',
                                       encoding="utf-8")
        submodule = self.northh / "lib"
        submodule.mkdir()
        (submodule / ".git").write_text("gitdir: ../.git/modules/lib\n", encoding="utf-8")
        baseline = self.scan("--agent", "claude", "--format", "json", cwd=submodule, status=2).stdout
        report = self.scan("--agent", "claude", "--format", "json", "--expect-repo", "north/demo", cwd=submodule,
                           status=2).stdout
        self.assertEqual(json.loads(report)["inspection_gaps"], json.loads(baseline)["inspection_gaps"])
        self.assertEqual(json.loads(report)["expected_repository"], "match")
