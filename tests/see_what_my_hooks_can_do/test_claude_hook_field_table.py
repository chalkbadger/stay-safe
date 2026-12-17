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

    def assert_same_report(self, name, kind, extra):
        self.assertEqual(self.report(f"{name}-with", {**HOOKS[kind], **extra}),
                         self.report(f"{name}-without", HOOKS[kind]))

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
        for kind in HOOKS:
            foreign = [field for field in ALL_FIELDS
                       if field not in PINNED["common"] + PINNED[kind] and field != "args"]
            for field in foreign:
                with self.subTest(kind=kind, field=field):
                    self.assert_same_report(f"{kind}-{field}", kind, {field: 5})
            for value in ("true", True):
                with self.subTest(kind=kind, fields=f"all set to {value!r}"):
                    self.assert_same_report(f"{kind}-all-{type(value).__name__}", kind, dict.fromkeys(foreign, value))

    # Why: #297
    def test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged(self):
        for kind in HOOKS:
            with self.subTest(kind=kind):
                self.assert_same_report(f"{kind}-unknown", kind, {"asynk": "true", "Timeout": 0, "on_failure": "x"})
