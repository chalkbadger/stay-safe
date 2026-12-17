import json

from stay_safe.report import inspect
from tests.support import ConfigCase, closing_line, ROOT, run_checkout, section


BASE = 'approval_policy="on-request"\nsandbox_mode="workspace-write"\nshell_environment_policy.inherit="none"\n'
SERVER = '[mcp_servers.remote_tool]\ncommand="private-helper"\n'
GAP = ("config-1: mcp_servers.remote_tool selects a named environment to run its program. "
       "stay-safe did not check whether the environment exists or which machine would run the program.")


class McpEnvironmentTests(ConfigCase):
    # Why: #320
    def test_named_environment_marks_the_launch_location_unchecked(self):
        for setting, gaps, status in (('environment_id="devbox"', [GAP], 2),
                                      ('environment_id="local"', [], 0), ("", [], 0)):
            with self.subTest(setting=setting):
                path = self.config(BASE + SERVER + setting)
                run = run_checkout(ROOT, "--config", str(path), "--format", "json", cwd=self.root)
                report = json.loads(run.stdout)
                self.assertIn(("configured_program", "config-1:mcp_servers.remote_tool"),
                              [(risk["rule"], risk["entry"]) for risk in report["risks"]])
                self.assertEqual(report["inspection_gaps"], gaps)
                self.assertEqual((run.returncode, run.stderr), (status, closing_line(run.stdout) if gaps else ""))

    # Why: #320
    def test_only_the_enabled_named_environment_stdio_server_gets_the_location_gap(self):
        path = self.config(BASE + SERVER + 'environment_id="devbox"\n'
                           '[mcp_servers.local_tool]\ncommand="other"\nenvironment_id="local"\n'
                           '[mcp_servers.off]\ncommand="other"\nenvironment_id="devbox"\nenabled=false\n'
                           '[mcp_servers.endpoint]\nurl="https://example.invalid"\nenvironment_id="devbox"\n')
        report = inspect([path])
        self.assertEqual(report["inspection_gaps"], [GAP])
        self.assertNotIn(("configured_program", "config-1:mcp_servers.off"),
                         [(risk["rule"], risk["entry"]) for risk in report["risks"]])
        run = run_checkout(ROOT, "--config", str(path), "--format", "markdown", cwd=self.root)
        paragraph = section(run.stdout, "Not checked")
        self.assertIn("mcp_servers.remote_tool", paragraph)
        self.assertIn("whether the environment exists or which machine would run the program", paragraph)
        self.assertIn("Look up `environment_id` under `[mcp_servers.remote_tool]`", paragraph)
