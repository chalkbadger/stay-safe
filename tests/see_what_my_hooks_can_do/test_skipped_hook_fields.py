import json

from tests.support import ConfigCase, agent_home, run_home


HOOKS = {
    "command": {"command": "private-command"},
    "http": {"url": "https://private.example"},
    "mcp_tool": {"server": "private-server", "tool": "private-tool"},
    "prompt": {"prompt": "private-prompt"},
    "agent": {"prompt": "private-agent"},
}
FIELDS = {
    "once": (set(HOOKS), "yes", False, "true or false"),
    "statusMessage": (set(HOOKS), 5, "private-message", "text"),
    "shell": ({"command"}, "zsh", "bash", "powershell"),
    "headers": ({"http"}, "X-Synthetic: v", {"X-Private": "private-value"}, "text values"),
    "allowedEnvVars": ({"http"}, "SYNTHETIC_VAR", ["PRIVATE_VAR"], "list"),
    "input": ({"mcp_tool"}, "x", {"private-key": [1, False]}, "object"),
    "model": ({"prompt", "agent"}, 5, "private-model", "text"),
}
OBSERVED = {"command": {"once", "shell", "statusMessage"}, "http": {"headers", "allowedEnvVars"},
            "mcp_tool": {"input"}, "prompt": {"model"}, "agent": set()}


class SkippedHookFields(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root)
        settings_dir = self.root / ".claude"
        settings_dir.mkdir()
        self.settings = settings_dir / "settings.json"

    def scan(self, hooks, event="PreToolUse", disabled=False, output="json", cloud=False, permissions=None, **other_settings):
        settings = {"permissions": {"defaultMode": "default", **(permissions or {})}, "disableAllHooks": disabled,
                    "hooks": {event: [{"hooks": hooks}]}, **other_settings}
        self.settings.write_text(json.dumps(settings), encoding="utf-8")
        run = run_home(self.home, "--agent", "claude", "--format", output, cwd=self.root,
                       CLAUDE_CODE_REMOTE="true" if cloud else "")
        self.assertNotIn("private-", run.stdout)
        self.assertNotIn("PRIVATE_VAR", run.stdout)
        self.assertNotIn("X-Private", run.stdout)
        if output == "json":
            return run.returncode, json.loads(run.stdout)
        return run.stdout

    def hook(self, kind, **fields):
        return {"type": kind, **HOOKS[kind], **fields}

    # Why: #263
    def test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types(self):
        for field, (kinds, invalid, valid, repair) in FIELDS.items():
            for kind in sorted(kinds):
                with self.subTest(field=field, kind=kind):
                    status, report = self.scan([self.hook(kind, **{field: invalid})])
                    gaps = [gap for gap in report["inspection_gaps"] if f"{field} under hooks.PreToolUse" in gap]
                    self.assertEqual(len(gaps), 1)
                    self.assertIn("matcher group 1, hook 1", gaps[0])
                    self.assertIn(repair, gaps[0])
                    self.assertEqual(status, 2)
                    rule = {"command": ["configured_program"], "http": ["network_access"]}.get(kind, [])
                    self.assertEqual([risk["rule"] for risk in report["risks"]], rule)
                    entry = next(entry for entry in report["catalog"] if entry["kind"] == "hook")
                    note = " ".join(entry["observations"])
                    self.assertIn(f"invalid `{field}`", note)
                    self.assertEqual("skipped such a hook in our test" in note, field in OBSERVED[kind])
                    self.assertEqual("can't tell whether Claude Code runs it" in note, field not in OBSERVED[kind])
                    for phrase in ("can approve", "can block", "can read and search", "call a tool on an MCP server"):
                        self.assertNotIn(phrase, json.dumps(report))

    # Why: #263
    def test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field(self):
        for kind in HOOKS:
            permissions = {"allow": ["WebFetch(domain:example.org)"]}
            baseline_status, baseline = self.scan([self.hook(kind)], permissions=permissions)
            self.assertTrue(any(risk["rule"] == "network_access" for risk in baseline["risks"]))
            for field, (kinds, invalid, valid, repair) in FIELDS.items():
                with self.subTest(field=field, kind=kind):
                    repaired = self.hook(kind, **{field: valid if kind in kinds else invalid})
                    status, report = self.scan([repaired], permissions=permissions)
                    self.assertEqual(report["risks"], baseline["risks"])
                    self.assertEqual(report["inspection_gaps"], baseline["inspection_gaps"])
                    self.assertEqual(report["catalog"], baseline["catalog"])
                    self.assertEqual(status, baseline_status)
            if kind == "command":
                _, alternate = self.scan([self.hook(kind, shell="powershell", once=True)], permissions=permissions)
                self.assertEqual(alternate["inspection_gaps"], baseline["inspection_gaps"])
            if kind == "mcp_tool":
                self.assertTrue(any("server" in gap and "MCP" in gap for gap in baseline["inspection_gaps"]))
                _, invalid_report = self.scan([self.hook(kind, input="x")])
                self.assertTrue(any("server" in gap and "MCP" in gap for gap in invalid_report["inspection_gaps"]))

    # Why: #263
    def test_container_fields_check_members_and_allow_empty_containers(self):
        for field, invalid, valid in (("headers", {"X-Private": 2}, {}), ("allowedEnvVars", [2], [])):
            with self.subTest(field=field):
                _, report = self.scan([self.hook("http", **{field: invalid})])
                self.assertTrue(any(f"{field} under hooks." in gap for gap in report["inspection_gaps"]))
                _, report = self.scan([self.hook("http", **{field: valid})])
                self.assertFalse(any(f"{field} under hooks." in gap for gap in report["inspection_gaps"]))

    # Why: #263
    def test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit(self):
        hooks = [self.hook("command", shell="zsh", **{"async": True, "if": "Bash"}), self.hook("command")]
        for cloud in (False, True):
            with self.subTest(cloud=cloud):
                report = self.scan(hooks, output="markdown", cloud=cloud)
                self.assertIn("Hook 1 has an invalid `shell`", report)
                self.assertIn("powershell", report)
                self.assertIn(".claude/settings.json`", report)
                self.assertIn("matcher group 1, hook 1", report)
                self.assertIn("Hook 2 can run before Claude uses a tool", report)
                if not cloud:
                    self.assertIn("runs valid hooks from a project", report)
                for phrase in ("runs 2 command hooks", "can run 2 command hooks", "runs in the background",
                               "runs only for matching", "runs only for tool calls", "runs them from a project",
                               "is what it runs", "trust the command it runs"):
                    self.assertNotIn(phrase, report)

    # Why: #263
    def test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix(self):
        invalid = self.hook("command", shell="zsh")
        pair = self.scan([invalid, self.hook("command")], output="markdown")
        overview, details = pair.split("## Claude Code findings", 1)
        self.assertIn("1. [Attempt to run command hooks](#claude-code-finding-1)", overview)
        self.assertIn("### Claude Code finding 1\n\n**Hook 2 can block or change a matching tool call, "
                      "or approve it without asking you.**", details)
        self.assertIn("Hook 1 has an invalid `shell`.** In our test, Claude Code skipped a command hook", details)
        self.assertIn("If you don’t want this program reviewing those calls, remove hook 2 from the first group "
                      "under `hooks.PreToolUse`.", details)
        after = self.scan([invalid], output="markdown")
        self.assertNotIn("approve", after.split("## Claude Code findings", 1)[0])
        self.assertNotIn("reviewing those calls", after)
        self.assertIn("Hook 1 has an invalid `shell`", after)
        self.assertIn("Not checked: `shell`", after)

    # Why: #263
    def test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls(self):
        for kind, fields in (("http", {"headers": 1}), ("mcp_tool", {"input": 1})):
            with self.subTest(kind=kind):
                report = self.scan([self.hook(kind, **fields)], output="markdown")
                self.assertIn("matcher group 1, hook 1", report)
                self.assertIn("configured", report.lower())
                self.assertIn("server" if kind == "mcp_tool" else "`url`", report)
                for phrase in ("sends each matching event", "the address it sends to", "They call a tool",
                               "which call a tool", "Claude Code runs it from a project"):
                    self.assertNotIn(phrase.lower(), report.lower())

        mixed = self.scan([self.hook("http", headers=1), self.hook("http")], output="markdown",
                          allowedHttpHookUrls=["https://private.example"])
        self.assertIn("Hook 2 can run before Claude uses a tool", mixed)
        self.assertIn("which configured addresses `allowedHttpHookUrls` permits", mixed)
        self.assertNotIn("Claude Code sends each matching event", mixed)

    # Why: #263
    def test_disabled_hook_keeps_its_repair_without_a_runtime_note(self):
        report = self.scan([self.hook("agent", model=5)], disabled=True, output="markdown")
        self.assertIn("turned off by disableAllHooks", report)
        self.assertIn("Not checked: `model`", report)
        for phrase in ("skipped such a hook", "whether Claude Code runs it", "can block the call", "can read and search"):
            self.assertNotIn(phrase, report)

    # Why: #263
    def test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate(self):
        _, report = self.scan([self.hook("http", headers=2, once="yes")])
        entry = next(entry for entry in report["catalog"] if entry["kind"] == "hook")
        notes = " ".join(entry["observations"])
        self.assertIn("invalid `headers`: Claude Code skipped such a hook in our test", notes)
        self.assertIn("invalid `once`: stay-safe can't tell whether Claude Code runs it", notes)
        explanation = report["risks"][0]["explanation"]
        self.assertIn("invalid `headers`, and Claude Code skipped such a hook in our test", explanation)
        self.assertIn("invalid `once`", explanation)
        self.assertIn("can't tell whether Claude Code runs it", explanation)

    # Why: #263
    def test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent(self):
        hooks = [self.hook("prompt", model=5), self.hook("agent", model=5)]
        for disabled in (False, True):
            with self.subTest(disabled=disabled):
                sarif = json.loads(self.scan(hooks, disabled=disabled, output="sarif"))
                notes = sarif["runs"][0]["invocations"][0]["toolExecutionNotifications"]
                gaps = [note["message"]["text"] for note in notes if "model under hooks.PreToolUse" in note["message"]["text"]]
                self.assertTrue(gaps)
                if disabled:
                    self.assertTrue(all("skipped" not in gap and "whether Claude Code runs" not in gap for gap in gaps))
                else:
                    self.assertTrue(any("hook 1 " in gap and "skipped" in gap for gap in gaps))
                    self.assertTrue(any("hook 2 " in gap and "can't tell whether Claude Code runs" in gap for gap in gaps))
