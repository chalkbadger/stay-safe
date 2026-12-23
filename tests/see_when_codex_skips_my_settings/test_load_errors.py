from tests.report_support import ReportLayoutCase
from tests.support import section


class LoadErrorTests(ReportLayoutCase):
    # Why: #1252
    def test_load_errors_share_one_lead_and_count_only_as_config_problems(self):
        run = self.run_cli('''approval_policy = "on-request"
sandbox_mode = "read-only"
approvals_reviewer = "invalid"
shell_environment_policy.inherit = "none"

[sandbox_workspace_write]
exclude_slash_tmp = "invalid"
exclude_tmpdir_env_var = "invalid"

[mcp_servers.local]
command = "fixture-program"
enabled = "false"
http_headers = {}
env_http_headers = {}
bearer_token_env_var = "FIXTURE"
oauth = {}
oauth_resource = ""
auth = ""
http_headers_helper = "fixture-helper"

[mcp_servers.web]
url = "https://example.invalid"
args = []
env = {}
env_vars = []
cwd = ""
bearer_token = "fixture-token"

[mcp_servers.bad_map]
command = "fixture-program"
env = []

[apps.calendar]
default_tools_enabled = "invalid"
default_tools_approval_mode = "invalid"
approvals_reviewer = "invalid"

[model_providers.custom]
aws = {}
requires_openai_auth = 1
supports_websockets = "invalid"

[model_providers.amazon-bedrock]
supports_websockets = true

[model_providers.other]
auth = {}
env_key = ""
''')
        self.assertEqual(run.returncode, 2)
        problems = section(run.stdout, "Problems in your config file")
        self.assertEqual(problems.count("**Codex can't load your config file.**"), 1)
        edits = (
            "remove the quotes and use `enabled = false`",
            *(f"remove `{field}`" for field in ("http_headers", "env_http_headers", "bearer_token_env_var",
                                                  "oauth", "oauth_resource", "auth", "http_headers_helper",
                                                  "args", "env", "env_vars", "cwd", "bearer_token", "aws",
                                                  "supports_websockets")),
            "Give each entry in `mcp_servers.bad_map.env` a quoted string value",
            *(f"Set `{field}`" for field in ("sandbox_workspace_write.exclude_slash_tmp",
                                               "sandbox_workspace_write.exclude_tmpdir_env_var",
                                               "apps.calendar.default_tools_enabled",
                                               "apps.calendar.default_tools_approval_mode",
                                               "model_providers.custom.requires_openai_auth",
                                               "model_providers.custom.supports_websockets")),
            'Set `approvals_reviewer = "user"`',
            'Set `apps.calendar.approvals_reviewer = "user"`',
            "remove either `auth` or `env_key`",
        )
        lines = [line for line in problems.splitlines() if line.startswith("- ")]
        self.assertEqual(len(lines), len(edits))
        for edit in edits:
            self.assertEqual(sum(edit.lower() in line.lower() for line in lines), 1, edit)
        self.assertRegex(run.stdout, rf"(?m)^{len(edits)} config problems, \d+ findings?, 1 thing not checked\.$")
        unchecked = section(run.stdout, "Not checked")
        self.assertIn("a model provider's sign-in command", unchecked)
        self.assertEqual(unchecked.count("**Not checked:"), 1)
