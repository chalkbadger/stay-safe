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
