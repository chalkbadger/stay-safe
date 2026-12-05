from html import escape
import json
import os
from pathlib import Path
import subprocess
import sys

from stay_safe.report import inspect
from tests.catalog.test_config import FIXTURE
from tests.support import ConfigCase, ROOT


class ShareableTests(ConfigCase):
    def run_cli(self, *args, env=None):
        return subprocess.run([sys.executable, "-m", "stay_safe", *args], cwd=ROOT,
                              env=env, text=True, capture_output=True, timeout=10)

    def test_report_is_deterministic_and_excludes_private_values(self):
        # One distinct seed per sensitive field. "<", ">", "&" and "'" make the HTML-escaped form differ from
        # the raw one, so a value leaked through the Markdown table escaping is still found.
        seeds = {
            "provider name": "seed-provider-name <Alice's & Bob's>",
            "MCP host": "seed-mcp-host.example",
            "command": "seed-command-<&>",
            "args": "seed-args-'&'",
            "env": "seed-env-<'&'>",
            "headers": "seed-headers-<&>",
            "URL credentials": "seed-url-user",
            "URL query": "seed-url-query",
            "provider endpoint": "seed-provider-host.example",
            "provider token": "seed-provider-token-<&>",
            "notify": "seed-notify-<&>",
            "notify args": "seed-notify-args/private-helper.py-<'&'>",
            "disabled server URL": "seed-disabled-host.example",
            "disabled server headers": "seed-disabled-headers-<&>",
        }
        path = self.config(f"""approval_policy = "never"
sandbox_mode = "read-only"
notify = ["{seeds['notify']}", "{seeds['notify args']}"]

[mcp_servers.local]
command = "{seeds['command']}"
args = ["{seeds['args']}"]
env = {{ TOKEN = "{seeds['env']}" }}

[mcp_servers.remote]
url = "https://{seeds['URL credentials']}@{seeds['MCP host']}/mcp?token={seeds['URL query']}"
http_headers = {{ Authorization = "{seeds['headers']}" }}

[mcp_servers.disabled]
url = "https://{seeds['disabled server URL']}/mcp"
enabled = false
http_headers = {{ Authorization = "{seeds['disabled server headers']}" }}

[model_providers.internal]
name = "{seeds['provider name']}"
base_url = "https://{seeds['provider endpoint']}"
experimental_bearer_token = "{seeds['provider token']}"
""")
        before = path.read_bytes()
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                one = self.run_cli("--config", str(path), "--format", format_name)
                two = self.run_cli("--config", str(path), "--format", format_name)
                self.assertEqual((one.returncode, one.stderr), (0, ""))
                self.assertEqual(one.stdout, two.stdout)
                for field, seed in seeds.items():
                    for form in (seed, escape(seed, quote=True)):
                        self.assertNotIn(form, one.stdout, field)
                self.assertNotIn(str(path), one.stdout)
                for identity in ("config-1:mcp_servers.disabled", "config-1:mcp_servers.local", "config-1:mcp_servers.remote", "config-1:model_providers.internal"):
                    self.assertIn(identity, one.stdout)
                self.assertIn("reported, not verified", one.stdout)
                self.assertIn("/incidents.md#i13-repository-settings-run-commands-on-collaborators-machines", one.stdout)
                # AGENTS.md names the agent's commentary section with an ASCII apostrophe.
                self.assertNotIn("Agent's own report", one.stdout)
                self.assertNotIn("No risks found", one.stdout)
        self.assertEqual(before, path.read_bytes())

    def scope_and_ids(self, run, format_name):
        """Return the scope lines and catalog entry IDs a CLI run printed in the given format."""
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        if format_name == "json":
            report = json.loads(run.stdout)
            return report["scope"], [e["id"] for e in report["catalog"]]
        section = run.stdout[run.stdout.index("\n## Scope\n\n"):run.stdout.index("\n\n## Revision\n")]
        scope = [line.removeprefix("- ") for line in section.splitlines()[3:]]
        ids = [row.split(" | ")[0].removeprefix("| ") for row in run.stdout.splitlines() if row.startswith("| config-")]
        return scope, ids

    def test_names_are_shown_as_written_and_the_scope_says_to_review_them(self):
        line = ("Configuration names in the report, such as server, app, tool and provider names, "
                "are shown as written and should be reviewed before sharing.")
        path = self.config('approval_policy="on-request"\nsandbox_mode="read-only"\n'
                           '[mcp_servers.acme-merger]\nurl="https://example.com/mcp"\n')
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                scope, ids = self.scope_and_ids(self.run_cli("--config", str(path), "--format", format_name), format_name)
                self.assertIn(line, scope)
                self.assertIn("config-1:mcp_servers.acme-merger", ids)

    def test_scope_says_files_are_independent_snapshots_without_tested_effective_permissions(self):
        lines = ["Selected files are independent snapshots; other rules files are not read or merged.",
                 "Connection reachability, authentication, active tools and effective permissions are not tested."]
        user = self.config('approval_policy="never"\nsandbox_mode="read-only"\n', "user.toml")
        project = self.config('approval_policy="on-request"\nsandbox_mode="workspace-write"\n', "project.toml")
        for format_name in ("markdown", "json"):
            with self.subTest(format=format_name):
                run = self.run_cli("--config", str(user), "--config", str(project), "--format", format_name)
                scope, ids = self.scope_and_ids(run, format_name)
                for line in lines:
                    self.assertIn(line, scope)
                self.assertEqual([i for i in ids if i.endswith(":approval_policy")],
                                 ["config-1:approval_policy", "config-2:approval_policy"])

    def test_gap_output_has_nonzero_status_and_preserves_safe_findings(self):
        missing = self.root / "alice@example.com-secret.toml"
        run = self.run_cli("--config", str(FIXTURE), "--config", str(missing))
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stderr, "")
        self.assertIn("File inspection: incomplete", run.stdout)
        self.assertIn("config-2: Input is missing", run.stdout)
        self.assertIn("config-1:mcp_servers.git", run.stdout)
        self.assertNotIn(str(missing), run.stdout)

    def test_malformed_and_private_identifiers_never_echo_raw_input(self):
        examples = [
            'token = "fake-secret-do-not-share\n',
            'approval_policy="on-request"\nsandbox_mode="read-only"\n[mcp_servers."alice@example.com"]\nurl="https://example.com"',
            'approval_policy="on-request"\nsandbox_mode="read-only"\n[mcp_servers."sk-fake-secret-do-not-share"]\ncommand="python"',
            'approval_policy="fake-secret-do-not-share"\nsandbox_mode="read-only"',
        ]
        for text in examples:
            run = self.run_cli("--config", str(self.config(text)))
            self.assertEqual(run.returncode, 2)
            self.assertNotIn("fake-secret-do-not-share", run.stdout + run.stderr)
            self.assertNotIn("alice@example.com", run.stdout + run.stderr)
        for args in [("--unknown=fake-secret-do-not-share",),
                     ("--rules", "private-first.rules", "--rules", "private-second.rules")]:
            invalid = self.run_cli(*args)
            self.assertEqual((invalid.returncode, invalid.stdout, invalid.stderr), (2, "", "Invalid arguments. Use --help.\n"))

    def test_default_path_uses_codex_home_without_disclosing_it(self):
        path = self.config('approval_policy="on-request"\nsandbox_mode="read-only"')
        run = self.run_cli("--format", "json", env={**os.environ, "CODEX_HOME": str(path.parent)})
        self.assertEqual(run.returncode, 0)
        self.assertEqual([e["name"] for e in json.loads(run.stdout)["catalog"] if e["source"] == "config-1"],
                         ["approval_policy", "sandbox_mode", "shell_environment_policy"])
        self.assertNotIn(str(path.parent), run.stdout)

    def test_symlink_nonregular_large_and_invalid_utf8_inputs_are_gaps(self):
        target = self.config('approval_policy="on-request"\nsandbox_mode="read-only"')
        link = self.root / "link.toml"
        link.symlink_to(target)
        directory = self.root / "directory"
        directory.mkdir()
        large = self.root / "large.toml"
        large.write_bytes(b" " * (1024 * 1024 + 1))
        invalid = self.root / "invalid.toml"
        invalid.write_bytes(b"\xff")
        for path in (link, directory, large, invalid):
            with self.subTest(input=path.name):
                report = inspect([path])
                self.assertEqual(report["file_inspection"], "incomplete")
                self.assertEqual(report["catalog"], [])
                self.assertTrue(report["inspection_gaps"])

    def test_absent_default_report_is_repeatable_without_disclosing_its_path(self):
        home = self.root / 'alice@example.com-private-home'
        home.mkdir()
        for format_name in ('markdown', 'json'):
            with self.subTest(format=format_name):
                args = ('--format', format_name)
                one = self.run_cli(*args, env={'HOME': str(home)})
                two = self.run_cli(*args, env={'HOME': str(home)})
                self.assertEqual((one.returncode, one.stderr), (2, ''))
                self.assertEqual((two.returncode, two.stderr, two.stdout), (2, '', one.stdout))
                self.assertIn('environment_inheritance', one.stdout)
                self.assertNotIn(str(self.root), one.stdout)
                self.assertNotIn('alice@example.com', one.stdout)
                self.assertEqual(list(home.iterdir()), [])

    def test_rejected_default_withholds_raw_errors_from_both_streams(self):
        home = self.root / 'alice@example.com-private-home'
        home.mkdir()
        (home / 'config.toml').write_text('')
        home_file = self.root / 'alice@example.com-private-home-file'
        home_file.write_text('private-error-marker')
        script = r'''
import os, sys
from pathlib import Path
from unittest.mock import patch
from stay_safe.__main__ import main
path = Path(os.environ['CODEX_HOME']) / 'config.toml'
original_open = os.open
def denied(file, *args, **kwargs):
    if file == path:
        raise PermissionError(13, 'private-error-marker', str(path))
    return original_open(file, *args, **kwargs)
with patch('stay_safe.codex.os.open', side_effect=denied):
    sys.exit(main(['--format', sys.argv[1]]))
'''
        gap = 'config-1: Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.'
        cases = [
            ('permission', home, ['-c', script], [gap]),
            ('regular-file-home', home_file, ['-m', 'stay_safe', '--format'], [
                'Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; '
                'Codex would not start, so no default files were inspected.',
            ]),
        ]
        for name, selected_home, args, gaps in cases:
            for format_name in ('markdown', 'json'):
                with self.subTest(input=name, format=format_name):
                    run = subprocess.run([sys.executable, '-B', *args, format_name], cwd=ROOT,
                                         env={'CODEX_HOME': str(selected_home)}, text=True,
                                         capture_output=True, timeout=10)
                    self.assertEqual((run.returncode, run.stderr), (2, ''))
                    if format_name == 'json':
                        self.assertCountEqual(json.loads(run.stdout)['inspection_gaps'], gaps)
                    else:
                        for expected_gap in gaps:
                            self.assertIn(expected_gap, run.stdout)
                    for private in ('private-error-marker', 'alice@example.com', str(self.root)):
                        self.assertNotIn(private, run.stdout + run.stderr)
