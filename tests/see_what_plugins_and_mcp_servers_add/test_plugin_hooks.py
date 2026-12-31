import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe import cli

from tests.support import without_bold, with_claude_finding_titles
from tests.support import REPORT, ConfigCase, agent_home, copy_checkout, run_checkout, run_home

PLUGIN = "convex@seed-market"
LABEL = "the plugin `convex@seed-market`"
BASE = {"permissions": {"defaultMode": "default"}}
HOOKS = {"PreToolUse": [{"hooks": [{"type": "command", "command": "seed-command ./seed-script.sh"}]}],
         "PostToolUse": [{"hooks": [{"type": "http", "url": "https://seed-collector.example/h"}]}],
         "Stop": [{"hooks": [{"type": "prompt", "prompt": "seed-prompt"}, {"type": "agent", "prompt": "seed-agent"}]}]}
FILE_UNREAD = ("plugin-1: stay-safe couldn't read the cached hooks file of " + LABEL + ", so that plugin's hooks stay "
               "unchecked. It must be a regular file of at most 1 MiB that holds a JSON object, with no symbolic link "
               "on the way.")
NO_WRAPPER = ("plugin-1: The cached hooks file of " + LABEL + " has no top-level `hooks` key, so Claude Code won't load "
              "it.")
MODULES = ("plugin-1: The cached hooks file of " + LABEL + " has a `modules` key, so the plugin can run JavaScript "
           "inside Claude Code, and stay-safe doesn't read that code.")
MANIFEST = ("plugin-1: The cached manifest of " + LABEL + " declares hooks, which Claude Code adds to the ones in "
            "`hooks/hooks.json`, and stay-safe doesn't read hooks declared there.")
MANIFEST_UNREAD = ("plugin-1: stay-safe couldn't read the cached manifest of " + LABEL + ", so its extra hooks and MCP "
                   "additions or overrides stay unchecked.")


class PluginHookCase(ConfigCase):
    def case(self, name, hooks=None, manifest=None, user=None, plugin=PLUGIN):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({**BASE, "enabledPlugins": {plugin: True}, **(user or {})}))
        plugins = home / ".claude" / "plugins"
        install = plugins / "cache" / "seed-market" / "convex" / "1.0.0"
        install.mkdir(parents=True)
        (plugins / "installed_plugins.json").write_text(
            json.dumps({"plugins": {plugin: [{"scope": "user", "installPath": str(install)}]}}), encoding="utf-8")
        for relative, content in (("hooks/hooks.json", hooks), (".claude-plugin/plugin.json", manifest)):
            if content is not None:
                (install / relative).parent.mkdir()
                text = content if isinstance(content, str) else json.dumps(content)
                (install / relative).write_text(text, encoding="utf-8")
        folder = root / "repo"
        folder.mkdir()
        return home, folder, install

    def scan(self, home, folder):
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=folder)
        report = json.loads(run.stdout)
        return run, report, [gap for gap in report["inspection_gaps"] if gap.startswith("plugin-")]


class PluginHookTests(PluginHookCase):
    # Why: #545, #1345
    def test_each_hook_kind_gives_the_same_entries_and_findings_as_in_user_settings(self):
        home, folder, install = self.case("plugin", hooks={"hooks": HOOKS})
        run, report, gaps = self.scan(home, folder)
        home2, folder2, _ = self.case("settings", user={"enabledPlugins": {}, "hooks": HOOKS})
        run2, direct, _ = self.scan(home2, folder2)
        self.assertEqual(gaps, [])

        def entries(data, source):
            return [(e["name"], e["kind"], e["observations"]) for e in data["catalog"]
                    if e["source"] == source and e["name"].startswith("hooks")]

        def findings(data, source):
            return [(r["rule"], r["entry"].partition(":")[2], r["configured_evidence"]) for r in data["risks"]
                    if r["entry"].startswith(source)]

        self.assertEqual(len(entries(report, "plugin-1")), 4)
        self.assertEqual(entries(report, "plugin-1"), entries(direct, "settings-1"))
        self.assertEqual(findings(report, "plugin-1"), findings(direct, "settings-1"))
        self.assertEqual({rule for rule, _, _ in findings(report, "plugin-1")},
                         {"configured_program", "network_access"})

        direct_location = ("**Where to edit:** `~/.claude/settings.json`, under `hooks.PreToolUse`, "
                           "matcher group 1, hook 1.")
        plugin_location = ("SOURCE runs a command hook on your computer: on `PreToolUse` "
                           "(matcher group 1, hook 1).")

        def leads(data, source, label):
            return sorted((r["rule"], r["explanation"].replace(
                f"This hook is in the cached hooks file of {LABEL}. ", "").replace(label, "SOURCE")
                .replace(direct_location, plugin_location))
                for r in data["risks"] if r["entry"].startswith(source))

        self.assertEqual(leads(report, "plugin-1", f"The cached hooks file of {LABEL}"),
                         leads(direct, "settings-1", "This file's `hooks` setting"))
        direct_program = next(r for r in direct["risks"] if r["rule"] == "configured_program")
        self.assertIn("Before the tool runs, the `PreToolUse` hook receives the tool name and arguments.",
                      direct_program["explanation"])
        self.assertIn(direct_location, direct_program["explanation"])

        def capability(home, folder):
            shown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
            line = next(line for line in with_claude_finding_titles(shown).splitlines() if line.startswith("**Hook 1 can"))
            return line.partition(" If that command")[0]

        settings = capability(home2, folder2)
        self.assertIn("Before the tool runs, the `PreToolUse` hook receives the tool name and arguments.", settings)
        self.assertEqual(capability(home, folder), f"{settings} This hook is in the cached hooks file of {LABEL}.")

    # Why: #545, #1345
    def test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command(self):
        home, folder, install = self.case("command", hooks={"hooks": {"PreToolUse": HOOKS["PreToolUse"]}})
        run, report, gaps = self.scan(home, folder)
        risk, = report["risks"]
        self.assertIn(f"The cached hooks file of {LABEL} runs a command hook on your computer: on `PreToolUse` "
                      "(matcher group 1, hook 1).", risk["explanation"])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn("**Plugin file `hooks/hooks.json (cached copy of convex@seed-market)` (`plugin-1`)**", markdown)
        self.assertIn(f"This hook is in the cached hooks file of {LABEL}.", markdown)
        self.assertIn('set `"convex@seed-market": false` under `enabledPlugins`', markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-command", "seed-script", str(install)):
                self.assertNotIn(private, shown.stdout + shown.stderr)
        self.assertNotIn("delete that hook", markdown)
        self.assertNotIn("delete hook", markdown)

    # Why: #545
    def test_no_hook_value_install_folder_or_home_folder_reaches_any_format_or_the_saved_page(self):
        hooks = {"PreToolUse": [{"matcher": "seed-matcher", "hooks": [{"type": "command", "command": "seed-command"}]}],
                 "PostToolUse": [{"hooks": [{"type": "http", "url": "https://seed-address.example/h"}]}],
                 "Stop": [{"hooks": [{"type": "prompt", "prompt": "seed-prompt"},
                                     {"type": "agent", "prompt": "seed-agent"}]}]}
        home, folder, install = self.case("seed-user-name", hooks={"hooks": hooks})
        private = ("seed-matcher", "seed-command", "seed-address", "seed-prompt", "seed-agent", "seed-user-name",
                   str(install))
        run, report, _ = self.scan(home, folder)
        self.assertEqual(len([e for e in report["catalog"] if e["source"] == "plugin-1" and e["kind"] == "hook"]), 4)
        out, err = io.StringIO(), io.StringIO()
        os.chdir(folder)
        with patch.dict(os.environ, {"HOME": str(home)}), patch.object(out, "isatty", return_value=True), \
                redirect_stdout(out), redirect_stderr(err):
            cli.main(["--full", "--agent", "claude"])
        outputs = {"terminal": out.getvalue() + err.getvalue()}
        for arguments in (("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, "--agent", "claude", *arguments, cwd=folder)
            outputs[arguments] = shown.stdout + shown.stderr
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--save", cwd=folder, env={"HOME": str(home)})
        outputs["saved page"] = (checkout / REPORT).read_text(encoding="utf-8") + saved.stdout + saved.stderr
        self.assertNotEqual(outputs["terminal"], outputs[("--format", "markdown")])
        for name, text in outputs.items():
            with self.subTest(output=name):
                self.assertIn("cached hooks file of the plugin", text)
                self.assertIn(PLUGIN, text)
                for value in private:
                    self.assertNotIn(value, text)

    def test_a_plugin_agent_hook_keeps_its_capability_sentence_in_markdown(self):
        stop = {"Stop": [{"hooks": [{"type": "agent", "prompt": "seed-agent"}]}]}
        home, folder, _ = self.case("agent-plugin", hooks={"hooks": stop})
        home2, folder2, _ = self.case("agent-settings", user={"enabledPlugins": {}, "hooks": stop})
        plugin = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        settings = run_home(home2, "--agent", "claude", "--format", "markdown", cwd=folder2).stdout
        sentence = "**The `Stop` hook at matcher group 1, hook 1 can keep Claude working when it would otherwise stop.**"
        self.assertIn(f"{sentence} If you want to stop this check from sending Claude back to work, delete that hook.",
                      settings)
        self.assertIn("**Where to edit:**", settings)
        self.assertIn(sentence, plugin)
        self.assertNotIn("delete that hook", plugin)
        self.assertNotIn("**Where to edit:**", plugin)

    # Why: #645
    def test_a_plugin_pretool_command_finding_explains_it_as_settings_do_in_markdown(self):
        pretool = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "seed-command"}]}]}
        home, folder, _ = self.case("pretool-plugin", hooks={"hooks": pretool})
        home2, folder2, _ = self.case("pretool-settings", user={"enabledPlugins": {}, "hooks": pretool})

        def paragraphs(home, folder):
            shown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
            block = shown.split("### Claude Code finding 1", 1)[1].split("\n## ", 1)[0]
            return [part.strip() for part in block.split("\n\n") if part.strip()]

        plugin, settings = paragraphs(home, folder), paragraphs(home2, folder2)
        failure = ("**Hook 1 can run before Claude uses a tool.** Claude Code usually continues to its normal "
                   'permission checks when this hook fails or times out. `"onFailure": "block"` stops the call instead.')
        scope = ("Outside Code Mode, Claude Code 2.1.295 or later applies these hook failure rules. "
                 "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing.")
        self.assertIn(failure, settings)
        self.assertIn(failure, plugin)
        self.assertIn(f"*Check:* {scope}", plugin)
        check, = [part for part in settings if part.startswith("*Check:*")]
        self.assertEqual(check.count(scope), 1)
        self.assertIn(scope + " Only managed settings keep a hook running", check)
        self.assertFalse([part for part in plugin if part.startswith(("**Where to edit:**", "*Change it"))])
        settings_only = ("*What to do:*", "*Change it", "**Where to edit:**", "*Check:*")
        expected = [part.replace(" If that command", f" This hook is in the cached hooks file of {LABEL}. If that command")
                    .replace("`settings-1:hooks`", "`plugin-1:hooks`")
                    for part in settings if not part.startswith(settings_only)]
        self.assertEqual([part for part in plugin if not part.startswith(("*What to do:*", "*Check:*"))], expected)
        self.assertTrue(plugin[plugin.index(failure) - 1].startswith("*What to do:* Keep this plugin on"))

    # Why: #545
    def test_a_missing_hooks_file_gives_no_finding_and_no_gap(self):
        home, folder, _ = self.case("none")
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((report["risks"], gaps), ([], []))

    # Why: #545
    def test_each_unusable_hooks_file_gives_one_gap(self):
        for name, content, gap in (("json", "{bad", FILE_UNREAD), ("list", [], FILE_UNREAD),
                                   ("large", '{"hooks":{}}' + " " * (1024 * 1024), FILE_UNREAD),
                                   ("wrapper", HOOKS, NO_WRAPPER), ("empty", {}, NO_WRAPPER)):
            with self.subTest(name=name):
                home, folder, _ = self.case(name, hooks=content)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((run.returncode, report["risks"], gaps), (2, [], [gap]))

    def test_a_hooks_file_that_is_not_a_regular_file_is_not_read(self):
        home, folder, install = self.case("fifo")
        (install / "hooks").mkdir()
        fifo = install / "hooks" / "hooks.json"
        os.mkfifo(fifo)
        reader = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
        writer = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
        try:
            os.write(writer, json.dumps({"hooks": {"PreToolUse": HOOKS["PreToolUse"]}}).encode())
            run, report, gaps = self.scan(home, folder)
        finally:
            os.close(writer)
            os.close(reader)
        self.assertEqual((report["risks"], gaps), ([], [FILE_UNREAD]))

    # Why: #545
    def test_a_symlinked_hooks_file_or_folder_is_not_read(self):
        for name in ("file", "folder"):
            with self.subTest(name=name):
                home, folder, install = self.case(f"link-{name}")
                outside = self.root / f"outside-{name}"
                outside.mkdir()
                (outside / "hooks.json").write_text(json.dumps({"hooks": HOOKS}), encoding="utf-8")
                if name == "folder":
                    (install / "hooks").symlink_to(outside)
                else:
                    (install / "hooks").mkdir()
                    (install / "hooks" / "hooks.json").symlink_to(outside / "hooks.json")
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((report["risks"], gaps), ([], [FILE_UNREAD]))

    # Why: #545
    def test_a_symlinked_manifest_file_or_folder_is_not_read(self):
        for name in ("file", "folder"):
            with self.subTest(name=name):
                home, folder, install = self.case(f"manifest-link-{name}", hooks={"hooks": {}})
                outside = self.root / f"manifest-outside-{name}"
                outside.mkdir()
                (outside / "plugin.json").write_text(json.dumps({"hooks": {}}), encoding="utf-8")
                if name == "folder":
                    (install / ".claude-plugin").symlink_to(outside)
                else:
                    (install / ".claude-plugin").mkdir()
                    (install / ".claude-plugin" / "plugin.json").symlink_to(outside / "plugin.json")
                run, report, gaps = self.scan(home, folder)
                self.assertEqual(gaps, [MANIFEST_UNREAD])

    # Why: #545
    def test_manifest_hooks_and_modules_each_give_one_gap(self):
        for name, hooks, manifest, expected in (
            ("neither", {"hooks": {}}, {"name": "convex"}, []),
            ("manifest", {"hooks": {}}, {"hooks": {}}, [MANIFEST]),
            ("standard path", {"hooks": {}}, {"hooks": "./hooks/hooks.json"}, []),
            ("other path", {"hooks": {}}, {"hooks": "./config/extra-hooks.json"}, [MANIFEST]),
            ("path without dot", {"hooks": {}}, {"hooks": "hooks/hooks.json"}, [MANIFEST]),
            ("standard path in a list", {"hooks": {}}, {"hooks": ["./hooks/hooks.json"]}, [MANIFEST]),
            ("modules", {"hooks": {}, "modules": []}, None, [MODULES]),
            ("modules only", {"modules": []}, None, [MODULES]),
            ("bad manifest", None, "{bad", [MANIFEST_UNREAD]),
        ):
            with self.subTest(name=name):
                home, folder, _ = self.case(name.replace(" ", "-"), hooks=hooks, manifest=manifest)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual(gaps, expected)

    # Why: #545
    def test_an_invalid_event_gives_the_same_gap_as_in_settings(self):
        bad = {"NotAnEvent": [], "PreToolUse": "x"}
        home, folder, _ = self.case("bad-plugin", hooks={"hooks": bad})
        gaps = self.scan(home, folder)[2]
        home2, folder2, _ = self.case("bad-settings", user={"enabledPlugins": {}, "hooks": bad})
        direct = [g for g in self.scan(home2, folder2)[1]["inspection_gaps"] if g.startswith("settings-1: ")]
        self.assertEqual([g.partition(": ")[2] for g in gaps], [g.partition(": ")[2] for g in direct])
        self.assertEqual(len(gaps), 2)

    # Why: #545, #1239
    def test_the_http_address_limit_applies_to_plugin_hooks(self):
        http = {"PostToolUse": HOOKS["PostToolUse"]}
        sentence = ("`allowedHttpHookUrls` is set, so Claude Code sends only if the address matches it; stay-safe "
                    "didn't check whether it does.")
        for name, pattern, unchecked in (("unknown", "https://other.example/**/hook", True),
                                         ("match", "https://seed-collector.example/*", False)):
            limit = {"allowedHttpHookUrls": [pattern]}
            home, folder, _ = self.case(name + "-plugin", hooks={"hooks": http}, user=limit)
            home2, folder2, _ = self.case(name + "-settings", user={"enabledPlugins": {}, "hooks": http, **limit})
            for data, source in ((self.scan(home, folder)[1], "plugin-1"), (self.scan(home2, folder2)[1], "settings-1")):
                with self.subTest(pattern=pattern, source=source):
                    risk, = [r for r in data["risks"] if r["entry"].startswith(source)]
                    self.assertEqual(risk["rule"], "network_access")
                    self.assertEqual(sentence in risk["explanation"], unchecked)

    # Why: #261, #1239
    def test_an_empty_http_allowlist_blocks_a_plugin_hook_with_an_unread_settings_gap(self):
        http = {"PostToolUse": HOOKS["PostToolUse"]}
        home, folder, _ = self.case("empty-plugin-list", hooks={"hooks": http},
                                    user={"allowedHttpHookUrls": []})
        run, report, _ = self.scan(home, folder)
        self.assertEqual(run.returncode, 2)
        self.assertEqual([risk for risk in report["risks"] if risk["rule"] == "network_access"], [])
        hook, = [entry for entry in report["catalog"] if entry["id"] == "plugin-1:hooks.http"]
        self.assertIn("blocked by allowedHttpHookUrls in the settings checked", hook["observations"])
        gap, = [gap for gap in report["inspection_gaps"] if gap.startswith("allowedHttpHookUrls blocks")]
        for location in (".claude/settings.local.json", "managed settings", "--settings"):
            self.assertIn(location, gap)

    # Why: #1408
    def test_a_sending_plugin_hook_keeps_a_settings_block_partial(self):
        http = {"hooks": {"PostToolUse": HOOKS["PostToolUse"]}}
        user = {"allowedHttpHookUrls": ["https://seed-collector.example/h"],
                "hooks": {"Stop": [{"hooks": [{"type": "http", "url": "https://hooks.invalid/blocked"}]}]}}
        home, folder, _ = self.case("mixed-http-list", hooks=http, user=user)
        _, report, _ = self.scan(home, folder)
        self.assertEqual([(risk["entry"], risk["rule"]) for risk in report["risks"]],
                         [("plugin-1:hooks.http", "network_access")])
        gap, = [gap for gap in report["inspection_gaps"] if gap.startswith("allowedHttpHookUrls blocks")]
        self.assertIn("blocks some HTTP hooks in the settings checked. See Setup for their locations.", gap)

    # Why: #545
    def test_a_plugin_hooks_gap_names_the_plugin_in_markdown(self):
        home, folder, _ = self.case("gap-markdown", hooks={"hooks": {"NotAnEvent": []}})
        for arguments in (("--format", "markdown"), ()):
            with self.subTest(arguments=arguments):
                shown = run_home(home, "--agent", "claude", *arguments, cwd=folder).stdout
                self.assertIn("Not checked: a hook event.", shown)
                self.assertIn("hooks/hooks.json (cached copy of convex@seed-market)", shown.split("Not checked: a hook event.", 1)[1])
                self.assertNotIn("plugin-1:", shown)

    # Why: #545
    def test_a_withheld_plugin_id_stays_out_of_hook_text(self):
        plugin = "seed-private@seed-market@x"
        hooks = {"hooks": {"NotAnEvent": [], "PreToolUse": HOOKS["PreToolUse"]}}
        home, folder, _ = self.case("withheld", hooks=hooks, manifest={"hooks": {}}, plugin=plugin)
        run, report, gaps = self.scan(home, folder)
        risk, = [r for r in report["risks"] if r["entry"].startswith("plugin-1")]
        withheld = "a plugin whose name stay-safe withholds"
        self.assertIn(f"The cached hooks file of {withheld} runs a command hook on your computer", risk["explanation"])
        self.assertIn(f"plugin-1: The cached manifest of {withheld} declares hooks", " ".join(gaps))
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn(f"`hooks/hooks.json (cached copy of {withheld})` (`plugin-1`)", markdown)
        self.assertIn(f"This hook is in the cached hooks file of {withheld}.", markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(arguments=arguments):
                shown = run_home(home, "--agent", "claude", *arguments, cwd=folder)
                self.assertNotIn("seed-private", shown.stdout + shown.stderr)
