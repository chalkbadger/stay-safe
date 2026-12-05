# Stay safe

Get a deterministic, shareable report that names every connection configured for
Codex, each permission that can change a finding, and the reported incidents behind
matching risk rules. Python 3.11 or newer is required. No agent is needed:

```sh
git clone --branch v0.1.0 https://github.com/chalkbadger/stay-safe.git
cd stay-safe
python3 -m stay_safe
```

## Ask Codex to explain the report

Start Codex inside the checkout with the
[read-only sandbox and on-request approvals](https://developers.openai.com/codex/concepts/sandboxing):

```sh
codex --sandbox read-only --ask-for-approval on-request
```

Ask Codex:

> Run the stay-safe diagnostic for my Codex configuration and show me the report.

Codex runs the diagnostic in its read-only sandbox, which can read files but not
write them. If Codex asks to run `python3 -m stay_safe` outside the sandbox, choose
"Yes, proceed" to approve that run once. Never choose a "don't ask again" option:
"Yes, and don't ask again for commands that start with ..." saves a rule that runs
later commands with that prefix outside the sandbox without asking. Share the code's
output; the agent's own commentary stays in the conversation.

## Run

There are no third-party dependencies. The test suite has been run on Linux with
Python 3.11 and 3.13; Windows is untested. From this checkout:

```sh
python3 -m stay_safe
python3 -m stay_safe --config /path/to/config.toml
python3 -m stay_safe --config /path/to/user.toml --config /path/to/project.toml
python3 -m stay_safe --config /path/to/config.toml --format json
python3 -m stay_safe --rules /path/to/default.rules
python3 -m stay_safe --config /path/to/config.toml --rules /path/to/default.rules
```

With no file arguments, the reader opens `config.toml` and `rules/default.rules`
under `$CODEX_HOME`, falling back to `~/.codex` when it is unset or empty, as
Codex does. Other `.rules` files in that `rules/` directory are not read; their
presence, or a `rules/` directory that cannot be listed, is an inspection gap. A
`CODEX_HOME` that is missing or not a directory, or a home directory that cannot
be determined, is an inspection gap and no defaults are assessed.
Explicit `--config` and `--rules` options inspect only the selected files as
independent snapshots. Select at most one rules file. The report goes to standard
output. Redirect it to a new file to share it; never redirect onto an input file.

A symlinked configuration or rules file is refused and reported as an inspection gap.
stay-safe runs only on Unix.

When automatic discovery finds no default configuration file, the report identifies
its absence and assesses documented shell-environment defaults. Approval and sandbox
settings remain unknown, so this assessment still exits `2`. See the
[absent-default contract](contracts/default-config.md) for the behavior and checks.

Exit status `0` means the supported fields in the selected files were inspected;
it is not a safety score. Status `2` means the report names inspection gaps, or the arguments were invalid and no report was produced.

## Read the report

Entry IDs are configuration keys, such as `mcp_servers.github`, prefixed with
`config-1`, `config-2`, and so on in the order of `--config` arguments.
Saved approvals use `rules-1:prefix_rule.N`, where N is the physical line number
in the selected rules file.

Configuration names, such as server, app, tool and provider names, are shown as
written, and a name can itself be private, such as `mcp_servers.acme-merger`.
Review them before sharing the report.

The [diagnostic contract](contracts/diagnostic.md) and
[saved-approval contract](contracts/saved-approvals.md) state what the report
promises and cite its tests. The [Codex meanings table](harnesses/codex.md) gives each interpreted
setting, its source and status. Each risk rule in `stay_safe/rules.py` cites
[reported incidents](incidents.md).

## Challenge a finding

Use the [challenge form](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml)
to submit the finding, revision, disputed claim and evidence.

## Develop

Git is required for the development tests. Run:

```sh
python3 -m unittest discover -s tests -v
```
