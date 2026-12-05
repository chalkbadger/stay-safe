import json

from stay_safe.toml import loads


BASELINE = {'approval_policy': 'on-request', 'sandbox_mode': 'workspace-write',
            'shell_environment_policy': {'inherit': 'none'}}
INPUTS = {
    182: [{'apps': {'calendar': {'approvals_reviewer': value}}} for value in (7, 'user')],
    183: [{'sandbox_workspace_write': {'network_access': False, 'exclude_slash_tmp': value}}
          for value in ('yes', False)],
    186: [{'mcp_servers': {'demo': {'url': 'https://example.invalid/mcp', **extra}}}
          for extra in ({'args': []}, {})],
    251: [{'model_providers': {'amazon-bedrock': {'aws': {}, 'supports_websockets': value}}}
          for value in (True, False)],
    252: ['prefix_rule(pattern=["curl", "-I"], decision="allow")', ''],
    301: ['prefix_rule(pattern=["git", "status"])', 'prefix_rule(pattern=["git", "status"], decision="allow")'],
}


class InvalidInput(ValueError):
    pass


def check_input(issue, side, fmt, args, contents):
    is_config = issue not in (252, 301)
    expected_args = ['--agent', 'codex', '--config' if is_config else '--rules',
                     'case.toml' if is_config else 'case.rules', '--format', fmt]
    if args != expected_args:
        raise InvalidInput(f'invalid input: expected {expected_args}, received {args}')
    expected = INPUTS[issue][side == 'control']
    if is_config:
        expected = {**BASELINE, **expected}
        try:
            actual = loads(contents)
            actual = json.dumps(actual, sort_keys=True)
        except (TypeError, ValueError) as error:
            raise InvalidInput(f'invalid input: {error}') from error
        expected = json.dumps(expected, sort_keys=True)
    else:
        actual = contents.strip()
    if actual != expected:
        raise InvalidInput(f'invalid input: expected {expected}, received {actual}')
