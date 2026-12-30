import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from tests.support import chdir, hang_guard
from pathlib import Path
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import ConfigCase, closing_line, ROOT, finding_items, section


def other_risks(report):
    return [risk for risk in report["risks"]
            if risk["rule"] != "legacy_sandbox_credential_reads"
            and (risk["rule"], risk["entry"].partition(":")[2]) != ("workspace_write_without_prompts", "sandbox_mode")]


class WorkspaceSettingsTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.workspace = self.root.resolve() / "private-project-name"
        home = patch.dict(os.environ, {"HOME": str(self.root.resolve() / "user-home")})
        home.start()
        self.addCleanup(home.stop)
        self.workspace.mkdir()
        self.target = self.workspace / ".codex"
        self.target.mkdir()

    def settings(self, roots=None, *, mode='sandbox_mode="workspace-write"', name="config.toml", extra=""):
        lines = ['approval_policy="on-request"', 'approvals_reviewer="user"', 'shell_environment_policy={inherit="none"}', mode, extra]
        if roots is not None:
            lines += ["[sandbox_workspace_write]", "writable_roots=" + json.dumps(roots)]
        return self.config("\n".join(lines), name)

    def run_report(self, *paths, workspace=True, fmt="json", status=2):
        args = ["--agent", "codex", "--format", fmt]
        if workspace:
            args += ["--workspace", str(self.workspace)]
        for path in paths:
            args += ["--config", str(path)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                result = main(args)
            except SystemExit as error:
                result = error.code
        self.assertEqual((result, err.getvalue()), (status, closing_line(out.getvalue()) if status == 2 else ""))
        self.assertNotIn("private-project-name", out.getvalue())
        self.assertNotIn(str(self.root), out.getvalue())
        return json.loads(out.getvalue()) if fmt == "json" else out.getvalue()

    # Why: #35
    def test_direct_grant_warns_once_and_keeps_the_unchecked_effects_visible(self):
        path = self.settings([str(self.target), str(self.target)])
        report = self.run_report(path)
        self.assertEqual([(r["rule"], r["entry"]) for r in other_risks(report)],
                         [("writable_project_settings", "config-1:sandbox_workspace_write.writable_roots")])
        risk = other_risks(report)[0]
        self.assertIn("later trusted", risk["explanation"])
        self.assertEqual(len(report["inspection_gaps"]), 1)
        self.assertIn("other effects of extra folders", report["inspection_gaps"][0])
        markdown = self.run_report(path, fmt="markdown")
        finding, = [item for item in finding_items(markdown) if "Rule `writable_project_settings`" in item]
        self.assertIn("later trusted", finding)
        self.assertIn("writable_roots", finding)
        edit_prompt = finding.split("or ask Codex: ", 1)[1].splitlines()[0]
        self.assertIn("remove the selected project's `.codex` directory from `writable_roots`", edit_prompt)
        self.assertIn("other effects of extra writable folders", section(markdown, "Not checked"))

    # Why: #35
    def test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning(self):
        roots = [self.workspace, self.workspace.parent / "sibling", self.workspace / ".codex-backup",
                 self.target / "narrower"]
        direct = self.settings([str(path) for path in roots] + [str(self.target)])
        self.assertEqual(other_risks(self.run_report(direct))[0]["rule"], "writable_project_settings")
        report = self.run_report(self.settings([str(p) for p in roots]))
        self.assertEqual(other_risks(report), [])
        self.assertIn("writable_roots", " ".join(report["inspection_gaps"]))

    # Why: #35
    def test_equivalent_home_and_parent_spellings_identify_only_direct_grants(self):
        elsewhere = self.workspace / "route"
        elsewhere.symlink_to(self.root.resolve(), target_is_directory=True)
        home = self.workspace.parent
        for root, selected_home, expected in [
                ("~/private-project-name/.codex", home, True),
                ("~//private-project-name/.codex", home, True),
                ("~", self.target, True),
                (str(elsewhere / ".." / ".codex"), home, True),
                (str(self.workspace / "missing" / ".." / ".codex"), home, True),
                (str(self.target / ".."), home, False),
                ("~/private-project-name", home, False),
                ("~/private-project-name/.codex", self.workspace, False),
                ("~someone/private-project-name/.codex", home, False)]:
            with self.subTest(root=root, home=selected_home), patch.dict(os.environ, {
                    "HOME": str(selected_home), "CODEX_HOME": str(self.root.resolve() / "private-codex-home")}):
                path = self.settings(["relative-unknown", root])
                report = self.run_report(path)
                self.assertEqual([r["entry"] for r in other_risks(report)],
                                 ["config-1:sandbox_workspace_write.writable_roots"] if expected else [])

    # Why: #35
    def test_home_relative_root_with_unknown_home_keeps_independent_direct_grants(self):
        tilde = "~/private-project-name/.codex"
        direct = str(self.target)
        for home in (None, "", "private-relative-home", str(self.workspace.parent)):
            with patch.dict(os.environ, {"CODEX_HOME": str(self.root.resolve() / "private-codex-home")}):
                if home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = home
                known = home == str(self.workspace.parent)
                for roots in ([tilde], ["~"], [tilde, direct], [direct, tilde], [direct], ["~user"], ["relative"]):
                    with self.subTest(home=home, roots=roots):
                        report = self.run_report(self.settings(roots))
                        needs_home = tilde in roots or "~" in roots
                        named = [g for g in report["inspection_gaps"] if "HOME" in g and "absolute" in g]
                        self.assertEqual(len(named), int(needs_home and not known))
                        self.assertTrue(any("outside the workspace" in g for g in report["inspection_gaps"]))
                        self.assertNotIn("private-relative-home", json.dumps(report))
                        self.assertEqual([r["entry"] for r in other_risks(report)],
                                         ["config-1:sandbox_workspace_write.writable_roots"]
                                         if direct in roots or tilde in roots and known else [])
                if not known:
                    with self.subTest(home=home, fmt="markdown"):
                        markdown = self.run_report(self.settings([tilde, direct]), fmt="markdown")
                        gap = section(markdown, "Not checked")
                        self.assertIn("home-relative", gap)
                        self.assertIn("HOME", gap)
                        self.assertIn("absolute", gap)
                        self.assertNotIn("private-relative-home", markdown)

    # Why: #35
    def test_unusable_workspace_names_the_gap_even_with_a_differently_spelled_root(self):
        alias = self.root.resolve() / "private-alias"
        alias.symlink_to(self.workspace, target_is_directory=True)
        file = self.config("private-contents", name="private-file")
        path = self.settings([str(self.target)])
        for workspace in (alias, file):
            with self.subTest(workspace=workspace.name), patch.object(self, "workspace", workspace):
                report = self.run_report(path)
                self.assertEqual(other_risks(report), [])
                self.assertTrue(any(g.startswith("config-1: The project .codex comparison") for g in
                                    report["inspection_gaps"]), report["inspection_gaps"])
                self.assertEqual(self.run_report(self.settings([], name="empty.toml"), status=0)["inspection_gaps"], [])

    # Why: #35
    def test_repeated_workspace_is_rejected_without_disclosing_either_directory(self):
        out, err = io.StringIO(), io.StringIO()
        config = self.settings([str(self.target)])
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as rejected:
            main(["--config", str(config), "--workspace", "private-first", "--workspace", "private-second"])
        self.assertEqual(rejected.exception.code, 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("--workspace", err.getvalue())
        self.assertNotIn("private-", err.getvalue())

    # Why: #35
    def test_extra_folder_gap_explains_outside_access_and_withheld_paths(self):
        path = self.settings([str(self.target)])
        for supplied in (True, False):
            for fmt in ("markdown", "json"):
                with self.subTest(workspace=supplied, fmt=fmt):
                    report = self.run_report(path, workspace=supplied, fmt=fmt)
                    gap = " ".join(report["inspection_gaps"]) if fmt == "json" else section(report, "Not checked")
                    self.assertIn("outside", gap.lower())
                    self.assertRegex(gap.lower(), r"paths (?:were |are )?(?:withheld|left out)")
                    if fmt == "markdown":
                        self.assertIn("Docker socket", gap)

    # Why: #35
    def test_mode_and_roots_must_appear_in_the_same_selected_snapshot(self):
        eligible = self.settings()
        roots = self.settings([str(self.target)], mode="", name="roots.toml")
        report = self.run_report(eligible, roots)
        self.assertEqual(other_risks(report), [])
        self.assertIn("config-2: sandbox_mode is absent", " ".join(report["inspection_gaps"]))
        eligible = self.settings([str(self.target)], name="eligible.toml")
        self.assertEqual([r["entry"] for r in other_risks(self.run_report(roots, eligible))],
                         ["config-2:sandbox_workspace_write.writable_roots"])

    # Why: #35, #1297
    def test_inactive_empty_invalid_and_profile_cases(self):
        root = [str(self.target)]
        for mode, roots, gap in [('sandbox_mode="read-only"', root, None),
                                 ('sandbox_mode="workspace-write"', [], None),
                                 ('sandbox_mode="workspace-write"', None, None),
                                 ('sandbox_mode="read-only"', 7, "invalid"),
                                 ('default_permissions=":workspace"', root, "profile"),
                                 ('default_permissions="private-profile"', root, "profile"),
                                 ('sandbox_mode="workspace-write"\nprofile="private-profile"', root, "profile")]:
            with self.subTest(mode=mode, roots=roots):
                report = self.run_report(self.settings(roots, mode=mode), status=2 if gap else 0)
                expected = ([("profile_credential_reads", "config-1:default_permissions"),
                             ("workspace_write_without_prompts", "config-1:default_permissions")]
                            if mode == 'default_permissions=":workspace"' else [])
                self.assertEqual([(risk["rule"], risk["entry"]) for risk in other_risks(report)], expected)
                if gap:
                    self.assertIn(gap, " ".join(report["inspection_gaps"]).lower())

    # Why: #35
    def test_project_profile_keys_preserve_the_direct_grant_finding(self):
        target = str(self.target)
        project = self.target / "config.toml"
        for selector in ("", 'profile="work"'):
            for tables in ("", 'profiles.work={}'):
                with self.subTest(selector=selector, tables=tables):
                    self.settings([target], name=project, extra=selector + "\n" + tables)
                    report = self.run_report(project)
                    self.assertEqual([(r["rule"], r["entry"]) for r in other_risks(report)],
                                     [("writable_project_settings", "config-1:sandbox_workspace_write.writable_roots")])
                    self.assertTrue(any("other effects of extra folders" in gap for gap in report["inspection_gaps"]))
                    if selector:
                        self.assertTrue(any("ignores this setting in project configuration" in gap
                                            for gap in report["inspection_gaps"]))
        self.settings([str(self.workspace)], name=project, extra='profile="work"')
        self.assertEqual(other_risks(self.run_report(project)), [])

    # Why: #35
    def test_only_the_selected_workspace_config_ignores_its_legacy_selector(self):
        user = self.root.resolve() / "user-home" / ".codex"
        user.mkdir(parents=True)
        project = self.target / "config.toml"
        paths = [user / "config.toml", self.target / "other.toml", project]
        with patch.dict(os.environ, {"CODEX_HOME": str(user)}):
            self.settings([str(self.target)], name=project, extra='profile="work"')
            for path in paths[:2]:
                os.link(project, path)
            report = self.run_report(*paths)
            self.assertEqual([r["entry"] for r in other_risks(report)], ["config-3:sandbox_workspace_write.writable_roots"])
            self.assertTrue(any(g.startswith("config-1:") and "rejects a top-level profile selector" in g
                                for g in report["inspection_gaps"]))
        with patch.dict(os.environ, {"CODEX_HOME": str(self.target)}):
            self.assertEqual(other_risks(self.run_report(project)), [])

    # Why: #35
    def test_missing_project_settings_directory_preserves_the_user_selector_gaps(self):
        user = self.root.resolve() / "user-home" / ".codex"
        user.mkdir(parents=True)
        selected = self.settings([str(self.target)], name=user / "config.toml", extra='profile="work"')
        with patch.dict(os.environ, {"CODEX_HOME": str(user)}):
            reference = self.run_report(selected)
            self.target.rmdir()
            report = self.run_report(selected)
        self.assertEqual(other_risks(report), [])
        self.assertEqual(report["inspection_gaps"], reference["inspection_gaps"])

    # Why: #35
    def test_unavailable_project_config_identity_names_the_unchecked_grant(self):
        selected = self.settings([str(self.target)], name=self.target / "config.toml", extra='profile="work"')
        original_lstat = Path.lstat

        def lstat(path):
            if path == selected:
                raise PermissionError("private identity error")
            return original_lstat(path)

        with patch.object(Path, "lstat", lstat):
            report = self.run_report(selected)
            self.assertEqual(other_risks(report), [])
            self.assertTrue(any("could not tell whether the selected file is the project's settings file" in gap
                                for gap in report["inspection_gaps"]))
            markdown = self.run_report(selected, fmt="markdown")
            self.assertIn("could not check the direct grant", markdown)
            self.assertNotIn("check covers a direct grant", markdown)
            self.assertNotIn("private identity error", markdown)

    # Why: #35
    def test_missing_workspace_and_unresolved_aliases_name_the_boundary(self):
        path = self.settings([str(self.target)])
        for fmt in ["json", "markdown"]:
            with chdir(self.workspace):
                report = self.run_report(path, workspace=False, fmt=fmt)
            if fmt == "json":
                self.assertEqual(other_risks(report), [])
            gap = " ".join(report["inspection_gaps"]) if fmt == "json" else section(report, "Not checked")
            self.assertIn("--workspace", gap)
        err = io.StringIO()
        with chdir(self.workspace), redirect_stderr(err), redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as invalid:
                main(["--workspace", "", "--config", str(path)])
        self.assertEqual(invalid.exception.code, 1)
        self.assertIn("--workspace needs a directory", err.getvalue())
        alias = self.workspace / "private-alias"
        alias.symlink_to(self.target, target_is_directory=True)
        ordinary = self.run_report(self.settings([str(self.workspace)]))
        for candidate in [str(alias), "../private-project-name/.codex"]:
            report = self.run_report(self.settings([candidate]))
            self.assertEqual(other_risks(report), [])
            self.assertEqual(report["inspection_gaps"], ordinary["inspection_gaps"])

    # Why: #35
    def test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path(self):
        workspace_link = self.root.resolve() / "private-workspace-alias"
        workspace_link.symlink_to(self.workspace, target_is_directory=True)
        linked_target_workspace = self.root.resolve() / "private-project-symlink"
        linked_target_workspace.mkdir()
        (linked_target_workspace / ".codex").symlink_to(self.target, target_is_directory=True)
        expected = ("config-1: The project .codex comparison depends on an unresolved path, symlink or directory "
                    "that could not be checked.")
        for workspace in (linked_target_workspace, workspace_link):
            with self.subTest(workspace=workspace.name), patch.object(self, "workspace", workspace):
                path = self.settings([str(workspace / ".codex")])
                report = self.run_report(path)
                self.assertIn(expected, report["inspection_gaps"])
                self.assertEqual(other_risks(report), [])

    # Why: #35
    def test_settings_folder_message_names_the_list_entry_and_its_edit(self):
        build = str(self.workspace / "private-build-output")
        home = str(self.target)
        with patch.dict(os.environ, {"CODEX_HOME": home}):
            for position, roots in [(2, [build, home]), (1, [home, build])]:
                with self.subTest(position=position):
                    report = self.run_report(self.settings(roots), fmt="markdown")
                    self.assertIn(f"**Entry {position} in `writable_roots` lists your Codex settings folder "
                                  "as writable.**", report)
                    self.assertIn("settings and saved approvals that affect future sessions", report)
                    self.assertIn(f"remove entry {position} under `[sandbox_workspace_write]`", report)
                    self.assertIn("rerun stay-safe", report)
                    self.assertIn("whether commands in your current session can write there", report)
                    self.assertNotIn("private-build-output", report)
        separate_home = self.workspace / "private-separate-home"
        separate_home.mkdir()
        with patch.dict(os.environ, {"CODEX_HOME": str(separate_home)}):
            project = self.run_report(self.settings([build, home]), fmt="markdown")
        self.assertIn("Your config lists the project's `.codex` directory as writable.", project)
        self.assertNotIn("your Codex settings folder", project)

    # Why: #35
    def test_repeated_settings_folder_lists_every_matching_position_together(self):
        home = str(self.target)
        build = str(self.workspace / "private-build-output")
        same = str(self.workspace / "unused" / ".." / ".codex")
        with patch.dict(os.environ, {"CODEX_HOME": home}):
            report = self.run_report(self.settings([home, build, same]), fmt="markdown")
        self.assertIn("**Entries 1, 3 in `writable_roots` list your Codex settings folder as writable.**", report)
        self.assertIn("remove entries 1, 3 under `[sandbox_workspace_write]`", report)

    # Why: #35
    def test_removing_only_the_settings_folder_leaves_the_other_folder_unchecked(self):
        build = str(self.workspace / "private-build-output")
        home = str(self.target)
        with patch.dict(os.environ, {"CODEX_HOME": home}):
            before = self.run_report(self.settings([build, home]), fmt="markdown")
            after = self.run_report(self.settings([build]), fmt="markdown")
        self.assertIn("lists your Codex settings folder as writable", before)
        self.assertNotIn("your Codex settings folder", after)
        self.assertIn("Not checked: other effects of extra writable folders", section(after, "Not checked"))
        self.assertNotIn("private-build-output", after)

    # Why: #35
    def test_user_codex_home_is_outside_the_project_settings_check(self):
        path = self.settings([str(self.target)])
        with patch.dict(os.environ, {"CODEX_HOME": str(self.target)}):
            report = self.run_report(path)
        self.assertEqual(other_risks(report), [])
        self.assertIn("Codex home", " ".join(report["inspection_gaps"]))
        alias = self.root / "private-home-alias"
        alias.symlink_to(self.target, target_is_directory=True)
        with patch.dict(os.environ, {"CODEX_HOME": str(alias)}):
            report = self.run_report(path)
        self.assertEqual(other_risks(report), [])
        self.assertIn("Codex home", " ".join(report["inspection_gaps"]))

    def test_invalid_codex_home_keeps_the_default_home_out_of_project_findings(self):
        path = self.settings([str(self.target)])
        with patch.dict(os.environ, {"HOME": str(self.workspace), "CODEX_HOME": os.fsdecode(b"invalid-\xff")}):
            report = self.run_report(path)
        self.assertEqual(other_risks(report), [])
        self.assertIn("is the user Codex home", " ".join(report["inspection_gaps"]))

    # Why: #35
    def test_different_home_spellings_use_directory_identity(self):
        candidate = self.workspace / ".CODEX"
        candidate.mkdir(exist_ok=True)
        path = self.settings([str(self.target)])
        with patch.dict(os.environ, {"CODEX_HOME": str(candidate)}):
            report = self.run_report(path)
        if candidate.samefile(self.target):
            self.assertEqual(other_risks(report), [])
            self.assertIn("user Codex home", " ".join(report["inspection_gaps"]))
        else:
            self.assertEqual([r["rule"] for r in other_risks(report)], ["writable_project_settings"])
        distinct = self.workspace / "other-home"
        distinct.mkdir()
        with patch.dict(os.environ, {"CODEX_HOME": str(distinct)}):
            self.assertEqual([r["rule"] for r in other_risks(self.run_report(path))], ["writable_project_settings"])
            alternate = self.run_report(self.settings([str(candidate)]))
            self.assertEqual(other_risks(alternate), [])

    # Why: #35
    def test_missing_settings_directory_preserves_the_existing_parent_identity(self):
        self.target.rmdir()
        path = self.settings([str(self.target)])
        other_spelling = self.workspace.with_name(self.workspace.name.upper())
        other_spelling.mkdir(exist_ok=True)
        distinct = self.root.resolve() / "other-home"
        distinct.mkdir()
        for home in (other_spelling, distinct):
            with self.subTest(home=home.name), patch.dict(os.environ, {"HOME": str(home), "CODEX_HOME": ""}):
                report = self.run_report(path)
                if home.samefile(self.workspace):
                    self.assertEqual(other_risks(report), [])
                    self.assertIn("user Codex home", " ".join(report["inspection_gaps"]))
                else:
                    self.assertEqual([r["rule"] for r in other_risks(report)], ["writable_project_settings"])
        with patch.dict(os.environ, {"CODEX_HOME": str(self.workspace / ".CODEX")}):
            report = self.run_report(path)
        self.assertEqual(other_risks(report), [])
        self.assertIn("could not be distinguished", " ".join(report["inspection_gaps"]))
        with patch.dict(os.environ, {"CODEX_HOME": str(self.workspace / "separate-missing-home")}):
            self.assertEqual([r["rule"] for r in other_risks(self.run_report(path))], ["writable_project_settings"])
        selected = self.workspace / "caf\u00e9"
        possible_home = self.workspace / "cafe\u0301" / ".codex"
        path = self.settings([str(selected / ".codex")])
        with patch.object(self, "workspace", selected), patch.dict(os.environ, {"CODEX_HOME": str(possible_home)}):
            report = self.run_report(path)
        self.assertEqual(other_risks(report), [])
        self.assertIn("could not be distinguished", " ".join(report["inspection_gaps"]))

    # Why: #35, #1576
    def test_workspace_comparison_allows_only_project_config_in_discovery(self):
        home = self.root.resolve() / "private-codex-home"
        home.mkdir()
        neutral = self.root / "neutral"
        neutral.mkdir()
        checkout = self.workspace
        child = checkout / "child"
        child.mkdir()
        self.settings([str(child / ".codex")]).rename(home / "config.toml")
        for folder in (child, checkout, checkout.parent):
            (folder / ".codex").mkdir(exist_ok=True)
            for name in ["config.toml", "auth.json", "AGENTS.md"]:
                (folder / ".codex" / name).write_text("private-project-contents", encoding="utf-8")
        script = """
import sys
from pathlib import Path
from stay_safe.cli import main

workspace = Path(sys.argv[1])
selected = sys.argv[2:]
checkout = workspace.parent
allowed = set()
if not selected:
    for folder in ([workspace, checkout] if (checkout / ".git").exists() else [workspace]):
        allowed.update([folder / ".codex", folder / ".codex/config.toml"])
def guard(event, args):
    if event in ("open", "os.listdir", "os.scandir") and isinstance(args[0], str):
        path = Path(args[0])
        if event == "open" and path in allowed:
            return
        if path == checkout or checkout in path.parents or path == checkout.parent / ".codex" or checkout.parent / ".codex" in path.parents:
            raise RuntimeError("opened project contents")
        if not path.is_absolute() and not (allowed and event == "open" and path == Path("config.toml")):
            raise RuntimeError("opened project contents")
sys.addaudithook(guard)
raise SystemExit(main(["--agent", "codex", "--workspace", str(workspace), "--format", "json", *selected]))
"""
        for git in (False, True):
            if git:
                (checkout / ".git").mkdir()
            for selected in ([], ["--config", str(home / "config.toml")]):
                run = subprocess.run([sys.executable, "-B", "-c", script, str(child), *selected],
                                     cwd=neutral, env={**os.environ, "PYTHONPATH": str(ROOT), "CODEX_HOME": str(home)},
                                     capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertNotIn("private-", run.stdout)
                report = json.loads(run.stdout)
                self.assertEqual([r["rule"] for r in other_risks(report)], ["writable_project_settings"])
                self.assertEqual(any(g.startswith(".codex/config.toml:") for g in report["inspection_gaps"]), not selected)
                self.assertEqual(any(g.startswith("../.codex/config.toml:") for g in report["inspection_gaps"]), git and not selected)
