import json
import subprocess
from html import unescape

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section, hang_guard

INCIDENT = "https://github.com/chalkbadger/stay-safe/blob/main/incidents/session-810058.md"
UPSTREAM_REPORT = "https://github.com/anthropics/claude-code/issues/118863"
DELIVERY_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                 "docs/cross-session-messaging.md#L19-L67")
INBOUND_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                "docs/cross-session-messaging.md#L204-L219")
FORMATS = ("markdown", "plain", "html", "json")
CAN_START = "A message from another of your sessions can start a turn while you're away"
HOLD_ADVICE = 'set crossSessionInbound to "hold" in your user settings'
HOLD = "Claude Code shows a notice for each message instead of delivering it."
REFUSE = "Claude Code drops each message."
UNRECOGNIZED = "v2.1.248 or later holds messages while it's present"


class InboundMessages(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def setup(self, report, output):
        result = render(report, output)
        if output == "json":
            report = json.loads(result)
            notes = [note for entry in report["catalog"] if entry["name"] == "crossSessionInbound"
                     for note in entry["observations"]]
            notes.extend(report.get("cross_session_inbound_defaults", {}).values())
            return " ".join(notes).replace("`", "")
        if output == "markdown":
            result = section(result, "Claude Code setup")
        elif output == "plain":
            result = result.split("Claude Code setup", 1)[1]
        else:
            result = result.split('id="claude-code-setup"', 1)[1]
            result = unescape(result.replace("<code>", "").replace("</code>", ""))
        return result.replace("`", "")

    # Why: #1030
    def test_accept_explains_turns_and_hold_in_four_formats(self):
        report = self.selected({"crossSessionInbound": "accept"})
        for output in FORMATS:
            with self.subTest(output=output):
                setup = self.setup(report, output)
                self.assertIn(CAN_START, setup, f"{INCIDENT} · {UPSTREAM_REPORT} · {DELIVERY_DOCS}")
                self.assertIn(HOLD_ADVICE, setup, INBOUND_DOCS)

    # Why: #1347
    def test_prompting_modes_without_peer_warning_omit_unset_note_in_four_formats(self):
        for mode in (None, "default", "acceptEdits", "plan", "auto"):
            data = {} if mode is None else {"permissions": {"defaultMode": mode, "allow": ["Bash(*)"]}}
            report = self.selected(data)
            self.assertNotIn("auto_mode_peer_messages", [risk["rule"] for risk in report["risks"]])
            for output in FORMATS:
                with self.subTest(mode=mode, output=output):
                    setup = self.setup(report, output)
                    self.assertNotIn("crossSessionInbound: unset", setup)
                    self.assertNotIn(CAN_START, setup)
                    self.assertNotIn(HOLD_ADVICE, setup)
                    if output == "json":
                        self.assertNotIn("cross_session_inbound_defaults", json.loads(render(report, output)))

    # Why: #1210
    def test_peer_finding_replaces_hold_advice_in_four_formats(self):
        permissions = {"defaultMode": "auto", "allow": ["Bash(npm test)"]}
        for inbound in ({}, {"crossSessionInbound": "accept"}):
            report = self.selected({"permissions": permissions, **inbound})
            for output in FORMATS:
                with self.subTest(inbound=inbound, output=output):
                    rendered = render(report, output)
                    if output == "json":
                        rules = [risk["rule"] for risk in json.loads(rendered)["risks"]]
                        self.assertIn("auto_mode_peer_messages", rules)
                    else:
                        advice = unescape(rendered).replace("`", "").replace("<code>", "").replace("</code>", "")
                        self.assertIn('set crossSessionInbound to "refuse"', advice)
                    setup = self.setup(report, output)
                    self.assertNotIn(HOLD_ADVICE, setup)
                    self.assertIn(f"{CAN_START}.", setup, DELIVERY_DOCS)

    # Why: #1210
    def test_bypass_without_peer_warning_keeps_hold_advice(self):
        report = self.selected({"permissions": {"defaultMode": "bypassPermissions"}})
        self.assertNotIn("auto_mode_peer_messages", [risk["rule"] for risk in report["risks"]])
        for output in FORMATS:
            with self.subTest(output=output):
                setup = self.setup(report, output)
                self.assertIn(CAN_START, setup, INBOUND_DOCS)
                self.assertIn(HOLD_ADVICE, setup, INBOUND_DOCS)
        markdown = section(render(report, "markdown"), "Claude Code setup")
        self.assertIn("- `crossSessionInbound`: unset. A message from another of your sessions can start a turn "
                      "while you're away — for a notice instead, set `crossSessionInbound` to `\"hold\"` in your "
                      "user settings.", markdown.splitlines())

    # Why: #1347
    def test_discovery_keeps_unset_hold_advice_when_user_settings_select_bypass(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"bypassPermissions"}}')
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        self.config('{"permissions":{"allow":["Read(./ordinary/**)"]}}', "project/.claude/settings.json")
        subprocess.run(["git", "init", "-q", str(project)], check=True, timeout=hang_guard())
        expected = (f"{CAN_START} — for a notice instead, set `crossSessionInbound` "
                    'to `"hold"` in your user settings.')
        markdown = run_home(home, "--agent", "claude", cwd=project)
        self.assertEqual(markdown.returncode, 2, markdown.stderr)
        setup = section(markdown.stdout, "Claude Code setup")
        user_settings, _ = setup.split("**Settings file `.claude/settings.json`", 1)
        self.assertIn(f"- `crossSessionInbound`: unset. {expected}", user_settings.splitlines())
        raw = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        self.assertEqual(raw.returncode, 2, raw.stderr)
        self.assertEqual(json.loads(raw.stdout).get("cross_session_inbound_defaults"), {"settings-1": expected})

    # Why: #1210
    def test_only_snapshot_with_peer_finding_shows_unset_note(self):
        home = agent_home(self.root)
        with_rule = self.config('{"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test)"]}}', "with-rule.json")
        without_rule = self.config('{"permissions": {"defaultMode": "auto"}}', "without-rule.json")
        run = run_home(home, "--agent", "claude", "--config", str(without_rule), "--config", str(with_rule),
                       "--format", "json")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        warned = [risk["entry"] for risk in report["risks"] if risk["rule"] == "auto_mode_peer_messages"]
        self.assertEqual(warned, ["settings-2:permissions.defaultMode"])
        self.assertEqual(report["cross_session_inbound_defaults"], {"settings-2": f"{CAN_START}."})

    # Why: #1347
    def test_rendered_unset_note_belongs_to_the_snapshot_with_the_finding(self):
        report = self.selected({"permissions": {"defaultMode": "auto"}},
                               {"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test)"]}})
        for output in ("markdown", "plain", "html"):
            with self.subTest(output=output):
                setup = self.setup(report, output)
                without, with_finding = setup.split("settings-2", 1)
                self.assertIn("settings-1", without)
                self.assertNotIn("crossSessionInbound: unset", without)
                self.assertNotIn(CAN_START, without)
                self.assertIn(f"{CAN_START}.", with_finding)
                self.assertNotIn(HOLD_ADVICE, with_finding)

    # Why: #1030
    def test_hold_and_refuse_explain_what_happens_in_four_formats(self):
        for value, expected in (("hold", HOLD), ("refuse", REFUSE)):
            report = self.selected({"crossSessionInbound": value})
            for output in FORMATS:
                with self.subTest(value=value, output=output):
                    setup = self.setup(report, output)
                    self.assertIn(expected, setup, INBOUND_DOCS)
                    self.assertNotIn(CAN_START, setup)

    # Why: #1030
    def test_discovery_with_no_settings_files_omits_unset_note(self):
        home = agent_home(self.root)
        (home / ".claude").mkdir()
        project = self.root / "project"
        project.mkdir()
        subprocess.run(["git", "init", "-q", str(project)], check=True, timeout=hang_guard())
        run = run_home(home, "--agent", "claude", cwd=project)
        self.assertNotIn(CAN_START, section(run.stdout, "Claude Code setup"), DELIVERY_DOCS)
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=project)
        self.assertNotIn("cross_session_inbound_defaults", json.loads(run.stdout))

    # Why: #1210
    def test_discovery_peer_finding_replaces_hold_advice(self):
        home = agent_home(self.root, claude='{"permissions": {"defaultMode": "auto"}}')
        (self.root / ".claude").mkdir()
        self.config('{"permissions": {"allow": ["Bash(npm test)"]}}', ".claude/settings.json")
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertIn("auto_mode_peer_messages", [risk["rule"] for risk in report["risks"]])
        self.assertEqual(list(report["cross_session_inbound_defaults"].values()), [f"{CAN_START}."])

    # Why: #1030
    def test_discovery_stops_the_turn_note_when_project_settings_stop_delivery(self):
        user = self.config("{}", "user.json")
        project = self.config("{}", "project.json")
        sources = {"settings-1": "user settings", "settings-2": ".claude/settings.json"}
        for user_value in ({}, {"crossSessionInbound": "accept"}):
            user.write_text(json.dumps(user_value), encoding="utf-8")
            for project_value, expected in (("hold", HOLD), ("refuse", REFUSE), ("private", UNRECOGNIZED)):
                with self.subTest(user=user_value, project=project_value):
                    project.write_text(json.dumps({"crossSessionInbound": project_value}), encoding="utf-8")
                    report = inspect([user, project], discovered=True, scopes=("user", "project"),
                                     discovered_files=sources.copy(), cloud=True)
                    setup = self.setup(report, "markdown")
                    self.assertNotIn(CAN_START, setup)
                    self.assertIn(expected, setup, INBOUND_DOCS)

    # Why: #1030
    def test_separate_files_keep_their_own_inbound_message_notes(self):
        report = self.selected({}, {"crossSessionInbound": "hold"}, {"crossSessionInbound": "private"})
        by_source = {entry["source"]: " ".join(entry["observations"]) for entry in report["catalog"]
                     if entry["name"] == "crossSessionInbound"}
        defaults = report.get("cross_session_inbound_defaults", {})
        self.assertEqual(defaults, {})
        self.assertIn(HOLD, by_source["settings-2"])
        self.assertIn(UNRECOGNIZED, by_source["settings-3"])
        self.assertNotIn(CAN_START, by_source["settings-2"])
        self.assertNotIn(CAN_START, by_source["settings-3"])

    # Why: #1030
    def test_setup_notes_leave_findings_and_exit_status_as_on_main(self):
        home = agent_home(self.root)
        selected = self.root / "settings.json"
        selected.write_text("{}", encoding="utf-8")
        args = ("--agent", "claude", "--config", str(selected), "--format", "json")
        baseline = run_home(home, *args)
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        for data, note in (({}, None), ({"crossSessionInbound": "accept"}, CAN_START),
                           ({"crossSessionInbound": "hold"}, HOLD), ({"crossSessionInbound": "refuse"}, REFUSE),
                           ({"crossSessionInbound": "private"}, UNRECOGNIZED)):
            with self.subTest(data=data):
                selected.write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, *args)
                self.assert_same_findings_and_status(baseline, run)
                report = json.loads(run.stdout)
                if note is None:
                    self.assertNotIn("cross_session_inbound_defaults", report)
                else:
                    self.assertIn(note, self.setup(report, "json"))
