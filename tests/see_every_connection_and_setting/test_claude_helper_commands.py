import json

from tests.support import ConfigCase

WITHHELD = (["command withheld"], True)
PROJECT = (["command withheld", "project settings"], True)
SSH = [{"id": "seed-id", "name": "seed-name", "command": "seed-dev create"}]
COMMANDS = [
    ("apiKeyHelper", "seed-vault-token --id sk-seed", WITHHELD, PROJECT),
    ("fileSuggestion", {"type": "command", "command": "~/seed/file-index.sh"}, WITHHELD, PROJECT),
    ("statusLine", {"type": "command", "command": "seed-status --token sk-seed", "padding": 1}, WITHHELD, PROJECT),
    ("processWrapper", "/seed/corp-launcher --flag",
     (["command withheld", "Claude Code uses `processWrapper` only in user or managed settings."], True),
     (["Claude Code ignores `processWrapper` in `.claude/settings.json`."], False)),
    ("sshHostCommands", SSH, None,
     (["Claude Desktop ignores `sshHostCommands` in `.claude/settings.json`."], False)),
]
INVALID = [
    ("apiKeyHelper", None, "apiKeyHelper has a non-text value. Claude Code expects a command written as text."),
    ("apiKeyHelper", "  ", "apiKeyHelper is blank. There is no command to check."),
    ("apiKeyHelper", ["seed"], "apiKeyHelper has a non-text value. Claude Code expects a command written as text."),
    ("processWrapper", '', "processWrapper is blank. There is no command to check."),
    ("processWrapper", [], "processWrapper has a non-text value. Claude Code expects a command written as text."),
    ("fileSuggestion", [], "fileSuggestion needs a JSON object with a type field and a command field."),
    ("fileSuggestion", {"command": "seed"}, 'fileSuggestion.type must be "command".'),
    ("fileSuggestion", {"type": "static", "command": "seed"}, 'fileSuggestion.type must be "command".'),
    ("fileSuggestion", {"type": "command"}, "fileSuggestion.command is missing."),
    ("fileSuggestion", {"type": "command", "command": 7}, "fileSuggestion.command must be text."),
    ("fileSuggestion", {"type": "command", "command": "  "}, "fileSuggestion.command is blank."),
    ("statusLine", [], "statusLine needs a JSON object with a type field and a command field."),
    ("statusLine", {"command": "seed"}, 'statusLine.type must be "command".'),
    ("statusLine", {"type": "static", "command": "seed"}, 'statusLine.type must be "command".'),
    ("statusLine", {"type": "command"}, "statusLine.command is missing."),
    ("statusLine", {"type": "command", "command": 7}, "statusLine.command must be text."),
    ("statusLine", {"type": "command", "command": "  "}, "statusLine.command is blank."),
]


class ClaudeHelperCommandTests(ConfigCase):
    def read(self, settings, scope=None):
        from stay_safe import claude
        path = self.config(json.dumps({"permissions": {"defaultMode": "default"}, **settings}), "settings.json")
        return claude.read_file(path, "settings-1", **({"scope": scope} if scope else {}))

    def programs(self, entries):
        return {entry["name"]: (entry["observations"], entry["facts"].get("configured_program"))
                for entry in entries if entry["kind"] == "program"}

    # Why: #163, #1614, #1615
    def test_commands_are_withheld_or_ignored_by_scope(self):
        for name, value, selected, project in COMMANDS:
            for scope, expected in ((None, selected), ("user", WITHHELD), ("project", project)):
                with self.subTest(name=name, scope=scope):
                    entries, gaps = self.read({name: value}, scope)
                    if expected is None:
                        _, note = self.programs(entries)[name][0]
                        reader, sources = note.split(" reads ")
                        self.assertEqual(reader, "Claude Desktop")
                        self.assertRegex(sources, r"\A`sshHostCommands` from your user settings "
                                                  r"or (?:from )?a managed file or policy on your computer\.\Z")
                        expected = (["command withheld", note], True)
                    self.assertEqual(self.programs(entries), {name: expected})
                    self.assertEqual(gaps, [])
                    self.assertNotIn("seed", json.dumps([entries, gaps]))

            if name in ("fileSuggestion", "statusLine"):
                with self.subTest(name=name, disableAllHooks=True):
                    entries, gaps = self.read({name: value, "disableAllHooks": True}, "user")
                    self.assertEqual(self.programs(entries), {
                        name: (["command withheld", "disableAllHooks is true in this file"], False)
                    })

    def check_invalid(self, cases):
        for name, value, message in cases:
            with self.subTest(name=name, value=value):
                entries, gaps = self.read({name: value})
                self.assertEqual(gaps, [f"settings-1: {message}"])
                self.assertEqual(self.programs(entries), {})
                self.assertNotIn("seed", json.dumps([entries, gaps]))

    # Why: #163, #1614
    def test_malformed_commands_name_the_setting_and_reason(self):
        self.check_invalid(INVALID)

    # Why: #163, #1614
    def test_malformed_ssh_host_commands_names_the_setting(self):
        self.check_invalid([
            ("sshHostCommands", [{"id": "unit", "name": "Unit"}],
             "Connection 1 in sshHostCommands is missing command. Add the program and arguments that print the SSH host."),
            ("sshHostCommands", [{'id': 'seed', 'name': 'seed', 'command': ''}], "Connection 1 in sshHostCommands needs text in command. Enter the program and arguments that print the SSH host as a nonblank string."),
            ("sshHostCommands", [42], "Connection 1 in sshHostCommands must be a JSON object. Give the connection an id, a name and a command."),
            ("sshHostCommands", {}, "sshHostCommands must be a list of connection entries."),
        ])
        for field in ("id", "name", "command"):
            with self.subTest(missing=field):
                connection = {"id": "second", "name": "seed-second", "command": "seed-command"}
                del connection[field]
                entries, gaps = self.read({"sshHostCommands": [*SSH, connection]})
                self.assertEqual(len(gaps), 1)
                self.assertIn(f"Connection 2 in sshHostCommands is missing {field}.", gaps[0])
                self.assertNotIn("seed", json.dumps([entries, gaps]))

    # Why: #163
    def test_invalid_and_duplicate_connection_fields_are_reported_by_position(self):
        connections = [{"id": identifier, "name": label, "command": "secret-marker"}
                       for identifier, label in [("same", "first"), ("same", "second"),
                                                 ("bad id", "third"), ("four", "too long" * 30),
                                                 ("five", "line\nbreak")]]
        entries, gaps = self.read({"sshHostCommands": connections})
        self.assertEqual(self.programs(entries), {})
        self.assertEqual(len(gaps), 5)
        for position, problem in enumerate(["shares an id", "shares an id", "has an invalid id",
                                            "has an invalid name", "has an invalid name"], 1):
            self.assertTrue(any(f"Connection {position} in sshHostCommands {problem}" in gap for gap in gaps))
        self.assertNotIn("secret-marker", json.dumps([entries, gaps]))
