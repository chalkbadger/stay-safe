## Changed

- Claude Code JSON now omits `auto_memory` and `cross_session_inbound_defaults` when there is nothing to report for the respective field. `format_version` stays at 3 ([#1359](https://github.com/chalkbadger/stay-safe/pull/1359)).
- A clean Claude Code setup with recognized ask or deny rules now exits with status 0 instead of 2. Unrecognized rules still appear under Not checked ([#1356](https://github.com/chalkbadger/stay-safe/pull/1356)).

## Removed

- Removed `--sarif-repo-locations`. Use `--format sarif` to export findings with logical setting locations.
