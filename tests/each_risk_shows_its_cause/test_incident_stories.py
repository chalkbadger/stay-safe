import json
import re
import shutil

from scripts.report_size import FIXTURES, write_project
from stay_safe.report import page, plain_markdown
from tests.findings_say_what_to_do.test_plain_findings import HOW
from tests.support import ConfigCase, agent_home, run_home


class IncidentStoryTests(ConfigCase):
    # Why: #1620
    def test_servers_and_hook_share_the_first_story_and_keep_their_own_incidents(self):
        project = self.root / "project"
        write_project(FIXTURES / "cc-multi-warning.project", project)
        self.check_stories(project, expanded=True)
        original = self.root / "original"
        shutil.copytree(project, original, ignore=shutil.ignore_patterns("node_modules"))
        settings = original / ".claude" / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        del data["permissions"]["allow"]
        settings.write_text(json.dumps(data), encoding="utf-8")
        self.check_stories(original, expanded=False)

    def check_stories(self, project, *, expanded):
        outputs = {}
        for fmt in ("markdown", "json", "sarif"):
            run = run_home(self.root, "--agent", "claude", "--format", fmt, cwd=project)
            self.assertEqual(run.returncode, 2, run.stderr)
            outputs[fmt] = run.stdout
        report = json.loads(outputs["json"])
        results = json.loads(outputs["sarif"])["runs"][0]["results"]
        markdown = outputs["markdown"]
        plain = plain_markdown(markdown)
        html = page(None, text=markdown, title="Report")
        blocks = dict(re.findall(r"(?ms)^### Claude Code finding (\d+)\n(.*?)(?=^#{1,3} |\Z)", markdown))
        if expanded:
            launch, = [block for block in blocks.values() if "node_modules/demo/package.json" in block]
        else:
            launch, = [block for block in blocks.values() if "`project-package.json:launch-1`" in block]
            self.assertIn("The cited assessment describes agent loops whose commands ran outside the checks "
                          "of the parent agent.", launch)
        self.assertIn("[monitor-1b7b58](", launch)
        self.assertIn("/incidents/monitor-1b7b58.md) (reported, not verified).", launch)
        self.assertEqual(report["incident_status"], "reported, not verified")
        story = HOW["configured_program"]
        image = "mcp-1:mcpServers.git-image"
        first, = [n for n, block in blocks.items() if f"setting `{image}` =" in block]
        reference = f"See [finding {first}](#claude-code-finding-{first})."
        link = f'See <a href="#claude-code-finding-{first}">finding {first}</a>.'
        for entry, evidence, advice in (
            (image, "transport: stdio; program: docker", '["git-image"]'),
            ("mcp-1:mcpServers.git-package", "transport: stdio; program: uvx", '["git-package"]'),
            ("settings-1:hooks", "command withheld; SessionStart", "remove hook 1 of matcher group 1"),
        ):
            number, = [n for n, block in blocks.items() if f"setting `{entry}` =" in block]
            if entry != image:
                self.assertLess(int(first), int(number))
            ids = ["I13", "I14", "I19", "I33"] + (["I69"] if entry == "settings-1:hooks" else [])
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
            expected = story if entry == image else reference
            self.assertIn(f"*How it has gone wrong:* {expected} {citations} (reported, not verified).", block)
            heading = f"Claude Code finding {number}"
            text = plain.split(f"\n{heading}\n")[1].split("\nClaude Code finding ")[0]
            anchor = f'<h3 id="claude-code-finding-{number}">{heading}</h3>'
            self.assertEqual(html.count(anchor), 1)
            section = html.split(anchor)[1].split("<h3")[0]
            self.assertIn(f"setting {entry} = {evidence}", text)
            self.assertIn(f"setting <code>{entry}</code> = <code>{evidence}", section)
            self.assertIn(advice, text)
            self.assertIn(advice, section)
            self.assertIn("How it has gone wrong: " + (story if entry == image else f"See finding {first}."), text)
            self.assertIn("<em>How it has gone wrong:</em> " + (story if entry == image else link), section)
        self.assertEqual(markdown.count(story), 1)
        self.assertEqual(plain.count(story), 1)
        self.assertEqual(html.count(story), 1)
        self.assertEqual(plain.count(f"How it has gone wrong: See finding {first}."), 2)
        self.assertEqual(html.count(link), 2)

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
