## Changed

- Claude Code JSON now omits `auto_memory` and `cross_session_inbound_defaults` when there is nothing to report for the respective field. `format_version` stays at 3 ([#1359](https://github.com/chalkbadger/stay-safe/pull/1359)).
- Ask or deny rules that stay-safe recognizes in a Claude Code setup no longer appear under Not checked, so a scan whose only gap was those rules now exits with status 0 instead of 2. Unrecognized rules still appear under Not checked ([#1356](https://github.com/chalkbadger/stay-safe/pull/1356)).

## Removed

- Removed `--sarif-repo-locations`. Use `--format sarif` to export findings with logical setting locations.
- Removed `--check-local-hooks` and the combined message that your local file turns the project's hooks off.
