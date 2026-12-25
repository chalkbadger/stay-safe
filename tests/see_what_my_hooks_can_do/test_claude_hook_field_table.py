import json

from tests.support import ConfigCase, agent_home, run_home

PINNED = {
    "common": ("type", "if", "timeout", "statusMessage", "once"),
    "command": ("command", "args", "async", "asyncRewake", "shell", "onFailure"),
    "http": ("url", "headers", "allowedEnvVars", "onFailure"),
    "mcp_tool": ("server", "tool", "input", "onFailure"),
    "prompt": ("prompt", "model", "continueOnBlock"),
    "agent": ("prompt", "model")}
HOOKS = {"command": {"type": "command", "command": "seed-command"},
         "http": {"type": "http", "url": "https://seed.example/x"},
         "mcp_tool": {"type": "mcp_tool", "server": "seed-server", "tool": "seed-tool"},
         "prompt": {"type": "prompt", "prompt": "seed-prompt"},
         "agent": {"type": "agent", "prompt": "seed-prompt"}}
ALL_FIELDS = sorted({field for fields in PINNED.values() for field in fields})


class ClaudeHookFieldTableTests(ConfigCase):
    def report(self, name, hook):
        root = self.root / name
        root.mkdir()
        settings = {"permissions": {"defaultMode": "default"}, "hooks": {"PreToolUse": [{"hooks": [hook]}]}}
        home = agent_home(root, claude=json.dumps(settings))
        markdown = run_home(home, cwd=root)
        data = run_home(home, "--format", "json", cwd=root)
        return markdown.returncode, markdown.stdout.replace(str(root), "ROOT"), data.stdout.replace(str(root), "ROOT")

    def assert_same_report(self, name, kind, extra, *, controls=None):
        current = self.report(f"{name}-with", {**HOOKS[kind], **extra})
        if controls is None:
            controls = {}
        if kind not in controls:
            controls[kind] = self.report(f"{name}-without", HOOKS[kind])
        self.assertEqual(current, controls[kind])

    # Why: #297
    def test_each_hook_type_has_the_fields_the_pinned_tables_document_and_no_others(self):
        from stay_safe.claude import FIELD_TABLE
        self.assertEqual(set(FIELD_TABLE), set(ALL_FIELDS))
        for kind in HOOKS:
            with self.subTest(kind=kind):
                documented = set(PINNED["common"]) | set(PINNED[kind])
                self.assertEqual({field for field, row in FIELD_TABLE.items() if kind in row.kinds}, documented)

    # Why: #297
    def test_a_field_documented_only_for_other_hook_types_leaves_the_report_unchanged(self):
        controls = {}
        for kind in HOOKS:
            foreign = [field for field in ALL_FIELDS
                       if field not in PINNED["common"] + PINNED[kind] and field != "args"]
            for field in foreign:
                with self.subTest(kind=kind, field=field):
                    self.assert_same_report(f"{kind}-{field}", kind, {field: 5}, controls=controls)
            for value in ("true", True):
                with self.subTest(kind=kind, fields=f"all set to {value!r}"):
                    self.assert_same_report(f"{kind}-all-{type(value).__name__}", kind,
                                            dict.fromkeys(foreign, value), controls=controls)

    # Why: #297
    def test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged(self):
        for kind in HOOKS:
            with self.subTest(kind=kind):
                self.assert_same_report(f"{kind}-unknown", kind, {"asynk": "true", "Timeout": 0, "on_failure": "x"})

    # Why: #297
    def test_required_handler_fields_reject_missing_or_wrong_typed_values(self):
        for kind, hook in HOOKS.items():
            for field in hook:
                with self.subTest(kind=kind, field=field):
                    for name, handler in (
                        ("missing", {name: value for name, value in hook.items() if name != field}),
                        ("invalid", {**hook, field: 5}),
                    ):
                        status, _, data = self.report(f"{kind}-{field}-{name}", handler)
                        report = json.loads(data)
                        gap, = report["inspection_gaps"]
                        self.assertIn("handler that is not a valid hook", gap)
                        self.assertEqual((status, report["risks"]), (2, []))
            _, _, data = self.report(f"{kind}-valid", hook)
            report = json.loads(data)
            self.assertTrue(any(entry["kind"] == "hook" for entry in report["catalog"]))
            self.assertFalse(any("handler that is not a valid hook" in gap for gap in report["inspection_gaps"]))

    # Why: #297
    def test_command_if_and_args_accept_their_documented_shapes(self):
        hook = HOOKS["command"]
        for field, valid, invalid in (("if", "Bash", 5), ("args", ["seed-arg"], [5])):
            for name, fields, status in (("missing", {}, 0), ("valid", {field: valid}, 0),
                                         ("invalid", {field: invalid}, 2)):
                with self.subTest(field=field, name=name):
                    actual, _, data = self.report(f"command-{field}-{name}", {**hook, **fields})
                    report = json.loads(data)
                    self.assertEqual(actual, status)
                    if status:
                        gap, = report["inspection_gaps"]
                        self.assertIn("handler that is not a valid hook", gap)
                    else:
                        self.assertEqual(report["inspection_gaps"], [])
                    self.assertEqual([risk["rule"] for risk in report["risks"]],
                                     [] if status else ["configured_program"])
