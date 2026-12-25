from scripts.open_cases.cases import Answer, BASE, LEGACY_READS, Pair


WORKSPACE_FINDINGS = LEGACY_READS + (('workspace_write_without_prompts', 'config-1:sandbox_mode'),)
WORKSPACE = Answer(findings=WORKSPACE_FINDINGS)
BOOLEAN_CASE = Pair(
    issue=999,
    option='--config',
    filename='case.toml',
    shared=BASE + 'approvals_reviewer = "user"\n[model_providers.amazon-bedrock]\naws = {}\n',
    probe='supports_websockets = true\n',
    control='supports_websockets = false\n',
    expected_probe=Answer(2, findings=WORKSPACE_FINDINGS, gap=('load', 'aws', 'supports_websockets'), withheld=r'\btrue\b'),
    expected_control=WORKSPACE,
    known_wrong=WORKSPACE,
)
BOOLEAN_INPUTS = {BOOLEAN_CASE.issue: [
    {'approvals_reviewer': 'user', 'model_providers': {'amazon-bedrock': {'aws': {}, 'supports_websockets': value}}}
    for value in (True, False)
]}
