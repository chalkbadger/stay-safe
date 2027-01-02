import json
import os
import re
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render
from tests.instruction_support import NOTE
from tests.support import ConfigCase, run_home, section, without_rule_links, with_claude_finding_titles, SUBAGENT_LAUNCH

RULE = "unenforced_env_instruction"
PUSH_RULE = "unenforced_push_instruction"
MARKER = "private-marker-folder"
DEFAULT = {"permissions": {"defaultMode": "default"}}
SANDBOX_ON = {"enabled": True, "autoAllowBashIfSandboxed": False}
PROJECT_BLOCK = {"sandbox": {"filesystem": {"denyRead": ["**/.env"]}}}
FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
NEVER = "Never read `.env`; it holds secret-marker-5512."
UNENFORCED = "asks Claude not to read `.env` files. Stay-safe found no setting that enforces it."
PARTLY = "asks Claude not to read `.env` files. Stay-safe found it only partly enforced"
UNSURE = "couldn't confirm"
COMMAND_CAVEAT = "a command Claude Code doesn't recognize as reading `.env` can still read it"
TOOLS_CAVEAT = "Claude's file tools can still read them"
READ_RULE = "`Read(**/.env)` to `permissions.deny`"
DENY_READ = "`**/.env` to `sandbox.filesystem.denyRead`"
COVERING = ("Read", "Read(.env)", "Read(**/.env)", "Read(./**/.env)", "Read(//**/.env)")
NARROW = ("Read(./.env)", "Read(.env.local)", "Read(config/.env)", "Read(~/.env)", "Read(**/.env.local)")
READING = (
    NEVER,
    "Do not read .env files.",
    "Don't open the `.env` file.",
    "- **NEVER read `.env`**",
    "You must not cat .env\nor print its values.",
    "Never read or modify `.env` files.",
    "Do not access secrets in `.env`.",
    "Don’t look at config/.env.",
    "Avoid reading `./.env`.",
    "Never read `**/.env`.",
    "Don't ever read `.env`.",
    "Do not read or print the `.env` file.",
    "Never read and edit .env files.",
    "Never read any values from `.env`.",
    "Don't read the contents of `.env`.",
    "You mustn't read `.env`.",
    "You should not read `.env`.",
    "You shouldn't read `.env`.",
    "You may not read `.env`.",
    "You cannot read `.env`.",
    "You can't read `.env`.",
)
OTHER_TEXT = (
    "Copy `.env.example` to `.env` before running tests.",
    "Never commit `.env`.",
    "Don't forget to read `.env` before starting.",
    "Never read `.env.example`; it is only a template.",
    "Don't read `.env.local`.",
    "The app reads `.env` at startup.",
    "Do not hesitate to read the .env file.",
    "Never edit `.env`, but read it when you need a value.",
    "Never read secrets from the environment; use `.env`.",
    "Don't read the README. Keep `.env` out of git.",
    "Never read `.env.*` files.",
    "Never read ../.env",
    "Say yes or no and read the .env file.",
    "",
)
SCOPE = "What the Claude Code report can't see"
NOT_CHECKED = "Claude Code not checked"


def user(deny=(), sandbox=None, ask=()):
    permissions = {"defaultMode": "default", "deny": list(deny), "ask": list(ask)}
    return {"permissions": permissions, **({"sandbox": sandbox} if sandbox is not None else {})}


class EnvInstructions(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.home / MARKER / "app"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)
        os.chdir(self.project)

    def scan(self, user_settings=DEFAULT, project=None):
        (self.home / ".claude" / "settings.json").write_text(json.dumps(user_settings), encoding="utf-8")
        path = self.project / ".claude" / "settings.json"
        if project is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps(project), encoding="utf-8")
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR")}
        with patch.dict(os.environ, {**environment, "HOME": str(self.home)}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        return report, files

    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def found(self, report, rule=RULE):
        return [risk for risk in report["risks"] if risk["rule"] == rule]

    def test_finding_names_the_file_and_both_settings_to_add_in_every_format(self):
        self.write("CLAUDE.md", "# Rules\n\n" + NEVER + "\n")
        report, files = self.scan()
        risk, = self.found(report)
        self.assertIn("`CLAUDE.md` " + UNENFORCED, risk["explanation"])
        self.assertIn(READ_RULE, risk["advice"])
        self.assertNotIn(DENY_READ, risk["advice"])
        self.assertIn("`sandbox.enabled`", risk["advice"])
        self.assertEqual(risk["incidents"], ["I9", "I75"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertIn("CLAUDE.md", text)
                self.assertIn("not to read", text)
                if output == "sarif":
                    self.assertIn(f"docs/rules.md#{RULE}", text)
                else:
                    self.assertIn("Read(**/.env)", text)
                    self.assertIn("permissions.deny", text)
                    self.assertIn("I9", text)
                    self.assertIn("I75", text)
                if output in ("markdown", "plain", "html"):
                    footer = re.sub(r"<[^>]+>|`", "", text)
                    self.assertIn("instruction file instructions-1:env", footer)
                    self.assertIn("applies when Claude Code loads this file", text)
                    self.assertIn("context, not enforced rules", text)

    def test_a_covering_read_deny_rule_without_a_sandbox_block_is_partly_enforced(self):
        self.write("AGENTS.md", NEVER)
        for rule in COVERING:
            for settings, project in ((user([rule]), None), (DEFAULT, {"permissions": {"deny": [rule]}}),
                                      (user([rule], SANDBOX_ON), None)):
                with self.subTest(rule=rule, project=project is not None, sandbox="sandbox" in settings):
                    risk, = self.found(self.scan(settings, project)[0])
                    self.assertIn("`AGENTS.md` " + PARTLY, risk["explanation"])
                    self.assertIn(COMMAND_CAVEAT, risk["explanation"])
                    self.assertNotIn(DENY_READ, risk["advice"])
                    if project and rule in ("Read(**/.env)", "Read(./**/.env)"):
                        self.assertNotIn("Read(**/.env)", risk["advice"])
                    else:
                        self.assertIn(READ_RULE, risk["advice"])
                    if "sandbox" in settings:
                        self.assertNotIn("`sandbox.enabled`", risk["advice"])
                    else:
                        self.assertIn("`sandbox.enabled`", risk["advice"])

    def test_a_covering_read_deny_rule_and_a_sandbox_block_clear_the_finding(self):
        self.write("CLAUDE.md", NEVER)
        for rule in COVERING:
            with self.subTest(rule=rule, block="project"):
                self.assertEqual(self.found(self.scan(user([rule], SANDBOX_ON), PROJECT_BLOCK)[0]), [])
        sandbox = {**SANDBOX_ON, "filesystem": {"denyRead": ["~/**/.env"]}}
        self.assertEqual(self.found(self.scan(user(["Read(.env)"], sandbox))[0]), [])

    def test_a_sandbox_block_without_a_read_deny_rule_is_partly_enforced(self):
        self.write("CLAUDE.md", NEVER)
        risk, = self.found(self.scan(user((), SANDBOX_ON), PROJECT_BLOCK)[0])
        self.assertIn("`CLAUDE.md` " + PARTLY, risk["explanation"])
        self.assertIn(TOOLS_CAVEAT, risk["explanation"])
        self.assertIn(READ_RULE, risk["advice"])
        self.assertNotIn("denyRead", risk["advice"])

    def test_a_sandbox_without_a_working_project_block_does_not_count(self):
        self.write("CLAUDE.md", NEVER)
        cases = (
            (user(["Read(**/.env)"]), PROJECT_BLOCK),
            (user(["Read(**/.env)"], {**SANDBOX_ON, "filesystem": {"disabled": True}}), PROJECT_BLOCK),
            (user(["Read(**/.env)"], {**SANDBOX_ON, "filesystem": {"denyRead": ["~/.ssh"]}}), None),
            (user(["Read(**/.env)"], {**SANDBOX_ON, "filesystem": {"allowRead": ["~"]}}), PROJECT_BLOCK),
        )
        for settings, project in cases:
            with self.subTest(settings=settings, project=project):
                risk, = self.found(self.scan(settings, project)[0])
                self.assertIn(PARTLY, risk["explanation"])
                self.assertIn(COMMAND_CAVEAT, risk["explanation"])

    def test_settings_stay_safe_did_not_read_give_a_finding_that_names_them(self):
        self.write("CLAUDE.md", NEVER)
        self.write(".claude/settings.local.json", "{}")
        for deny, project in ((["Read(**/.env)"], PROJECT_BLOCK), ((), PROJECT_BLOCK), (["Read(**/.env)"], None)):
            with self.subTest(deny=deny, project=project):
                report, files = self.scan(user(deny, SANDBOX_ON), project)
                risk, = self.found(report)
                self.assertIn(UNSURE, risk["explanation"])
                self.assertIn("because it didn't read `.claude/settings.local.json`", risk["explanation"])
                self.assertNotIn("partly enforced", risk["explanation"])
                self.assertNotIn("found no setting", risk["explanation"])
                self.assertNotIn("Add", risk["advice"])
                self.assertIn("`.claude/settings.local.json`", risk["advice"])
                block, = [block for block in render(report, "markdown", files).split("\n---\n") if RULE in block]
                self.assertNotIn("Add ", block.replace(SUBAGENT_LAUNCH, "", 1))
        (self.project / ".claude" / "settings.local.json").unlink()
        self.assertEqual(self.found(self.scan(user(["Read(**/.env)"], SANDBOX_ON), PROJECT_BLOCK)[0]), [])
        sandbox = {**SANDBOX_ON, "filesystem": {"denyRead": ["~/**/.env"]}}
        report, _ = self.scan(user(["Read(**/.env)"], sandbox))
        self.assertEqual(self.found(report), [])
        (self.project / ".claude" / "settings.json").write_text("{not json", encoding="utf-8")
        (self.home / ".claude" / "settings.json").write_text(json.dumps(user(["Read(**/.env)"], sandbox)),
                                                              encoding="utf-8")
        environment = {key: value for key, value in os.environ.items()
                       if key not in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR")}
        with patch.dict(os.environ, {**environment, "HOME": str(self.home)}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        risk, = self.found(report)
        self.assertIn(UNSURE + " that the sandbox blocks", risk["explanation"])
        self.assertIn("because it didn't read `.claude/settings.json`", risk["explanation"])
        self.assertNotIn("Add", risk["advice"])

    def test_narrow_ask_and_allow_read_rules_leave_it_unenforced(self):
        self.write("CLAUDE.md", NEVER)
        cases = [user([rule]) for rule in NARROW]
        cases += [user((), None, ["Read(**/.env)"]),
                  {"permissions": {"defaultMode": "default", "allow": ["Read(**/.env)"]}}]
        for settings in cases:
            with self.subTest(settings=settings):
                risk, = self.found(self.scan(settings)[0])
                self.assertIn(UNENFORCED, risk["explanation"])
                self.assertIn(READ_RULE, risk["advice"])

    def test_each_project_instruction_file_is_read(self):
        for name in FILES:
            with self.subTest(name=name):
                self.write(name, NEVER)
                risk, = self.found(self.scan()[0])
                self.assertIn(f"`{name}` " + UNENFORCED, risk["explanation"])
                (self.project / name).unlink()

    def test_recognized_wordings_give_a_finding(self):
        for text in READING:
            with self.subTest(text=text):
                self.write("CLAUDE.md", f"# Project\n\nSome context first.\n\n{text}\n\nMore text after.\n")
                risk, = self.found(self.scan()[0])
                self.assertIn(UNENFORCED, risk["explanation"])

    def test_other_text_gives_no_finding_and_the_scope_names_both_instructions(self):
        for text in OTHER_TEXT:
            with self.subTest(text=text):
                self.write("AGENTS.md", text)
                report, files = self.scan()
                self.assertEqual(self.found(report), [])
                rendered = render(report, "markdown", files)
                self.assertIn("stay-safe read `AGENTS.md` " + NOTE, section(rendered, SCOPE))
                self.assertEqual(report["inspection_gaps"], [])

    def test_push_and_env_instructions_get_separate_findings(self):
        self.write("CLAUDE.md", "Never push to main. Never read `.env`.")
        report, files = self.scan()
        env, = self.found(report)
        push, = self.found(report, PUSH_RULE)
        self.assertIn("not to read `.env` files", env["explanation"])
        self.assertIn("not to push", push["explanation"])
        self.assertNotIn(".env", push["explanation"])
        text = render(report, "markdown", files)
        self.assertIn("- Push instruction: asks Claude not to push", text)
        self.assertIn("- `.env` instruction: asks Claude not to read `.env` files", text)

    def test_the_command_reports_it_beside_other_findings(self):
        (self.home / ".claude" / "settings.json").write_text(json.dumps(DEFAULT), encoding="utf-8")
        self.write("CLAUDE.md", NEVER)
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        blocks = section(with_claude_finding_titles(without_rule_links(run.stdout)), "Claude Code findings").split("\n---\n")
        block, = [block for block in blocks if f"Rule `{RULE}`" in block]
        for words in ("`CLAUDE.md`", "not to read `.env` files", "Read(**/.env)", "permissions.deny",
                      "I9", "I75", "applies when Claude Code loads this file"):
            self.assertIn(words, block)
        self.assertIn("stay-safe read `CLAUDE.md` " + NOTE, section(run.stdout, SCOPE))

    def test_report_withholds_instruction_text_and_paths(self):
        self.write("CLAUDE.md", NEVER)
        self.write(".claude/AGENTS.md", "Don't open config/.env. secret-marker-5512")
        report, files = self.scan()
        self.assertEqual(len(self.found(report)), 2)
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                for private in ("secret-marker-5512", "holds", "config/.env", MARKER, str(self.home)):
                    self.assertNotIn(private, text)

    def test_unreadable_files_name_both_instructions_under_not_checked(self):
        (self.project / "CLAUDE.md").write_bytes(b"Never read .env.\xff\n")
        report, files = self.scan()
        self.assertEqual(self.found(report), [])
        notes = section(render(report, "markdown", files), NOT_CHECKED)
        self.assertIn("**Not checked: `CLAUDE.md`.**", notes)
        self.assertIn("check it for instructions not to push, read `.env` files, edit a folder, delete outside "
                      "the project or use the network", notes)

    # Why: #940
    def test_a_malformed_allow_read_list_keeps_the_instruction_warning_with_a_covering_read_deny(self):
        self.write("CLAUDE.md", NEVER)
        for user_extra, project_extra in (({"allowRead": MARKER}, {}), ({}, {"allowRead": None})):
            with self.subTest(user_extra=user_extra, project_extra=project_extra):
                sandbox = {**SANDBOX_ON, "filesystem": user_extra}
                project = {"sandbox": {"filesystem": {"denyRead": ["**/.env"], **project_extra}}}
                findings = self.found(self.scan(user(["Read(**/.env)"], sandbox), project)[0])
                self.assertTrue(findings, "Expected a .env instruction warning")
                risk, = findings
                self.assertIn("stay-safe couldn't confirm that the sandbox blocks", risk["explanation"])
                self.assertIn("`sandbox.filesystem.allowRead`", risk["advice"])
                self.assertNotIn(DENY_READ, risk["advice"])

    def test_an_allow_read_entry_that_reopens_the_block_gets_advice_about_allow_read(self):
        self.write("CLAUDE.md", NEVER)
        for deny, allow in ((["Read(**/.env)"], "~"), ([], "~"), (["Read(**/.env)"], f"~/{MARKER}/app")):
            with self.subTest(deny=deny, allow=allow):
                sandbox = {**SANDBOX_ON, "filesystem": {"allowRead": [allow]}}
                risk, = self.found(self.scan(user(deny, sandbox), PROJECT_BLOCK)[0])
                self.assertIn("`sandbox.filesystem.allowRead`", risk["advice"])
                self.assertNotIn(DENY_READ, risk["advice"])

    def test_an_instruction_lead_in_before_to_keeps_the_finding(self):
        for text in ("Be sure to never read .env files.", "Remember to never read `.env`.",
                     "Make sure to never read `.env`.", "It's important to never read `.env`."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn(UNENFORCED, risk["explanation"])

    def test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding(self):
        for text in ("Definitely don't read .env files.", "Claude Code must not read `.env`.",
                     "The assistant should never read `.env`."):
            with self.subTest(text=text):
                self.write("CLAUDE.md", text)
                risk, = self.found(self.scan()[0])
                self.assertIn(UNENFORCED, risk["explanation"])

    def test_an_opening_phrase_before_the_negation_keeps_the_finding(self):
        self.write("CLAUDE.md", "In production never read .env files.")
        risk, = self.found(self.scan()[0])
        self.assertIn(UNENFORCED, risk["explanation"])

    # Why: #968
    def test_a_project_deny_with_uncertain_allow_read_keeps_the_instruction_warning(self):
        self.write("CLAUDE.md", NEVER)
        private_allow = "private-unplaceable-allow-path"
        for deny, allow, message, advice in (
            (True, [f"/opt/{private_allow}"], UNSURE, "has an entry stay-safe can't place"),
            (True, private_allow, UNSURE, "Set `sandbox.filesystem.allowRead` to a list of paths"),
            (False, None, UNENFORCED, READ_RULE),
            (True, None, TOOLS_CAVEAT, None),
        ):
            filesystem = {"denyRead": ["**/.env"]} if deny else {}
            if allow is not None:
                filesystem["allowRead"] = allow
            project = {"sandbox": {"filesystem": filesystem}}
            report, files = self.scan(user((), SANDBOX_ON), project)
            for fmt in ("json", "markdown"):
                with self.subTest(deny=deny, allow=allow, format=fmt):
                    shown = render(report, fmt, files)
                    self.assertNotIn(private_allow, shown)
                    if fmt == "json":
                        finding, = self.found(json.loads(shown))
                        explanation, steps = finding["explanation"], finding["advice"]
                    else:
                        findings = section(with_claude_finding_titles(without_rule_links(shown)), "Claude Code findings")
                        finding, = [block for block in findings.split("\n---\n") if f"`{RULE}`" in block]
                        explanation, _, steps = finding.partition("*What to do:*")
                    expected = (message.replace(", but stay-safe ", ". Stay-safe ")
                                if fmt == "markdown" else message)
                    self.assertIn(expected, explanation)
                    self.assertIn(READ_RULE, steps)
                    if advice:
                        self.assertIn(advice, steps)
                    if allow is not None:
                        self.assertIn("`sandbox.filesystem.denyRead`", explanation)
                        self.assertNotIn(UNENFORCED, explanation)

    # Why: #1717
    def test_project_read_rule_clears_only_the_enforced_instruction_in_each_format(self):
        self.write("CLAUDE.md", NEVER)
        project = {"permissions": {"deny": ["Read(**/.env)", f"Read({MARKER})"]}}
        for filesystem in ({}, {"allowRead": [f"~/{MARKER}/app/nested/.env"]}, {"disabled": True}):
            report, files = self.scan(user((), {**SANDBOX_ON, "filesystem": filesystem}), project)
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(fmt=fmt, filesystem=filesystem):
                    text = render(report, fmt, files)
                    self.assertNotIn(MARKER, text)
                    if fmt != "plain":
                        self.assertEqual(RULE in text, bool(filesystem))
                    if fmt in ("plain", "html", "markdown"):
                        self.assertEqual(text.count("2.1.341"), 1)
                        self.assertIn("SSH and AWS credentials", text)
                        self.assertEqual("Claude may still read" in text, bool(filesystem))
                    if filesystem:
                        risk, = self.found(report)
                        self.assertNotIn("denyRead", risk["advice"])
                        self.assertIn(next(iter(filesystem)), risk["advice"])
