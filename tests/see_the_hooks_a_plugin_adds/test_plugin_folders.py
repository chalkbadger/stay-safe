import json
import os
import shutil
from unittest.mock import patch

from stay_safe.claude import cached_folder, read_plugin_hooks
from tests.see_the_hooks_a_plugin_adds.test_plugin_hooks import HOOKS, PLUGIN, PluginHookCase

FOLDER = os.O_DIRECTORY | os.O_NOFOLLOW


def recorder(calls, before=None, names=()):
    real = os.open
    pending = [before] if before else []

    def spy(path, flags, mode=0o777, *, dir_fd=None):
        if pending and (not names or os.path.basename(str(path)) in names):
            pending.pop()()
        calls.append((str(path), flags, dir_fd))
        return real(path, flags, mode, dir_fd=dir_fd)

    return spy


class PluginFolderTests(PluginHookCase):
    def test_a_regular_file_in_place_of_the_hooks_or_manifest_folder_gives_no_gap(self):
        for name, folder in (("hooks", "hooks"), ("manifest", ".claude-plugin")):
            with self.subTest(folder=folder):
                home, project, install = self.case(name)
                (install / folder).write_text("seed", encoding="utf-8")
                run, report, gaps = self.scan(home, project)
                self.assertEqual((run.returncode, gaps), (2, []))
                self.assertEqual([risk["entry"] for risk in report["risks"]], [])

    def test_an_empty_hooks_folder_and_a_linked_one_differ_only_in_the_gap(self):
        home, project, install = self.case("empty", hooks={"hooks": HOOKS})
        shutil.rmtree(install / "hooks")
        (install / "hooks").mkdir()
        self.assertEqual(self.scan(home, project)[2], [])
        shutil.rmtree(install / "hooks")
        outside = self.root / "outside"
        outside.mkdir()
        (install / "hooks").symlink_to(outside)
        self.assertEqual(len(self.scan(home, project)[2]), 1)

    def test_an_install_folder_that_is_gone_or_is_now_a_link_or_file_is_read_as_missing_or_unreadable(self):
        home, _, install = self.case("gone", hooks={"hooks": HOOKS})
        self.assertEqual(read_plugin_hooks(self.root / "missing", "plugin-1", PLUGIN), ([], []))
        moved = install.with_name("moved")
        install.rename(moved)
        install.symlink_to(moved)
        self.assertEqual(len(read_plugin_hooks(install, "plugin-1", PLUGIN)[1]), 2)
        install.unlink()
        install.write_text("seed", encoding="utf-8")
        self.assertEqual(len(read_plugin_hooks(install, "plugin-1", PLUGIN)[1]), 2)

    def test_a_named_pipe_in_place_of_the_hooks_or_manifest_folder_gives_one_gap(self):
        for name, folder in (("hooks", "hooks"), ("manifest", ".claude-plugin")):
            with self.subTest(folder=folder):
                home, project, install = self.case(name)
                os.mkfifo(install / folder)
                run, report, gaps = self.scan(home, project)
                self.assertEqual((run.returncode, len(gaps)), (2, 1))

    def test_a_link_to_a_regular_file_in_place_of_the_hooks_or_manifest_folder_gives_one_gap(self):
        for name, folder in (("hooks", "hooks"), ("manifest", ".claude-plugin")):
            with self.subTest(folder=folder):
                home, project, install = self.case(name)
                target = self.root / f"{name}-target"
                target.write_text("seed", encoding="utf-8")
                (install / folder).symlink_to(target)
                run, report, gaps = self.scan(home, project)
                self.assertEqual((run.returncode, len(gaps)), (2, 1))

    def test_an_install_path_that_leaves_or_is_the_cache_folder_is_not_opened(self):
        home, _, install = self.case("outside", hooks={"hooks": HOOKS})
        cache = home / ".claude" / "plugins" / "cache"
        beside = cache.parent / "beside"
        beside.mkdir()
        for label, path in (
            ("dot dot", f"{cache}/../beside"),
            ("the cache folder itself", str(cache)),
            ("a null byte", f"{install}/a\0b"),
        ):
            with self.subTest(path=label):
                self.assertIsNone(cached_folder(path, home / ".claude"))
        self.assertEqual(cached_folder(str(install), home / ".claude"), install)

    def test_every_folder_and_file_stay_closed_after_a_read(self):
        home, _, install = self.case("closed", hooks={"hooks": HOOKS}, manifest={})
        opened = []
        real = os.open

        def spy(path, flags, mode=0o777, *, dir_fd=None):
            descriptor = real(path, flags, mode, dir_fd=dir_fd)
            opened.append(descriptor)
            return descriptor

        with patch("os.open", spy):
            cached_folder(str(install), home / ".claude")
            read_plugin_hooks(install, "plugin-1", PLUGIN)
            for broken in ("hooks", ".claude-plugin"):
                shutil.rmtree(install / broken)
                (install / broken).write_text("seed", encoding="utf-8")
                read_plugin_hooks(install, "plugin-1", PLUGIN)
        self.assertGreaterEqual(len(opened), 10)
        for descriptor in opened:
            with self.assertRaises(OSError):
                os.fstat(descriptor)

    def test_each_plugin_file_is_opened_relative_to_its_folders_descriptor(self):
        home, _, install = self.case("relative", hooks={"hooks": HOOKS}, manifest={})
        calls = []
        with patch("os.open", recorder(calls)):
            entries, gaps = read_plugin_hooks(install, "plugin-1", PLUGIN)
        self.assertEqual((len(entries), gaps), (4, []))
        names = [(path, dir_fd is not None) for path, _, dir_fd in calls]
        self.assertEqual(names, [(str(install), False), ("hooks", True), ("hooks.json", True),
                                 (str(install), False), (".claude-plugin", True), ("plugin.json", True)])
        flags = {path: flag for path, flag, _ in calls}
        for path in (str(install), "hooks", ".claude-plugin"):
            self.assertEqual(flags[path] & FOLDER, FOLDER)
        for path in ("hooks.json", "plugin.json"):
            self.assertTrue(flags[path] & os.O_NOFOLLOW)

    def test_each_cache_folder_is_opened_relative_to_the_folder_above_it(self):
        home, _, install = self.case("cache")
        calls = []
        with patch("os.open", recorder(calls)):
            found = cached_folder(str(install), home / ".claude")
        self.assertEqual(found, install)
        self.assertEqual([(path, dir_fd is not None) for path, _, dir_fd in calls],
                         [(str(home / ".claude" / "plugins"), False), ("cache", True), ("seed-market", True),
                          ("convex", True), ("1.0.0", True)])
        self.assertTrue(all(flag & FOLDER == FOLDER for _, flag, _ in calls))

    def test_a_hooks_folder_swapped_for_a_link_during_the_scan_is_not_followed(self):
        for target in ("hooks", ".claude-plugin"):
            with self.subTest(folder=target):
                home, _, install = self.case(target, hooks={"hooks": HOOKS}, manifest={})
                outside = self.root / f"outside-{target}"
                outside.mkdir()
                decoy = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "seed-decoy-command"}]}]}}
                (outside / "hooks.json").write_text(json.dumps(decoy), encoding="utf-8")
                (outside / "plugin.json").write_text(json.dumps({"hooks": "./seed-decoy.json"}), encoding="utf-8")

                def swap():
                    shutil.rmtree(install / target)
                    (install / target).symlink_to(outside)

                names = ("hooks", "hooks.json") if target == "hooks" else (".claude-plugin", "plugin.json")
                with patch("os.open", recorder([], swap, names)):
                    entries, gaps = read_plugin_hooks(install, "plugin-1", PLUGIN)
                self.assertEqual(len(gaps), 1, gaps)
                self.assertIn("couldn't read the cached", gaps[0])
                self.assertNotIn("seed-decoy", json.dumps(entries) + "".join(gaps))
                self.assertEqual(len(entries), 0 if target == "hooks" else 4)
