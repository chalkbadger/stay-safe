# stay-safe 0.3.0

stay-safe now reports an inspection gap when an enabled Codex MCP server has inline environment or HTTP header values. The report names the setting, withholds the values and asks you to check them for credentials. This gap makes the diagnostic exit 2. [Issue #199](https://github.com/chalkbadger/stay-safe/issues/199)

Codex reports now flag approval settings that can let commands run without a prompt under full access. They also name AWS credential commands, visible user skills and an environments.toml file under “Not checked” when present. [Release scope](https://github.com/chalkbadger/stay-safe/issues/149)

The report also reads Claude Code user and project settings on Unix, including command and HTTP hooks. Each report describes what the selected files configure. [Coverage and limits](https://github.com/chalkbadger/stay-safe/blob/c0ad5e5e8a1b2063a754635e4236836a4d5d176f/docs/usage.md#claude-code---agent)

The report guide includes an offline example that pairs a saved synthetic Snyk Agent Scan result with an MCP server’s configured approval mode in a selected Codex snapshot. [Example](https://github.com/chalkbadger/stay-safe/blob/c0ad5e5e8a1b2063a754635e4236836a4d5d176f/docs/report.md#entry-ids)

Requires Unix and Python 3.11 or newer. To run the packaged version with uv, use `uvx --python 3.11 stay-safe@0.3.0`. The README also gives the tagged clone and source ZIP commands. [Install instructions](https://github.com/chalkbadger/stay-safe/blob/c0ad5e5e8a1b2063a754635e4236836a4d5d176f/README.md)

Source commit `c0ad5e5e8a1b2063a754635e4236836a4d5d176f`. [Changes since v0.2.4](https://github.com/chalkbadger/stay-safe/compare/v0.2.4...c0ad5e5e8a1b2063a754635e4236836a4d5d176f)
