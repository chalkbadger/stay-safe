import json
import re

from tests.managed_settings import ManagedSettingsCase
from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE
from tests.support import run_home, section


BACKGROUND = "claude_background_bypass"
BLOCK = "disableBypassPermissionsMode"
LOCATION = "Line 2 of `Makefile`"


class ClaudeBypassLaunchSettingsTests(DirectLaunchCase):
    def scan(self, output):
        return run_home(self.home, "--agent", "claude", "--format", output, cwd=self.project,
                        STAY_SAFE_TEST_NO_NETWORK="1")

    # Why: #1496
    def test_discovered_request_stays_visible_when_user_settings_disable_bypass(self):
        makefile = self.project / "Makefile"
        recipe = f"check:\n\tclaude {CLAUDE_OPTION} -p fixture\n"
        makefile.write_text(recipe, encoding="utf-8")
        (self.project / ".mcp.json").write_text('{"mcpServers":{"fixture":{"command":"offline-fixture-server"}}}',
                                                     encoding="utf-8")
        path = self.home / ".claude" / "settings.json"
        settings = {"skipDangerousModePermissionPrompt": True, "permissions": {"defaultMode": "default"}}

        for state in ("accepted", "disabled", "uncertain", "removed"):
            if state == "disabled":
                settings["permissions"][BLOCK] = "disable"
            if state == "uncertain":
                settings["sandbox"] = {"network": {"httpProxyPort": None}}
            if state == "removed":
                del settings["sandbox"]
                makefile.write_text(recipe.replace(CLAUDE_OPTION, ""), encoding="utf-8")
            path.write_text(json.dumps(settings), encoding="utf-8")
            run = self.scan("markdown")
            self.assertEqual(run.returncode, 2 if state == "uncertain" else 0)
            findings = json.loads(self.scan("json").stdout)["risks"]
            with self.subTest(state=state, surface="background"):
                self.assertEqual(any(f["rule"] == BACKGROUND for f in findings), state == "accepted")
                if state == "uncertain":
                    self.assertIn("may not load this settings file", run.stdout)
            with self.subTest(state=state, surface="setup"):
                setup = section(run.stdout, "Claude Code setup")
                if state == "accepted":
                    self.assertNotIn("how Claude Code starts", setup)
                    self.assertRegex(setup, r"\[.*project launch.*\]\(#claude-code-finding-\d+\)")
                elif state == "removed":
                    self.assertNotIn("project launch", setup)
            with self.subTest(state=state, surface="launch"):
                launch = [f for f in findings if f["rule"] == RULE]
                if state == "removed":
                    self.assertEqual(launch, [])
                    continue
                finding, = launch
                self.assertIn(LOCATION, finding["explanation"])
                self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", finding["advice"])
                if state == "disabled":
                    self.assertNotIn(f"{LOCATION} can start Claude Code without permission prompts", run.stdout)
                    self.assertIn(f"{LOCATION} requests", run.stdout)
                    self.assertIn(f"`permissions.{BLOCK}`", finding["explanation"])
                    self.assertIn("user settings", finding["explanation"])
                    self.assertNotIn("rejects", finding["explanation"])
                else:
                    self.assertNotIn(f"`permissions.{BLOCK}`", finding["explanation"])

    # Why: #1496
    def test_uncertain_saved_acceptance_keeps_the_launch_link_and_mcp_exception_until_repaired(self):
        (self.project / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION} -p fixture\n", encoding="utf-8")
        (self.project / ".mcp.json").write_text('{"mcpServers":{"fixture":{"command":"offline-fixture-server"}}}',
                                               encoding="utf-8")
        path = self.home / ".claude" / "settings.json"
        settings = {"skipDangerousModePermissionPrompt": True, "permissions": {"defaultMode": "default"}}
        note = "Claude Code may not load this settings file."
        for uncertain in (True, False):
            if uncertain:
                settings["sandbox"] = {"network": {"httpProxyPort": None}}
            else:
                del settings["sandbox"]
            path.write_text(json.dumps(settings), encoding="utf-8")
            markdown = self.scan("markdown")
            self.assertEqual(markdown.returncode, 2 if uncertain else 0)
            report = json.loads(self.scan("json").stdout)
            server = self.assert_finding(report, "configured_program", "mcp-1:mcpServers.fixture")
            launch = self.assert_finding(report, RULE, "project-Makefile:launch-1")
            self.assertIn(LOCATION, launch["explanation"])
            self.assertIn(f"Remove `{CLAUDE_OPTION}`", launch["advice"])
            self.assertEqual(bool(self.findings_for_rule(report, BACKGROUND)), not uncertain)
            setup = section(markdown.stdout, "Claude Code setup")
            with self.subTest(uncertain=uncertain, surface="setup"):
                self.assertRegex(setup, r"\[project launch \d+\]\(#claude-code-finding-\d+\)")
                self.assertIn("can start without asking once you trust the folder", setup)
                if uncertain:
                    self.assertIn("if Claude Code loads this file", setup)
            with self.subTest(uncertain=uncertain, surface="finding"):
                self.assertIn(f"except after you trust the folder if you start Claude Code with `{CLAUDE_OPTION}`",
                              server["explanation"])
                self.assertEqual(note in server.get("state_note", ""), uncertain)
                self.assertEqual(markdown.stdout.count(note), int(uncertain))


class ManagedBypassLaunchSettingsTests(ManagedSettingsCase):

    def mixed_launch_inputs(self):
        return {
            "GEMINI.md": "Run `gemini --yolo`.\n",
            "Makefile": f"first:\n\tclaude {CLAUDE_OPTION} -p fixture\n"
                        "second:\n\tclaude --permission-mode=bypassPermissions -p fixture\n",
        }

    # Why: #1546
    def test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice(self):
        locations = {
            "Line 1 of `GEMINI.md`": ("GEMINI.md", "--yolo"),
            LOCATION: ("Makefile", CLAUDE_OPTION),
            "Line 4 of `Makefile`": ("Makefile", "--permission-mode=bypassPermissions"),
        }
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('approval_policy = "on-request"\nsandbox_mode = "read-only"\n', encoding="utf-8")
        for managed in (False, True):
            if managed:
                self.write_managed({"permissions": {BLOCK: "disable"}})
            for name, content in self.mixed_launch_inputs().items():
                (self.project / name).write_text(content, encoding="utf-8")
            run = self.scan("markdown", agent=None)
            self.assertEqual(run.returncode, 2 if managed else 0, run.stderr)
            for label, report in zip(("Finding", "Claude Code finding"), run.stdout.split(
                    "# Claude Code configuration diagnostic")):
                with self.subTest(managed=managed, report=label, surface="policy"):
                    links, blocks = self.mixed_launch_blocks(report, label)
                    for location, (name, _) in locations.items():
                        if name != "Makefile":
                            continue
                        target, = [anchor for anchor in links if location in blocks[anchor]]
                        self.assertEqual(links[target], location)
                        detail = blocks[target]
                        title = detail.splitlines()[0]
                        if managed:
                            self.assertRegex(title, r"requests Claude Code bypass mode|Claude Code bypass request")
                            self.assertIn("requests Claude Code bypass mode", detail)
                            self.assertNotIn("without permission prompts", title)
                            guidance = self.linked_launch_guidance(detail, blocks)
                            self.assertIn(f"Managed policy in `{self.system_path(self.managed)}`", guidance)
                            self.assertIn(f"`permissions.{BLOCK}` to disable bypass when that policy applies", guidance)
                        else:
                            self.assertIn("without permission prompts", title)
                            guidance = self.linked_launch_guidance(detail, blocks)
                            self.assertIn(f"`permissions.{BLOCK}` to `\"disable\"` in managed settings", guidance)
            with self.subTest(managed=managed, surface="action and rule"):
                for label, report in zip(("Finding", "Claude Code finding"), run.stdout.split(
                        "# Claude Code configuration diagnostic")):
                    links, blocks = self.mixed_launch_blocks(report, label)
                    visited = set()
                    for location, (_, option) in reversed(locations.items()):
                        target, = [anchor for anchor in links if location in blocks[anchor]]
                        visited.add(target)
                        detail = blocks[target]
                        self.assertIn(f"`{option}`", detail)
                        guidance = self.linked_launch_guidance(detail, blocks)
                        self.assertRegex(guidance, rf"Remove (?:`{re.escape(option)}`|(?:each|the) listed options?) "
                                                   r"[^\n]*(?:scan again|rescan)")
                        self.assertRegex(guidance, rf"\[[^\]\n]+\]\(https://github\.com/chalkbadger/stay-safe/"
                                                   rf"blob/[0-9a-f]{{40}}/docs/rules\.md#{RULE}\)")
                        self.assertRegex(guidance, r"(?i)options request launches without permission prompts")
                        self.assertRegex(guidance, r"\[monitor-1b7b58\]\(https://[^)]+/incidents/monitor-1b7b58\.md\)")
                        self.assertIn("(reported, not verified)", guidance)
                    self.assertEqual(len(visited), len(locations))
                for name, option in locations.values():
                    path = self.project / name
                    path.write_text(path.read_text(encoding="utf-8").replace(f" {option}", "", 1), encoding="utf-8")
                repaired = self.scan("markdown", agent=None)
                self.assertEqual(repaired.returncode, run.returncode, repaired.stderr)
                self.assertNotIn(RULE, repaired.stdout)
                for location in locations:
                    self.assertNotIn(location, repaired.stdout)

    def mixed_launch_blocks(self, report, label):
        overview, _, _ = report.partition(f"\n### {label} ")
        blocks = {heading.lower().replace(" ", "-"): body for heading, body in re.findall(
            rf"(?ms)^### ({label} \d+)\n\n(.*?)(?=^### |^## |\Z)", report)}
        links = {target: title for title, target in re.findall(r"(?m)^\d+\. \[(.+?)\]\(#([\w-]+)\)", overview)
                 if target in blocks}
        return links, blocks

    def linked_launch_guidance(self, detail, blocks):
        shared = re.findall(r"\[[^\]]+\]\(#([\w-]+)\)", detail)
        return detail + "\n" + "\n".join(blocks[anchor] for anchor in shared)

    # Why: #1459
    def test_managed_bypass_lock_replaces_admin_advice_but_keeps_the_request(self):
        (self.project / "Makefile").write_text(
            f"check:\n\tclaude {CLAUDE_OPTION} -p fixture\n"
            f"verify:\n\tclaude {CLAUDE_OPTION} -p other-fixture\n", encoding="utf-8")
        self.write_settings({"skipDangerousModePermissionPrompt": True}, "user")
        self.write_managed({"permissions": {BLOCK: "disable"}})
        path = self.system_path(self.managed)
        md = self.scan("markdown")
        raw = self.scan()
        self.assertEqual((md.returncode, raw.returncode), (2, 2))
        report = json.loads(raw.stdout)
        repair = f"Remove `{CLAUDE_OPTION}` and rescan."
        numbers = []
        for index, location in enumerate((LOCATION, "Line 4 of `Makefile`"), 1):
            with self.subTest(location=location):
                finding = self.assert_finding(report, RULE, f"project-Makefile:launch-{index}", advice=repair)
                self.assertIn(f"{location} requests", finding["explanation"])
                self.assertIn(path, finding["explanation"])
                self.assertIn(f"`permissions.{BLOCK}`", finding["explanation"])
                self.assertIn("when that policy applies", finding["explanation"])
                match = re.search(rf"\[{re.escape(location)}\]\(#claude-code-finding-(\d+)\)", md.stdout)
                self.assertIsNotNone(match, md.stdout)
                self.assertIn(f"### Claude Code finding {match[1]}\n\n**{location} requests Claude Code bypass mode.**", md.stdout)
                numbers.append(match[1])
                self.assertNotIn(f"{location} can start Claude Code without permission prompts", md.stdout)
        first, second = numbers
        context = f"Managed policy in `{path}` configures"
        details = dict(re.findall(r"(?ms)^### Claude Code finding (\d+)\n(.*?)(?=^### |\Z)",
                                  section(md.stdout, "Claude Code findings")))
        self.assertIn(first, details)
        self.assertIn(second, details)
        first_detail, second_detail = details[first], details[second]
        self.assertEqual(md.stdout.count(context), 1)
        self.assertIn(context, first_detail)
        self.assertIn(f"See [managed bypass policy](#claude-code-finding-{first}).", second_detail)
        for detail in (first_detail, second_detail):
            self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", detail)
        self.assertNotIn("An administrator can set", md.stdout)
        self.assertIn("Managed background bypass", md.stdout)
        self.assertTrue(any(gap.startswith("Managed background bypass:") for gap in report["inspection_gaps"]))

        self.write_drop_in("20-rules.json", {"permissions": {"deny": ["Read"]}})
        self.write_profile({"allowManagedHooksOnly": False})
        unlocked = self.scan("markdown").stdout
        self.assertIn(f"{LOCATION} can start Claude Code without permission prompts", unlocked)
        self.assertIn("An administrator can set", unlocked)

        self.write_profile({"managedSourcesBehavior": "merge", "allowManagedHooksOnly": False})
        merged = json.loads(self.scan().stdout)
        finding = self.assert_finding(merged, RULE, "project-Makefile:launch-1")
        self.assertIn(path, finding["explanation"])
        self.assertEqual(finding["advice"], repair)

    # Why: #1532
    def test_both_agent_reports_show_the_managed_bypass_lock_until_i_remove_the_hook_request(self):
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('sandbox_mode = "read-only"\n', encoding="utf-8")
        hook = self.project / ".git/hooks/pre-commit"
        hook.parent.mkdir(parents=True)
        (hook.parent.parent / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (hook.parent.parent / "config").touch()
        command = f"#!/bin/sh\nclaude {CLAUDE_OPTION} -p fixture\n"
        hook.write_text(command, encoding="utf-8")
        hook.chmod(0o755)
        self.write_managed({"permissions": {BLOCK: "disable"}})
        location = "Line 2 of `.git/hooks/pre-commit`"
        path = self.system_path(self.managed)
        policy = (f"Managed policy in `{path}` configures `permissions.{BLOCK}` to disable bypass "
                  "when that policy applies.")
        repair = f"Remove `{CLAUDE_OPTION}` and rescan."
        for removed in (False, True):
            if removed:
                hook.write_text(command.replace(CLAUDE_OPTION, ""), encoding="utf-8")
            md = self.scan("markdown", agent=None)
            raw = self.scan("json", agent=None)
            self.assertEqual((md.returncode, raw.returncode), (2, 2), (md.stderr, raw.stderr))
            reports = json.loads(raw.stdout)["reports"]
            self.assertEqual([report["harness"] for report in reports], ["Codex", "Claude Code"])
            for report in reports:
                harness = report["harness"]
                markdown = md.stdout.split(f"# {harness} configuration diagnostic", 1)[1].split("\n# ", 1)[0]
                with self.subTest(harness=harness, removed=removed, output="markdown"):
                    self.assertEqual(location in markdown, not removed)
                    self.assertEqual(repair in markdown, not removed)
                    self.assertEqual(policy in markdown, not removed)
                    self.assertNotIn("An administrator can set", markdown)
                with self.subTest(harness=harness, removed=removed, output="json"):
                    if removed:
                        self.assert_no_finding(report, RULE)
                    else:
                        finding = self.assert_finding(report, RULE, "project-.git/hooks/pre-commit:launch-1")
                        self.assertIn(location, finding["explanation"])
                        self.assertIn(policy, finding["explanation"])
                        self.assertEqual(finding["advice"], repair)
