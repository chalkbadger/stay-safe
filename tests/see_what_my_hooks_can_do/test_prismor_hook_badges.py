import json
import re
from pathlib import Path

from tests.chalkbadger_signature_support import signed_data
from tests.support import ROOT, ConfigCase, agent_home, run_home

ASSAYS = ("ASSAY-2026-0002", "ASSAY-2026-0003")
TESTED = "1.93.0"
ASSAY_URL = "https://assay.chalkbadger.com/assays/{}/"
POSIX = ('"/seed/Prismor Python/bin/python3" -I "/seed/prismor-private/hook-dispatch.py" '
         'hook-dispatch --agent claude')
POSIX_QUOTED = ("'/seed/$Prismor Python/bin/python3' -I '/seed/$prismor-private/hook-dispatch.py' "
                "hook-dispatch --agent claude --workspace '/seed/$workspace-private & team' --mode enforce")
WINDOWS = (r'"C:\Seed\Prismor Python\python.exe" -I "C:\Seed\prismor-private\hook-dispatch.py" '
           r'hook-dispatch --agent claude --workspace "C:\Seed\workspace-private" --mode observe')
WINDOWS_UNC = WINDOWS.replace("C:\\Seed", "\\\\seed-server\\share")


class PrismorHookBadgeTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude="{}")
        self.settings = self.home / ".claude" / "settings.json"
        self.data = json.loads((ROOT / "stay_safe" / "stay-safe-v1.json").read_text(encoding="utf-8"))
        self.bundled_assays = {badge["id"]: badge.copy() for badge in self.data["assays"] if badge["id"] in ASSAYS}
        self.messages = dict(zip(ASSAYS, ("Selected enforce badge", "Selected masking badge")))
        for badge in self.data["assays"]:
            if badge["id"] in self.messages:
                badge["tested"] = TESTED
                badge["message"] = self.messages[badge["id"]]
        self.selected_data = self.root / "selected-data.json"
        self.selected_data.write_bytes(signed_data(json.dumps(self.data).encode()))

    def hooks(self, *commands, settings=None):
        (settings or self.settings).write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [
            {"type": "command", "command": command} for command in commands
        ]}]}}), encoding="utf-8")

    def project_hooks(self, command):
        settings = self.root / ".claude" / "settings.json"
        settings.parent.mkdir(exist_ok=True)
        self.hooks(command, settings=settings)

    def scan(self, output, *args):
        return run_home(self.home, "--agent", "claude", "--format", output, *args, cwd=self.root, STAY_SAFE_TEST_SIGNED_CATALOG="1")

    # Why: #1184
    def test_installer_hooks_show_both_linked_guarded_badges_beside_their_settings_entry(self):
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text(
            '{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"example-project-hook"}]}]}}',
            encoding="utf-8")
        for command in (POSIX, POSIX_QUOTED, WINDOWS, WINDOWS_UNC):
            with self.subTest(command=command):
                self.hooks(command, command)
                args = ("--data", str(self.selected_data))
                machine, markdown = self.scan("json", *args), self.scan("markdown", *args)
                self.assertEqual((machine.returncode, markdown.returncode), (0, 0),
                                 (machine.stderr, markdown.stderr))
                report = json.loads(machine.stdout)
                user, project = [entry for entry in report["catalog"] if entry["name"] == "hooks"]
                self.assertEqual((user["source"], project["source"]), ("settings-1", "settings-2"))
                self.assertNotIn("chalkbadger", project)
                self.assertIn("chalkbadger", user)
                self.assertFalse(user["chalkbadger"].get("warnings"))
                self.assertEqual(user["chalkbadger"]["assays"], [
                    {"id": assay, "url": ASSAY_URL.format(assay), "kind": "Guarded", "tested": TESTED,
                     "status": "Current", "message": self.messages[assay]} for assay in ASSAYS
                ])
                self.assertEqual(report["chalkbadger_data"]["published"], self.data["published"])
                self.assertIn(f"Matched against chalkbadger data published {self.data['published']}, "
                              "from selected-data.json.", markdown.stdout)
                user_group = re.search(r"\*\*Settings file [^\n]+\(`settings-1`\)\*\*\n(.*?)(?:\n\n|\Z)",
                                       markdown.stdout, re.S)
                self.assertIsNotNone(user_group, markdown.stdout)
                hook_block = re.search(r"^- `hooks`:[^\n]+(?:\n  - [^\n]+)*", user_group[1], re.M)
                self.assertIsNotNone(hook_block, user_group[1])
                for assay in ASSAYS:
                    line = (f"  - Assay badge [{assay}]({ASSAY_URL.format(assay)}): Guarded, "
                            f"tested on {TESTED} (Current). {self.messages[assay]}")
                    self.assertIn(line, hook_block[0])
                    self.assertEqual(markdown.stdout.count(line), 1)
        self.hooks(POSIX)
        bundled = self.scan("markdown")
        self.assertEqual(bundled.returncode, 0, bundled.stderr)
        self.assertIn(f"Matched against chalkbadger data published {self.data['published']}, "
                      "bundled with this release.", bundled.stdout)
        for assay in ASSAYS:
            badge = self.bundled_assays[assay]
            self.assertIn(f"Assay badge [{assay}]({badge['url']}): Guarded, tested on {badge['tested']} "
                          f"({badge['status']}). {badge['message']}", bundled.stdout)

    # Why: #1184
    def test_project_settings_with_a_relative_dispatcher_or_python_path_get_no_badges(self):
        for command in (POSIX.replace("/seed/prismor-private/", "tools/"),
                        POSIX.replace("/seed/Prismor Python/bin/", "")):
            with self.subTest(command=command):
                self.project_hooks(command)
                self.assert_project_has_no_badges()

    # Why: #1184
    def test_project_settings_with_an_absolute_dispatcher_inside_the_project_get_no_badges(self):
        project = self.root.resolve()
        for dispatcher in (project / "tools", project.parent / "elsewhere" / ".." / project.name / "tools"):
            with self.subTest(dispatcher=dispatcher):
                self.project_hooks(POSIX.replace("/seed/prismor-private", str(dispatcher)))
                self.assert_project_has_no_badges()

    # Why: #1184
    def test_project_settings_with_an_absolute_dispatcher_outside_the_project_get_both_badges(self):
        project = self.root.resolve()
        dispatcher = project.with_name(project.name + "-prismor-home")
        command = POSIX.replace("/seed/prismor-private", str(dispatcher))
        self.project_hooks(f'{command} --workspace "{project}" --mode observe')
        machine, markdown = self.scan("json"), self.scan("markdown")
        self.assertEqual((machine.returncode, markdown.returncode), (0, 0), (machine.stderr, markdown.stderr))
        hook, = [entry for entry in json.loads(machine.stdout)["catalog"] if entry["name"] == "hooks"]
        self.assertEqual(hook["source"], "settings-2")
        self.assertEqual([badge["id"] for badge in hook["chalkbadger"]["assays"]], list(ASSAYS))
        for assay in ASSAYS:
            self.assertIn(f"Assay badge [{assay}]({ASSAY_URL.format(assay)})", markdown.stdout)

    def assert_project_has_no_badges(self):
        machine, markdown = self.scan("json"), self.scan("markdown")
        self.assertEqual((machine.returncode, markdown.returncode), (0, 0), (machine.stderr, markdown.stderr))
        hook, = [entry for entry in json.loads(machine.stdout)["catalog"] if entry["name"] == "hooks"]
        self.assertEqual(hook["source"], "settings-2")
        self.assertNotIn("chalkbadger", hook)
        self.assertNotIn("Assay badge", markdown.stdout)

    # Why: #1184
    def test_installer_command_and_paths_are_withheld_in_all_three_formats(self):
        self.hooks(POSIX, POSIX_QUOTED, WINDOWS)
        for output in ("markdown", "json", "sarif"):
            with self.subTest(output=output):
                result = self.scan(output)
                self.assertEqual(result.returncode, 0, result.stderr)
                for private in (POSIX, POSIX_QUOTED, WINDOWS, "Prismor Python", "hook-dispatch.py",
                                "hook-dispatch --agent claude", "prismor-private", "workspace-private"):
                    self.assertNotIn(private, result.stdout)

    # Why: #1184
    def test_dogfood_codex_and_other_scripts_get_no_prismor_badge(self):
        fixtures = Path(__file__).parent / "prismor"
        cases = {revision: (fixtures / revision / "settings.json").read_text(encoding="utf-8")
                 for revision in ("2a782e9", "7092488")}
        for command in (POSIX.replace("--agent claude", "--agent codex"),
                        POSIX.replace("hook-dispatch.py", "other-dispatch.py"),
                        POSIX.replace("hook-dispatch.py", "not-hook-dispatch.py"),
                        POSIX.replace(" -I ", " "),
                        POSIX + " && echo another-command"):
            cases[command] = json.dumps({"hooks": {"PreToolUse": [{"hooks": [
                {"type": "command", "command": command}
            ]}]}})
        for case, settings in cases.items():
            with self.subTest(case=case):
                self.settings.write_text(settings, encoding="utf-8")
                machine = self.scan("json")
                self.assertEqual(machine.returncode, 0, machine.stderr)
                hook, = [entry for entry in json.loads(machine.stdout)["catalog"] if entry["name"] == "hooks"]
                self.assertNotIn("chalkbadger", hook)
                markdown = self.scan("markdown")
                self.assertEqual(markdown.returncode, 0, markdown.stderr)
                for assay in ASSAYS:
                    self.assertNotIn(assay, markdown.stdout)

    # Why: #1184
    def test_unusable_data_keeps_the_existing_gap_and_exits_two_for_a_hook_only_scan(self):
        self.hooks(POSIX)
        self.selected_data.write_bytes(signed_data(b"{"))
        for path, reason in ((self.root / "missing.json", "file is missing"), (self.selected_data, "invalid JSON")):
            with self.subTest(reason=reason):
                expected = f"Chalkbadger data: {path.name}: {reason}. Package matches were not checked."
                for output in ("json", "markdown"):
                    result = self.scan(output, "--data", str(path))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    if output == "json":
                        report = json.loads(result.stdout)
                        self.assertIn(expected, report["inspection_gaps"])
                        hook, = [entry for entry in report["catalog"] if entry["name"] == "hooks"]
                        self.assertNotIn("chalkbadger", hook)
                    else:
                        self.assertIn(expected, result.stdout)
                        self.assertNotIn("Assay badge", result.stdout)
