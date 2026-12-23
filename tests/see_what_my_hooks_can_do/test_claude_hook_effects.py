import html
import json
import re

from tests.see_what_my_hooks_can_do.test_claude_hook_pairs import FIELDS, PINNED
from tests.support import ConfigCase, agent_home, copy_checkout, plugin_home, run_checkout, run_home

BASE = {"permissions": {"defaultMode": "default"}}
RELATED = ("In a related case, an unattended `/goal` run, not a hook in a settings file, sent Claude back to work "
           "574 times in one session, which the user reported as 85% of that day's usage.")


class ClaudeHookEffectTests(ConfigCase):
    def run_hooks(self, name, hooks):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        run = run_home(home, "--format", "json", cwd=root)
        return run, json.loads(run.stdout)

    def markdown(self, name, hooks):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}, "hooks": hooks}))
        return run_home(home, cwd=root).stdout

    def hook(self, kind):
        return {"type": kind, **FIELDS[kind]}

    def notes(self, report):
        return [note for entry in report["catalog"] if entry["name"].startswith("hooks")
                for note in entry["observations"]]

    # Why: #292
    def test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not(self):
        effect = "can block stopping and keep Claude working"
        for event, applies in (("Stop", True), ("Notification", False)):
            with self.subTest(event=event):
                hook = {"type": "command", "command": "seed-command"}
                run, report = self.run_hooks(f"effect-{event}", {event: [{"matcher": "seed-matcher", "hooks": [hook]}]})
                self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                self.assertEqual(any(effect in note for note in self.notes(report)), applies)
                self.assertEqual(effect in report["risks"][0]["explanation"], applies)
                self.assertIn(f"{event}: matcher group 1, hook 1", " ".join(self.notes(report)))
                self.assertIn("command withheld", self.hook_observations(report))
                self.assertNotIn("seed", run.stdout)

    def hook_observations(self, report):
        return " ".join(note for entry in report["catalog"] if entry["name"] == "hooks"
                        for note in entry["observations"])

    # Why: #292
    def test_each_decision_belongs_to_its_own_stop_handler(self):
        effect = "can block stopping and keep Claude working"
        group = {"matcher": "seed-matcher", "hooks": [
            {"type": "command", "command": "seed-one"},
            {"type": "command", "command": "seed-two", "async": True},
            {"type": "command", "command": "seed-three", "asyncRewake": True},
            {"type": "command", "command": "seed-four"}]}
        run, report = self.run_hooks("handlers", {"Stop": [group]})
        notes = [note for entry in report["catalog"] if entry["name"] == "hooks" for note in entry["observations"]
                 if note.startswith("Stop:")]
        self.assertEqual([effect in note for note in notes], [True, False, False, True])
        explanation = report["risks"][0]["explanation"]
        self.assertIn(f"The `Stop` hook at matcher group 1, hook 1 {effect}.", explanation)
        self.assertIn(f"The `Stop` hook at matcher group 1, hook 4 {effect}.", explanation)
        self.assertNotIn(f"hook 2 {effect}", explanation)
        self.assertNotIn(f"hook 3 {effect}", explanation)
        self.assertNotIn("seed", run.stdout)

    # Why: #292
    def test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other(self):
        stops = {"Stop": "can block stopping and keep Claude working",
                 "SubagentStop": "can block the subagent from stopping",
                 "TeammateIdle": "can keep the teammate working", "TaskCompleted": "can keep the task open",
                 "TaskCreated": "can cancel the task"}
        for event in sorted(PINNED):
            for kind in ("command", "http"):
                with self.subTest(event=event, kind=kind):
                    run, report = self.run_hooks(f"effects-{event}-{kind}", {event: [{"hooks": [self.hook(kind)]}]})
                    notes = [note for note in self.notes(report) if note.startswith(f"{event}:")]
                    supported = kind in PINNED[event]
                    expected = stops.get(event) if supported else None
                    named = [effect for effect in stops.values() if any(effect in note for note in notes)]
                    self.assertEqual(named, [expected] if expected else [])
                    if expected:
                        self.assertIn(expected, report["risks"][0]["explanation"])
                    self.assertNotIn("seed", run.stdout)

    # Why: #292
    def test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event(self):
        teammate = "can keep the teammate working"
        pinned = {("Stop", "prompt", False): "can block stopping and keep Claude working",
                  ("Stop", "agent", False): "can block stopping and keep Claude working",
                  ("SubagentStop", "prompt", False): "can block the subagent from stopping",
                  ("SubagentStop", "agent", False): "can block the subagent from stopping",
                  ("TeammateIdle", "prompt", False): None, ("TeammateIdle", "prompt", True): teammate,
                  ("TeammateIdle", "agent", False): teammate,
                  ("TaskCompleted", "prompt", False): None, ("TaskCompleted", "prompt", True): None,
                  ("TaskCompleted", "agent", False): None,
                  ("TaskCreated", "prompt", False): None, ("TaskCreated", "agent", False): None}
        phrases = ("can block stopping", "can block the subagent", "can keep the teammate", "can keep the task",
                   "can cancel the task")
        for (event, kind, on_block), expected in pinned.items():
            with self.subTest(event=event, kind=kind, continue_on_block=on_block):
                    hook = {**self.hook(kind), **({"continueOnBlock": True} if on_block else {})}
                    run, report = self.run_hooks(f"{event}-{kind}-{on_block}", {event: [{"hooks": [hook]}]})
                    notes = [note for note in self.notes(report) if note.startswith(f"{event}:")]
                    self.assertEqual(len(notes), 1)
                    self.assertEqual([phrase for phrase in phrases if phrase in notes[0]],
                                     [phrase for phrase in phrases if expected and phrase in expected])

    # Why: #292
    def test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping(self):
        root = self.root / "stop-prompt-disabled"
        root.mkdir()
        settings = {"permissions": {"defaultMode": "default"}, "disableAllHooks": True,
                    "hooks": {"Stop": [{"hooks": [self.hook("prompt")]}]}}
        home = agent_home(root, claude=json.dumps(settings))
        notes = self.notes(json.loads(run_home(home, "--format", "json", cwd=root).stdout))
        self.assertFalse(any("can block stopping" in note for note in notes))

    # Why: #292
    def test_a_disabled_stop_hook_does_not_say_it_can_block_stopping(self):
        for setting in (True, False):
            with self.subTest(disable_all_hooks=setting):
                root = self.root / f"stop-disabled-{setting}"
                root.mkdir()
                settings = {"permissions": {"defaultMode": "default"}, "disableAllHooks": setting,
                            "hooks": {"Stop": [{"hooks": [self.hook("command")]}]}}
                home = agent_home(root, claude=json.dumps(settings))
                notes = self.notes(json.loads(run_home(home, "--format", "json", cwd=root).stdout))
                self.assertEqual(any("can block stopping and keep Claude working" in note for note in notes), not setting)

    # Why: #292
    def test_a_hook_with_an_invalid_field_makes_no_effect_claim(self):
        effect = "can block stopping and keep Claude working"
        cases = {"timeout": ({"timeout": "forever"}, None), "async": ({"async": "true"}, None),
                 "asyncRewake": ({"asyncRewake": 1}, None), "matcher": ({}, 5), "valid": ({}, None)}
        for name, (fields, matcher) in cases.items():
            with self.subTest(field=name):
                group = {"hooks": [{**self.hook("command"), **fields}]}
                if matcher is not None:
                    group["matcher"] = matcher
                run, report = self.run_hooks(f"invalid-{name}", {"Stop": [group]})
                claimed = effect in report["risks"][0]["explanation"]
                self.assertEqual(claimed, name == "valid")
                self.assertEqual(any(effect in note for note in self.notes(report)), name == "valid")

    # Why: #292
    def test_an_invalid_prompt_or_agent_hook_makes_no_effect_claim(self):
        effect = "can block stopping and keep Claude working"
        for kind in ("prompt", "agent"):
            with self.subTest(kind=kind):
                hooks = {"Stop": [{"hooks": [{**self.hook(kind), "timeout": -1}, self.hook(kind)]}]}
                run, report = self.run_hooks(f"invalid-{kind}", hooks)
                self.assertEqual(run.returncode, 2)
                notes = [note for note in self.notes(report) if note.startswith("Stop:")]
                self.assertEqual(["invalid `timeout`" in note for note in notes], [True, False])
                self.assertEqual([effect in note for note in notes], [False, True])

    # Why: #292
    def test_a_wait_field_set_to_text_makes_no_effect_claim_on_any_of_the_five_events(self):
        effects = {"Stop": ("can block stopping and keep Claude working",
                            "can keep claude working when it would otherwise stop"),
                   "SubagentStop": ("can block the subagent from stopping",
                                    "can keep a subagent working when it would otherwise stop"),
                   "TeammateIdle": ("can keep the teammate working",
                                    "can tell a teammate to keep working when it would otherwise go idle"),
                   "TaskCompleted": ("can keep the task open",
                                     "can keep a task open when it would otherwise be marked complete"),
                   "TaskCreated": ("can cancel the task", "can cancel a task when it is created")}
        for event, (effect, entry) in effects.items():
            for field in ("async", "asyncRewake"):
                with self.subTest(event=event, field=field):
                    other = "asyncRewake" if field == "async" else "async"
                    hooks = {event: [{"hooks": [{**self.hook("command"), field: "true", other: True}, self.hook("command"),
                                                {**self.hook("command"), field: True}]}]}
                    run, report = self.run_hooks(f"wait-{event}-{field}", hooks)
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                    gaps = [gap for gap in report["inspection_gaps"] if f"under hooks.{event}" in gap]
                    self.assertEqual(len(gaps), 1)
                    self.assertIn(f"{field} under hooks.{event} in matcher group 1, hook 1 is not true or false",
                                  gaps[0])
                    explanation = report["risks"][0]["explanation"]
                    headline = explanation.split(". ", 1)[0]
                    self.assertIn(" 3 command hooks", headline)
                    self.assertIn(f"on `{event}` (matcher group 1, hook 1)", headline)
                    self.assertIn(f"hook 1 has an invalid `{field}`", explanation)
                    self.assertNotIn(f"hook 1 {effect}", explanation)
                    self.assertNotIn("hook 1 runs in the background", explanation)
                    self.assertIn(f"hook 2 {effect}", explanation)
                    self.assertNotIn(f"hook 3 {effect}", explanation)
                    self.assertIn("hook 3 runs in the background, so it can't block", explanation)
                    notes = [note for note in self.notes(report) if note.startswith(f"{event}:")]
                    self.assertEqual([effect in note for note in notes], [False, True, False])
                    self.assertEqual(["background" in note for note in notes], [False, False, True])
                    lone = {event: [{"hooks": [{**self.hook("command"), field: "true"}]}]}
                    run, report = self.run_hooks(f"wait-lone-{event}-{field}", lone)
                    self.assertEqual((run.returncode, [risk["rule"] for risk in report["risks"]]),
                                     (2, ["configured_program"]))
                    markdown = self.markdown(f"wait-md-{event}-{field}", hooks).lower()
                    self.assertNotIn("hook 1 runs in the background", markdown)
                    self.assertNotIn(f"hook 1 {entry}", markdown)
                    self.assertIn(f"hook 2 {entry}", markdown)
                    self.assertNotIn(f"hook 3 {entry}", markdown)
                    self.assertNotIn("seed", run.stdout)

    # Why: #292
    def test_a_stop_command_hook_gets_its_own_entry_with_the_edit(self):
        markdown = self.markdown("stop-entry", {"Stop": [{"hooks": [self.hook("command")]}]})
        self.assertIn("*Change it, one hook at a time, using a text editor:*\n\n"
                      "**Hook 1 can keep Claude working when it would otherwise stop.** If you want to stop this "
                      "check from sending Claude back to work, delete hook 1.\n\n"
                      "**Where to edit:** `~/.claude/settings.json`, under `hooks.Stop`, matcher group 1, hook 1.",
                      markdown)
        self.assertNotIn("seed", markdown)

    # Why: #292
    def test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working(self):
        markdown = self.markdown("teammate", {"TeammateIdle": [{"hooks": [
            self.hook("agent"), {**self.hook("prompt"), "continueOnBlock": True}, self.hook("prompt")]}]})
        self.assertIn("0 findings", markdown)
        entry = ("**The `TeammateIdle` hook at matcher group 1, hook {} can tell a teammate to keep working when it "
                 "would otherwise go idle.** If you want to stop this check from sending the teammate back to work, "
                 "delete that hook.\n\n    **Where to edit:** `~/.claude/settings.json`, under `hooks.TeammateIdle`, "
                 "matcher group 1, hook {}.")
        self.assertIn(entry.format(1, 1), markdown)
        self.assertIn(entry.format(2, 2), markdown)
        self.assertNotIn("hook 3 can tell a teammate", markdown)
        self.assertNotIn("seed", markdown)

    # Why: #292
    def test_a_disabled_teammate_hook_gets_no_entry(self):
        root = self.root / "teammate-off"
        root.mkdir()
        settings = {"permissions": {"defaultMode": "default"}, "disableAllHooks": True,
                    "hooks": {"TeammateIdle": [{"hooks": [self.hook("agent")]}]}}
        markdown = run_home(agent_home(root, claude=json.dumps(settings)), cwd=root).stdout
        self.assertIn("turned off by disableAllHooks", markdown)
        self.assertNotIn("can tell a teammate to keep working", markdown)

    def scan(self, home, *args):
        run = run_home(home, "--agent", "claude", "--format", "json", *args, cwd=home)
        markdown = run_home(home, "--agent", "claude", *args, cwd=home)
        self.assertEqual(markdown.returncode, run.returncode, markdown.stderr)
        return json.loads(run.stdout), how_lines(markdown.stdout)

    def test_a_hook_that_can_keep_work_going_cites_the_goal_loop_as_a_related_case(self):
        cited = {"command": ["I13", "I14", "I19", "I33", "I52"], "http": ["I15", "I21", "I52"]}
        cases = [(event, kind, where) for event in ("Stop", "SubagentStop", "TeammateIdle")
                 for kind in cited for where in ("settings", "plugin")]
        for event, kind, where in cases:
            with self.subTest(event=event, kind=kind, where=where):
                hooks = {event: [{"hooks": [self.hook(kind)]}]}
                folder = self.root / f"related-{event}-{kind}-{where}"
                folder.mkdir()
                home = (agent_home(folder, claude=json.dumps({**BASE, "hooks": hooks})) if where == "settings"
                        else plugin_home(folder, BASE, hooks))
                report, hows = self.scan(home)
                self.assertEqual([risk["incidents"] for risk in report["risks"]], [cited[kind]])
                self.assertEqual(len(hows), 1)
                self.assertIn(RELATED, hows[0])
                self.assertIn("[I52](", hows[0])
                self.assertTrue(hows[0].endswith("(reported, not verified)."), hows[0])

    def test_a_hook_that_cannot_keep_work_going_cites_no_goal_loop(self):
        cases = {"SessionStart": {"SessionStart": [{"hooks": [self.hook("command")]}]},
                 "TaskCompleted": {"TaskCompleted": [{"hooks": [self.hook("command")]}]},
                 "TaskCreated": {"TaskCreated": [{"hooks": [self.hook("command")]}]},
                 "async Stop": {"Stop": [{"hooks": [{**self.hook("command"), "async": True}]}]},
                 "asyncRewake SubagentStop": {"SubagentStop": [{"hooks": [{**self.hook("command"),
                                                                           "asyncRewake": True}]}]},
                 "asyncRewake TeammateIdle": {"TeammateIdle": [{"hooks": [{**self.hook("command"),
                                                                           "asyncRewake": True}]}]},
                 "invalid asyncRewake Stop": {"Stop": [{"hooks": [{**self.hook("command"), "asyncRewake": True,
                                                                   "timeout": "seed"}]}]},
                 "asyncRewake Stop with if": {"Stop": [{"hooks": [{**self.hook("command"), "asyncRewake": True,
                                                                   "if": "Bash(*)"}]}],
                                              "SessionStart": [{"hooks": [self.hook("command")]}]}}
        for name, hooks in cases.items():
            with self.subTest(case=name):
                folder = self.root / f"unrelated-{name.replace(' ', '-')}"
                folder.mkdir()
                report, hows = self.scan(agent_home(folder, claude=json.dumps({**BASE, "hooks": hooks})))
                self.assertEqual([risk["incidents"] for risk in report["risks"]], [["I13", "I14", "I19", "I33"]])
                self.assertEqual(len(hows), 1)
                self.assertNotIn("/goal", hows[0])
                self.assertNotIn("I52", hows[0])

    def test_an_async_rewake_stop_hook_says_it_can_wake_claude_and_cites_the_goal_loop(self):
        wake = "can wake Claude after Claude stops, which starts another turn."
        background = "runs in the background, so it can't block, approve or rewrite the call."
        cases = {"asyncRewake": {"asyncRewake": True}, "async and asyncRewake": {"async": True, "asyncRewake": True}}
        for (name, fields), where in [(case, where) for case in cases.items() for where in ("settings", "plugin")]:
            with self.subTest(case=name, where=where):
                hooks = {"Stop": [{"hooks": [{**self.hook("command"), **fields}]}]}
                folder = self.root / f"rewake-{name.replace(' ', '-')}-{where}"
                folder.mkdir()
                home = (agent_home(folder, claude=json.dumps({**BASE, "hooks": hooks})) if where == "settings"
                        else plugin_home(folder, BASE, hooks))
                report, hows = self.scan(home)
                self.assertEqual([risk["incidents"] for risk in report["risks"]],
                                 [["I13", "I14", "I19", "I33", "I52"]])
                explanation = report["risks"][0]["explanation"]
                self.assertIn(f"The `Stop` hook at matcher group 1, hook 1 {background} It {wake}", explanation)
                self.assertNotIn("can block stopping", explanation)
                markdown = run_home(home, "--agent", "claude", cwd=home).stdout
                self.assertIn(f"hook 1 {background} It {wake}", markdown)
                self.assertNotIn("can block stopping", markdown)
                self.assertEqual(len(hows), 1)
                self.assertIn(RELATED, hows[0])
                self.assertIn("[I52](", hows[0])
                self.assertNotIn("seed-command", markdown)

    # Why: #873
    def test_an_async_rewake_stop_hook_shows_the_wake_in_the_setting_and_setup(self):
        hook = {**self.hook("command"), "asyncRewake": True}
        summary = "Stop: matcher group 1, hook 1; runs in the background; can't approve or block; may wake Claude"
        for name, event, fields, disabled in (
                ("rewake", "Stop", hook, False), ("off", "Stop", hook, True),
                ("async", "Stop", {**self.hook("command"), "async": True}, False),
                ("invalid", "Stop", {**hook, "timeout": "seed"}, False),
                ("never", "Stop", {**hook, "if": "Bash(*)"}, False),
                ("subagent", "SubagentStop", hook, False), ("idle", "TeammateIdle", hook, False)):
            with self.subTest(name):
                root = self.root / name
                root.mkdir()
                settings = {**BASE, "hooks": {event: [{"hooks": [fields]}]}, "disableAllHooks": disabled}
                home = agent_home(root, claude=json.dumps(settings))
                markdown = run_home(home, "--agent", "claude").stdout
                if name == "rewake":
                    self.assertIn("setting `settings-1:hooks` = `command withheld; " + summary, markdown)
                    self.assertIn("- `hooks`: command withheld, " + summary, markdown)
                else:
                    self.assertIn(f"{event}: matcher group 1, hook 1", markdown)
                    self.assertNotIn("wake Claude", markdown)

    def test_an_async_rewake_stop_hook_beside_another_gets_an_entry_saying_it_can_wake_claude(self):
        markdown = self.markdown("rewake-entry", {"Stop": [{"hooks": [
            {**self.hook("command"), "asyncRewake": True}, self.hook("command")]}]})
        self.assertIn("**Hook 1 runs in the background on `Stop`.** It can't block, approve or rewrite the call. "
                      "It can wake Claude after Claude stops, which starts another turn. To stop it, delete hook 1.",
                      markdown)
        self.assertEqual(markdown.count("can wake Claude"), 4)
        self.assertNotIn("seed-command", markdown)

    def test_an_async_rewake_hook_on_subagent_stop_or_teammate_idle_says_nothing_about_waking(self):
        for event in ("SubagentStop", "TeammateIdle"):
            with self.subTest(event=event):
                hooks = {event: [{"hooks": [{**self.hook("command"), "asyncRewake": True}]}]}
                folder = self.root / f"rewake-other-{event}"
                folder.mkdir()
                home = agent_home(folder, claude=json.dumps({**BASE, "hooks": hooks}))
                report, _ = self.scan(home)
                self.assertNotIn("can wake Claude", report["risks"][0]["explanation"])
                self.assertNotIn("can wake Claude", run_home(home, "--agent", "claude", cwd=home).stdout)

    def test_a_stop_hook_turned_off_by_disable_all_hooks_cites_no_goal_loop(self):
        folder = self.root / "related-disabled"
        folder.mkdir()
        settings = {**BASE, "disableAllHooks": True, "hooks": {"Stop": [{"hooks": [self.hook("command")]}]}}
        home = agent_home(folder, claude=json.dumps(settings))
        report, hows = self.scan(home)
        self.assertEqual(report["risks"], [])
        self.assertEqual(hows, [])
        markdown = run_home(home, "--agent", "claude", cwd=home).stdout
        self.assertNotIn("I52", markdown)
        self.assertNotIn("/goal", markdown)

    def test_the_saved_page_cites_the_goal_loop_for_a_stop_hook(self):
        settings = self.root / "settings.json"
        settings.write_text(json.dumps({**BASE, "hooks": {"Stop": [{"hooks": [{"type": "command",
                                                                                 "command": "echo hi"}]}]}}),
                            encoding="utf-8")
        checkout = copy_checkout(self.root / "checkout")
        saved = run_checkout(checkout, "--agent", "claude", "--config", str(settings), "--save", cwd=self.root)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        page = (checkout / "stay-safe-report.html").read_text(encoding="utf-8")
        text = " ".join(html.unescape(re.sub("<[^>]+>", "", page.replace("<code>", "`")
                                             .replace("</code>", "`"))).split())
        self.assertIn(RELATED, text)
        self.assertIn(f"{RELATED} I13, I14, I19, I33, I52 (reported, not verified).", text)

    def scan_setup(self, home):
        report = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=home).stdout)
        markdown = run_home(home, "--agent", "claude", cwd=home).stdout
        return report, markdown.partition("## Claude Code setup")[2].partition("## Claude Code sources")[0]

    def test_a_prompt_or_agent_hook_that_can_keep_work_going_cites_the_goal_loop(self):
        cases = [(event, kind, where) for event in ("Stop", "SubagentStop", "TeammateIdle")
                 for kind in ("prompt", "agent") for where in ("settings", "plugin")]
        for event, kind, where in cases:
            with self.subTest(event=event, kind=kind, where=where):
                hook = {**self.hook(kind), **({"continueOnBlock": True} if (event, kind) == ("TeammateIdle", "prompt")
                                              else {})}
                hooks = {event: [{"hooks": [hook]}]}
                folder = self.root / f"model-related-{event}-{kind}-{where}"
                folder.mkdir()
                home = (agent_home(folder, claude=json.dumps({**BASE, "hooks": hooks})) if where == "settings"
                        else plugin_home(folder, BASE, hooks))
                report, setup = self.scan_setup(home)
                self.assertEqual(report["risks"], [])
                entries = [entry for entry in report["catalog"] if entry["name"] == f"hooks.{kind}"]
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0]["incidents"], ["I52"])
                link = report["incident_links"]["I52"]
                self.assertIn("#i52-unattended-goal-loop-used-most-of-a-days-usage", link)
                lines = setup.splitlines()
                effect = next(number for number, line in enumerate(lines)
                              if line.startswith(f"  - **The `{event}` hook at matcher group 1, hook 1 "))
                how = f"    *How it has gone wrong:* {RELATED} [I52]({link}) (reported, not verified)."
                self.assertEqual([line for line in lines if "/goal" in line], [how])
                self.assertGreater(lines.index(how), effect)
                self.assertNotIn("seed prompt", setup)

    def test_a_prompt_or_agent_hook_that_cannot_keep_work_going_cites_no_goal_loop(self):
        cases = {"PreToolUse prompt": ({"PreToolUse": [{"hooks": [self.hook("prompt")]}]}, False, "hooks.prompt"),
                 "PreToolUse agent": ({"PreToolUse": [{"hooks": [self.hook("agent")]}]}, False, "hooks.agent"),
                 "TaskCompleted prompt": ({"TaskCompleted": [{"hooks": [self.hook("prompt")]}]}, False,
                                          "hooks.prompt"),
                 "TaskCompleted agent": ({"TaskCompleted": [{"hooks": [self.hook("agent")]}]}, False, "hooks.agent"),
                 "TeammateIdle prompt": ({"TeammateIdle": [{"hooks": [self.hook("prompt")]}]}, False,
                                         "hooks.prompt"),
                 "disabled Stop prompt": ({"Stop": [{"hooks": [self.hook("prompt")]}]}, True, "hooks.prompt")}
        for name, (hooks, disabled, entry_name) in cases.items():
            with self.subTest(case=name):
                folder = self.root / f"model-unrelated-{name.replace(' ', '-')}"
                folder.mkdir()
                settings = {**BASE, **({"disableAllHooks": True} if disabled else {}), "hooks": hooks}
                report, setup = self.scan_setup(agent_home(folder, claude=json.dumps(settings)))
                entries = [entry for entry in report["catalog"] if entry["name"] == entry_name]
                self.assertEqual(len(entries), 1)
                self.assertEqual(any("turned off by disableAllHooks" in note for note in entries[0]["observations"]),
                                 disabled)
                self.assertIn(f"- `{entry_name}`:", setup)
                self.assertNotIn("incidents", entries[0])
                self.assertNotIn("I52", report["incident_links"])
                self.assertNotIn("I52", setup)
                self.assertNotIn("/goal", setup)


def how_lines(markdown):
    return [line for line in markdown.splitlines() if line.startswith("*How it has gone wrong:*")]
