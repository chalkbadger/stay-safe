from contextlib import contextmanager
import json
import os
import re
import shutil
import time

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER, formatted_scan


class NpmLifecycleTests(DirectLaunchCase):
    def write_package(self, name, scripts):
        package = self.project / "node_modules" / name
        package.mkdir(parents=True, exist_ok=True)
        manifest = package / "package.json"
        manifest.write_text(json.dumps({"scripts": scripts}, indent=2) + "\n", encoding="utf-8")
        return package

    # Why: #1611
    def test_nested_npm_script_gap_names_the_package_for_both_scripts(self):
        package = self.write_package("demo", {"install": "sh setup.sh"})
        (package / "setup.sh").write_text("echo setup\n./bin/inner.sh\n", encoding="utf-8")
        report = self.scan_project("codex", "markdown", status=2)
        self.assertIn("Project launch check for `node_modules/demo/bin/inner.sh`: "
                      "Line 2 of `node_modules/demo/setup.sh` starts another shell script.", report)

    # Why: #1611
    def test_npm_event_location_uses_the_key_line_when_the_value_follows(self):
        manifest = self.write_package("demo", {}) / "package.json"
        manifest.write_text('{"scripts": {\n  "postinstall":\n    "codex --yolo"}}', encoding="utf-8")
        finding, = self.findings("codex")
        self.assertIn("Line 2 of `node_modules/demo/package.json` (npm `postinstall`)", finding["explanation"])

    # Why: #1611
    def test_repeated_scripts_key_reports_only_events_from_the_last_object(self):
        manifest = self.write_package("demo", {}) / "package.json"
        manifest.write_text('{"scripts": {"preinstall": "gemini -y"},\n'
                            ' "scripts": {"install": "codex --yolo"}}', encoding="utf-8")
        finding, = self.findings("codex")
        self.assertIn("Line 2 of `node_modules/demo/package.json` (npm `install`)", finding["explanation"])
        self.assertNotIn("preinstall", finding["explanation"])

    # Why: #1468
    def test_npm_lifecycle_locations_and_repairs_in_both_scanners(self):
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                plain = self.write_package("plain", {
                    "preinstall": "echo ordinary",
                    "install": f"claude {CLAUDE_OPTION} {SOURCE_MARKER}",
                    "test": f"gemini --yolo {SOURCE_MARKER}",
                })
                scoped = self.write_package("@scope/demo", {"postinstall": "sh check.sh"})
                (scoped / "check.sh").write_text("echo ordinary\ngemini --yolo\n", encoding="utf-8")
                (self.project / "check.sh").write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
                self.write_package("plain/node_modules/nested", {"install": "gemini --yolo"})

                manifest_location = "Line 4 of `node_modules/plain/package.json`"
                script_location = "Line 2 of `node_modules/@scope/demo/check.sh`"
                trigger = "Line 3 of `node_modules/@scope/demo/package.json`"
                findings = self.findings(agent)
                self.assertEqual(len(findings), 2)
                manifest, = [risk for risk in findings if manifest_location in risk["explanation"]]
                script, = [risk for risk in findings if script_location in risk["explanation"]]
                self.assertIn("`install`", manifest["explanation"])
                self.assertIn("Claude Code", manifest["explanation"])
                self.assertIn(f"Remove `{CLAUDE_OPTION}`", manifest["advice"])
                self.assertIn("Gemini CLI", script["explanation"])
                self.assertIn(trigger, script["explanation"])
                self.assertIn("`postinstall`", script["explanation"])
                self.assertIn("Remove `--yolo`", script["advice"])
                for output in ("markdown", "sarif"):
                    report = self.scan_project(agent, output)
                    for expected in (manifest_location, script_location, trigger, "Remove `--yolo`"):
                        self.assertIn(expected, report)

                self.write_package("plain", {"preinstall": "claude", "test": "gemini --yolo"})
                self.assertEqual([risk["entry"] for risk in self.findings(agent)], [script["entry"]])
                shutil.rmtree(scoped)
                self.assertEqual(self.findings(agent), [])
                shutil.rmtree(plain)

    # Why: #1468
    def test_npm_and_project_launches_share_framing_with_location_specific_repairs(self):
        (self.project / "package.json").write_text(
            json.dumps({"scripts": {"check": "gemini --yolo"}}), encoding="utf-8")
        scoped = self.write_package("@scope/demo", {"postinstall": "sh check.sh"})
        (scoped / "check.sh").write_text(
            f"echo ordinary\nclaude -p 'Run claude {CLAUDE_OPTION}'\n", encoding="utf-8")
        title = "Project launch without permission prompts"
        guidance = "This source can start an agent without permission prompts."
        project = "Script 1 in `package.json` — Gemini CLI (`--yolo`)."
        dependency = f"Line 2 of `node_modules/@scope/demo/check.sh` (Claude Code): Remove `{CLAUDE_OPTION}`."
        trigger = "Referenced from Line 3 of `node_modules/@scope/demo/package.json` (npm `postinstall`)."
        for agent, anchor, label in (("codex", "finding", "Finding"), ("claude", "claude-code-finding", "Claude Code finding")):
            with self.subTest(agent=agent):
                markdown = self.scan_project(agent, "markdown")
                links = re.findall(rf"(?m)^(\d+)\. \[Script 1 in `package\.json`\]\(#{anchor}-\1\)", markdown)
                self.assertEqual(len(links), 1, markdown)
                link, = links
                heading = f"### {label} {link}\n\n**{title}**\n\n**{guidance}**"
                self.assertIn(heading, markdown)
                body = markdown.split(heading, 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]
                self.assertEqual(body.count("[monitor-1b7b58]("), 1)
                self.assertEqual(body.count("Remove each listed option from its launch and scan again."), 1)
                self.assertIn(project, body)
                other, = [block for block in markdown.split(f"### {label} ")[1:] if dependency in block]
                self.assertIn(f"{dependency} {trigger}", other)
                self.assertIn(f"[Fix](#{anchor}-{link})", other)
                self.assertNotIn(dependency, body)
                self.assertNotIn("[Script 1 in `package.json` can start", markdown)
                plain, html = formatted_scan(self.home, agent, self.project)
                self.assertIn(f'<a href="#{anchor}-{link}">Script 1 in <code>package.json</code></a>', html)
                self.assertIn(f'<h3 id="{anchor}-{link}">{label} {link}</h3>', html)
                self.assertIn(f"{link}. Script 1 in package.json", plain)
                self.assertIn(f'{label} {other.splitlines()[0]}\n', plain)
                self.assertIn(f'href="#{anchor}-{other.splitlines()[0]}"', html)
                self.assertIn(f"{label} {link}\n\n{title}\n\n{guidance}", plain)
                self.assertIn(project.replace("`", ""), plain)
                self.assertIn(dependency.replace("`", ""), plain)
                findings = self.findings(agent)
                self.assertCountEqual([risk["entry"] for risk in findings], [
                    "project-package.json:launch-1", "project-node_modules/@scope/demo/check.sh:launch-1",
                ])
                for risk in findings:
                    self.assertEqual(risk["rule"], "project_checks_off_launch")

        settings = {"permissions": {"defaultMode": "default", "disableBypassPermissionsMode": "disable"}}
        (self.home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
        markdown = self.scan_project("claude", "markdown")
        self.assertEqual(markdown.count("Your user settings disable Claude Code bypass mode through"), 1)
        self.assertIn("**Project launch requests.**", markdown)
        self.assertNotIn("managed settings to turn off Claude Code's bypass mode.", markdown)
        self.assertIn(dependency, markdown)

    # Why: #1468
    def test_npm_lifecycle_gaps_name_unreadable_inputs_and_keep_valid_siblings(self):
        malformed = self.write_package("malformed", {})
        (malformed / "package.json").write_bytes(b"\xff")
        (self.project / "node_modules/incomplete").mkdir()
        self.write_package("valid", {"preinstall": "gemini --yolo", "postinstall": "sh ../outside.sh"})
        (self.project / "node_modules/outside.sh").write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
        self.write_package("@scope/unknown", {"install": 2})
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                findings = self.findings(agent, status=2)
                finding, = findings
                self.assertIn("Line 3 of `node_modules/valid/package.json`", finding["explanation"])
                report = self.scan_project(agent, "markdown", status=2)
                for name in ("malformed/package.json", "incomplete/package.json", "valid/../outside.sh",
                             "@scope/unknown/package.json"):
                    self.assertRegex(report, rf"Not checked[^\n]*`node_modules/{name}`")

    # Why: #1468
    def test_npm_lifecycle_does_not_follow_linked_packages_or_manifests(self):
        modules = self.project / "node_modules"
        outside = self.root / "outside"
        outside.mkdir()
        target = outside / "package.json"
        target.write_text('{"scripts":{"install":"gemini --yolo"}}', encoding="utf-8")
        package = modules / "@scope" / "linked-manifest"
        package.mkdir(parents=True)
        try:
            (modules / "linked-package").symlink_to(outside, target_is_directory=True)
            (package / "package.json").symlink_to(target)
            (modules / "@linked-scope").symlink_to(package.parent, target_is_directory=True)
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:
                raise
            self.skipTest(str(error))
        self.assertEqual(self.findings("codex", status=2), [])
        report = self.scan_project("codex", "markdown", status=2)
        for name in ("linked-package/package.json", "@scope/linked-manifest/package.json", "@linked-scope"):
            self.assertRegex(report, rf"Not checked[^\n]*`node_modules/{name}`")

    # Why: #1468
    def test_npm_lifecycle_finds_a_late_package_in_a_large_install(self):
        for number in range(60):
            self.write_package(f"@scope/pkg-{number:03}", {})
        for number in reversed(range(575)):
            self.write_package(f"pkg-{number:03}", {})
        self.write_package("z-final", {"postinstall": "gemini --yolo"})
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent)
                self.assertIn("Line 3 of `node_modules/z-final/package.json` (npm `postinstall`)",
                              finding["explanation"])
                self.assertIn("Gemini CLI", finding["explanation"])
                self.assertIn("Remove `--yolo`", finding["advice"])

    # Why: #1544
    def test_missing_npm_manifests_share_a_gap_and_keep_a_late_launch_until_repaired(self):
        modules = self.project / "node_modules"
        for number in range(2047):
            (modules / f"empty-{number:04}").mkdir(parents=True)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.write_package("z-valid", {"install": "gemini --yolo"})
                report = self.scan_project(agent, "markdown", status=2)
                gaps = [line for line in report.splitlines() if "Not checked" in line and "node_modules" in line]
                self.assertLessEqual(len(gaps), 2)
                self.assertLessEqual(len("\n".join(gaps)), 512)
                self.assertRegex(report, r"Not checked[^\n]*`node_modules`[^\n]*missing package.json")
                self.assertIn("Line 3 of `node_modules/z-valid/package.json`", report)
                self.assertIn("Remove `--yolo`", report)
                self.write_package("z-valid", {"install": "gemini"})
                self.assertEqual(self.findings(agent, status=2), [])

    def fill_npm_budget(self):
        for number in range(8):
            scripts = {"install": "gemini --yolo"} if number == 7 else {}
            manifest = self.write_package(f"pkg-{number}", scripts) / "package.json"
            manifest.write_bytes(manifest.read_bytes().ljust(1024 * 1024))
        return manifest

    # Why: #1544
    def test_npm_exact_fit_shows_the_launch_and_names_the_next_skipped_manifest(self):
        self.fill_npm_budget()
        for later in (False, True):
            if later:
                self.write_package("pkg-8", {"install": "gemini --yolo"})
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, later=later):
                    report = self.scan_project(agent, "markdown", status=2 if later else 0)
                    self.assertIn("Line 3 of `node_modules/pkg-7/package.json`", report)
                    if later:
                        self.assertRegex(report, r"Not checked[^\n]*`node_modules/pkg-8/package.json`[^\n]*byte limit")
                        self.assertNotIn("Line 3 of `node_modules/pkg-8/package.json`", report)
                    else:
                        self.assertNotIn("byte limit", report)

    # Why: #1544
    def test_npm_over_budget_manifest_with_a_valid_prefix_gives_no_launch(self):
        manifest = self.fill_npm_budget()
        manifest.write_bytes(manifest.read_bytes() + b" ")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent, status=2), [])
                report = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(report, r"Not checked[^\n]*`node_modules/pkg-7/package.json`[^\n]*byte limit")

    # Why: #1468
    def test_npm_lifecycle_file_count_limit_checks_a_deterministic_subset(self):
        for number in reversed(range(1025)):
            self.write_package(f"pkg-{number:04}", {"install": "gemini --yolo" if number in (0, 1024) else "echo ok"})
        finding, = self.findings("codex", status=2)
        self.assertIn("node_modules/pkg-0000/package.json", finding["explanation"])
        report = self.scan_project("codex", "markdown", status=2)
        self.assertRegex(report, r"Not checked[^\n]*`node_modules/pkg-1024/package.json`[^\n]*file limit")
        self.assertNotIn("Line 3 of `node_modules/pkg-1024/package.json`", report)

    @contextmanager
    def assert_scan_within_ten_seconds(self, output):
        start = time.perf_counter()
        yield
        self.assertLessEqual(time.perf_counter() - start, 10, output)

    # Why: #1468, #1554, #1618
    def test_npm_lifecycle_byte_limit_includes_referenced_scripts(self):
        for number in range(9):
            package = self.write_package(f"pkg-{number}", {"install": "sh check.sh"})
            script = package / "check.sh"
            script.write_text("gemini --yolo\n" + "#" * (1024 * 1024 - 32), encoding="utf-8")
        with self.assert_scan_within_ten_seconds("JSON"):
            findings = self.findings("codex", status=2)
        self.assertEqual(len(findings), 7)
        self.assertIn("Line 1 of `node_modules/pkg-6/check.sh`", findings[-1]["explanation"])
        with self.assert_scan_within_ten_seconds("Markdown"):
            report = self.scan_project("codex", "markdown", status=2)
        self.assertRegex(report, r"Not checked[^\n]*`node_modules/pkg-7/check.sh`[^\n]*byte limit")
        self.assertNotIn("Line 1 of `node_modules/pkg-7/check.sh`", report)

    # Why: #1468
    def test_npm_lifecycle_directory_limit_names_the_scope_and_keeps_siblings(self):
        for number in range(2049):
            self.write_package(f"@huge/pkg-{number}", {"install": "gemini --yolo"})
        self.write_package("valid", {"install": "gemini --yolo"})
        finding, = self.findings("codex", status=2)
        self.assertIn("node_modules/valid/package.json", finding["explanation"])
        report = self.scan_project("codex", "markdown", status=2)
        self.assertRegex(report, r"Not checked[^\n]*`node_modules/@huge`[^\n]*directory entry limit")

    # Why: #1468
    def test_npm_lifecycle_shares_a_script_location_with_a_project_trigger(self):
        package = self.write_package("shared", {"install": "sh check.sh", "postinstall": "sh ./check.sh"})
        (package / "check.sh").write_text("gemini --yolo\n", encoding="utf-8")
        (self.project / "Makefile").write_text("check:\n\tsh node_modules/shared/check.sh\n", encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent)
                evidence = finding["explanation"]
                self.assertIn("Line 1 of `node_modules/shared/check.sh`", evidence)
                self.assertIn("Line 2 of `Makefile`", evidence)
                self.assertIn("Line 3 of `node_modules/shared/package.json` (npm `install`)", evidence)
                self.assertIn("Line 4 of `node_modules/shared/package.json` (npm `postinstall`)", evidence)

    # Why: #1468, #1470
    def test_npm_and_gemini_hook_keep_both_triggers_for_one_shell_location(self):
        package = self.write_package("shared", {"install": "sh check.sh"})
        (package / "check.sh").write_text("gemini --yolo\n", encoding="utf-8")
        hooks = self.project / ".gemini/settings.json"
        hooks.parent.mkdir()
        hooks.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": "sh node_modules/shared/check.sh"},
        ]}]}}), encoding="utf-8")
        location = "Line 1 of `node_modules/shared/check.sh`"
        triggers = ("Line 3 of `node_modules/shared/package.json` (npm `install`)",
                    "`hooks.SessionStart[0].hooks[0]` in `.gemini/settings.json`")
        condition = "Gemini runs enabled, trusted hooks on matching events."
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent)
                self.assertEqual(finding["entry"], "project-node_modules/shared/check.sh:launch-1")
                self.assertIn(location, finding["explanation"])
                for trigger in triggers:
                    self.assertIn(trigger, finding["explanation"])
                markdown = self.scan_project(agent, "markdown")
                self.assertEqual(markdown.split("### ", 1)[1].count(location), 1)
                self.assertIn(f"[{location}](#", markdown.split("### ", 1)[0])
                self.assertEqual(markdown.count(condition), 1)
                for trigger in triggers:
                    self.assertIn(trigger, markdown)
