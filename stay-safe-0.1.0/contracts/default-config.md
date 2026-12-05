# Absent default configuration
Issue: https://github.com/chalkbadger/stay-safe/issues/40

## [default_config] Automatic discovery reads the Codex home that Codex selects and reports documented environment defaults when its configuration is absent, while retaining inspection gaps.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): Both CLI formats identify the absent source and show the cited default environment finding with approval and sandbox gaps and exit status 2.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): A missing `~/.codex` with `CODEX_HOME` unset still produces the default assessment.
- [tests/default_config/test_home.py](../tests/default_config/test_home.py): An empty or unset `CODEX_HOME` reads `~/.codex` rather than the working directory, and a set `CODEX_HOME` is read even when the home lookup fails.
- [tests/default_config/test_home.py](../tests/default_config/test_home.py): A `CODEX_HOME` that is missing or a file, or an unknown home directory with `CODEX_HOME` unset, gives only a Codex-home gap, no defaults and status 2.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): A readable default file reports its own policy without an absence notice.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): Rejected default inputs produce inspection gaps without default observations.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): Explicit configuration or rules selection never supplies defaults for a missing configuration.
- [tests/default_config/test_report.py](../tests/default_config/test_report.py): Saved rule findings and gaps remain visible alongside the absent-configuration assessment.
