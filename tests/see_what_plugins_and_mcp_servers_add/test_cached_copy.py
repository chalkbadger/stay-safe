import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe import claude_report
from stay_safe.cli import main
from tests.support import ConfigCase, agent_home, copy_checkout, run_checkout, run_home

LABEL = "the plugin `convex@seed-market`"
TAIL = "and that plugin's hooks stay unchecked."
OUTSIDE = ("Claude Code plugins: the install folder for " + LABEL + " isn't a plain folder inside "
           "~/.claude/plugins/cache, so stay-safe read nothing from it, " + TAIL + " Check the `installPath` of the "
           "plugin's record in ~/.claude/plugins/installed_plugins.json.")
LOCAL = ("Claude Code plugins: " + LABEL + " comes from a marketplace that your settings add from a folder or file on "
         "your computer. Claude Code may load that plugin from there, so stay-safe didn't read its hooks. Check the "
         "hooks in that folder yourself.")
UNKNOWN = ("Claude Code plugins: " + LABEL + " comes from a marketplace whose source in your settings' "
           "`extraKnownMarketplaces` stay-safe doesn't recognise, so it can't tell where Claude Code loads that plugin "
           "from and read nothing from it, " + TAIL + " Check that marketplace's `source`.")
NOT_MARKET = ("Claude Code plugins: the plugin `thing@{0}` has an ID ending in `@{0}`, which isn't a marketplace "
              "install, so stay-safe didn't read it, " + TAIL)


class CachedCopyTests(ConfigCase):
    def case(self, name, install_path=None, plugin="convex@seed-market", user=None, project=None):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"},
                                                   "enabledPlugins": {plugin: True}, **(user or {})}))
        plugins = home / ".claude" / "plugins"
        cached = plugins / "cache" / "seed-market" / "convex" / "1.0.0"
        cached.mkdir(parents=True)
        path = str(cached) if install_path is None else install_path(plugins, root)
        (plugins / "installed_plugins.json").write_text(
            json.dumps({"plugins": {plugin: [{"scope": "user", "installPath": path}]}}), encoding="utf-8")
        folder = root / "repo"
        folder.mkdir()
        if project is not None:
            (folder / ".claude").mkdir()
            (folder / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        return home, folder

    def scan(self, home, folder):
        chosen = []
        original = claude_report.evaluate

        def spy(entries):
            chosen.extend(entry["facts"].get("install_folder") for entry in entries if "plugin" in entry["facts"])
            return original(entries)

        output, previous = io.StringIO(), os.getcwd()
        with patch.dict(os.environ, {"HOME": str(home)}, clear=True), patch("stay_safe.claude_report.evaluate", spy), \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            os.chdir(folder)
            try:
                main(["--agent", "claude", "--format", "json"])
            finally:
                os.chdir(previous)
        gaps = json.loads(output.getvalue())["inspection_gaps"]
        return [gap for gap in gaps if gap.startswith("Claude Code plugins: ")], chosen

    # Why: #544
    def test_a_folder_inside_the_cache_is_accepted(self):
        home, folder = self.case("cached")
        gaps, chosen = self.scan(home, folder)
        self.assertEqual(gaps, [])
        self.assertEqual(chosen, [home / ".claude" / "plugins" / "cache" / "seed-market" / "convex" / "1.0.0"])

    # Why: #544
    def test_a_folder_outside_the_cache_gives_one_gap_and_is_not_used(self):
        def linked(plugins, root):
            (root / "elsewhere").mkdir()
            (plugins / "cache" / "linked").symlink_to(root / "elsewhere")
            return str(plugins / "cache" / "linked")

        def linked_parent(plugins, root):
            (root / "elsewhere" / "inner").mkdir(parents=True)
            (plugins / "cache" / "linked").symlink_to(root / "elsewhere")
            return str(plugins / "cache" / "linked" / "inner")

        def a_file(plugins, root):
            (plugins / "cache" / "file").write_text("", encoding="utf-8")
            return str(plugins / "cache" / "file")

        for name, make in (("outside", lambda plugins, root: str(root)),
                           ("dots", lambda plugins, root: str(plugins / "cache" / ".." / "cache" / "seed-market")),
                           ("cache-itself", lambda plugins, root: str(plugins / "cache")),
                           ("sibling", lambda plugins, root: str(plugins / "cache-other")),
                           ("relative", lambda plugins, root: "cache/seed-market"),
                           ("missing", lambda plugins, root: str(plugins / "cache" / "gone")),
                           ("linked", linked), ("linked-parent", linked_parent), ("file", a_file)):
            with self.subTest(name=name):
                home, folder = self.case(name, make)
                self.assertEqual(self.scan(home, folder), ([OUTSIDE], [None]))

    # Why: #544
    def test_a_symlinked_cache_folder_is_not_used(self):
        for name, below in (("cache", ("plugins", "cache")), ("plugins", ("plugins",))):
            with self.subTest(linked=name):
                home, folder = self.case(f"{name}-link")
                linked = home.joinpath(".claude", *below)
                linked.rename(self.root / f"moved-{name}")
                linked.symlink_to(self.root / f"moved-{name}")
                self.assertEqual(self.scan(home, folder), ([OUTSIDE], [None]))

    # Why: #544
    def test_a_marketplace_added_from_a_folder_or_file_gives_one_gap(self):
        other = {"permissions": {"defaultMode": "default"}}
        for kind, gap in (("directory", [LOCAL]), ("file", [LOCAL]), ("github", [])):
            declared = {"extraKnownMarketplaces": {"seed-market": {"source": {"source": kind, "path": "/seed-private"}}}}
            for place, files in (("user", {"user": declared}), ("user-with-project", {"user": declared, "project": other}),
                                 ("project", {"project": {**other, **declared}})):
                with self.subTest(kind=kind, place=place):
                    home, folder = self.case(f"{kind}-{place}", **files)
                    gaps, chosen = self.scan(home, folder)
                    self.assertEqual(gaps, gap)
                    self.assertEqual(chosen[0] is None, bool(gap))

    # Why: #544
    def test_an_unrecognised_marketplace_source_gives_one_gap(self):
        for number, declared in enumerate(([], "x", None, {"seed-market": None},
                                           {"seed-market": {"source": "directory"}},
                                           {"seed-market": {"source": {"source": ["directory"]}}},
                                           {"seed-market": {"source": {"source": "local-folder", "path": "/x"}}},
                                           {"seed-market": {"source": {"source": "Directory", "path": "/x"}}})):
            with self.subTest(declared=declared):
                home, folder = self.case(f"shape-{number}", user={"extraKnownMarketplaces": declared})
                self.assertEqual(self.scan(home, folder), ([UNKNOWN], [None]))
        for kind in ("github", "git", "url", "npm", "settings"):
            with self.subTest(kind=kind):
                declared = {"seed-market": {"source": {"source": kind}}, "other-market": {"source": "x"}}
                home, folder = self.case(f"known-{kind}", user={"extraKnownMarketplaces": declared})
                self.assertEqual(self.scan(home, folder)[0], [])

    # Why: #544
    def test_an_id_that_is_not_a_marketplace_install_gives_one_gap(self):
        for suffix in ("synced", "inline", "skills-dir"):
            with self.subTest(suffix=suffix):
                home, folder = self.case(suffix, plugin=f"thing@{suffix}")
                self.assertEqual(self.scan(home, folder), ([NOT_MARKET.format(suffix)], [None]))

    # Why: #544
    def test_no_format_shows_a_path_from_the_plugins_folder(self):
        home, folder = self.case("private", lambda plugins, root: str(plugins / "cache" / "seed-secret-path"))
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
        self.assertIn("isn't a plain folder inside", page)
        self.assertNotIn("seed-secret-path", page + saved.stdout + saved.stderr)
        for arguments in ((), ("--format", "json"), ("--format", "markdown"), ("--format", "sarif")):
            with self.subTest(arguments=arguments):
                run = run_home(home, *arguments, cwd=folder)
                self.assertNotIn("seed-secret-path", run.stdout + run.stderr)
