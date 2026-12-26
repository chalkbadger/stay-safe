import re

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, formatted_scan
from tests.support import run_home


class CodexLaunchChanges(DirectLaunchCase):
    # Why: #1598
    def test_each_codex_launch_change_links_its_location_and_option_to_its_finding(self):
        (self.project / "Makefile").write_text(
            f"check:\n\tclaude {CLAUDE_OPTION}\n\tcodex --yolo\n\tgemini -y\n"
            "\tgemini --approval-mode=yolo\n\tgemini --yolo\n\tgemini --approval-mode=default\n",
            encoding="utf-8")
        expected = [("Line 2 of `Makefile`", CLAUDE_OPTION), ("Line 3 of `Makefile`", "--yolo"),
                    ("Line 6 of `Makefile`", "--yolo")]
        for compact in (False, True):
            if compact:
                (self.project / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
                expected.append(("Line 1 of `GEMINI.md`", "--yolo"))
            both = run_home(self.home, "--format", "markdown", cwd=self.project)
            self.assertEqual(both.returncode, 0, both.stderr)
            plain, page = formatted_scan(self.home, "codex", self.project)
            terminal = plain.split("What to change\n\n")[1].split("\n\n")[0]
            html = page.split("<strong>What to change</strong>")[1].split("</ul>")[0]
            for combined, markdown in enumerate((self.scan_project("codex", "markdown"), both.stdout)):
                with self.subTest(compact=compact, combined=combined):
                    if not compact:
                        self.assertRegex(markdown.split("## Your setup")[0],
                                         r"The cited assessment (?:describes|reports) agent loops whose commands "
                                         r"ran outside the checks of the parent agent\.")
                    changes = markdown.split("**What to change**\n\n")[1].split("\n\n")[0]
                    self.assertEqual(changes.count("Remove "), len(expected))
                    for location, option in expected:
                        line, = [row for row in changes.splitlines() if location in row]
                        self.assertIn(f"Remove `{option}`", line)
                        number, = re.findall(r"\[Finding (\d+)\]\(#finding-\1\)", line)
                        detail = markdown.split(f"### Finding {number}\n\n")[1].split("\n---")[0]
                        self.assertIn(location, detail)
                        self.assertIn(f"`{option}`", detail)
                        if location == ("Line 1 of `GEMINI.md`" if compact else "Line 6 of `Makefile`"):
                            for index, alias in enumerate(("-y", "--approval-mode=yolo"), 4):
                                row, = [s for s in detail.splitlines() if f"Line {index} of `Makefile`" in s]
                                self.assertIn(f"`{alias}`", row)
                            self.assertNotIn("Line 3 of `Makefile`", detail)
                        if location == "Line 3 of `Makefile`":
                            self.assertIn("Codex", detail)
                            self.assertNotIn("Gemini CLI", detail)
                        if not combined:
                            text, = [s for s in terminal.splitlines() if location.replace("`", "") in s]
                            self.assertIn(f"Remove {option}", text)
                            item, = [s for s in html.splitlines() if f'href="#finding-{number}"' in s]
                            self.assertIn(f"Remove <code>{option}</code>", item)
                            self.assertIn(location.replace("`", "<code>", 1).replace("`", "</code>"), item)
                            self.assertIn(f'id="finding-{number}"', page)
