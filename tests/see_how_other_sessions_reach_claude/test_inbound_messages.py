import json
import subprocess
from html import unescape

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home, section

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
    def test_unset_and_accept_explain_turns_and_hold_in_four_formats(self):
        for data in ({}, {"crossSessionInbound": "accept"}):
            report = self.selected(data)
            for output in FORMATS:
                with self.subTest(data=data, output=output):
                    setup = self.setup(report, output)
                    self.assertIn(CAN_START, setup, f"{INCIDENT} · {UPSTREAM_REPORT} · {DELIVERY_DOCS}")
                    self.assertIn(HOLD_ADVICE, setup, INBOUND_DOCS)

        markdown = section(render(self.selected({}), "markdown"), "Claude Code setup")
        self.assertIn("- `crossSessionInbound`: unset. A message from another of your sessions can start a turn "
                      "while you're away — for a notice instead, set `crossSessionInbound` to `\"hold\"` in your "
                      "user settings.", markdown.splitlines())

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
    def test_auto_without_narrow_rules_and_bypass_keep_hold_advice(self):
        for mode in ("auto", "bypassPermissions"):
            report = self.selected({"permissions": {"defaultMode": mode}})
            for output in FORMATS:
                with self.subTest(mode=mode, output=output):
                    setup = self.setup(report, output)
                    self.assertIn(CAN_START, setup, INBOUND_DOCS)
                    self.assertIn(HOLD_ADVICE, setup, INBOUND_DOCS)

    # Why: #1210
    def test_peer_finding_only_replaces_advice_in_its_own_snapshot(self):
        home = agent_home(self.root)
        with_rule = self.config('{"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test)"]}}', "with-rule.json")
        without_rule = self.config('{"permissions": {"defaultMode": "auto"}}', "without-rule.json")
        run = run_home(home, "--agent", "claude", "--config", str(without_rule), "--config", str(with_rule),
                       "--format", "json")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        warned = [risk["entry"] for risk in report["risks"] if risk["rule"] == "auto_mode_peer_messages"]
        self.assertEqual(warned, ["settings-2:permissions.defaultMode"])
        defaults = report["cross_session_inbound_defaults"]
        self.assertIn(HOLD_ADVICE, defaults["settings-1"].replace("`", ""))
        self.assertEqual(defaults["settings-2"], f"{CAN_START}.")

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
    def test_discovery_with_no_settings_files_explains_turns(self):
        home = agent_home(self.root)
        (home / ".claude").mkdir()
        project = self.root / "project"
        project.mkdir()
        subprocess.run(["git", "init", "-q", str(project)], check=True, timeout=10)
        run = run_home(home, "--agent", "claude", cwd=project)
        self.assertIn(CAN_START, section(run.stdout, "Claude Code setup"), DELIVERY_DOCS)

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
        self.assertIn(CAN_START, defaults.get("settings-1", ""))
        self.assertEqual(set(defaults), {"settings-1"})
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
        for data, note in (({}, CAN_START), ({"crossSessionInbound": "accept"}, CAN_START),
                           ({"crossSessionInbound": "hold"}, HOLD), ({"crossSessionInbound": "refuse"}, REFUSE),
                           ({"crossSessionInbound": "private"}, UNRECOGNIZED)):
            with self.subTest(data=data):
                selected.write_text(json.dumps(data), encoding="utf-8")
                run = run_home(home, *args)
                self.assert_same_findings_and_status(baseline, run)
                self.assertIn(note, self.setup(json.loads(run.stdout), "json"))
