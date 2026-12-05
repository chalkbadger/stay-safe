from dataclasses import dataclass


BASE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
        'shell_environment_policy.inherit = "none"\n')
APP = (('destructive_tools', 'config-1:apps.calendar'), ('self_described_tools', 'config-1:apps.calendar'))
SERVER = (('self_described_tools', 'config-1:mcp_servers.demo'),)
APPROVAL = (('saved_approval', 'rules-1:prefix_rule.1'),)


@dataclass(frozen=True)
class Answer:
    status: int = 0
    findings: tuple = ()
    gap: tuple = ()
    coverage: str = ''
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
SAVED = Answer(findings=APPROVAL)
CASES = {pair.issue: pair for pair in (
    Pair(182, '--config', 'case.toml', BASE + '[apps.calendar]\n',
              'approvals_reviewer = 7\n', 'approvals_reviewer = "user"\n',
              Answer(2, gap=('load', 'calendar', 'approvals_reviewer'), optional=APP, withheld=r'\b7\b'), Answer(findings=APP), Answer(findings=APP)),
    Pair(183, '--config', 'case.toml', BASE + '[sandbox_workspace_write]\nnetwork_access = false\n',
              'exclude_slash_tmp = "yes"\n', 'exclude_slash_tmp = false\n',
              Answer(2, gap=('load', 'exclude_slash_tmp'), withheld=r'\byes\b'), CLEAN, CLEAN),
    Pair(186, '--config', 'case.toml', BASE + '[mcp_servers.demo]\nurl = "https://example.invalid/mcp"\n',
              'args = []\n', '', Answer(2, gap=('load', 'demo', 'args'), withheld=r'\[\s*\]'), Answer(findings=SERVER),
              Answer(findings=SERVER)),
    Pair(251, '--config', 'case.toml', BASE + '[model_providers.amazon-bedrock]\naws = {}\n',
              'supports_websockets = true\n', 'supports_websockets = false\n',
              Answer(2, gap=('load', 'aws', 'supports_websockets'), withheld=r'\btrue\b'), CLEAN, CLEAN),
    Pair(252, '--rules', 'case.rules', '', 'prefix_rule(pattern=["curl", "-I"], decision="allow")\n', '',
              Answer(findings=APPROVAL, coverage='same name at any path'), CLEAN,
              Answer(findings=APPROVAL, coverage='old explanation')),
    Pair(301, '--rules', 'case.rules', '', 'prefix_rule(pattern=["git", "status"])\n',
              'prefix_rule(pattern=["git", "status"], decision="allow")\n',
              SAVED, SAVED, Answer(2, gap=('unchecked rule lines',))),
)}
