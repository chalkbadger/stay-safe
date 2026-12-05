# Maintainer outreach drafts

The five messages below are unsent. Send after the first public 0.3.x install passes the check in [#207](https://github.com/chalkbadger/stay-safe/issues/207).

## audr

I maintain stay-safe, which helps people review their coding-agent settings. We ran audr v0.14.170 on a synthetic Codex home. We’d like to check how we describe the setting that triggered your rule.

`audr scan --no-deps -f json -o - /tmp/companion-home`

> Parsed one file and reported one critical `codex-approval-disabled` finding at `.codex/config.toml:1` for `never` plus `danger-full-access`; exit 1.

Is `codex-approval-disabled` the right rule to cite for this combination of settings? [Fixture, command and observed output](https://github.com/chalkbadger/stay-safe/pull/225)

## AIHound

I maintain stay-safe. We ran AIHound’s OpenAI/Codex scanner on a synthetic Codex home with an invented token in a JSON file. We used the v3.2.3 source tag, which identifies itself as 3.2.1 at runtime.

`/opt/homebrew/bin/python3 -B -m aihound --tools openai-cli --json`

> The OpenAI/Codex scanner reported one masked `openai:fixture_token` finding in `.codex/fixture.json`, zero errors and exit 0.

Is “the OpenAI/Codex scanner found the marker in the JSON file” a fair description of this run? [Fixture, command and observed output](https://github.com/chalkbadger/stay-safe/pull/225)

## Betterleaks

I maintain stay-safe. We used Betterleaks v1.10.1 to scan a synthetic Codex home containing a transcript with an invented database password. We’re documenting what the scan found and what a reader can learn from it.

`betterleaks dir /tmp/companion-home/.codex --redact=100 -f json -r -`

> Reported one `generic-credential-uri` on line 1 of `.codex/history.jsonl`, with the invented password redacted; exit 1.

Is `generic-credential-uri` the right rule to cite when we describe the transcript finding? [Fixture, command and observed output](https://github.com/chalkbadger/stay-safe/pull/225)

## agentscrub

I maintain stay-safe. We ran agentscrub v1.1.36 on three synthetic Codex files. Gitleaks was installed. TruffleHog and Titus were absent, and agentscrub reported reduced coverage.

`agentscrub scan --only codex`

> Checked three Codex files with Gitleaks 8.30.1 as its sole detector, reported zero credential patterns and exited 0.

Does that describe the coverage of this Gitleaks-only run accurately? [Fixture, command and observed output](https://github.com/chalkbadger/stay-safe/pull/225)

## Snyk Agent Scan

I maintain stay-safe. We wrote an offline example for someone reviewing a flagged MCP tool description. It uses a saved, synthetic Snyk Agent Scan v0.7.1 result with `server_risks[].risk_indexes.prompt_injection_tool_desc`. We pair that flag with the configured approval default for `team.api` in the Codex snapshot the reader selects. One snapshot says `approve` and the other says `prompt`.

Does the example describe the Snyk field accurately? The guide has a “Challenge this description” link if a correction would help. [Worked example](https://github.com/chalkbadger/stay-safe/blob/7b5533f0ebf90966f0e28d398806ddde3e457094/docs/report.md#a-saved-tool-description-flag)
