import json

from tests.support import ConfigCase, copy_checkout, full_scope, run_checkout, run_home, section
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import PluginHookCase

VALUES = (None, "continue", "block")


def expected(ending, value, plugin=False):
    change = f"remove `{ending}`" if value == "block" else f'remove `{ending}` and set `"onFailure": "block"` on this hook'
    action = f"ask the plugin's author to {change}" if plugin else change
    return (f"This hook's command ends in `{ending}`, so when its program crashes, or exits with an error to block a "
            f"call, the call goes ahead. To block the call in those cases, {action}.")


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

    def test_a_command_that_always_exits_zero_says_a_crash_lets_the_call_through_and_what_to_change(self):
        for command, ending in (("cat | private-guard pre-command || true", "|| true"),
                                ("cat | private-guard pre-command || :", "|| :"),
                                ("cat | private-guard pre-command; exit 0", "; exit 0"),
                                ("private-guard . || true", "|| true"),
                                ("private-guard kill || true", "|| true"),
                                ("cd private-dir\nprivate-guard || true\n", "|| true")):
            for value in VALUES:
                with self.subTest(command=command, onFailure=value):
                    run = self.scan(command, **on_failure(value))
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertEqual(entry(run.stdout, LEAD), LEAD + expected(ending, value))
                    self.assertNotIn("when this hook fails or times out", run.stdout)
                    self.assertNotIn("Code Mode", entry(run.stdout, LEAD))
        for value in VALUES:
            with self.subTest(control=value):
                run = self.scan("cat | private-guard pre-command", **on_failure(value))
                self.assertNotIn("the call goes ahead. To block the call in those cases", run.stdout)
                self.assertIn("when this hook fails or times out", entry(run.stdout, LEAD))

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
                                ("private-guard; kill -9 $$; exit 0", {}),
                                ("cd private-dir\n. ./private-env.sh\nprivate-guard || true", {}),
                                ("private-guard || true", {"args": ["pre-command"]}),
                                ("private-guard || true", {"shell": "powershell"})):
            with self.subTest(command=command, fields=fields):
                run = self.scan(command, **fields)
                self.assertEqual(run.returncode, 0, run.stderr)
                text = entry(run.stdout, LEAD)
                self.assertNotIn("the call goes ahead. To block the call in those cases", text)
                self.assertIn("usually continues to its normal permission checks when this hook fails or times out",
                              text)

    # Why: #1344
    def test_the_headline_counts_and_exit_status_stay_and_only_the_ending_of_the_command_is_shown(self):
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
        scope = "a pre-tool hook command's ending `|| true`, `|| :` or `; exit 0`"
        self.assertIn(scope, " ".join(full_scope().split()))
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, "--agent", "claude", "--config", str(path), "--format", fmt)
            outputs.append(run.stdout + run.stderr)
            if fmt == "json":
                self.assertIn(scope, " ".join(json.loads(run.stdout)["scope"]))
            elif fmt == "markdown":
                self.assertIn("docs/report.md#full-scope)", section(run.stdout, "What the Claude Code report can't see"))
        self.assertIn("ends in <code>|| true</code>", outputs[0])
        for text in outputs:
            self.assertNotIn("private-guard", text)
            self.assertNotIn("pre-command", text)


class PluginHookExitCodeHidden(PluginHookCase):
    def test_a_plugin_hook_that_always_exits_zero_asks_its_author_for_the_change(self):
        for value in VALUES:
            with self.subTest(onFailure=value):
                hook = {"type": "command", "command": "cat | private-guard pre-command || true", **on_failure(value)}
                home, folder, _ = self.case(f"plugin-{value}", hooks={"hooks": {"PreToolUse": [{"hooks": [hook]}]}})
                run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder)
                self.assertEqual(entry(run.stdout, LEAD), LEAD + expected("|| true", value, plugin=True))
                self.assertNotIn("private-guard", run.stdout + run.stderr)
