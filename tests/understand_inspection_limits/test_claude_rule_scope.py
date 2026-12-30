from tests.claude_scope import ScopeCase

WINDOWS = "//c/**/.env"
DESKTOP = "Desktop’s Code tab"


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
