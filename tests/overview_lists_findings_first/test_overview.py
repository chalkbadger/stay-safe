from html.parser import HTMLParser
import json
import re
import subprocess
import sys
from unittest import skipUnless

from stay_safe.report import inspect, render
from tests.codex_requirements import LISTS, RequirementsCase
from tests.report_support import GROUP_1, LEAD_IN, OverviewCase, listed, overview
from tests.support import SELECTOR_GAP, hang_guard
from tests.support import without_rule_links
from tests.support import closing_line, REPORT, ROOT, ConfigCase, agent_home, copy_checkout, run_checkout, run_home, section

GROUP_2 = "**Network access, credentials, and connected tools**"
GROUP_3 = "**Something else has to be tampered with first**"
NOT_RANKED = ("**Based on Codex's source code and not yet seen in a live run, so stay-safe has no basis to rank these. "
              "That does not make them minor.**")
NO_FINDINGS = ("None of stay-safe's rules matched your settings. That doesn't mean your setup is safe: "
               "see what stay-safe didn't check and what this report can't see, below.")

SANDBOX_OFF = "Your config turns off Codex’s sandbox."

QUIET = 'approval_policy = "on-request"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\nshell_environment_policy = { inherit = "none" }\n'
EVERY_GROUP = """approval_policy = "never"
sandbox_mode = "danger-full-access"
profile = "work"

[mcp_servers.github]
command = "seed-command"

[mcp_servers.search]
url = "https://seed-host.example/mcp"
default_tools_approval_mode = "approve"
"""
CHANNELS = QUIET.replace("read-only", "workspace-write") + """
[sandbox_workspace_write]
network_access = true

[apps.files]
default_tools_approval_mode = "prompt"

[apps.calendar]
default_tools_approval_mode = "prompt"
"""
APPROVALS = ('\nprefix_rule(pattern=["git", "status"], decision="allow")\n' + "\n" * 7
             + 'prefix_rule(pattern=["curl"], decision="allow")\n')
SANDBOX_ONLY = QUIET.replace("read-only", "danger-full-access")
MOST_COMMANDS = "With these settings, Codex runs most commands without approval."


def details(report):
    body = section(without_rule_links(report), "Findings")
    found = []
    for item in body.split("\n\n---\n\n"):
        number = re.search(r"^### Finding (\d+)\n\n\*\*(.+?)\*\*(?: |$)", item, re.MULTILINE)
        trace = re.search(r"\n\n\*Rule `([a-z_]+)` · (?:setting|rules entry) `(.+?)` = ", item)
        found.append((int(number[1]) if number else None, number[2] if number else None,
                      trace[1] if trace else None, trace[2] if trace else None))
    return found


class Targets(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.links, self.overview_links, self.ids, self.text, self.tags, self.words = [], [], [], {}, [], []
        self.current = self.link_start = None
        self.in_list = False
        self.finding_links = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attributes = dict(attrs)
        if tag == "ol":
            self.in_list = True
        if "href" in attributes:
            self.links.append(attributes["href"])
            if self.current is None:
                self.overview_links.append(attributes["href"])
                if self.in_list:
                    self.link_start = len(self.words)
        if "id" in attributes:
            self.ids.append(attributes["id"])
            if tag in ("h2", "h3"):
                self.current = attributes["id"]
                self.text[self.current] = ""

    def handle_endtag(self, tag):
        if tag == "ol":
            self.in_list = False
        if tag == "a" and self.link_start is not None:
            self.finding_links.append(("".join(self.words[self.link_start:]), self.links[-1]))
            self.link_start = None

    def handle_data(self, data):
        self.words.append(data)
        if self.current is not None:
            self.text[self.current] += data


class OverviewTests(OverviewCase):
    # Why: #1172
    def test_claude_settings_with_no_findings_keep_the_count_and_reminder(self):
        path = self.config('{"permissions":{"defaultMode":"default"}}', "settings.json")
        run = run_home(agent_home(self.root), "--agent", "claude", "--config", str(path), "--format", "markdown",
                       cwd=self.root, STAY_SAFE_TEST_NO_NETWORK="1")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("0 findings, 0 things not checked.", run.stdout.splitlines()[:3])
        reminder = NO_FINDINGS.replace("your settings", "your Claude Code settings")
        self.assertEqual(section(run.stdout, "Claude Code findings"), reminder)

    # Why: #351
    def test_claude_command_titles_name_the_source_and_trigger(self):
        settings = {"permissions": {"defaultMode": "default"}, "apiKeyHelper": "private-helper",
                    "fileSuggestion": {"type": "command", "command": "private-suggest"},
                    "statusLine": {"type": "command", "command": "private-status"}}
        home = agent_home(self.root, claude=json.dumps(settings))
        project = self.root / "repo"
        path = project / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(settings), encoding="utf-8")
        hosted = run_home(home, "--agent", "claude", cwd=project, CLAUDE_CODE_REMOTE="true")
        self.assertEqual(hosted.returncode, 0, hosted.stderr)
        hosted_overview = hosted.stdout.split("## Claude Code findings", 1)[0]
        self.assertEqual(hosted.returncode, 0, hosted.stderr)
        self.assertNotIn("private-", hosted.stdout)
        self.assertEqual(re.findall(r"^(\d+)\. \[(.*?)\]\(#claude-code-finding-\1\)", hosted_overview, re.M),
                         [("1", "`apiKeyHelper`"), ("2", "`fileSuggestion`"), ("3", "`statusLine`")])
        for n, field in enumerate(("apiKeyHelper", "fileSuggestion", "statusLine"), 1):
            detail = hosted.stdout.split(f"### Claude Code finding {n}\n\n")[1].split("\n---")[0]
            self.assertTrue(detail.startswith(f"**`{field}`** This project file specifies a command in `{field}`."))
            self.assertIn("Its use by the cloud runtime was not checked.", detail)
            self.assertIn(f"`settings-1:{field}`", detail)
        for scope, command, args in (
            ("project", "the project’s command", ()),
            ("selected", "the selected file’s command", ("--config", str(path))),
            ("user", "the command from your user settings", ()),
        ):
            with self.subTest(scope=scope):
                if scope == "user":
                    path.unlink()
                run = run_home(home, "--agent", "claude", *args, cwd=project)
                self.assertEqual(run.returncode, 0, run.stderr)
                overview = run.stdout.split("## Claude Code findings", 1)[0]
                credential_command = "this project’s command" if scope == "project" else command
                self.assertEqual(re.findall(r"^(\d+)\. \[(.*?)\]\(#claude-code-finding-\1\)$", overview, re.M),
                                 [("1", "Get credentials for model requests"),
                                  ("2", "Suggest files in trusted projects"),
                                  ("3", "Update the status line in trusted projects")])
                self.assertEqual(re.findall(r"^### Claude Code finding \d+\n\n\*\*(.+?)\*\*", run.stdout, re.M), [
                    f"Claude Code can run {credential_command} to get a credential for model requests.",
                    f"When you type `@` in a trusted project, Claude Code can run {command} to suggest files.",
                    f"Once the project is trusted, Claude Code can run {command} to update your status line.",
                ])
                self.assertNotIn("private-", run.stdout)

    # Why: #163, #1704
    def test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html(self):
        path = self.config(json.dumps({"permissions": {"defaultMode": "default",
                                                      "allow": ["Bash(make *)", "Bash(git status)", "WebFetch(domain:example.invalid)"]}}))
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--agent", "claude", "--config", str(path), "--format", "markdown",
                           "--save", cwd=checkout)
        self.assertEqual(run.returncode, 0)
        self.assertRegex(run.stdout, r"(?m)^1\. \[2 saved approvals\..*\]\(#claude-code-finding-1\)\n\n"
                         r"\*\*Network access\*\*\n\n2\. \[Fetch matching addresses under rule 3\]\(#claude-code-finding-2\)")
        page = (checkout / REPORT).read_text()
        self.assertEqual(re.findall(r'<ol start="(\d+)">', page), ["1", "2"])
        group = page.split('id="claude-code-finding-1"')[1].split('id="claude-code-finding-2"')[0]
        self.assertIn("settings-1:permissions.allow.1", group)
        self.assertIn("settings-1:permissions.allow.2", group)
        self.assertNotIn("settings-1:permissions.allow.3", group)
        self.assertIn("settings-1:permissions.allow.3", page.split('id="claude-code-finding-2"')[1])

    def test_every_finding_appears_once_in_policy_order_with_matching_details(self):
        report = self.report(EVERY_GROUP, CHANNELS, CHANNELS, rules=APPROVALS)
        markdown = render(report, "markdown")
        expected = [
            ("unrestricted_filesystem", "config-1:sandbox_mode"),
            ("legacy_sandbox_credential_reads", "config-2:sandbox_mode"),
            ("legacy_sandbox_credential_reads", "config-3:sandbox_mode"),
            ("workspace_write_without_prompts", "config-2:sandbox_mode"),
            ("workspace_write_without_prompts", "config-3:sandbox_mode"),
            ("commands_without_prompts", "config-1:approval_policy"),
            ("saved_approval", "rules-1:prefix_rule.2"),
            ("saved_approval", "rules-1:prefix_rule.10"),
            ("destructive_tools", "config-2:apps.calendar"),
            ("destructive_tools", "config-2:apps.files"),
            ("destructive_tools", "config-3:apps.calendar"),
            ("destructive_tools", "config-3:apps.files"),
            ("network_access", "config-2:sandbox_workspace_write.network_access"),
            ("network_access", "config-3:sandbox_workspace_write.network_access"),
            ("environment_inheritance", "config-1:shell_environment_policy"),
            ("automatic_tools", "config-1:approval_policy"),
            ("automatic_tools", "config-1:mcp_servers.search"),
            ("configured_program", "config-1:mcp_servers.github"),
            ("self_described_tools", "config-1:mcp_servers.github")]
        found = details(markdown)
        self.assertEqual([(rule, entry) for _, _, rule, entry in found], expected)
        self.assertEqual([number for number, *_ in found], list(range(1, 20)))
        headings = [GROUP_1] * 8 + [GROUP_2] * 9 + [GROUP_3, NOT_RANKED]
        labels = (["Unrestricted file access"] + ["Read credential files"] * 2 + ["Change workspace files"] * 2
                  + ["Skip permission prompts", "Run commands matching `prefix_rule.2`", "Run commands matching `prefix_rule.10`"]
                  + ["Change or delete data with `apps.calendar`", "Change or delete data with `apps.files`"] * 2
                  + ["Network access via `sandbox_workspace_write.network_access`"] * 2
                  + ["Inherited environment variables", "Skip tool prompts under `approval_policy`",
                     "Skip tool prompts under `mcp_servers.search`", "Start the program for `mcp_servers.github`",
                     "Skip tool prompts under `mcp_servers.github`"])
        self.assertEqual(listed(markdown), [
            (heading, number, f"[{label}](#finding-{number}) (`{entry.split(':')[0]}`)")
            for heading, label, (number, _, _, entry) in zip(headings, labels, found)])
        plain = render(report, "plain")
        for label, (number, headline, _, entry) in zip(labels, found):
            line = f"{number}. {label.replace('`', '')} ({entry.split(':')[0]})"
            self.assertEqual(plain.count("\n" + line + "\n"), 1)
            self.assertEqual(plain.count(f"\nFinding {number}\n"), 1)
            self.assertIn(f"\nFinding {number}\n\n{headline.replace('`', '')}", plain)
        self.assertLess(plain.index("\n16. "), plain.index("\nFinding 1\n"))
        self.assertNotIn("#finding", plain)

    # Why: #1620
    def test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding(self):
        report = self.report(SANDBOX_ONLY, SANDBOX_ONLY)
        markdown = render(report, "markdown")
        self.assertEqual(listed(markdown), [(GROUP_1, 1, f"[Unrestricted file access](#finding-1) (`config-1`)"),
                                            (GROUP_1, 2, f"[Unrestricted file access](#finding-2) (`config-2`)"),
                                            (GROUP_1, 3, f"[Skip permission prompts](#finding-3) (`config-1`)"),
                                            (GROUP_1, 4, f"[Skip permission prompts](#finding-4) (`config-2`)")])
        body = section(markdown, "Findings")
        for number in (1, 2):
            heading = f"Finding {number}"
            self.assertEqual(body.count(f"### {heading}\n"), 1)
            finding = body.split(f"### {heading}\n\n", 1)[1].split("\n\n---\n\n", 1)[0]
            self.assertTrue(finding.startswith(f"**{SANDBOX_OFF}** "), finding)
            self.assertIn(f"*Rule `unrestricted_filesystem` · setting `config-{number}:sandbox_mode` = ", without_rule_links(finding))
        self.assertEqual(markdown.count("\n## Not checked (0)\n"), 1)
        page = Targets(render(report, "html"))
        self.assertEqual([link for link in page.links if link.startswith("#")],
                         ["#finding-1", "#finding-3", "#finding-2", "#finding-4", "#finding-1",
                          "#finding-2", "#finding-3", "#finding-4", "#finding-3", "#finding-1", "#finding-4", "#finding-3"])
        for target in ("finding-1", "finding-2", "not-checked-0"):
            self.assertEqual(page.ids.count(target), 1)
        self.assertLess(page.ids.index("finding-1"), page.ids.index("finding-2"))
        self.assertLess(page.ids.index("finding-2"), page.ids.index("not-checked-0"))
        for number in (1, 2):
            self.assertIn(f"config-{number}:sandbox_mode", page.text[f"finding-{number}"])
            self.assertNotIn(f"config-{3 - number}:sandbox_mode", page.text[f"finding-{number}"])
        self.assertTrue(page.text["not-checked-0"].startswith("Not checked"))
        self.assertEqual(listed(render(self.report(SANDBOX_ONLY), "markdown")),
                         [(GROUP_1, 1, f"[Unrestricted file access](#finding-1)"),
                          (GROUP_1, 2, f"[Skip permission prompts](#finding-2)")])

    # Why: #432
    def test_saved_overview_links_reach_each_agents_own_finding_details(self):
        home = agent_home(self.root, codex=SANDBOX_ONLY,
                          claude=json.dumps({"permissions": {"defaultMode": "default", "allow": ["Bash"]}}))
        checkout = copy_checkout(self.root / "checkout")
        run = run_checkout(checkout, "--agent", "codex", "--agent", "claude", "--save",
                           cwd=self.root, env={"HOME": str(home)})
        self.assertIn(run.returncode, (0, 2), run.stderr)
        html = (checkout / REPORT).read_text(encoding="utf-8")
        ids = Targets(html).ids
        parts = re.split(r"<h1[^>]*>(.*?)</h1>", html, flags=re.S)
        sections = dict(zip(parts[1::2], parts[2::2]))
        expected = {
            "Codex": {"Unrestricted file access": (SANDBOX_OFF, "config-1:sandbox_mode"),
                      "Skip permission prompts": (MOST_COMMANDS, "config-1:approval_policy")},
            "Claude Code": {"A hijacked agent could reach other people through your account.": ("A hijacked agent could reach other people through your account.",
                                              "settings-1:permissions.allow.1")},
        }
        for agent, settings in expected.items():
            html_section = sections[f"{agent} configuration diagnostic"]
            page = Targets(html_section)
            if agent == "Claude Code":
                _, _, opening = html_section.partition('>What Claude can do without asking you</h2>')
                links = Targets(opening.split("<h2", 1)[0]).finding_links
            else:
                links = page.finding_links
            self.assertCountEqual([title for title, href in links], settings.keys(), agent)
            for title, href in links:
                with self.subTest(agent=agent, title=title, href=href):
                    self.assertTrue(href.startswith("#"), href)
                    target = href[1:]
                    self.assertEqual(ids.count(target), 1, href)
                    headline, entry = settings[title]
                    self.assertIn(headline, page.text[target])
                    self.assertIn(f"setting {entry} =", page.text[target])

    # Why: #153
    def test_network_credentials_and_tools_group_uses_topic_and_count(self):
        network = QUIET.replace("read-only", "workspace-write") + "[sandbox_workspace_write]\nnetwork_access = true\n"
        cases = [
            (SANDBOX_ONLY, None),
            (network, "1 is about"),
            (network.replace('inherit = "none"', 'inherit = "all"'), "2 are about"),
        ]
        topic = "network access, credentials, or connected tools"
        for config, count_phrase in cases:
            report = self.report(config)
            for fmt in ("plain", "markdown", "html"):
                with self.subTest(count_phrase=count_phrase, fmt=fmt):
                    text = render(report, fmt)
                    if fmt == "html":
                        text = " ".join(Targets(text).words)
                    heading = GROUP_2.strip("*")
                    if count_phrase is None:
                        self.assertNotIn(heading, text)
                        self.assertNotIn(topic, text)
                    else:
                        self.assertIn(heading, text)
                        self.assertIn(f"{count_phrase} {topic}.", text)

    # Why: #1547
    def test_codex_opening_counts_launches_as_findings_and_limits_the_file_list(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex=QUIET)
        (self.root / "Makefile").write_text("check:\n\tcodex --yolo\n", encoding="utf-8")
        result = run_home(home, "--agent", "codex", "--format", "markdown", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Line 2 of `Makefile`", result.stdout)
        self.assertIn("stay-safe found 2 findings.", result.stdout)
        self.assertIn("stay-safe read one file: your Codex settings (`~/.codex/config.toml`).", result.stdout)
        self.assertNotIn("This report describes what that file says", result.stdout)
        self.assertIn("without running any tests in Codex", result.stdout)

    def test_representative_introduction_explains_results_and_limits(self):
        self.require_no_system_folder()
        home = self.root / "home"
        (home / ".codex" / "rules").mkdir(parents=True)
        (home / ".codex" / "config.toml").write_text(
            QUIET + 'profile = "work"\nfuture_setting = 1\nnotify = ["seed-notify"]\n'
            '[mcp_servers.github]\ncommand = "seed-command"\n', encoding="utf-8")
        (home / ".codex" / "rules" / "default.rules").write_text("# no saved approvals yet\n", encoding="utf-8")
        runs = [run_home(home, "--format", name, cwd=self.root) for name in ("json", "markdown")]
        self.assertEqual([(run.returncode, run.stderr) for run in runs], [(2, closing_line(run.stdout)) for run in runs])
        report = json.loads(runs[0].stdout)
        self.assertEqual(sorted(risk["rule"] for risk in report["risks"]),
                         ["configured_program", "configured_program", "legacy_sandbox_credential_reads", "self_described_tools"])
        self.assertEqual(len(report["inspection_gaps"]), 2)
        counts, _, _, *intro = overview(runs[1].stdout)
        self.assertEqual([counts, *intro[:5]], [
            "4 findings, 2 things not checked.",
            "stay-safe read two files: your Codex settings (`~/.codex/config.toml`) and your saved approvals "
            "(`~/.codex/rules/default.rules`). It checked them without running any tests "
            "in Codex.",
            "`~/.codex/config.toml` has 8 top-level settings: stay-safe interpreted 6, lists 1 under Not checked "
            "and doesn't recognize 1.",
            "stay-safe found 4 risky settings. 1 is about command approvals or file access. "
            "2 matter only if something else is tampered with first. "
            "1 rests on Codex's source code alone.",
            "2 parts of your setup could not be verified because they are missing from those files or outside what "
            "stay-safe covers. stay-safe flagged them for you to review.",
            LEAD_IN])
        self.assertEqual([heading for heading, *_ in listed(runs[1].stdout)], [GROUP_1, GROUP_3, GROUP_3, NOT_RANKED])

    def test_no_findings_does_not_imply_safety_or_hide_incomplete_checks(self):
        report = self.report(QUIET.replace('sandbox_mode = "read-only"\n', "") + 'profile = "work"\n')
        markdown = render(report, "markdown")
        self.assertIn(NO_FINDINGS, section(markdown, "Findings"))
        self.assertIn("2 things not checked", "\n".join(overview(markdown)))
        self.assertIn("This file uses an old way to select a profile.", section(markdown, "Not checked"))
        self.assertEqual(listed(markdown), [])
        self.assertNotIn("#finding", markdown)
        plain = render(report, "plain")
        self.assertIn(NO_FINDINGS, plain)
        self.assertNotIn("risky setting", plain)

    def test_overview_names_only_read_files_and_keeps_inspection_gaps_visible(self):
        read = self.config(SANDBOX_ONLY, "read.toml")
        other = self.config(QUIET, "other.toml")
        missing = self.root / "missing.toml"
        invalid = self.config("[broken", "invalid.toml")
        cases = [([read, other], None, ["config-1", "config-2"], 0),
                 ([read, missing], self.root / "missing.rules", ["config-1"], 2),
                 ([missing], None, [], 1), ([invalid], None, [], 1)]
        for paths, rules, labels, gaps in cases:
            with self.subTest(paths=paths, rules=rules):
                report = inspect(paths, rules_path=rules)
                markdown = render(report, "markdown")
                intro = "\n".join(overview(markdown))
                read_lines = [line for line in intro.splitlines() if line.startswith("stay-safe read ")]
                if labels:
                    self.assertEqual(len(read_lines), 1)
                    self.assertEqual(re.findall(r"`([^`]+)`", read_lines[0]), labels)
                    self.assertIn("without running any tests in Codex", read_lines[0])
                else:
                    self.assertEqual(read_lines, [])
                    self.assertIn("could not read any configuration files", intro)
                    self.assertIn("Not checked", intro)
                    self.assertNotIn("those files", intro)
                if gaps:
                    self.assertRegex(intro, rf"{gaps} parts? of your setup could not be verified")
                    self.assertIn("**Not checked:", section(markdown, "Not checked"))
                    if report["risks"]:
                        page = Targets(render(report, "html"))
                        self.assertIn(f"#not-checked-{gaps}", page.overview_links)
                        self.assertEqual(page.ids.count(f"not-checked-{gaps}"), 1)
                        self.assertIn("Not checked", page.text[f"not-checked-{gaps}"])
                else:
                    self.assertNotIn("could not be verified", intro)
                    self.assertNotIn("flagged", intro)
                    self.assertNotIn("not checked:", intro)

    # Why: #1345, #1620
    def test_names_with_markdown_or_html_characters_are_escaped_in_the_list_and_links_stay_https_or_own(self):
        names = ["<b>bold</b>", "*x*", "[x](javascript:alert(1))", "a](https://example.com/)[b", "<script>alert(1)</script>"]
        report = self.report(QUIET + "".join(f'[mcp_servers.s{index}]\ncommand = "seed-command"\n'
                                             for index in range(len(names))))
        programs = [risk for risk in report["risks"] if risk["rule"] == "configured_program"]
        self.assertEqual(len(programs), len(names))
        for risk, name in zip(programs, names):
            risk["entry"] = f"config-1:mcp_servers.{json.dumps(name)}"
            risk["title"] = f"Your `{name}` MCP server can start a program on your computer."
        markdown, plain, html = (render(report, name) for name in ("markdown", "plain", "html"))
        written = [f"`{name}`" for name in names]
        lines = [(number, text) for heading, number, text in listed(markdown) if heading == GROUP_3]
        self.assertCountEqual([re.sub(r"\(#finding-(\d+)\)$", "", text) for _, text in lines],
                              [f"[Start the program for `mcp_servers.{json.dumps(name)}`]" for name in names])
        for number, text in lines:
            self.assertTrue(text.endswith(f"](#finding-{number})"), text)
        page = Targets(html)
        for name in names:
            sentence = f"Your {name} MCP server can start a program on your computer."
            self.assertIn(sentence, "".join(page.words))
            self.assertRegex(plain, r"\nFinding \d+\n\n" + re.escape(sentence))
        self.assertEqual([tag for tag in page.tags if tag in {"script", "b", "img"}], [])
        own = [f"#finding-{number}" for number in range(1, len(report["risks"]) + 1)]
        self.assertEqual([link for _, link in page.finding_links], own)
        stories = ["#finding-2"] * 4 + ["#finding-7"] * 4
        self.assertEqual([link for link in page.links if not link.startswith("https://")], own + own + stories)
        for link in own:
            self.assertEqual(page.ids.count(link[1:]), 1)


class UnchangedTests(ConfigCase):
    def test_overview_order_does_not_change_json_or_exit_status(self):
        for suffix, status in (("", 0), ('profile = "work"\n', 2)):
            with self.subTest(status=status):
                path = self.config('notify = ["seed-notify"]\n' + SANDBOX_ONLY + suffix)
                runs = [subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(path), "--format", name],
                                       cwd=ROOT, env={}, text=True, capture_output=True, timeout=hang_guard())
                        for name in ("json", "markdown")]
                self.assertEqual([(run.returncode, run.stderr) for run in runs],
                                 [(status, closing_line(run.stdout) if status else "") for run in runs])
                report = json.loads(runs[0].stdout)
                self.assertEqual([(risk["rule"], risk["entry"]) for risk in report["risks"]],
                                 [("commands_without_prompts", "config-1:approval_policy"),
                                  ("configured_program", "config-1:notify"),
                                  ("unrestricted_filesystem", "config-1:sandbox_mode")])
                self.assertEqual([(rule, entry) for _, _, rule, entry in details(runs[1].stdout)],
                                 [("unrestricted_filesystem", "config-1:sandbox_mode"),
                                  ("commands_without_prompts", "config-1:approval_policy"),
                                  ("configured_program", "config-1:notify")])
                self.assertEqual(report["inspection_gaps"], [] if status == 0 else [
                    "config-1: " + SELECTOR_GAP])


@skipUnless(sys.platform in ("darwin", "linux"), "Unix system requirements discovery")
class CodexSystemPolicyOverviewTests(RequirementsCase):
    # Why: #1363
    def test_system_policy_access_overview_counts_findings_and_names_access_check(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        control = "\n".join(overview(self.scan("markdown", "--agent", "codex")))
        self.assertIn("stay-safe found 3 risky settings.", control)
        self.assertNotIn("system policy access", control)
        self.system.chmod(0o777)
        intro = "\n".join(overview(self.scan("markdown", "--agent", "codex")))
        self.assertIn("stay-safe found 4 findings.", intro)
        self.assertIn("system policy access", intro)
        self.assertNotIn("risky settings", intro)
