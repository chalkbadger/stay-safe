import json
import os
import subprocess

from tests.expected_repo_support import CORE, GAP, ORIGIN, UNKNOWN, ExpectedRepoCase, gap_lines, not_checked

NO_CHECKOUT = "there is no Git checkout here."
NO_ORIGIN = "the checkout's Git configuration has no origin URL."
MANY = "origin has more than one URL."
ADDRESS = "origin isn't a plain GitHub HTTPS address."
INCLUDE = "a Git configuration file includes another file."
REWRITE = "a Git configuration file rewrites URLs."
UNREADABLE = "a Git configuration file couldn't be read or parsed."
WORKTREE = "the checkout has a worktree configuration file."
ENVIRONMENT = "Git configuration environment variables are set."
OUTSIDE = "user or system Git configuration sets origin."
REWRITES = ('[url "https://github.com/north/"]\n\tinsteadOf = https://github.com/northh/\n',
            '[url "https://github.com/north/"]\n\tpushInsteadOf = https://github.com/northh/\n')


class UnknownResultTests(ExpectedRepoCase):
    def unknown(self, reason, *, cwd=None, env=None):
        report = self.scan("--agent", "claude", "--format", "markdown", "--expect-repo", "north/demo",
                           cwd=cwd or self.northh, env=env, status=2).stdout
        self.assert_once(report, UNKNOWN)
        self.assertEqual(gap_lines(report), [not_checked(reason)])
        self.assert_private(report)
        if reason in (NO_CHECKOUT, NO_ORIGIN, MANY):
            short = self.scan("--agent", "claude", "--expect-repo", "north/demo", cwd=cwd or self.northh, status=2)
            self.assert_once(short.stdout, UNKNOWN)
            self.assertNotIn("https://github.com", short.stdout)
            self.assert_private(short.stdout)
        return report

    def origin(self, *urls):
        return CORE + '[remote "origin"]\n' + "".join(f'\turl = "{url}"\n' for url in urls)

    # Why: #1983
    def test_different_origin_push_address_prevents_a_match(self):
        def git(*options):
            subprocess.run(["git", *options],
                           cwd=self.north, env={"HOME": str(self.home), "PATH": os.defpath, "GIT_CONFIG_NOSYSTEM": "1"},
                           check=True, timeout=10)

        args = ("--agent", "claude", "--expect-repo=north/demo")
        same = "Expected repository: the configured origin matches."
        different = "https://github.com/south/demo"
        git("remote", "set-url", "--push", "origin", "https://github.com/north/demo")
        self.assertIn(same, self.scan(*args, cwd=self.north, status=0).stdout)
        git("remote", "set-url", "--push", "origin", different)
        text = self.scan(*args, cwd=self.north, status=2).stdout
        self.assertIn("Expected repository: not compared. Git pushes to a different address.", text.splitlines())
        self.assertNotIn("origin matches", text)
        self.assertNotIn("south", text)
        self.assert_private(text)
        self.unknown("Git pushes to a different address.", cwd=self.north)
        git("config", "--add", "remote.origin.pushurl", "")
        self.assertIn(same, self.scan(*args, cwd=self.north, status=0).stdout)
        git("config", "--add", "remote.origin.pushurl", different)
        self.assertIn("Expected repository: not compared. Git pushes to a different address.",
                      self.scan(*args, cwd=self.north, status=2).stdout.splitlines())

    # Why: #1913
    def test_without_a_checkout_or_an_origin_url_the_result_is_not_compared(self):
        loose = self.root / "loose" / "demo"
        (loose / ".claude").mkdir(parents=True)
        self.hooks(loose, [{"hooks": [{"type": "command", "command": "pwd"}]}])
        self.unknown(NO_CHECKOUT, cwd=loose)
        for config in (CORE, CORE + '[remote "upstream"]\n\turl = https://github.com/north/demo\n',
                       CORE + '[remote "origin"]\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n'):
            with self.subTest(config=config):
                self.config(self.northh, config)
                self.unknown(NO_ORIGIN)

    # Why: #1913
    def test_two_origin_urls_are_not_compared_even_when_one_matches(self):
        self.config(self.northh, self.origin("https://github.com/north/demo", "https://github.com/north/demo"))
        self.unknown(MANY)
        self.config(self.northh, CORE + ORIGIN.format("north") + '[remote "origin"]\n\turl = https://github.com/northh/demo\n')
        self.unknown(MANY)

    # Why: #1913
    def test_an_origin_that_is_not_a_plain_github_https_address_is_not_compared(self):
        for url in ("git@github.com:north/demo.git", "ssh://git@github.com/north/demo.git", "http://github.com/north/demo",
                    "https://www.github.com/north/demo", "https://github.com:443/north/demo",
                    "https://north@github.com/north/demo", "https://github.com/north/demo?tab=readme",
                    "https://github.com/north/demo#readme", "https://github.com/north/%64emo",
                    "https://github.com/north/demo/tree/main", "https://github.com/north", "https://gitlab.com/north/demo",
                    "https://github.com/north/demo//", "https://g\u0131thub.com/north/demo", "HTTP\u017f://github.com/north/demo",
                    ""):
            with self.subTest(url=url):
                self.config(self.northh, self.origin(url))
                self.unknown(ADDRESS)
                screen = self.scan("--agent=claude", "--expect-repo=north/demo", status=2).stdout
                self.assertIn("Expected repository: not compared.", screen.splitlines())
                self.assertIn("We check only plain https://github.com addresses.", screen.splitlines())
                self.assert_private(screen)
        for value in ("\turl\n", "\turl =\n"):
            with self.subTest(value=value):
                self.config(self.northh, CORE + '[remote "origin"]\n' + value)
                self.unknown(ADDRESS)
                screen = self.scan("--agent=claude", "--expect-repo=north/demo", status=2).stdout
                self.assertIn("Expected repository: not compared.", screen.splitlines())
                self.assertIn("We check only plain https://github.com addresses.", screen.splitlines())
                self.assert_private(screen)

    # Why: #1913
    def test_an_include_in_any_git_configuration_file_is_not_followed(self):
        self.config(self.northh, CORE + ORIGIN.format("north") + "[include]\n\tpath = extra\n")
        self.unknown(INCLUDE)
        self.config(self.northh, CORE + ORIGIN.format("north"))
        for path, text in ((self.home / ".gitconfig", '[includeIf "gitdir:~/work/"]\n\tpath = ~/.work\n'),
                           (self.system, "[include]\n\tpath = /etc/more\n")):
            with self.subTest(file=path.name):
                path.write_text(text, encoding="utf-8")
                self.unknown(INCLUDE)
                path.unlink()

    # Why: #1913
    def test_a_url_rewrite_in_any_git_configuration_file_is_not_interpreted(self):
        xdg = self.root / "xdg"
        places = ((self.northh / ".git" / "config", {}), (self.home / ".gitconfig", {}),
                  (self.home / ".config" / "git" / "config", {}), (xdg / "git" / "config", {"XDG_CONFIG_HOME": str(xdg)}),
                  (self.system, {}))
        for path, env in places:
            for rewrite in REWRITES:
                with self.subTest(file=str(path.relative_to(self.root)), rewrite=rewrite.split("\n")[1]):
                    self.config(self.northh, CORE + ORIGIN.format("northh"))
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("a", encoding="utf-8") as stream:
                        stream.write(rewrite)
                    self.unknown(REWRITE, env=env)
                    if path.name != "config" or path.parent.name != ".git":
                        path.unlink()

    # Why: #1913
    def test_an_unreadable_or_unparseable_git_configuration_file_is_not_compared(self):
        broken = (b'[remote "origin"\n\turl = https://github.com/north/demo\n',
                  b'[remote "origin"]\n\turl = "https://github.com/north/demo\n',
                  b'[remote "origin"]\n\turl = https://github.com/north/\xffdemo\n',
                  b'[remote "origin"]\n\t= https://github.com/north/demo\n',
                  b'[remote "origin"]\n\turl = https://github.com/north/demo\n[core]\n\tfilemode # manual note\n')
        for text in broken:
            with self.subTest(file="config", text=text):
                self.config(self.northh, text)
                self.unknown(UNREADABLE)
        self.config(self.northh, '[remote "origin"]\n\turl = https://github.com/north/demo\n[core]\n\tfilemode = true # manual note\n')
        report = json.loads(self.scan("--agent", "claude", "--format", "json", "--expect-repo", "north/demo", status=0).stdout)
        self.assertEqual(report["expected_repository"], "match")
        self.config(self.northh, CORE + ORIGIN.format("north"))
        for path in (self.home / ".gitconfig", self.system):
            with self.subTest(file=path.name):
                path.write_bytes(broken[0])
                self.unknown(UNREADABLE)
                path.unlink()
                path.mkdir()
                self.unknown(UNREADABLE)
                path.rmdir()
        (self.northh / ".git" / "config").unlink()
        (self.northh / ".git" / "config").mkdir()
        self.unknown(UNREADABLE)

    # Why: #1913
    def test_a_worktree_configuration_file_is_not_compared(self):
        self.config(self.northh, CORE + ORIGIN.format("north"))
        (self.northh / ".git" / "config.worktree").write_text('[remote "origin"]\n\turl = https://github.com/north/demo\n',
                                                              encoding="utf-8")
        self.unknown(WORKTREE)

    # Why: #1913
    def test_git_configuration_environment_variables_are_not_compared(self):
        self.config(self.northh, CORE + ORIGIN.format("north"))
        for name in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
                     "GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_KEY_0"):
            with self.subTest(name=name):
                self.unknown(ENVIRONMENT, env={name: ""})

    # Why: #1913
    def test_an_origin_in_user_or_system_git_configuration_is_not_compared(self):
        self.config(self.northh, CORE + ORIGIN.format("north"))
        for path in (self.home / ".gitconfig", self.system):
            for key in ("url", "pushurl"):
                with self.subTest(file=path.name, key=key):
                    path.write_text(f'[remote "origin"]\n\t{key} = https://github.com/north/demo\n', encoding="utf-8")
                    self.unknown(OUTSIDE)
                    path.unlink()

    # Why: #1913
    def test_not_compared_counts_as_a_gap_on_the_short_screen_and_in_json(self):
        (self.northh / ".git" / "config.worktree").write_text("", encoding="utf-8")
        screen = self.scan("--agent", "claude", "--expect-repo", "north/demo", status=2).stdout
        self.assert_once(screen, UNKNOWN)
        self.assertIn("Not checked: 1.", screen.splitlines())
        report = json.loads(self.scan("--agent", "claude", "--format", "json", "--expect-repo", "north/demo",
                                      status=2).stdout)
        self.assertEqual(report["inspection_gaps"], [GAP + WORKTREE])
        self.assertEqual(report["expected_repository"], "unknown")
