from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
import plistlib
import re
from unittest.mock import patch

from stay_safe.cli import main
from stay_safe.save import NAME
from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER


SCHEDULER_SCOPE = "User crontab was not read. Job status was not checked."
CODEX_OPTION = "--dangerously-bypass-approvals-and-sandbox"
TIMER = "[Timer]\nOnCalendar=daily\n"
SERVICE = "[Service]\nExecStart=/usr/bin/codex exec " + CODEX_OPTION + " " + SOURCE_MARKER + "\n"
JOB = {"Label": "example.job", "ProgramArguments": ["/opt/example/claude", CLAUDE_OPTION, "-p", SOURCE_MARKER]}


class ScheduledLaunchTests(DirectLaunchCase):
    def write(self, relative, content):
        path = self.home / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode() if isinstance(content, str) else content)
        return path

    def scan(self, platform, agent, output, *extra, status=0):
        stdout, stderr = StringIO(), StringIO()
        start = os.getcwd()
        try:
            os.chdir(self.project)
            with (patch.dict(os.environ, {"HOME": str(self.home)}, clear=True),
                  patch("sys.platform", platform), patch("stay_safe.claude_launcher.inspect", return_value=(None, {}, [])),
                  patch("subprocess.Popen", side_effect=AssertionError("launched a process")),
                  patch("socket.socket", side_effect=AssertionError("opened a socket")),
                  redirect_stdout(stdout), redirect_stderr(stderr)):
                result = main(["--agent", agent, "--format", output, *extra])
        finally:
            os.chdir(start)
        self.assertEqual(result, status, (stdout.getvalue(), stderr.getvalue()))
        report = stdout.getvalue()
        self.assertNotIn(SOURCE_MARKER, report + stderr.getvalue())
        self.assertNotIn(self.home.as_posix(), report)
        return json.loads(report) if output in ("json", "sarif") else report

    def launches(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def check_mixed_markdown(self, markdown, agent, headline, option):
        anchor = "finding" if agent == "codex" else "claude-code-finding"
        label = "Finding" if agent == "codex" else "Claude Code finding"
        location = headline.partition(" can start")[0]
        matches = re.findall(rf"(?m)^(\d+)\. \[{re.escape(location)}\]\(#{anchor}-\1\)$", markdown)
        self.assertEqual(len(matches), 1, headline)
        overview = matches[0]
        self.assertEqual(markdown.count(headline), 1)
        detail = markdown.split(f"### {label} {overview}\n\n**{headline}**\n\n", 1)[1].splitlines()[0]
        self.assertIn(f"Remove `{option}` from this launch", detail)
        self.assertIn("](#" + anchor + "-", detail)
        self.assertEqual(markdown.count("[monitor-1b7b58]("), 1)
        return detail

    # Why: #1469, #1545
    def test_timer_pairs_show_one_service_location_and_the_repair_clears_it(self):
        folder = ".config/systemd/user/"
        self.write(folder + "daily.timer", TIMER)
        self.write(folder + "alternate.timer", "[Timer]\nOnBootSec=2min\nUnit=daily.service\n")
        self.write(folder + "standalone.service", SERVICE)
        service = self.write(folder + "daily.service", SERVICE)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                report = self.scan("linux", agent, "json")
                finding, = self.launches(report)
                self.assertEqual(finding["title"],
                                 "Line 2 of `~/.config/systemd/user/daily.service` can start Codex without permission prompts.")
                self.assertIn("monitor-1b7b58", finding["incidents"])
                self.assertIn("Line 2 of `~/.config/systemd/user/daily.service`", finding["explanation"])
                self.assertIn("Codex launch", finding["explanation"])
                for name in ("daily.timer", "alternate.timer", "systemd"):
                    self.assertIn(name, finding["explanation"])
                self.assertIn("select this service.", finding["explanation"])
                self.assertEqual(finding["advice"], f"Remove `{CODEX_OPTION}` and rescan.")
                self.assertEqual(report["inspection_gaps"], [])
                self.assertTrue(finding["explanation"].endswith(SCHEDULER_SCOPE))
                markdown = self.scan("linux", agent, "markdown")
                for expected in ("Line 2", "daily.service", "alternate.timer", "daily.timer",
                                 f"Remove `{CODEX_OPTION}`"):
                    self.assertIn(expected, markdown)
                self.assertEqual(markdown.count(SCHEDULER_SCOPE), 1)
                heading = "## Claude Code findings" if agent == "claude" else "## Findings"
                end = "## Claude Code not checked" if agent == "claude" else "## Not checked"
                self.assertIn(SCHEDULER_SCOPE, markdown.split(heading, 1)[1].split(end, 1)[0])
                sarif = self.scan("linux", agent, "sarif")["runs"][0]
                result, = [item for item in sarif["results"] if item["ruleId"] == RULE]
                self.assertIn(finding["entry"], result["locations"][0]["logicalLocations"][0]["fullyQualifiedName"])
                self.assertIn(SCHEDULER_SCOPE, result["message"]["text"])
                self.assertTrue(sarif["invocations"][0]["executionSuccessful"])
        recipe = self.project / "Makefile"
        recipe.write_text("check:\n\tgemini --yolo\n", encoding="utf-8")
        try:
            headline = "Line 2 of `~/.config/systemd/user/daily.service` can start Codex without permission prompts."
            for agent in ("codex", "claude"):
                with self.subTest(mixed_agent=agent):
                    markdown = self.scan("linux", agent, "markdown")
                    detail = self.check_mixed_markdown(markdown, agent, headline, CODEX_OPTION)
                    self.assertIn(SCHEDULER_SCOPE, detail)
                    self.assertEqual(markdown.count(SCHEDULER_SCOPE), 1)
        finally:
            recipe.unlink()
        service.write_text(SERVICE.replace(CODEX_OPTION, ""), encoding="utf-8")
        for agent in ("codex", "claude"):
            repaired = self.scan("linux", agent, "json")
            self.assertEqual(self.launches(repaired), [])
            self.assertNotIn(SCHEDULER_SCOPE, json.dumps(repaired))
            self.assertNotIn(SCHEDULER_SCOPE, self.scan("linux", agent, "markdown"))
        service.write_text(SERVICE, encoding="utf-8")
        self.write(folder + "daily.timer", "[Timer]\n")
        self.write(folder + "alternate.timer", "[Timer]\nUnit=daily.service\n")
        self.assertEqual(self.launches(self.scan("linux", "codex", "json")), [])

    # Why: #1469, #1545, #1598
    def test_scheduled_plists_show_program_arguments_and_clear_when_schedule_is_removed(self):
        folder = "Library/LaunchAgents/"
        self.write(folder + "ordinary.plist", plistlib.dumps(JOB))
        cases = (("interval", {"StartInterval": 300}, plistlib.FMT_XML),
                 ("calendar-dictionary", {"StartCalendarInterval": {"Hour": 2}}, plistlib.FMT_XML),
                 ("calendar-array", {"StartCalendarInterval": [{"Hour": 2}]}, plistlib.FMT_BINARY))
        for name, schedule, encoding in cases:
            with self.subTest(name=name):
                path = self.write(folder + name + ".plist", plistlib.dumps({**JOB, **schedule}, fmt=encoding))
                report = self.scan("darwin", "claude", "json")
                finding, = self.launches(report)
                self.assertIn("Claude Code launch", finding["explanation"])
                self.assertIn(f"Key `ProgramArguments` in `~/Library/LaunchAgents/{name}.plist`",
                              finding["explanation"])
                self.assertIn("The LaunchAgent file specifies a schedule.", finding["explanation"])
                self.assertIn(SCHEDULER_SCOPE, finding["explanation"])
                self.assertEqual(report["inspection_gaps"], [])
                self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", finding["advice"])
                self.assertIn("permissions.disableBypassPermissionsMode", finding["advice"])
                recipe = self.project / "Makefile"
                recipe.write_text("check:\n\tgemini --yolo\n", encoding="utf-8")
                try:
                    headline = f"`{name}.plist` can start Claude Code without permission prompts."
                    for agent in ("claude", "codex"):
                        with self.subTest(mixed_agent=agent):
                            markdown = self.scan("darwin", agent, "markdown")
                            detail = self.check_mixed_markdown(markdown, agent, headline, CLAUDE_OPTION)
                            self.assertIn("`ProgramArguments` in `~/Library/LaunchAgents/`.", detail)
                            self.assertIn(SCHEDULER_SCOPE, detail)
                            self.assertEqual(markdown.count(SCHEDULER_SCOPE), 1)
                            control = ('An administrator can set `permissions.disableBypassPermissionsMode` to '
                                       '`"disable"` in managed settings to turn off Claude Code\'s bypass mode.')
                            self.assertEqual(markdown.count(control), 1)
                            self.assertEqual(markdown.count("permissions.disableBypassPermissionsMode"), 1)
                finally:
                    recipe.unlink()
                    path.write_bytes(plistlib.dumps(JOB, fmt=encoding))
                safe = {**JOB, "ProgramArguments": ["/opt/example/claude", f"'{CLAUDE_OPTION}'"]}
                path.write_bytes(plistlib.dumps({**safe, **schedule}, fmt=encoding))
                self.assertEqual(self.launches(self.scan("darwin", "claude", "json")), [])
                path.write_bytes(plistlib.dumps(JOB, fmt=encoding))
                self.assertEqual(self.launches(self.scan("darwin", "claude", "json")), [])

        (self.home / ".codex/config.toml").unlink()
        self.write(folder + "x.plist", plistlib.dumps({**JOB, "StartInterval": 300}))
        (self.project / "Makefile").write_text("check:\n\tgemini --yolo\n", encoding="utf-8")
        with patch("stay_safe.save.ROOT", self.project):
            markdown = self.scan("darwin", "codex", "markdown", "--save", status=2)
        page = (self.project / NAME).read_text(encoding="utf-8")
        repair = f"Remove `{CLAUDE_OPTION}` from this launch."
        self.assertEqual(markdown.count(repair), 1)
        edit = f"Key `ProgramArguments` in `~/Library/LaunchAgents/x.plist`: Remove `{CLAUDE_OPTION}`."
        changes = markdown.split("**What to change**\n\n")[1].split("\n\n")[0]
        link = re.search(r"(?m)^- \[Finding (\d+)\]\(#finding-\1\) — " + re.escape(edit) + "$", changes)
        self.assertIsNotNone(link)
        item, = [line for line in page.split("<strong>What to change</strong>")[1].split("</ul>")[0].splitlines()
                 if f'href="#finding-{link[1]}"' in line]
        self.assertIn("Key <code>ProgramArguments</code> in <code>~/Library/LaunchAgents/x.plist</code>", item)
        self.assertIn(f"Remove <code>{CLAUDE_OPTION}</code>.", item)
        self.assertEqual(page.count(f'id="finding-{link[1]}"'), 1)
        title = "`x.plist` can start Claude Code without permission prompts."
        self.assertEqual(markdown.count(title), 1)
        detail = markdown.split(f"### Finding {link[1]}\n\n**{title}**\n\n", 1)[1].splitlines()[0]
        self.assertIn(repair, detail)
        self.assertIn("`ProgramArguments` in `~/Library/LaunchAgents/`.", detail)

    # Why: #1545
    def test_multiple_scheduled_findings_share_one_scope_note(self):
        folder = ".config/systemd/user/"
        for name in ("first", "second"):
            self.write(folder + name + ".timer", TIMER)
            self.write(folder + name + ".service", SERVICE)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                markdown = self.scan("linux", agent, "markdown")
                self.assertEqual(markdown.count(SCHEDULER_SCOPE), 1)
                risks = self.launches(self.scan("linux", agent, "json"))
                self.assertEqual(len(risks), 2)
                self.assertEqual(sum(SCHEDULER_SCOPE in risk["explanation"] for risk in risks), 1)

    # Why: #1470, #1545
    def test_gemini_and_scheduled_launches_keep_their_sources_and_shared_guidance(self):
        self.write(".config/systemd/user/daily.timer", TIMER)
        self.write(".config/systemd/user/daily.service", SERVICE)
        (self.project / "GEMINI.md").write_text("Run `gemini --yolo`.\n", encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                markdown = self.scan("linux", agent, "markdown")
                self.assertIn("Line 1 of `GEMINI.md`", markdown)
                self.assertIn("daily.service", markdown)
                self.assertIn("daily.timer", markdown)
                self.assertEqual(markdown.count(SCHEDULER_SCOPE), 1)
                self.assertIn(f"Remove `{CODEX_OPTION}` from this launch", markdown)
                self.assertIn("[Why](#", markdown)
                self.assertEqual(markdown.count("[monitor-1b7b58]("), 1)
                report = self.scan("linux", agent, "json")
                self.assertEqual(len(self.launches(report)), 2)

    # Why: #1470, #1545
    def test_scheduled_launch_links_to_the_shared_bypass_guidance_with_gemini(self):
        self.write(".claude/settings.json", '{"permissions":{"disableBypassPermissionsMode":"disable"}}')
        self.write(".config/systemd/user/daily.timer", TIMER)
        self.write(".config/systemd/user/daily.service", f"[Service]\nExecStart=/usr/bin/claude {CLAUDE_OPTION}\n")
        (self.project / "GEMINI.md").write_text(
            f"Run `gemini --yolo`.\nRun `claude {CLAUDE_OPTION}`.\n", encoding="utf-8",
        )
        report = self.scan("linux", "claude", "markdown")
        detail, = [line for line in report.splitlines() if line.startswith("**Line 2 of") and "daily.service" in line]
        self.assertEqual(detail, "**Line 2 of `~/.config/systemd/user/daily.service` requests Claude Code bypass mode.**")
        detail = report.split(detail + "\n\n", 1)[1].splitlines()[0]
        self.assertIn(f"Remove `{CLAUDE_OPTION}` from this launch.", detail)
        self.assertNotIn("[bypass guidance]", detail)
        target = re.search(r"\[Why\]\(#claude-code-finding-(\d+)\)", detail)
        self.assertIsNotNone(target, detail)
        guidance = report.split(f"### Claude Code finding {target[1]}\n", 1)[1].split("\n---", 1)[0]
        self.assertIn("Your user settings disable Claude Code bypass mode", guidance)

    # Why: #1469, #1545
    def test_unsupported_or_unreadable_scheduled_definitions_are_named_without_contents(self):
        units = ".config/systemd/user/"
        self.write(units + "expanded.timer", TIMER + f"Unit={SOURCE_MARKER}%i.service\n")
        self.write(units + "absent.timer", TIMER)
        self.write(units + "invalid.timer", b"\xff")
        self.write(units + "wrapped.timer", TIMER)
        self.write(units + "wrapped.service", f"[Service]\nExecStart=/bin/sh -c 'codex {CODEX_OPTION}'\n")
        self.write(units + "linked.timer", TIMER)
        (self.home / units / "linked.service").symlink_to(self.write("outside.service", SERVICE))
        self.write(units + "large.timer", TIMER)
        self.write(units + "large.service", b"x" * (1024 * 1024 + 1))
        agents = "Library/LaunchAgents/"
        self.write(agents + "invalid.plist", SOURCE_MARKER)
        self.write(agents + "unsupported.plist", plistlib.dumps({**JOB, "StartInterval": 300,
                                                                "ProgramArguments": [23, SOURCE_MARKER]}))
        self.write(agents + "invalid-interval.plist", plistlib.dumps({**JOB, "StartInterval": True}))
        malformed_date = plistlib.dumps({**JOB, "StartInterval": 300, "Other": "invalid-date"})
        self.write(agents + "invalid-date.plist",
                   malformed_date.replace(b"<string>invalid-date</string>", b"<date>invalid-date</date>"))
        legacy = plistlib.dumps({"Label": "legacy", "StartInterval": 300, "ProgramArguments": ["/usr/bin/true"]})
        self.write(agents + "legacy.plist", legacy.replace(b'encoding="UTF-8"', b'encoding="x-mac-roman"'))
        self.write(agents + "safe.plist", legacy)
        self.write(agents + "zz-unreadable.plist", b"invalid plist")
        for platform, names in (
            ("linux", ("expanded.timer", "absent.service", "invalid.timer", "wrapped.service", "linked.service",
                       "large.service")),
            ("darwin", ("invalid.plist", "unsupported.plist", "invalid-interval.plist", "invalid-date.plist", "legacy.plist",
                         "zz-unreadable.plist")),
        ):
            for agent in ("codex", "claude"):
                with self.subTest(platform=platform, agent=agent):
                    report = self.scan(platform, agent, "json", status=2)
                    self.assertEqual(self.launches(report), [])
                    for name in names:
                        self.assertTrue(any(name in gap for gap in report["inspection_gaps"]), name)
                    self.assertFalse(any("safe.plist" in gap for gap in report["inspection_gaps"]))
                    self.assertNotIn(SCHEDULER_SCOPE, json.dumps(report))
        explicit = self.scan("linux", "codex", "json", "--config", str(self.home / ".codex/config.toml"))
        self.assertEqual(self.launches(explicit), [])
        self.assertFalse(any("crontab" in gap for gap in explicit["inspection_gaps"]))

        config = self.home / ".config"
        target = self.root / "linked-config"
        config.rename(target)
        config.symlink_to(target, target_is_directory=True)
        linked = self.scan("linux", "codex", "json", status=2)
        self.assertEqual(self.launches(linked), [])
        self.assertTrue(any("`~/.config` is a symbolic link" in gap for gap in linked["inspection_gaps"]))
