from dataclasses import dataclass


BASE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
        'shell_environment_policy.inherit = "none"\n')
LEGACY_READS = (('legacy_sandbox_credential_reads', 'config-1:sandbox_mode'),)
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
SAVED = Answer(findings=APPROVAL)
CASES = {pair.issue: pair for pair in (
    Pair(252, '--rules', 'case.rules', '', 'prefix_rule(pattern=["curl", "-I"], decision="allow")\n', '',
              SAVED, CLEAN, SAVED),
)}
