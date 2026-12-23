from dataclasses import replace

from scripts.open_cases.cases import Answer, BASE, CASES, LEGACY_READS


LEGACY = Answer(findings=LEGACY_READS)
BOOLEAN_CASE = replace(
    CASES[182],
    issue=999,
    shared=BASE + '[model_providers.amazon-bedrock]\naws = {}\n',
    probe='supports_websockets = true\n',
    control='supports_websockets = false\n',
    expected_probe=Answer(2, findings=LEGACY_READS, gap=('load', 'aws', 'supports_websockets'), withheld=r'\btrue\b'),
    expected_control=LEGACY,
    known_wrong=LEGACY,
)
BOOLEAN_INPUTS = {BOOLEAN_CASE.issue: [
    {'model_providers': {'amazon-bedrock': {'aws': {}, 'supports_websockets': value}}}
    for value in (True, False)
]}
