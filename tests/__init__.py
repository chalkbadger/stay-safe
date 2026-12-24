import os

os.environ.update({"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false"})

for variable in tuple(os.environ):
    if variable.startswith("CLAUDE_CODE_") or variable in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "CODEX_HOME"):
        os.environ.pop(variable)
