# stay-safe unreleased

Changes since [v0.3.7](v0.3.7.md). Exit-status changes below assume the rest of the scan has no inspection gaps.

## Claude Code

- **Background permission prompts.** Local discovery warns when your user settings record acceptance of background bypass, even when you start interactive sessions in default mode. The finding shows how to withdraw that acceptance. If managed policy contains bypass settings, or the scanner cannot read managed settings and finds saved acceptance, the report asks you to check with your administrator. This new inspection gap can change exit 0 to 2. ([#1454](https://github.com/chalkbadger/stay-safe/pull/1454))
- **Hook prompts in auto mode.** The report flags eligible command and HTTP hooks that run before a tool call when Claude Code may skip a prompt the hook asks for. It links the reported case and points to the settings where selecting default mode clears the warning. ([#1455](https://github.com/chalkbadger/stay-safe/pull/1455))
- **Hook failures in bypass mode.** When a command or HTTP hook is set to continue after failure or timeout, the report explains that the tool call can run without asking. The settings summary identifies hooks where setting `onFailure` to `"block"` stops the call. Cached plugin hooks keep their plugin-specific advice. ([#1479](https://github.com/chalkbadger/stay-safe/pull/1479))
- **Unreadable instructions.** When `CLAUDE.md` or an imported instruction file has a UTF-16 byte order mark, its existing inspection gap explains that Claude Code may miss its instructions and suggests saving it as UTF-8. A scan still exits 2 while the gap remains. Resaving can clear the gap and return 0. ([#1453](https://github.com/chalkbadger/stay-safe/pull/1453))
- **Settings files with null proxy ports.** A null HTTP or SOCKS proxy port now gets a specific warning that Claude Code may ignore the entire file. The report names the keys to remove, keeps the findings from the file, and qualifies what its hooks and bypass restriction can do. The warning replaces the generic gap, so the same file still gives exit 2. Removing the keys can clear that gap and return 0. ([#1456](https://github.com/chalkbadger/stay-safe/pull/1456))
- **Credentials stored in settings.** The report warns about recognized credentials stored in plain text in `env` even when the subprocess scrub is enabled. It explains which names commands can inherit, qualifies that guidance when Claude Code may skip the file, and withholds credential values. Remove credentials from `env`. For an Anthropic API key, the report points to an `apiKeyHelper` that retrieves the key from outside the file. ([#1475](https://github.com/chalkbadger/stay-safe/pull/1475))
- **Native launcher advisory.** On Linux and macOS, local discovery checks the documented native launcher when it is the first executable `claude` on the scanner's PATH. An affected release gets an advisory and update advice for 2.1.129 or later. A release outside the affected range gets a scope note. If the version is unknown, the report asks you to check it in your shell. These results leave the settings-based exit status as it was. ([#1461](https://github.com/chalkbadger/stay-safe/pull/1461))

## Codex

- **Workspace profile findings.** A setting named by a finding counts as interpreted in its own config snapshot. It can still have a **Not checked** item, which continues to affect exit status. Workspace-write findings for permission profiles suggest keeping backups outside folders commands can write to. For the built-in `:workspace` profile, the report shows how to switch to `:read-only` if you can work without writes. ([#1442](https://github.com/chalkbadger/stay-safe/pull/1442))
- **Credential-safe profile advice.** Markdown gives the full profile recipe once per config file and links related findings to that file's instructions, including when search is unset. ([#1444](https://github.com/chalkbadger/stay-safe/pull/1444))

## MCP servers

- **Claude Code plugin manifests.** Local discovery lists servers declared directly in an enabled cached plugin's manifest or in a local JSON file it references. The last readable declaration wins when a name repeats. The report names the source and withholds referenced paths, commands, and addresses. Fully readable declarations can clear the old manifest gap and change exit 2 to 0. Unsupported or unreadable declarations still leave a gap, and readable servers stay visible. ([#1457](https://github.com/chalkbadger/stay-safe/pull/1457))
- **MCP Git in Docker.** Codex and Claude Code reports link the upstream guidance that recognized MCP Git images treat every mounted repository as trusted. ([#1462](https://github.com/chalkbadger/stay-safe/pull/1462))
- **Local package advisories.** Use `--mcp-advisories FILE` to check enabled npm and PyPI MCP server configurations in either agent against a local JSON file alongside the bundled advisories. Reports cite matching advisories and suggest a fixed version to pin. Use summaries and public source links you are comfortable sharing because the report includes them. An unusable file or an invalid advisory record can change exit 0 to 2 while bundled results still appear. ([#1477](https://github.com/chalkbadger/stay-safe/pull/1477))

## Project launch reports

- **One finding per location.** When a project script or instruction asks for multiple ways to launch with checks off at the same location, the report groups them and keeps every edit. It also shows what refers to a flagged script and explains once that the launched agent's settings and account determine what it can reach. Markdown links to related credentials or MCP sections when available. JSON keeps additional IDs in `related_entries` and adds the access explanation to `scope`. SARIF keeps the IDs in `logicalLocations` and the explanation in `projectLaunchScope`. ([#1476](https://github.com/chalkbadger/stay-safe/pull/1476))

## Incident catalog

- Added reports of Claude Code background work before the first prompt, including access to another session's messages, and of OpenCode rollback reverting another session's files, including on Windows. ([#1452](https://github.com/chalkbadger/stay-safe/pull/1452))
