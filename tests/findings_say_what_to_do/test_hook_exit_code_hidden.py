import json

from tests.support import ConfigCase, copy_checkout, run_checkout, run_home, section
from tests.see_the_hooks_a_plugin_adds.test_plugin_hooks import PluginHookCase

ZERO = ("When `sh` or Git Bash runs it, its command always exits 0, so its program can block this call only by "
        "printing a JSON decision; exiting 2 doesn't block. If the program fails or is missing, the call goes "
        'ahead to Claude Code\'s normal permission checks, even with `"onFailure": "block"`.')
WINDOWS = "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing."
TIMEOUT = ("Outside Code Mode, Claude Code 2.1.295 or later still blocks the call if this hook times out or prints "
           "JSON that Claude Code rejects.")
EXPECTED = {None: f"{ZERO} {WINDOWS}", "continue": ZERO, "block": f"{ZERO} {TIMEOUT}"}
LEAD = "**Hook 1 can run before Claude uses a tool.** "


def settings(command, **fields):
    return {"permissions": {"defaultMode": "default"},
            "hooks": {"PreToolUse": [{"matcher": "Bash",
                                      "hooks": [{"type": "command", "command": command, **fields}]}]}}


def entry(markdown, lead):
    found = [p for p in section(markdown, "Claude Code findings").split("\n\n") if p.startswith(lead)]
    if len(found) != 1:
        raise AssertionError(f"Expected one entry starting {lead!r}, found {found!r}")
    return found[0]


def on_failure(value):
    return {} if value is None else {"onFailure": value}


class HookExitCodeHidden(ConfigCase):
    def scan(self, command, *arguments, **fields):
        path = self.config(json.dumps(settings(command, **fields)), "test.json")
        return run_home(self.root, "--agent", "claude", "--config", str(path), *arguments)

    def test_a_command_that_always_exits_zero_can_block_only_by_printing_a_decision(self):
        for ending in ("|| true", "|| :", "; exit 0"):
            for value, expected in EXPECTED.items():
                with self.subTest(ending=ending, onFailure=value):
                    run = self.scan(f"cat | private-guard pre-command {ending}", **on_failure(value))
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertEqual(entry(run.stdout, LEAD), LEAD + expected)
                    self.assertNotIn("if this hook fails or times out", run.stdout)
        for value in EXPECTED:
            with self.subTest(control=value):
                run = self.scan("cat | private-guard pre-command", **on_failure(value))
                self.assertNotIn("always exits 0", run.stdout)
                self.assertIn("if this hook fails or times out", entry(run.stdout, LEAD))

    def test_other_endings_and_shells_keep_the_failure_advice(self):
        for command, fields in (("private-guard || true; private-next", {}),
                                ("private-guard || true && private-next", {}),
                                ('private-guard "x || true"', {}),
                                ("private-guard '||' true", {}),
                                ("private-guard # || true", {}),
                                ("private-guard && true", {}),
                                ("private-guard && exit 0", {}),
                                ("private-guard exit 0", {}),
                                ("set -e; private-guard; exit 0", {}),
                                ("exec private-guard; exit 0", {}),
                                ("exec private-guard || true", {}),
                                ("private-guard || exit 3; exit 0", {}),
                                ("trap 'exit 2' EXIT; private-guard || true", {}),
                                ('eval "exit 2" || true', {}),
                                (". ./private-guard.sh; exit 0", {}),
                                ("source ./private-guard.sh || true", {}),
                                ("return 2; exit 0", {}),
                                ("kill -9 $$; exit 0", {}),
                                ("private-guard || true", {"args": ["pre-command"]}),
                                ("private-guard || true", {"shell": "powershell"})):
            with self.subTest(command=command, fields=fields):
                run = self.scan(command, **fields)
                self.assertEqual(run.returncode, 0, run.stderr)
                text = entry(run.stdout, LEAD)
                self.assertNotIn("always exits 0", text)
                self.assertIn("usually continues to its normal permission checks if this hook fails or times out",
                              text)

    def test_the_headline_counts_and_exit_status_stay_and_the_command_stays_withheld(self):
        def summary(command):
            path = self.config(json.dumps(settings(command, onFailure="block")), "test.json")
            run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", "json")
            report = json.loads(run.stdout)
            markdown = run_home(self.root, "--agent", "claude", "--config", str(path)).stdout
            overview = markdown.split("## Claude Code findings")[0]
            return run.returncode, overview, [(r["rule"], r["explanation"].split(".")[0]) for r in report["risks"]]

        self.assertEqual(summary("private-guard pre-command || true"), summary("private-guard pre-command"))
        path = self.config(json.dumps(settings("private-guard pre-command || true", onFailure="block")), "test.json")
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--config", str(path), "--save", cwd=self.root,
                             env={"HOME": str(self.root)})
        outputs = [(checkout / "stay-safe-report.html").read_text(encoding="utf-8"), saved.stdout + saved.stderr]
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", fmt)
            outputs.append(run.stdout + run.stderr)
        self.assertIn("always exits 0", outputs[0])
        for text in outputs:
            self.assertNotIn("private-guard", text)
            self.assertNotIn("pre-command", text)
            self.assertNotIn("|| true", text)


class PluginHookExitCodeHidden(PluginHookCase):
    def test_a_plugin_hook_that_always_exits_zero_gets_the_same_entry(self):
        for value, expected in EXPECTED.items():
            with self.subTest(onFailure=value):
                hook = {"type": "command", "command": "cat | private-guard pre-command || true", **on_failure(value)}
                home, folder, _ = self.case(f"plugin-{value}", hooks={"hooks": {"PreToolUse": [{"hooks": [hook]}]}})
                run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder)
                self.assertEqual(entry(run.stdout, LEAD), LEAD + expected)
                self.assertNotIn("private-guard", run.stdout + run.stderr)
