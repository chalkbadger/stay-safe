from dataclasses import dataclass


BASE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
        'shell_environment_policy.inherit = "none"\n')
LEGACY_READS = (('legacy_sandbox_credential_reads', 'config-1:sandbox_mode'),)
SERVER = (('self_described_tools', 'config-1:mcp_servers.demo'),)
APPROVAL = (('saved_approval', 'rules-1:prefix_rule.1'),)


@dataclass(frozen=True)
class Answer:
    status: int = 0
    findings: tuple = ()
    gap: tuple = ()
    optional: tuple = ()
    withheld: str = ''


@dataclass(frozen=True)
class Pair:
    issue: int
    option: str
    filename: str
    shared: str
    probe: str
    control: str
    expected_probe: Answer
    expected_control: Answer
    known_wrong: Answer


CLEAN = Answer()
LEGACY = Answer(findings=LEGACY_READS)
SAVED = Answer(findings=APPROVAL)
CASES = {pair.issue: pair for pair in (
    Pair(183, '--config', 'case.toml', BASE + '[sandbox_workspace_write]\nnetwork_access = false\n',
              'exclude_slash_tmp = "yes"\n', 'exclude_slash_tmp = false\n',
              Answer(2, findings=LEGACY_READS, gap=('load', 'exclude_slash_tmp'), withheld=r'\byes\b'), LEGACY, LEGACY),
    Pair(186, '--config', 'case.toml', BASE + '[mcp_servers.demo]\nurl = "https://example.invalid/mcp"\n',
              'args = []\n', '', Answer(2, findings=LEGACY_READS, gap=('load', 'demo', 'args'), withheld=r'\[\s*\]'), Answer(findings=LEGACY_READS + SERVER),
              Answer(findings=LEGACY_READS + SERVER)),
    Pair(251, '--config', 'case.toml', BASE + '[model_providers.amazon-bedrock]\naws = {}\n',
              'supports_websockets = true\n', 'supports_websockets = false\n',
              Answer(2, findings=LEGACY_READS, gap=('load', 'aws', 'supports_websockets'), withheld=r'\btrue\b'), LEGACY, LEGACY),
    Pair(252, '--rules', 'case.rules', '', 'prefix_rule(pattern=["curl", "-I"], decision="allow")\n', '',
              SAVED, CLEAN, SAVED),
)}
