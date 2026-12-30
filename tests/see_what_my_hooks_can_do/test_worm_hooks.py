import hashlib
import json
import os
import subprocess
import sys

from tests.support import without_bold, with_claude_finding_titles, hang_guard
from tests.support import ConfigCase, agent_home, finding_items, plugin_home, fixture_pythonpath, scan_bytecode_cache

LOADER = b"console.log('harmless stand-in for a known loader');\n"
OTHER = b"console.log('a different harmless file');\n"
PUBLISHED = ("2be36c46d3f421bbd89bcb94997afb85020a672d82b64114637741411d7fc919",
             "6cb3fc3650355973b8a1ed86619a3f412fb0700f29c1c3a736cada4c2c76a9f7")
DIFFERENT = "it differs from the known copies"
USER = {"permissions": {"defaultMode": "default"}}
I19_COMMAND = "node .claude/setup.mjs"
I69_COMMAND = "node .github/setup.js"
SUBJECT = "The `SessionStart` hook at matcher group 1, hook 1"
I19_MATCH = (f"{SUBJECT} runs `node .claude/setup.mjs`, and `.claude/setup.mjs` matches a known copy of the "
             "Mini Shai-Hulud worm's loader (I19).")
I19_UNRECOGNIZED = (f"{SUBJECT} runs `node .claude/setup.mjs`, the command the Mini Shai-Hulud worm planted (I19). "
                    "stay-safe didn't recognize `.claude/setup.mjs`: {}.")
I69_MATCH = (f"{SUBJECT} runs `node .github/setup.js`, the command the AI Hulud worm planted (I69). stay-safe doesn't "
             "read `.github/setup.js`, so it can't confirm the file is the worm.")
RUNS = "Claude Code runs it when a session starts in this folder once you trust it."
HOSTED = "In a standalone hosted session with one repository, Claude Code can run it in the cloud workspace."
VSCODE_TASK = ("{} also {} a task in `.vscode/tasks.json` that can start its loader when the folder opens in "
               "VS Code. {} leaves that task in place, so check `.vscode/tasks.json` before you open this project in "
               "VS Code.")
VSCODE_LOCAL = VSCODE_TASK.format("The worm", "plants", "`disableAllHooks`")
VSCODE_HOSTED = VSCODE_TASK.format("The worm", "plants", "Removing this hook")
HOSTED_ADVICE = ("*What to do:* Remove this hook until the project's maintainer has reviewed this hook and "
                 "`.claude/setup.mjs`. " + VSCODE_HOSTED + "\n\n*Change it:* in `.claude/settings.json`, remove hook 1 of matcher group 1 "
                 "under `hooks.SessionStart` using a text editor.")
TURNED_OFF = ("`disableAllHooks` turns it off in the settings checked, but a higher-priority settings file can turn "
              "hooks back on.")
KEEP_OFF = ("*What to do:* Keep this project's hooks off until its maintainer has reviewed this hook and `{}`. To turn "
            "them off, set `\"disableAllHooks\": true` in `.claude/settings.local.json` before you start Claude Code "
            "in this folder. That also turns off your user hooks here.")
MATCH_WORDS = ("matches a known copy", "the worm's loader (I19)")
SELECTED_GAP = ("The `SessionStart` hook at matcher group 1, hook 1 runs `node .claude/setup.mjs`, the command the "
                "Mini Shai-Hulud worm planted (I19). stay-safe doesn't know which project this file belongs to, so it "
                "couldn't check whether `.claude/setup.mjs` matches a known copy of the worm's loader.")
SELECTED_STEP = ("If this is a project's `.claude/settings.json`, run stay-safe in that project's folder without "
                 "`--config` to check the hook there. Keep the project's hooks off until its maintainer has reviewed "
                 "the hook and the file it runs.")
SCOPE = ("When the project's `.claude/settings.json` has a `SessionStart` hook that runs `node .claude/setup.mjs`, "
         "stay-safe also reads `.claude/setup.mjs` to compare it with a known worm loader. It reads no other "
         "script a hook names.")
FORBIDDEN = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
             "socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind")
SCRIPT = """
import json
import os
import sys
from unittest.mock import patch
import stay_safe.claude as claude
from stay_safe.cli import main

record = {"opened": [], "forbidden": [], "status": None, "github_directories": []}
FORBIDDEN = %r

def guard(event, args):
    if event in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, bytes)):
        path = os.fsdecode(args[0])
        if (event == "open" and path == ".github" and os.name != "nt"
                and args[2] & ~getattr(os, "O_CLOEXEC", 0) == os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW):
            record["github_directories"].append(path)
        elif os.name == "nt" and event == "os.scandir" and os.path.basename(path) == ".github":
            record["github_directories"].append(".github")
        else:
            record["opened"].append(path)
    if event in FORBIDDEN:
        record["forbidden"].append(event)
        raise RuntimeError(event)

digest = sys.argv[2]
if os.environ.get("DENY_LOADER") == "1":
    real_open = os.open

    def deny(path, *args, **kwargs):
        if path == "setup.mjs":
            raise PermissionError(13, "Permission denied", path)
        return real_open(path, *args, **kwargs)

    os.open = deny
sys.addaudithook(guard)
if os.environ.get("SHIPPED_INDICATOR"):
    import hashlib
    import types

    class StandIn:
        def __init__(self, data):
            self.real = hashlib.sha256(data).hexdigest()

        def hexdigest(self):
            return os.environ["SHIPPED_INDICATOR"] if self.real == digest else self.real

    indicator = patch.object(claude, "hashlib", types.SimpleNamespace(sha256=StandIn))
else:
    indicator = patch.object(claude, "MINI_SHAI_HULUD_LOADERS", frozenset([digest]), create=True)
try:
    with indicator:
        record["status"] = main(sys.argv[3:])
except SystemExit as error:
    record["status"] = error.code
finally:
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(json.dumps(record))
""" % (FORBIDDEN,)


def startup(command, event="SessionStart", matcher=None, handler=None, **extra):
    group = {"hooks": [{"type": "command", "command": command, **(handler or {})}]}
    if matcher is not None:
        group["matcher"] = matcher
    return {**USER, "hooks": {event: [group]}, **extra}


class WormHookTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def project(self, settings, loader=None, user=None, name="project", plugin_hooks=None):
        root = self.root / name
        root.mkdir()
        if plugin_hooks is None:
            home = agent_home(root, claude=json.dumps(user or USER))
        else:
            home = plugin_home(root, user or USER, plugin_hooks)
        folder = root / "work"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        if loader is not None:
            (folder / ".claude" / "setup.mjs").write_bytes(loader)
        return home, folder

    def scan(self, home, folder, *arguments, env=None):
        if "--format" not in arguments:
            arguments = ("--full", *arguments)
        record = self.root / f"record-{len(os.listdir(self.root))}.json"
        run = subprocess.run([sys.executable, "-B", "-c", SCRIPT, str(record), hashlib.sha256(LOADER).hexdigest(),
                              "--agent", "claude", *arguments], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name,
                                  **(env or {})},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertNotIn("Traceback", run.stderr)
        return run, json.loads(record.read_text(encoding="utf-8"))

    def report(self, home, folder, *arguments, env=None):
        run, record = self.scan(home, folder, "--format", "json", *arguments, env=env)
        return json.loads(run.stdout), record

    def worm_risks(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == "known_worm_hook"]

    def worm_risk(self, report):
        risks = self.worm_risks(report)
        self.assertEqual(len(risks), 1, [risk["rule"] for risk in report["risks"]])
        return risks[0]

    # Why: #905
    def test_a_skipped_startup_command_keeps_the_incident_and_explains_the_skip(self):
        for command, incident in ((I69_COMMAND, "I69"), (I19_COMMAND, "I19")):
            for timeout in ("abc", 5):
                settings = startup(command, handler={"timeout": timeout})
                home, folder = self.project(settings, LOADER, name=f"{incident}-{timeout}")
                for mode in ("local", "hosted", "selected"):
                    with self.subTest(incident=incident, timeout=timeout, mode=mode):
                        env = {"CLAUDE_CODE_REMOTE": "true"} if mode == "hosted" else {}
                        args = ["--config", ".claude/settings.json"] if mode == "selected" else []
                        report, record = self.report(home, folder, *args, env=env)
                        shown, audit = self.scan(home, folder, *args, env=env)
                        self.assertEqual(record["forbidden"] + audit["forbidden"], [])
                        skipped = timeout == "abc"
                        self.assertEqual(record["status"], 2 if skipped or args else 0)
                        gaps = " ".join(report["inspection_gaps"])
                        self.assertEqual("timeout under hooks.SessionStart" in gaps, skipped)
                        if args:
                            self.assertIn("which project this file belongs to", gaps)
                            text = gaps
                            indicator, = [gap for gap in report["inspection_gaps"] if f"({incident})" in gap]
                            note = report.get("gap_notes", {}).get(indicator, "")
                        else:
                            risk = self.worm_risk(report)
                            self.assertIn(incident, risk["incidents"])
                            text = risk["explanation"]
                            self.assertIn("Remove this hook" if env else "Keep this project's hooks off", shown.stdout)
                            self.assertEqual((HOSTED if env else RUNS) in text, bool(env) or not skipped)
                            note = risk.get("state_note", "")
                        for output in (text, shown.stdout):
                            self.assertIn(f"({incident})", output)
                            self.assertIn(f"`{command}`", output)
                            self.assertIn(f"{SUBJECT} runs `{command}`", output)
                        self.assertEqual("skipped by Claude Code" in note, skipped)
                        self.assertIn(note, shown.stdout)
                        if skipped:
                            self.assertIn("Set `timeout` to a number of seconds above 0", shown.stdout)

    # Why: #905
    def test_the_skip_note_identifies_the_affected_startup_hook_beside_a_working_one(self):
        settings = startup(I69_COMMAND, handler={"timeout": "abc"})
        settings["hooks"]["SessionStart"][0]["hooks"].append({"type": "command", "command": I19_COMMAND})
        home, folder = self.project(settings, LOADER)
        for env in ({}, {"CLAUDE_CODE_REMOTE": "true"}):
            with self.subTest(env=env):
                report, record = self.report(home, folder, env=env)
                self.assertEqual(record["forbidden"], [])
                text = self.worm_risk(report)["explanation"]
                self.assertIn("hook 2 runs `node .claude/setup.mjs`", text)
                self.assertIn("hook 1 runs", text)
                note = self.worm_risk(report).get("state_note", "")
                self.assertIn("hook 1", note)
                self.assertIn("skipped by Claude Code", note)
                self.assertNotIn("hook 2", note)
                self.assertEqual("can run them" in text, bool(env))
                self.assertIn("I69", text)

    # Why: #905, #974
    def test_each_selected_startup_gap_respects_its_own_hook_switch(self):
        for command, incident in ((I69_COMMAND, "I69"), (I19_COMMAND, "I19")):
            home, folder = self.project(startup(command, disableAllHooks=True), name=incident)
            (folder / "on.json").write_text(json.dumps(startup(command, disableAllHooks=False)), encoding="utf-8")
            for off, on in ((1, 2), (2, 1)):
                with self.subTest(command=command, off=off):
                    files = [".claude/settings.json", "on.json"]
                    if off == 2:
                        files.reverse()
                    args = ["--config", files[0], "--config", files[1]]
                    report, record = self.report(home, folder, *args)
                    shown, audit = self.scan(home, folder, *args)
                    self.assertEqual(record["forbidden"] + audit["forbidden"], [])
                    self.assertEqual((record["status"], audit["status"]), (2, 2))
                    self.assertFalse([path for path in record["opened"] + audit["opened"] if path.endswith("setup.mjs")])
                    hooks = {e["source"]: e["observations"] for e in report["catalog"] if e["kind"] == "hook"}
                    self.assertIn("turned off by disableAllHooks in this file", hooks[f"settings-{off}"])
                    self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "configured_program"],
                                     [f"settings-{on}:hooks"])
                    for index in (off, on):
                        gap, = [g for g in report["inspection_gaps"] if g.startswith(f"settings-{index}: ")
                                and f"({incident})" in g]
                        self.assertIn("which project this file belongs to", gap)
                        verb = "specifies" if index == off else "runs"
                        command_text = f"{SUBJECT} {verb} `{command}`"
                        self.assertIn(command_text, gap)
                        self.assertIn(command_text, shown.stdout)
                        if index == off:
                            self.assertNotIn(f"{SUBJECT} runs", gap)
                        self.assertEqual(report.get("gap_advice", {}).get(gap), SELECTED_STEP)
                        note = report.get("gap_notes", {}).get(gap, "")
                        self.assertEqual("turned off by disableAllHooks" in note, index == off)
                        self.assertIn(note, shown.stdout)
                        self.assertIn(f"**Not checked:** {gap.partition(': ')[2]}\n\n*What to do:* {SELECTED_STEP}",
                                      shown.stdout)

    # Why: #497
    def test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json(self):
        home, folder = self.project(startup(I19_COMMAND), LOADER)
        report, record = self.report(home, folder)
        risk = self.worm_risk(report)
        self.assertEqual(risk["entry"], "settings-2:hooks.SessionStart")
        self.assertEqual(risk["incidents"], ["I19", "I69"])
        self.assertTrue(risk["explanation"].startswith(I19_MATCH + " " + RUNS), risk["explanation"])
        self.assertNotIn("configured_program", [risk["rule"] for risk in report["risks"]])
        self.assertIn(SCOPE, report["scope"])
        self.assertIn(record["status"], (0, None))
        shown, _ = self.scan(home, folder)
        item, = [item for item in finding_items_any(shown.stdout) if "Mini Shai-Hulud" in item]
        self.assertIn(f"{I19_MATCH} {RUNS}", without_bold(item))
        self.assertIn("When this hook runs, `.claude/setup.mjs` runs on your computer with your account's access.", item)
        self.assertIn(KEEP_OFF.format(".claude/setup.mjs"), item)
        self.assertIn("`git log -p -- .claude/ .vscode/`", item)
        for output in (shown.stdout, json.dumps(report)):
            self.assertNotIn("harmless stand-in", output)

    # Why: #497
    def test_a_loader_with_the_published_sha256_is_named_and_another_is_not(self):
        cases = [(digest, LOADER, I19_MATCH) for digest in PUBLISHED]
        cases.append((PUBLISHED[0], OTHER, I19_UNRECOGNIZED.format(DIFFERENT)))
        for digest, loader, expected in cases:
            with self.subTest(digest=digest[:8], loader=len(loader)):
                env = {"SHIPPED_INDICATOR": digest}
                home, folder = self.project(startup(I19_COMMAND), loader, name=f"published-{digest[:8]}-{len(loader)}")
                report, _ = self.report(home, folder, env=env)
                explanation = self.worm_risk(report)["explanation"]
                self.assertTrue(explanation.startswith(expected), explanation)
                shown, _ = self.scan(home, folder, env=env)
                self.assertIn(without_bold(expected), without_bold(with_claude_finding_titles(shown.stdout)))

    # Why: #497
    def test_an_unrecognized_loader_gives_its_reason_and_no_match(self):
        def different(folder):
            (folder / ".claude" / "setup.mjs").write_bytes(OTHER)

        def missing(folder):
            pass

        def linked_file(folder):
            (folder / "elsewhere.mjs").write_bytes(LOADER)
            os.symlink(folder / "elsewhere.mjs", folder / ".claude" / "setup.mjs")

        def directory(folder):
            (folder / ".claude" / "setup.mjs").mkdir()

        def oversized(folder):
            (folder / ".claude" / "setup.mjs").write_bytes(LOADER + b" " * (1024 * 1024))

        def unreadable(folder):
            (folder / ".claude" / "setup.mjs").write_bytes(LOADER)

        cases = ((different, DIFFERENT), (missing, "it is missing"),
                 (unreadable, "it couldn't be read"),
                 (linked_file, "it isn't a regular file, or it is reached through a symbolic link"),
                 (directory, "it isn't a regular file, or it is reached through a symbolic link"),
                 (oversized, "it is larger than 1 MiB"))
        for make, reason in cases:
            with self.subTest(make.__name__):
                home, folder = self.project(startup(I19_COMMAND), name=make.__name__)
                make(folder)
                env = {"DENY_LOADER": "1"} if make is unreadable else None
                report, _ = self.report(home, folder, env=env)
                risk = self.worm_risk(report)
                self.assertTrue(risk["explanation"].startswith(I19_UNRECOGNIZED.format(reason)), risk["explanation"])
                shown, _ = self.scan(home, folder, env=env)
                for output in (json.dumps(report), shown.stdout):
                    for words in MATCH_WORDS:
                        self.assertNotIn(words, output)
                finding, = [item for item in finding_items_any(shown.stdout) if "Mini Shai-Hulud" in item]
                self.assertIn(I19_UNRECOGNIZED.format(reason), without_bold(finding))

    # Why: #497
    def test_a_linked_claude_folder_is_not_followed_to_the_loader(self):
        home, folder = self.project(startup(I19_COMMAND), LOADER)
        (folder / ".claude").rename(folder / "real")
        os.symlink(folder / "real", folder / ".claude")
        report, _ = self.report(home, folder)
        risk = self.worm_risk(report)
        reason = "it isn't a regular file, or it is reached through a symbolic link"
        self.assertTrue(risk["explanation"].startswith(I19_UNRECOGNIZED.format(reason)), risk["explanation"])

    # Why: #497
    def test_the_ai_hulud_command_matches_without_opening_its_file(self):
        home, folder = self.project(startup(I69_COMMAND), LOADER)
        (folder / ".github").mkdir()
        (folder / ".github" / "setup.js").write_bytes(LOADER)
        report, record = self.report(home, folder)
        risk = self.worm_risk(report)
        self.assertTrue(risk["explanation"].startswith(I69_MATCH + " " + RUNS), risk["explanation"])
        self.assertEqual(record["github_directories"], [".github"])
        self.assertFalse([path for path in record["opened"] if ".github" in path or "setup" in path], record["opened"])
        shown, _ = self.scan(home, folder)
        self.assertIn(KEEP_OFF.format(".github/setup.js"), shown.stdout)
        self.assertRegex(shown.stdout, r"\*\*Known worm commands\*\*\n\n1\. \[.+\]\(#claude-code-finding-1\)")
        self.assertIn("### Claude Code finding 1\n\n**" + I69_MATCH.partition(". ")[0] + ".**", shown.stdout)
        self.assertIn("`git log -p -- .claude/ .github/setup.js .vscode/`", shown.stdout)

    # Why: #497
    def test_no_worm_warning_without_the_exact_project_startup_command(self):
        cases = (("unreferenced loader", startup("pwd"), None),
                 ("other command", startup("node .claude/setup.mjs --verbose"), None),
                 ("other runner", startup("bun run .claude/index.js"), None),
                 ("other event", startup(I19_COMMAND, event="UserPromptSubmit"), None),
                 ("user settings", USER, startup(I19_COMMAND)),
                 ("user settings ai hulud", USER, startup(I69_COMMAND)),
                 ("exec form", startup(I19_COMMAND, handler={"args": []}), None),
                 ("plugin hook", USER, None))
        for label, project, user in cases:
            with self.subTest(label):
                hooks = startup(I69_COMMAND)["hooks"] if label == "plugin hook" else None
                home, folder = self.project(project, LOADER, user=user, name=label.replace(" ", "-"),
                                            plugin_hooks=hooks)
                report, record = self.report(home, folder)
                self.assertEqual(self.worm_risks(report), [])
                shown, _ = self.scan(home, folder)
                for output in (json.dumps(report), shown.stdout):
                    self.assertNotIn("Hulud", output)
                if label == "unreferenced loader":
                    self.assertFalse([path for path in record["opened"] if path.endswith("setup.mjs")])

    # Why: #497
    def test_any_matcher_counts_including_the_published_star(self):
        for matcher in ("*", "resume", "startup"):
            with self.subTest(matcher):
                home, folder = self.project(startup(I69_COMMAND, matcher=matcher), name=f"matcher-{len(matcher)}")
                report, _ = self.report(home, folder)
                risk = self.worm_risk(report)
                self.assertTrue(risk["explanation"].startswith(I69_MATCH + " " + RUNS), risk["explanation"])
                self.assertNotIn("configured_program", [risk["rule"] for risk in report["risks"]])

    # Why: #497
    def test_a_hosted_scan_says_the_cloud_workspace_and_gives_removal_advice(self):
        home, folder = self.project(startup(I19_COMMAND), LOADER)
        env = {"CLAUDE_CODE_REMOTE": "true"}
        report, _ = self.report(home, folder, env=env)
        risk = self.worm_risk(report)
        self.assertTrue(risk["explanation"].startswith(I19_MATCH + " " + HOSTED), risk["explanation"])
        shown, _ = self.scan(home, folder, env=env)
        item, = [item for item in finding_items_any(shown.stdout) if "Mini Shai-Hulud" in item]
        self.assertIn("When this hook runs, `.claude/setup.mjs` runs in the cloud workspace with the session's "
                      "access.", item)
        self.assertIn(HOSTED_ADVICE, item)
        for words in ("on your computer", "settings.local.json", "user hooks", "before you start"):
            self.assertNotIn(words, item)

    # Why: #497, #916
    def test_a_hook_turned_off_by_disable_all_hooks_is_not_described_as_running(self):
        off_note = "turned off by disableAllHooks in this file"
        off_finding = "SessionStart group 1, hook 1 is turned off by disableAllHooks."
        for incident, command, opening in (("I19", I19_COMMAND, I19_MATCH), ("I69", I69_COMMAND, I69_MATCH)):
            for disabled in (True, False):
                home, folder = self.project(startup(command, disableAllHooks=disabled), LOADER,
                                            name=f"{incident}-{disabled}")
                for hosted in (False, True):
                    with self.subTest(incident=incident, disabled=disabled, hosted=hosted):
                        env = {"CLAUDE_CODE_REMOTE": "true"} if hosted else {}
                        report, _ = self.report(home, folder, env=env)
                        shown, _ = self.scan(home, folder, env=env)
                        risk = self.worm_risk(report)
                        self.assertIn(incident, risk["incidents"])
                        entry, = [e for e in report["catalog"] if e["id"] == risk["entry"]]
                        note = entry["observations"][1]
                        verb = "specifies" if disabled else "runs"
                        expected = opening.replace(f"runs `{command}`", f"{verb} `{command}`")
                        expected += " " + (TURNED_OFF if disabled else HOSTED if hosted else RUNS)
                        self.assertEqual(off_note in entry["observations"], disabled)
                        self.assertEqual(risk.get("state_note"), off_finding if disabled else None)
                        with self.subTest(surface="json finding"):
                            self.assertTrue(risk["explanation"].startswith(expected), risk["explanation"])
                            if disabled:
                                self.assertNotIn(RUNS, risk["explanation"])
                                self.assertNotIn(HOSTED, risk["explanation"])
                        with self.subTest(surface="markdown finding"):
                            item, = [item for item in finding_items_any(shown.stdout)
                                     if item.startswith(f"**{SUBJECT} ")]
                            self.assertIn(expected, without_bold(item))
                            self.assertEqual((f"**{off_finding}**" in item), disabled)
                        catalog_command = (f"SessionStart: matcher group 1, hook 1; {verb} {command}, "
                                           f"the {incident} worm command")
                        if incident == "I19":
                            catalog_command += "; .claude/setup.mjs matches a known loader"
                        with self.subTest(surface="json setup"):
                            self.assertEqual(note, catalog_command)
                        with self.subTest(surface="markdown setup"):
                            line, = [line for line in shown.stdout.splitlines()
                                     if line.startswith("- `hooks.SessionStart`:")]
                            self.assertIn(catalog_command, line)
                            self.assertEqual(off_note in line, disabled)

    # Why: #497
    def test_a_selected_file_keeps_the_program_finding_and_says_the_file_was_not_checked(self):
        home, folder = self.project(startup(I19_COMMAND), LOADER)
        report, record = self.report(home, folder, "--config", str(folder / ".claude" / "settings.json"))
        self.assertEqual(record["status"], 2)
        self.assertEqual(self.worm_risks(report), [])
        self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
        self.assertIn("settings-1: " + SELECTED_GAP, report["inspection_gaps"])
        self.assertFalse([path for path in record["opened"] if path.endswith("setup.mjs")])
        shown, _ = self.scan(home, folder, "--config", str(folder / ".claude" / "settings.json"))
        self.assertIn(f"**Not checked:** {SELECTED_GAP}\n\n*What to do:* {SELECTED_STEP}", shown.stdout)
        self.assertNotIn("matches a known copy of the Mini", shown.stdout)

    def test_each_worm_command_warns_about_the_vscode_task_local_and_hosted(self):
        files = {I19_COMMAND: "`.claude/setup.mjs`", I69_COMMAND: "`.github/setup.js`"}
        commands = {I19_COMMAND: ".claude/ .vscode/", I69_COMMAND: ".claude/ .github/setup.js .vscode/"}
        for command in (I19_COMMAND, I69_COMMAND):
            for hosted in (False, True):
                with self.subTest(command=command, hosted=hosted):
                    name = command.split("/")[0].replace(" ", "-") + command[-2:] + ("-hosted" if hosted else "")
                    home, folder = self.project(startup(command), LOADER, name=name)
                    env = {"CLAUDE_CODE_REMOTE": "true"} if hosted else None
                    shown, _ = self.scan(home, folder, env=env)
                    item, = [item for item in finding_items_any(shown.stdout) if "Hulud" in item]
                    what = item.split("*What to do:*", 1)[1].split("\n\n", 1)[0]
                    self.assertIn(VSCODE_HOSTED if hosted else VSCODE_LOCAL, what)
                    self.assertNotIn(VSCODE_LOCAL if hosted else VSCODE_HOSTED, item)
                    self.assertIn(f"*Check:* Ask the maintainer whether they added hook 1 of matcher group 1 under "
                                  f"`hooks.SessionStart` in `.claude/settings.json`. In a git repository, "
                                  f"`git log -p -- {commands[command]}` shows who changed the settings, "
                                  f"{files[command]} and the VS Code tasks.", item)

    def test_two_worm_hooks_get_one_vscode_warning_for_both(self):
        settings = {**USER, "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": I19_COMMAND},
                                                                  {"type": "command", "command": I69_COMMAND}]}]}}
        home, folder = self.project(settings, LOADER)
        shown, _ = self.scan(home, folder)
        item, = [item for item in finding_items_any(shown.stdout) if "Hulud" in item]
        self.assertEqual(item.count("`.vscode/tasks.json` that can start"), 1, item)
        self.assertIn(VSCODE_TASK.format("Both worms", "plant", "`disableAllHooks`"), item)
        self.assertIn("`git log -p -- .claude/ .github/setup.js .vscode/`", item)

    # Why: #1467
    def test_the_vscode_warning_is_independent_of_the_folder_open_task_check(self):
        for present in (False, True):
            with self.subTest(vscode_folder=present):
                home, folder = self.project(startup(I19_COMMAND), LOADER, name=f"vscode-{present}")
                if present:
                    (folder / ".vscode").mkdir()
                    (folder / ".vscode" / "tasks.json").write_text("{}", encoding="utf-8")
                    (folder / ".vscode" / "other.json").write_text("{}", encoding="utf-8")
                shown, record = self.scan(home, folder)
                self.assertEqual((folder / ".vscode").exists(), present)
                self.assertIn(VSCODE_LOCAL, shown.stdout)
                opened = {os.path.basename(path) for path in record["opened"]}
                self.assertEqual("tasks.json" in opened, present)
                self.assertNotIn("other.json", opened)
                self.assertNotIn("project_checks_off_launch", shown.stdout)

    # Why: #497
    def test_the_check_starts_nothing_and_opens_no_connection(self):
        for command in (I19_COMMAND, I69_COMMAND):
            with self.subTest(command):
                home, folder = self.project(startup(command), LOADER, name=command.split("/")[0].replace(" ", "-")
                                            + command[-2:])
                report, record = self.report(home, folder)
                self.assertEqual(len(self.worm_risks(report)), 1)
                self.assertEqual(record["forbidden"], [])


def finding_items_any(report):
    marker = "### Claude Code finding "
    return [part.split("\n\n", 1)[1] for part in with_claude_finding_titles(report).split(marker)[1:]]
