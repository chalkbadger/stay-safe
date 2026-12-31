import errno
import io
import json
import os
import pty
import re
import subprocess
import sys
import termios
from unittest.mock import patch

from stay_safe import cli
from stay_safe.report import inspect, render
from tests.support import (ConfigCase, ROOT, SEEDED, SEEDS, auto_mode_scope, closing_line, copy_checkout, COPY_REVISION,
                           without_rule_links, hang_guard)

HINT = "Use --save to save a formatted HTML report.\n"


class TerminalTests(ConfigCase):
    def terminal(self, *args, cwd=ROOT):
        master, slave = pty.openpty()
        attrs = termios.tcgetattr(slave)
        attrs[1] &= ~termios.ONLCR
        termios.tcsetattr(slave, termios.TCSANOW, attrs)
        try:
            child = subprocess.Popen([sys.executable, '-B', '-m', 'stay_safe', *args], cwd=cwd,
                                     stdout=slave, stderr=subprocess.PIPE)
            os.close(slave)
            slave = None
            import threading
            output = []
            def read():
                while True:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError as error:
                        if error.errno == errno.EIO:
                            return
                        raise
                    if not chunk:
                        return
                    output.append(chunk)
            reader = threading.Thread(target=read)
            reader.start()
            try:
                _, stderr = child.communicate(timeout=hang_guard())
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate()
                reader.join(timeout=hang_guard())
            self.assertFalse(reader.is_alive())
            return child.returncode, b''.join(output).decode().replace('\r\n', '\n'), stderr.decode()
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)

    def fixture_terminal(self, name, agent):
        out, err = io.StringIO(), io.StringIO()
        fixture = ROOT / "tests" / "report_size_fixtures" / name
        with patch.object(out, "isatty", return_value=True), patch("sys.stdout", out), patch("sys.stderr", err), \
                patch("socket.socket", side_effect=AssertionError("A fixture scan tried to access the network")):
            status = cli.main(["--full", "--agent", agent, "--config", str(fixture)])
        return status, out.getvalue(), err.getvalue()

    # Why: #1280, #1287, #1273
    def test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once(self):
        read = "Unsandboxed Bash commands can read your credentials and change or delete your files."
        shell = (
            read,
            "Claude can stop your programs or end your desktop session.",
            "Claude can push to any branch (including the default branch), open pull requests or try merging them and try publishing releases.",
            "Bash can delete files in your working folder even with the sandbox on.",
            "Claude can install plugins and add plugin marketplaces if the classifier approves.",
        )
        expected = {
            "cc-auto": (2, (*shell, "Claude can rewrite ~/.claude/CLAUDE.md without asking.",
                            "Your other Claude sessions can trigger commands matching your Bash allow rules without classifier checks.",
                            "Bash can skip prompts when a command starts with npm and allow rule 1 applies.")),
            "cc-bypass": (2, ("Claude can skip permission prompts.", read,
                              "Claude can rewrite ~/.claude/CLAUDE.md without asking.")),
            "cc-default": (0, (*shell, "Claude can rewrite ~/.claude/CLAUDE.md without asking in built-in auto mode.")),
            "cc-hooks-mcp": (2, ("Claude can edit many files.",
                                 "Hook 1 in group 1 under hooks.PreToolUse can block or change a matching tool call, "
                                 "or approve it without asking you.",)),
            "cc-pretool-hooks": (0, ("This file's hooks setting has an HTTP hook set to send hook data to a web address: "
                                     "on PreToolUse (matcher group 1, hook 1).",
                                     "Two hooks can block or change a matching tool call, or approve it without asking you.")),
        }
        for fixture, (expected_status, titles) in expected.items():
            with self.subTest(fixture=fixture):
                status, output, errors = self.fixture_terminal(fixture + ".json", "claude")
                self.assertEqual(status, expected_status)
                self.assertEqual(errors, HINT + (closing_line(output) if status == 2 else ""))
                self.assertEqual(output.split("\n\n", 3)[2], "What Claude can do without asking you")
                abilities, changes = output.split("\nWhat to change\n", 1)
                changes, intro, _ = changes.partition("\nstay-safe read your Claude Code settings ")
                self.assertTrue(intro)
                self.assertTrue(changes.strip())
                self.assertNotIn("Fix first", output.splitlines())
                opening = [(int(number), title) for number, title in re.findall(r"(?m)^(\d+)\. (.+)$", abilities)]
                details = [int(number) for number in re.findall(r"(?m)^Claude Code finding (\d+)$", output)]
                self.assertEqual(details, list(range(1, len(details) + 1)))
                self.assertEqual([number for number, _ in opening], details)
                known = list(enumerate(titles, 1))
                self.assertEqual(len(known), len(opening))
                for number, title in known:
                    self.assertNotIn(title, abilities)
                    self.assertIn(f"Claude Code finding {number}\n\n{title}", output)
                    self.assertEqual(output.count(title), 1, title)
                if fixture == "cc-bypass":
                    self.assertIn("This file selects bypassPermissions, where Bash commands run without asking you. "
                                  "Findings 1 and 3 depend on that mode. The Bash sandbox is off.\n\n"
                                  "Shell commands and permission mode", abilities)
                    self.assertEqual(abilities.count("bypassPermissions"), 1)
                if fixture == "cc-auto":
                    mode = "This file selects auto mode, where a classifier, not you, approves Bash commands."
                    sandbox = "The Bash sandbox is off."
                    scoped = auto_mode_scope(abilities, mode, f" {sandbox}\n\nShell commands and permission mode")
                    self.assertTrue(set(scoped) <= set(details), scoped)
                    known_numbers = [number for number, _ in known]
                    self.assertEqual([number for number in scoped if number in known_numbers], known_numbers[1:-1])
                    self.assertEqual(output.count(mode), 1)
                    self.assertEqual(output.count(sandbox), 1)

    # Why: #352
    def test_command_hook_overviews_count_only_hooks_that_can_decide(self):
        checkout = copy_checkout(self.root / "checkout")
        settings = checkout / ".claude/settings.json"
        settings.parent.mkdir()
        command = {"type": "command", "command": "private-command", "args": ["private-argument"]}
        group = {"matcher": "private-matcher", "hooks": [command, command]}
        settings.write_text(json.dumps({"permissions": {"defaultMode": "default"},
                                        "hooks": {"SessionStart": [group], "PreToolUse": [group]}}))
        status, terminal, errors = self.terminal("--save", cwd=checkout)
        self.assertEqual((status, errors), (0, ""))
        title = "Two hooks can block or change a matching tool call, or approve it without asking you."
        self.assertIn("1. Attempt to run command hooks", terminal.splitlines())
        self.assertIn(f"Claude Code finding 1\n\n{title}", terminal)
        page = (checkout / "stay-safe-report.html").read_text()
        self.assertIn('<a href="#claude-code-finding-1">Attempt to run command hooks</a>', page)
        self.assertIn(f"<strong>{title}</strong>", page.split('id="claude-code-finding-1"')[1].split("<h3")[0])
        self.assertNotIn("private-", terminal + page)

    # Why: #52
    def test_terminal_default_is_plain_with_links_and_private_values_withheld(self):
        path = self.config(SEEDED)
        checkout = copy_checkout(self.root / 'checkout')
        status, output, errors = self.terminal('--full', '--config', str(path), cwd=checkout)
        self.assertEqual(status, 2)
        self.assertEqual(errors, HINT + closing_line(output))
        self.assertTrue(output.startswith('Codex configuration diagnostic\n\n'))
        headings = ['Findings (7)', 'Not checked (2)', 'Your setup', 'Sources', "What this report can't see"]
        positions = [output.index('\n' + heading + '\n') for heading in headings]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('What to do:', output)
        self.assertIn('Approval: never', output)
        self.assertIn('MCP server local: on', output)
        source = 'https://github.com/chalkbadger/stay-safe/blob/' + COPY_REVISION + '/'
        for link in ('incidents.md#i2-home-directory-added-to-a-delete-command',
                     'incidents.md#i3-windows-drive-wiped',
                     'incidents.md#i24-driver-update-followed-by-boot-and-network-failures',
                     'harnesses/codex.md', 'docs/report.md#full-scope'):
            self.assertIn('(' + source + link + ')', output)
        for marker in ('## ', '**', '`', ']('):
            self.assertNotIn(marker, output)
        for secret in SEEDS.values():
            self.assertNotIn(secret, output + errors)

    def test_explicit_formats_and_redirected_output_stay_unchanged(self):
        path = self.config('approval_policy = "never"\nsandbox_mode = "read-only"\n')
        for format_name in ('markdown', 'json'):
            with self.subTest(format=format_name):
                status, terminal, errors = self.terminal('--config', str(path), '--format', format_name)
                piped = subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--config', str(path),
                                        '--format', format_name], cwd=ROOT, capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual((status, errors), (0, ''))
                self.assertEqual(terminal, piped.stdout)
                if format_name == 'markdown':
                    self.assertTrue(terminal.startswith('# Codex configuration diagnostic\n'))
                else:
                    self.assertEqual(json.loads(terminal)['inspection_gaps'], [])
        default = subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--full', '--config', str(path)],
                                 cwd=ROOT, capture_output=True, text=True, timeout=hang_guard())
        explicit = subprocess.run([sys.executable, '-B', '-m', 'stay_safe', '--config', str(path), '--format', 'markdown'],
                                  cwd=ROOT, capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual((default.returncode, default.stdout, default.stderr),
                         (explicit.returncode, explicit.stdout, ''))

    def test_literal_names_survive_in_findings_advice_setup_and_evidence(self):
        name = 'team_wiki.v2-qa'
        path = self.config('approval_policy = "never"\nsandbox_mode = "read-only"\n'
                           + '[mcp_servers.' + json.dumps(name) + ']\ncommand = "private-command"\n')
        _, output, _ = self.terminal('--full', '--config', str(path))
        self.assertIn('Your ' + name + ' MCP server', output)
        self.assertIn('MCP server ' + name + ':', output)
        self.assertIn('Change it: under [mcp_servers.' + json.dumps(name) + ']', output)
        self.assertIn('Rule configured_program · setting config-1:mcp_servers.' + json.dumps(name) + ' = configured enabled;', without_rule_links(output))
        self.assertIn('Sandbox: read-only', output)
        self.assertNotIn('private-command', output)

    def test_save_keeps_html_and_suppresses_hint_even_when_save_fails(self):
        path = self.config('approval_policy = "never"\nsandbox_mode = "read-only"\n')
        expected = render(inspect([path]), 'html')
        for saved in (self.root / 'report.html', None):
            with self.subTest(saved=saved), patch('stay_safe.cli.save', return_value=saved) as save:
                out, err = io.StringIO(), io.StringIO()
                with patch.object(out, 'isatty', return_value=True), patch('sys.stdout', out), patch('sys.stderr', err):
                    self.assertEqual(cli.main(['--config', str(path), '--save']), 0)
                save.assert_called_once_with(expected)
                self.assertTrue(out.getvalue().startswith('Codex configuration diagnostic\n'))
                self.assertNotIn(HINT, out.getvalue() + err.getvalue())
                if saved:
                    self.assertIn('Saved the formatted report.', out.getvalue())
                    self.assertEqual(err.getvalue(), '')
                else:
                    self.assertEqual(err.getvalue(), cli.NOT_SAVED)

    def test_incomplete_exit_and_hint_follow_the_flushed_report(self):
        path = self.config('approval_policy = "never"\n')
        events = []
        class Output(io.StringIO):
            def isatty(self):
                return True
            def flush(self):
                events.append('flushed')
        class Error(io.StringIO):
            def write(self, value):
                events.append(value)
                return super().write(value)
        out, err = Output(), Error()
        with patch('sys.stdout', out), patch('sys.stderr', err):
            self.assertEqual(cli.main(['--full', '--config', str(path)]), 2)
        self.assertIn('Not checked: your sandbox setting.', out.getvalue())
        self.assertEqual(err.getvalue(), HINT + closing_line(out.getvalue()))
        self.assertLess(events.index('flushed'), events.index(HINT))
