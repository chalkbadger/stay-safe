import json
import re
import shutil

from scripts.report_size import FIXTURES
from stay_safe.report import page, plain_markdown
from tests.findings_say_what_to_do.test_plain_findings import HOW
from tests.support import ConfigCase, agent_home, run_home


class IncidentStoryTests(ConfigCase):
    # Why: #1620
    def test_servers_and_hook_share_the_first_story_and_keep_their_own_incidents(self):
        project = self.root / "project"
        shutil.copytree(FIXTURES / "cc-multi-warning", project)
        outputs = {}
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, "--agent", "claude", "--format", fmt, cwd=project)
            self.assertEqual(run.returncode, 2, run.stderr)
            outputs[fmt] = run.stdout
        report = json.loads(outputs["json"])
        results = json.loads(outputs["sarif"])["runs"][0]["results"]
        markdown = outputs["markdown"]
        blocks = re.split(r"(?m)^### Claude Code finding \d+\n", markdown)
        self.assertIn("The cited assessment describes agent loops", blocks[1])
        self.assertEqual(report["incident_status"], "reported, not verified")
        story = HOW["configured_program"]
        reference = "See [finding 3](#claude-code-finding-3)."
        for number, entry, evidence, advice in (
            (3, "mcp-1:mcpServers.git-image", "transport: stdio; program: docker", '["git-image"]'),
            (4, "mcp-1:mcpServers.git-package", "transport: stdio; program: uvx", '["git-package"]'),
            (5, "settings-1:hooks", "command withheld; SessionStart", "remove hook 1 of matcher group 1"),
        ):
            ids = ["I13", "I14", "I19", "I33"] + (["I69"] if number == 5 else [])
            self.assert_finding(report, "configured_program", entry, incidents=ids)
            result, = [item for item in results if item["ruleId"] == "configured_program"
                       and item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry]
            self.assertEqual(result["properties"]["incidents"], ids)
            citations = ", ".join(f"[{i}]({report['incident_links'][i]})" for i in ids)
            for i in ids:
                self.assertIn(f"/incidents.md#{i.lower()}-", report["incident_links"][i])
            block = blocks[number]
            self.assertIn(f"setting `{entry}` = `{evidence}", block)
            self.assertIn(advice, block.split("*What to do:*")[1])
            expected = story if number == 3 else reference
            self.assertIn(f"*How it has gone wrong:* {expected} {citations} (reported, not verified).", block)
        self.assertEqual(markdown.count(story), 1)
        self.assertEqual(plain_markdown(markdown).count("How it has gone wrong: See finding 3."), 2)
        html = page(None, text=markdown, title="Report")
        self.assertIn('<h3 id="claude-code-finding-3">Claude Code finding 3</h3>', html)
        self.assertEqual(html.count('See <a href="#claude-code-finding-3">finding 3</a>.'), 2)

    # Why: #1620
    def test_selected_codex_files_link_to_the_first_matching_story(self):
        args = ["--agent", "codex"]
        for number in range(3):
            path = self.config('notify = ["example"]\n', f"file-{number}.toml")
            args.extend(["--config", str(path)] if not number else [f"--config={path}"])
        run = run_home(self.root, *args)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        blocks = re.split(r"(?m)^### Finding \d+\n", run.stdout)
        numbers = [n for n, block in enumerate(blocks) if ":notify` = " in block]
        self.assertEqual(len(numbers), 3)
        first = numbers[0]
        self.assertIn(HOW["configured_program"], blocks[first])
        self.assertEqual(run.stdout.count(HOW["configured_program"]), 1)
        for n in numbers[1:]:
            self.assertIn(f"*How it has gone wrong:* See [Finding {first}](#finding-{first}). [I13]", blocks[n])

    # Why: #1620
    def test_claude_hook_points_to_the_codex_story_in_a_combined_report(self):
        home = agent_home(self.root, codex='notify = ["example"]',
                          claude='{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"example"}]}]}}')
        run = run_home(home)
        self.assertEqual(run.returncode, 2, run.stderr)
        codex, claude = run.stdout.split("# Claude Code configuration diagnostic")
        self.assertIn(HOW["configured_program"], codex.split("### Finding 2\n")[1])
        self.assertNotIn(HOW["configured_program"], claude)
        self.assertIn("*How it has gone wrong:* See [Codex finding 2](#finding-2). [I13]", claude)
        self.assertIn("See Codex finding 2.", plain_markdown(claude))
