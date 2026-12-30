from stay_safe.report import render
from tests.claude_scope import ScopeCase

WINDOWS = "//c/**/.env"
DESKTOP = "Desktop Code tab"


class RuleScope(ScopeCase):
    # Why: #1745
    def test_drive_letter_hint_keeps_unchecked_matches_private(self):
        for tool in ("Read", "Edit", "Write"):
            for key in ("allow", "ask", "deny"):
                for path in ("C:/private-marker/**", r"d:\private-marker\**"):
                    data = {"permissions": {key: [f"{tool}({path})"]}}
                    for report in (self.selected(data), self.discovered(data), self.discovered(project=data),
                                   self.discovered(managed=data)):
                        with self.subTest(tool=tool, key=key, path=path):
                            self.check_scope(report, WINDOWS, "lowercase")
                            self.assertTrue(any(f"permissions.{key}" in gap for gap in report["inspection_gaps"]))
        self.check_scope(self.selected(data, data), WINDOWS)
        self.absent(self.selected({"permissions": {"deny": ["Read(//c/private-marker/**)", "Edit(./src/**)",
                                                             "Bash(C:/private-marker)", "Read(foo:/file)"]}}), WINDOWS)

    # Why: #997
    def test_desktop_enforcement_is_unchecked_once_for_denies_or_sandbox(self):
        deny = {"permissions": {"deny": ["WebFetch"]}}
        on = {"sandbox": {"enabled": True}}
        for report in (self.selected(deny), self.selected(on), self.selected(deny, on),
                       self.discovered(deny, on), self.discovered(project=deny), self.discovered(managed=deny)):
            self.check_scope(report, DESKTOP, "own build", "unchecked", "reported", "2.1.352",
                             "https://github.com/anthropics/claude-code/issues/118466")
        for data in ({}, {"permissions": {"deny": [], "ask": ["Edit"]}}, {"sandbox": {"enabled": False}}):
            self.absent(self.selected(data), DESKTOP)

    # Why: #1791
    def test_unchecked_rules_share_manual_review_with_each_reason_and_file(self):
        edit = {"permissions": {"defaultMode": "plan", "deny": ["Edit(/secrets/**)"]}}
        drive = {"permissions": {"defaultMode": "acceptEdits", "deny": [r"Read(C:\Users\example\private.txt)"]}}
        sandbox = {"sandbox": {"enabled": True, "excludedCommands": ["git"]}}
        files = {"settings-1": "~/.claude/settings.json", "settings-2": ".claude/settings.json"}
        for user, project in ((edit, {}), ({}, drive), (edit, drive), (edit, {**drive, **sandbox}), ({}, sandbox)):
            for discovered in (False, True):
                report = self.discovered(user, project) if discovered else self.selected(user, project)
                anchor = "user settings directory" if discovered else "anchor unknown"
                expected = []
                if user:
                    expected.append((f"Path matching unchecked in permissions.deny: 1 Edit ({anchor}).", "settings-1"))
                if "permissions" in project:
                    expected.append(("Rule 1 in permissions.deny was not checked.", "settings-2"))
                for fmt in ("markdown", "plain"):
                    with self.subTest(user=user, project=project, discovered=discovered, fmt=fmt):
                        text = render(report, fmt, files if discovered else None).replace("`", "").replace("*", "")
                        for reason, source in expected:
                            self.assertIn(reason, text)
                            self.assertEqual(text.split(reason, 1)[1].split("File ", 1)[1].splitlines()[0],
                                             files[source] if discovered else source)
                        if "permissions" in project:
                            self.assertIn("For Windows drive paths use a lowercase drive", text)
                        if "sandbox" in project:
                            self.assertIn("What to do: Check your Claude Code version to determine how sandboxed "
                                          "Bash approvals work.", text)
                            source = files["settings-2"] if discovered else "settings-2"
                            self.assertIn("Not checked: command matching for sandbox.excludedCommands.\n\n"
                                          "What to do: Review the patterns in sandbox.excludedCommands in your "
                                          f"settings file.\n\nFile {source}", text)
                        self.assertEqual(text.count("your setup yourself."), int(bool(expected)))
                        if expected:
                            parts = "these parts" if len(expected) > 1 else "this part"
                            self.assertIn(f"What to do: Review {parts} of your setup yourself.", text)
