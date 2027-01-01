from html import unescape
import json
import re

from stay_safe.report import inspect, render
from tests.overview_lists_findings_first import test_search_posting as posting
from tests.support import ConfigCase, agent_home


COMMENT = "apps.github.tools.add_comment_to_issue"
APPROVE = f'{COMMENT}.approval_mode = "approve"\n'
EDIT = f'{COMMENT}.approval_mode = "prompt"'
BOTH = posting.BASE + posting.LIVE + posting.APPROVE + APPROVE


def reports(report):
    for fmt in ("plain", "markdown", "html", "json", "sarif"):
        text = render(report, fmt)
        if fmt == "html":
            text = unescape(re.sub("<[^>]+>", "", text))
        if fmt in ("json", "sarif"):
            text = str(json.loads(text))
        yield fmt, text


class PostingTools(ConfigCase):
    scan = posting.SearchPosting.scan

    def setUp(self):
        super().setUp()
        self.project = self.root / "project"
        self.project.mkdir()
        self.home = agent_home(self.root, codex=BOTH)
        self.path = self.home / ".codex/config.toml"

    def check_short(self, text, expected):
        self.assertEqual(text.splitlines().count(posting.SHORT), int(bool(expected)))
        self.assertNotIn(".approval_mode =", text)
        self.assertNotIn("Sign-in and posting were not checked.", text)

    def check_warning(self, text, expected):
        self.assertEqual(text.count(posting.WARNING), int(bool(expected)))
        warning = text.partition(posting.WARNING)[2].partition("Sign-in and posting were not checked.")[0]
        self.assertCountEqual(re.findall(r'apps\.github\.tools\.\w+\.approval_mode = "prompt"', warning), expected)

    # Why: #1957
    def test_formats_name_only_the_approved_tools_after_applying_each_edit(self):
        for tools, changes, remaining in (
            (posting.APPROVE, (), [posting.EDIT]),
            (APPROVE, (), [EDIT]),
            (posting.APPROVE + APPROVE, (), [posting.EDIT, EDIT]),
            (posting.APPROVE + APPROVE, (posting.TOOL,), [EDIT]),
            (posting.APPROVE + APPROVE, (COMMENT,), [posting.EDIT]),
            (posting.APPROVE + APPROVE, (COMMENT, posting.TOOL), []),
        ):
            with self.subTest(changes=changes, tools=tools):
                config = posting.BASE + posting.LIVE + tools
                self.path.write_text(config, encoding="utf-8")
                for tool in changes:
                    full = render(inspect([self.path]))
                    edit = re.search(re.escape(tool) + r'\.approval_mode = "prompt"', full)
                    self.assertIsNotNone(edit, tool)
                    config = config.replace(f'{tool}.approval_mode = "approve"', edit.group())
                    self.path.write_text(config, encoding="utf-8")
                report = inspect([self.path])
                control = inspect([self.config(config.replace("live", "cached"), "cached.toml")])
                self.assertEqual(report["risks"], control["risks"])
                self.check_short(posting.opening(report), remaining)
                for fmt, text in reports(report):
                    with self.subTest(fmt=fmt):
                        self.check_warning(text, remaining)
                if not remaining:
                    self.assertNotIn("Live web search", posting.opening(report))

    # Why: #1957
    def test_only_active_named_explicit_comment_approval_pairs_with_live_search(self):
        for settings in (
            'features.apps=false\n' + APPROVE, 'apps.github.enabled=false\n' + APPROVE,
            COMMENT + '.enabled=false\n' + APPROVE, 'apps.github.default_tools_enabled=false\n' + APPROVE,
            'apps.github.default_tools_approval_mode="approve"\n' + COMMENT + '.enabled=true',
            APPROVE.replace(COMMENT, 'apps.connector_0123456789abcdef0123456789abcdef.tools."github.add_comment_to_issue"'),
            "[profiles.secondary]\n" + APPROVE, APPROVE.replace("approve", "auto"), APPROVE.replace("github", "other"),
            APPROVE.replace("add_comment_to_issue", "post_comment"),
        ):
            with self.subTest(settings=settings):
                report = inspect([self.config(posting.BASE + posting.LIVE + settings)])
                self.assertNotIn(posting.SHORT, posting.opening(report))
        quoted = 'apps.github.default_tools_enabled=false\n[apps."github".tools."add_comment_to_issue"]\n'
        report = inspect([self.config(posting.BASE + posting.LIVE + quoted + 'enabled=true\napproval_mode="approve"')])
        self.check_short(posting.opening(report), [EDIT])
        self.check_warning(render(report), [EDIT])

    # Why: #1957
    def test_snapshot_labels_keep_edits_separate_and_an_unread_file_leaves_a_gap(self):
        first = self.config(posting.BASE + posting.LIVE, "a.toml")
        second = self.config(posting.BASE + APPROVE, "b.toml")
        self.assertNotIn(posting.SHORT, posting.opening(inspect([first, second])))
        first.write_text(posting.BASE + posting.LIVE + posting.APPROVE, encoding="utf-8")
        second.write_text(posting.BASE + posting.LIVE + APPROVE, encoding="utf-8")
        self.check_short(posting.opening(inspect([first, second])), [posting.EDIT, EDIT])
        for fmt, text in reports(inspect([first, second])):
            with self.subTest(fmt=fmt):
                warning = text.split(posting.WARNING)[-1].split("Sign-in and posting")[0]
                self.assertIn("config-1", warning.split(posting.EDIT)[0])
                self.assertIn("config-2", warning.split(EDIT)[0].split(posting.EDIT)[-1])
                self.assertIn(EDIT, warning)
        result = self.scan("--config", str(second), "--config", str(self.root / "missing.toml"))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Not checked: 1", result.stdout)
        self.check_short(result.stdout, [EDIT])
        result = self.scan("--config", str(second), "--config", str(self.root / "missing.toml"), "--full")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.check_warning(result.stdout, [EDIT])
        self.assertIn("config-1", result.stdout.split(posting.WARNING)[1].split(EDIT)[0])
        self.assertNotIn("config-2", result.stdout.split(posting.WARNING)[1].split(EDIT)[0])

    # Why: #1957
    def test_combined_discovery_keeps_three_actions_overflow_and_moves_both_edits_to_full(self):
        agent_home(self.root, claude=json.dumps({"permissions": {
            "defaultMode": "default", "allow": posting.CLAUDE_RULES,
        }}))
        self.path.write_text(BOTH, encoding="utf-8")
        for args in ((), ("--full",)):
            result = self.scan("--include-private", *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            text = result.stdout
            if args:
                self.check_warning(text, [posting.EDIT, EDIT])
            else:
                self.check_short(text, [posting.EDIT, EDIT])
                self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                for label in ("5 risky things", "Claude: Publish code", "Codex: Open a GitHub issue",
                              posting.SHARE, "2 more like these"):
                    self.assertIn(label, text)
                lines = (text + result.stderr).splitlines()
                self.assertLessEqual(len(lines), 24)
                self.assertLessEqual(max(map(len, lines)), 80)
        self.path.write_text(posting.BASE + posting.LIVE, encoding="utf-8")
        separate = self.scan("--include-private")
        self.assertEqual(separate.returncode, 0, separate.stderr)
        self.assertNotIn("Live web search", separate.stdout)
        self.assertIn("Claude: Publish code", separate.stdout)
        self.assertNotIn(posting.SHORT, separate.stdout)
