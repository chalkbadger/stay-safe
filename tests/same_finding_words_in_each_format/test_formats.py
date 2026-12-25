import json
import re

from scripts.report_size import findings, sentences
from tests.support import ROOT, ConfigCase, run_home, without_rule_links


TITLE = "Claude can stop your programs or end your desktop session."
OPENING = "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking."


class FormatTests(ConfigCase):
    def assert_finding_opening(self, title, block, exported, sarif):
        opening = re.split(r"(?m)^\*(?:How it has gone wrong|Evidence|What to do|Rule)", block, 1)[0]
        for sentence in filter(None, sentences(f"{title}\n{opening}".replace("**", ""))):
            self.assertIn(sentence.replace("`", ""), exported.replace("`", ""))
            self.assertIn(sentence.replace("`", ""), sarif.replace("`", ""))

    # Why: #1268
    def test_auto_and_bypass_snapshot_labels_stay_outside_exported_titles(self):
        fixtures = ROOT / "tests" / "report_size_fixtures"
        args = ("--agent", "claude", "--config", str(fixtures / "cc-auto.json"),
                "--config", str(fixtures / "cc-bypass.json"))
        markdown, report, sarif = (run_home(self.root, *args, "--format", fmt).stdout
                                   for fmt in ("markdown", "json", "sarif"))
        report = json.loads(report)
        results = json.loads(sarif)["runs"][0]["results"]
        reads = "Unsandboxed Bash commands can read your credentials and change or delete your files."
        for number, mode in enumerate(("auto", "bypassPermissions"), 1):
            entry = f"settings-{number}:permissions.defaultMode"
            self.assertIn(f"{number + 1}. [{reads}](#claude-code-finding-{number + 1}) In `settings-{number}`.",
                          markdown.splitlines())
            rewrite = (f"When this setting starts Claude Code in `{mode}`, "
                       "Claude can rewrite `~/.claude/CLAUDE.md` without asking.")
            for rule, title in (("unsandboxed_reads", reads), ("global_instructions_writable", rewrite)):
                with self.subTest(mode=mode, rule=rule):
                    self.assert_finding(report, rule, entry, title=title)
                    result, = (item for item in results if item["ruleId"] == rule
                               and item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry)
                    self.assertTrue(result["message"]["text"].startswith(f"{title} "))

    # Why: #1345
    def test_auto_mode_cleanup_has_the_same_title_and_opening_in_each_format(self):
        config = self.config('{"permissions": {"defaultMode": "auto"}}', "settings.json")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            formats[name] = result.stdout

        markdown = without_rule_links(formats["markdown"])
        numbered = re.search(rf"(?m)^\d+\. \[{re.escape(TITLE)}\]\(#claude-code-finding-(\d+)\)$", markdown)
        self.assertIsNotNone(numbered, markdown)
        start = f"### Claude Code finding {numbered[1]}\n\n"
        self.assertIn(f"{start}{OPENING}", markdown)
        self.assertIn("*Rule `unsandboxed_processes`", markdown.split(start)[1].split("\n### ", 1)[0])

        finding, = self.findings_for_rule(json.loads(formats["json"]), "unsandboxed_processes")
        sarif_result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                         if item["ruleId"] == "unsandboxed_processes")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), TITLE)
            self.assertTrue(finding["explanation"].startswith(OPENING), finding)
        with self.subTest(format="sarif"):
            message = sarif_result["message"]["text"]
            self.assertTrue(message.startswith(f"{TITLE} {OPENING}"), message)

    # Why: #1345
    def test_codex_inherited_environment_has_the_same_title_and_opening_in_each_format(self):
        title = "By default, Codex passes environment variables to the commands it runs."
        opening = ("For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
                   "the token has permission to read.")
        config = self.config('sandbox_mode = "read-only"\napproval_policy = "on-request"\n[features]\napps = false\n',
                             "config.toml")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "codex", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            formats[name] = result.stdout

        self.assertIn(f"**{title}** {opening}", formats["markdown"])
        finding, = self.findings_for_rule(json.loads(formats["json"]), "environment_inheritance")
        result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "environment_inheritance")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), title)
            self.assertTrue(finding["explanation"].startswith(opening), finding)
            self.assertIn("apart from a few Codex launch variables", finding["explanation"])
        with self.subTest(format="sarif"):
            message = result["message"]["text"]
            self.assertTrue(message.startswith(f"{title} {opening}"), message)
            self.assertIn("apart from a few Codex launch variables", message)


    # Why: #1345
    def test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports(self):
        config = ROOT / "tests" / "report_size_fixtures" / "cc-pretool-hooks.json"
        title = "Two hooks can block or change a matching tool call, or approve it without asking you."
        opening = "Before the tool runs, each matching hook receives its name and arguments."
        outputs = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            outputs[name] = result.stdout

        self.assertIn(f"2. [{title}](#claude-code-finding-2)", outputs["markdown"])
        self.assertIn(f"### Claude Code finding 2\n\n{opening}", outputs["markdown"])
        risk, = self.findings_for_rule(json.loads(outputs["json"]), "configured_program")
        result, = (item for item in json.loads(outputs["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "configured_program")
        message = result["message"]["text"]
        (heading, block), = next(blocks for (rule, _), blocks in findings(
            without_rule_links(outputs["markdown"])).items() if rule == "configured_program")
        self.assertEqual(risk["title"], title)
        self.assert_finding_opening(heading, block, f"{risk['title']} {risk['explanation']}", message)
        self.assertNotIn(title, risk["explanation"])
        self.assertNotIn("can also block or change a matching tool call", risk["explanation"])
        for text in (risk["explanation"], message):
            self.assertIn("`PreToolUse` (matcher group 1, hook 2)", text)
            self.assertIn("`PreToolUse` (matcher group 1, hook 3)", text)


    # Why: #1345
    def test_all_fixture_opening_sentences_appear_in_json_and_sarif(self):
        for config in sorted((ROOT / "tests" / "report_size_fixtures").iterdir()):
            if config.suffix not in (".json", ".toml"):
                continue
            agent = "claude" if config.name.startswith("cc-") else "codex"
            outputs = {}
            for fmt in ("markdown", "json", "sarif"):
                run = run_home(self.root, "--agent", agent, "--config", str(config), "--format", fmt)
                self.assertIn(run.returncode, (0, 2), run.stderr)
                outputs[fmt] = run.stdout
            markdown = findings(without_rule_links(outputs["markdown"]))
            json_risks = {(risk["rule"], risk["entry"]): risk for risk in json.loads(outputs["json"])["risks"]}
            sarif_risks = {(risk["ruleId"], risk["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]):
                           risk["message"]["text"] for risk in json.loads(outputs["sarif"])["runs"][0]["results"]}
            self.assertEqual(markdown.keys(), json_risks.keys(), config.name)
            self.assertEqual(markdown.keys(), sarif_risks.keys(), config.name)
            for key, blocks in markdown.items():
                with self.subTest(fixture=config.name, finding=key):
                    (title, block), = blocks
                    risk = json_risks[key]
                    exported = " ".join(filter(None, (risk.get("title"), risk["explanation"])))
                    self.assert_finding_opening(title, block, exported, sarif_risks[key])
                    if config.name == "cc-hooks-mcp.json" and key[0] == "configured_program":
                        self.assertNotIn("can also block or change a matching tool call", exported)
                        self.assertNotIn("can also block or change a matching tool call", sarif_risks[key])
