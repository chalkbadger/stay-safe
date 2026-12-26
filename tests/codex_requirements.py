from tests.codex_hook_support import system_scan
from tests.support import ConfigCase, closing_line

SOURCE = "/etc/codex/requirements.toml"
SANDBOX = "allowed_sandbox_modes"
APPROVAL = "allowed_approval_policies"
PROFILES = "allowed_permission_profiles"
SETTINGS = 'approval_policy="on-request"\nsandbox_mode="workspace-write"\nshell_environment_policy.inherit="none"\n'
LISTS = 'allowed_sandbox_modes = ["read-only", "workspace-write"]\nallowed_approval_policies = ["on-request"]\n'
HOST_SANDBOX = ('[[remote_sandbox_config]]\nhostname_patterns = ["*"]\n'
                'allowed_sandbox_modes = ["read-only", "danger-full-access"]\n')
BUILT_IN_PROFILES = f'[{PROFILES}]\n":workspace" = true\n":read-only" = true\n'
PLUGINS = "features.plugins"
MCP = "mcp_servers"
CODEX_SOURCE = "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/"
MCP_POLICY = CODEX_SOURCE + "protocol/src/mcp_policy.rs"
MCP_MATCHING = CODEX_SOURCE + "config/src/mcp_requirements.rs"
MCP_FILTER_TESTS = CODEX_SOURCE + "core/src/config/mcp_config_tests.rs#L114-L367"
FEATURE_REQUIREMENTS = ("https://github.com/openai/codex/blob/rust-v0.179.0/"
                        "codex-rs/config/src/config_requirements.rs#L1074-L1110")


class RequirementsCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.settings = self.root / ".codex" / "config.toml"
        self.settings.parent.mkdir()
        self.settings.write_text(SETTINGS, encoding="utf-8")
        self.system = self.root / "system"
        self.system.mkdir()
        self.requirements = self.system / "requirements.toml"
        self.env = {"HOME": str(self.root)}

    def scan(self, format_name, *args, expected_status=0, ownership=None):
        status, output, errors = system_scan(self.system, "--format", format_name, *args, env=self.env, ownership=ownership)
        self.assertEqual(status, expected_status, errors)
        self.assertEqual(errors, closing_line(output) if status == 2 else "")
        self.assertNotIn(str(self.system), output + errors)
        return output


NETWORK_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration#configure-network-access-requirements"
NETWORK_FIELDS = CODEX_SOURCE + "config/src/config_requirements.rs#L562-L641"
