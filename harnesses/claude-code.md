# Claude Code configuration meanings

Claude Code combines rules across its settings files and can apply session overrides. See [settings precedence] and [permission modes]. For differences between the current report and the pinned docs, see [What changed](#what-changed).

| Input | What the report can establish | Evidence |
|---|---|---|
| Settings file | The user settings file lives at `~/.claude/settings.json`. `CLAUDE_CONFIG_DIR` moves the folder. Explicitly selected settings are independent snapshots. The account and credential files are excluded. | [Settings locations], [account and credential files] |
| `permissions.defaultMode` | Lists the configured mode. `manual` is an alias for `default`. The built-in mode depends on surface and version. Project and project-local settings cannot enable `auto`. During discovery, a project mode supported in that scope, such as `plan`, can supply the ordinary CLI mode when the user file omits it. The reader leaves the built-in startup default and the decisions of the `auto` classifier unchecked. | [Modes], [starting mode], [Default mode] |
| `bypassPermissions` | Requests a mode that skips prompts. From v2.1.257, project and project-local settings cannot enable it. The file alone cannot establish the session mode. | [Default mode], [mode exceptions] |
| `permissions.allow` | Each entry is a string in the form `Tool` or `Tool(specifier)`. MCP tool names can include server identifiers and tool-name wildcards. | [Allow rule list], [Rule form], [MCP tool names] |
| `permissions.allow` with `Bash` or `Bash(*)` | Both match all Bash commands. A more specific rule matches the commands covered by its pattern. A final `:*` is the same as a final ` *`, and a `:*` anywhere else is matched as text, so `Bash(git:* push)` doesn't match git commands. The report names a known program only when the pattern's first word, after a final `:*` is removed, is that program. For a `:*` before the end, the finding and the setup line say Claude Code reads it as text, and the advice shows the space-separated form. A Bash allowance does not lift sandbox restrictions. | [Tool-wide rules], [Bash patterns], [Colon wildcard], [sandbox and permissions] |
| Bare `WebFetch` | Covers all fetch requests. A bare allowance leaves the sandbox domain list unchanged. | [WebFetch rules] |
| `WebFetch(domain:…)` | Matches the specified domain pattern. `domain:*` covers every fetch domain from v2.1.172 and adds every host to the sandbox network allowlist from v2.1.186. Only the scope is shown. | [WebFetch rules], [sandbox network isolation] |
| `permissions.ask` and `permissions.deny` | A matching deny rule can block an allowed action. A matching ask rule can require approval. During discovery, an allowance finding identifies the user or project file that contains a competing rule written as `Tool` or `Tool(specifier)`. Malformed entries are reported by position. Matches stay unchecked. | [Rule order], [sandbox exceptions] |
| `permissions.deny` with `Bash`, `Bash(*)` or `WebFetch` | The rule removes that tool from Claude's context, so Claude Code can't use it, and no allow rule lifts the block. stay-safe reports the block on the same file's allowance for that tool. A scoped rule such as `Bash(rm *)` blocks only matching calls, and the tool stays available. | [Rule order], [Tool-wide rules] |
| `sandbox.enabled` | A boolean configures Bash sandboxing. When omitted, the documented default is off. The pinned docs do not specify how Claude Code treats a non-object `sandbox` or a non-boolean `sandbox.enabled`. See [stay-safe’s advice for switching modes](../contracts/claims.md#claude-code-switching-out-of-auto-or-bypass-mode). | [Sandbox default] |
| `sandbox.autoAllowBashIfSandboxed` | With sandboxing enabled, `true` requests automatic approval for eligible Bash commands and `false` requests regular permission checks. When the setting is omitted, the default depends on the Claude Code version. | [Sandbox Bash approval], [Enable sandboxing alone] |
| Project settings file | Discovery also reads `.claude/settings.json` in the current folder, which Claude Code reads from the session's working directory. Its findings name that file. It is read even when the Claude Code folder is missing, and then a default run includes Claude Code. A project file that leaves out `permissions.defaultMode` or `sandbox.enabled` takes them from other files, so neither is reported for it. | [Project file location] |
| `hooks` | **Defined in:** any settings file; hooks merge across files. **Applies when:** the `disableAllHooks` value left after precedence across the files read isn't `true`, and stay-safe recognizes the event. For known errors in event recognition and handler support, see [the snapshot comparison](#what-changed). **Can do:** a `command` hook runs a command, an `http` hook posts event data to a URL, an `mcp_tool` hook calls an MCP tool, and `prompt` and `agent` hooks ask a model. The catalog has one entry per kind per file (`hooks`, `hooks.http`, `hooks.prompt`, `hooks.agent`, `hooks.mcp_tool`), and each entry and finding names every handler by event, matcher group and position. Commands, `args`, URLs, prompts, `if` rules, matchers and undocumented event names are withheld; an unrecognized event produces a gap. MCP servers are outside reader coverage, so an `mcp_tool` hook that can run is a gap. | [hooks setting], [Hook events], [Hook handler types], [HTTP hooks] |
| Project startup command advice | The report interprets standalone POSIX `true` and `pwd` in a project `SessionStart` command hook with no optional command fields and an absent, empty, `*` or `startup` matcher. It does not resolve shell aliases or inspect hook output. Windows without Git Bash defaults to PowerShell. | [Matcher table](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L297), [shell selection](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L468), [SessionStart output](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#sessionstart), [POSIX true](https://man7.org/linux/man-pages/man1/true.1p.html), [POSIX pwd](https://man7.org/linux/man-pages/man1/pwd.1p.html) |
| Hooks on `PreToolUse` and `PermissionRequest` | **Defined in:** any settings file. **Applies to:** synchronous `command` and `http` handlers on these events. **Can do:** a `PreToolUse` hook receives the tool name and input arguments. It can deny a matching call, replace its input or approve it without a prompt. Claude Code still evaluates its deny and ask rules. A `PermissionRequest` hook can grant a permission, replace the input, add rules or change the mode. | [PreToolUse input], [PreToolUse decisions], [PermissionRequest decisions] |
| Background command hooks | **Defined in:** a `command` handler's `async` or `asyncRewake` set to `true`, in any settings file. **Can do:** it runs in the background, and Claude Code doesn't wait for it, so its `decision`, `permissionDecision` and `continue` have no effect. It can't block, approve or rewrite the call it was triggered by. `asyncRewake` also runs in the background and wakes Claude on exit code 2. The finding is kept, without the decision capability. `async` applies only to `command` hooks. | [async field], [asyncRewake field], [Background hooks] |
| `if` on a hook | The reader reports a conditional hook on `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest` and `PermissionDenied`. On other recognized events it lists a hook with `if` as not running. For the additional documented event, see [the snapshot comparison](#what-changed). | [if field] |
| Exec form | With `args`, Claude Code spawns `command` directly with `args` as its arguments, so the Check names both. `args` must be a list of strings on a command hook; otherwise the handler is a gap. | [Command hook fields], [Exec form] |
| `prompt` and `agent` hooks | **Defined in:** any settings file. **Can do:** on `PreToolUse`, either can block the call or let normal processing continue. An agent hook can read, search and inspect files. On `PermissionRequest`, a prompt hook’s `ok: false` does not deny the request. Claude Code skips agent hooks on that event. They are listed by kind and event, with no finding. | [Prompt hook events], [Prompt hook decisions], [Agent hooks] |
| `allowedHttpHookUrls` | Limits the URLs HTTP hooks can send to; arrays merge across settings files. It is listed with its patterns withheld. When a file read sets it, an HTTP hook's finding says the match wasn't checked; discovery applies this across the user and project files, and a `--config` file only to itself. | [allowedHttpHookUrls setting], [Limit HTTP hooks] |
| Standalone Claude Code Cloud | In an Anthropic-hosted session outside Projects with one repository, the checkout supplies project hooks and permission rules. Project threads skip both, and multi-repository sessions skip repository hooks. `CLAUDE_CODE_REMOTE=true` identifies remote execution only. Cloud discovery reads the project settings file and describes this one-repository case conditionally. Cloud accepts only `acceptEdits`, `plan`, `default` and `auto` from `permissions.defaultMode`; the documented file-scope limits still apply. | [Hosted settings], [Hosted hooks], [Project threads], [Default mode] |
| Project hooks before trust | Claude Code uses hooks from a repository's settings in a `claude -p` run, and when you trusted a parent folder whose trust extends to this folder. A nested repository needs its own trust in an interactive session. | [What runs before trust] |
| `.mcp.json` | Local discovery reports that the file is present in the current folder and leaves it unread. In a folder you never trusted, `claude -p` connects its servers without asking, approved or not, unless `disabledMcpjsonServers` rejects them. A server with a `command` starts a program. A [live test of `.mcp.json`] on Claude Code 2.1.311 saw the connection without asking; it did not try the rejection. | [What runs before trust] |
| `disableAllHooks` | **Defined in:** any settings file. **Decided by:** the value left after precedence: the project's `.claude/settings.json` beats user settings, and `.claude/settings.local.json`, `--settings` and managed settings beat both. Discovery resolves it once across the user and project files and names the file that won. When the result is `true`, the hooks stay in the catalog with their source, have no active finding, and one gap names the unread higher-priority sources. When the winning value isn't a boolean, it is a gap and the hooks still count. The same value applies to the hooks in a turned-on plugin's cached hooks file. When it is `true`, those hooks are turned off in the same way, a `modules` key gets a gap that says `disableAllHooks` turns that code off, and one gap says it turns off plugin hooks but not a plugin's other parts. Outside managed settings, hooks and mods from plugins that managed settings force-enable or install keep running, and stay-safe doesn't read managed settings. Each `--config` file is resolved on its own. Reading `settings.local.json` is a separate alpha follow-up. | [disableAllHooks setting], [Disable hooks], [Local settings], [Hooks module], [disableAllHooks and mods], [What a mod switch leaves] |
| `enabledPlugins` | **Defined in:** any settings file. **Decided by:** for each plugin ID, the value from the highest-precedence file that mentions it: the project's `.claude/settings.json` beats user settings, and `.claude/settings.local.json`, `--settings`, `--add-dir` and managed settings are other sources. Discovery resolves the user and project files, keeps every copy in the catalog, and marks the lower one as overridden. A value that isn't `true` or `false` is a gap for that entry. One gap for each file that turns a plugin on says other settings can turn plugins on or off; in a `--config` or cloud run it also says stay-safe reads a plugin's hooks only during discovery and none of its other parts. During local discovery, one gap for each plugin that is on says stay-safe reads no more than that plugin's hooks. stay-safe shows a plugin ID only when it has exactly one `@`, uses only letters, digits, `.`, `_` and `-`, and is at most 100 characters. Otherwise it writes "a plugin whose name stay-safe withholds". A plugin hook finding's advice gives the `enabledPlugins` edit in the file that decides the plugin. It says that setting the plugin to `false` turns off the whole plugin, including its skills, commands and agents ([Plugin switch]), and that `.claude/settings.local.json`, managed settings and `--settings` can turn it back on, because each takes precedence over the user and project files ([Plugin precedence]). Each `--config` file is resolved on its own. | [Plugin precedence], [Plugin switch] |
| `plugins/installed_plugins.json` | When a plugin is on in a discovered file, stay-safe also opens `plugins/installed_plugins.json` in the Claude Code folder with the safe-open rules settings files use, to find each plugin's install folder. Each way that file can fail, and `CLAUDE_CODE_PLUGIN_CACHE_DIR`, gives one gap. For each plugin that is on, stay-safe uses a record only when exactly one applies to the folder it scans: a `user` record applies everywhere, and a `project` or `local` record applies when its `projectPath` is that folder's real path, compared as text without a trailing slash. No applicable record, more than one, or a record stay-safe can't place gives one gap for the plugin. stay-safe accepts the record's `installPath` only when it is a folder inside `plugins/cache` with no `..` or symbolic link on the way. It skips, with one gap, a plugin whose marketplace a settings file it reads adds from a `directory` or `file` source, because Claude Code can load such a plugin in place. It also skips, with one gap, a plugin whose marketplace source there isn't `github`, `git`, `url`, `npm` or `settings` in the documented shape. It also skips, with one gap, a plugin whose ID ends in `@synced`, `@inline` or `@skills-dir`, because none of these is a marketplace install. stay-safe doesn't yet detect a link-mode `command`-source plugin, whose cache entry links to files Claude Code loads in place. | [Plugin install record], [Plugin install fields], [Plugin cache folder], [Plugins loaded in place], [Plugin origins], [Marketplace sources] |
| `hooks/hooks.json` and `.claude-plugin/plugin.json` in a plugin | In an accepted folder stay-safe opens only `hooks/hooks.json`, which it reads with the settings hook reader, and `.claude-plugin/plugin.json`, to see whether the manifest declares more hooks. A manifest `hooks` value of exactly `./hooks/hooks.json` names the file stay-safe already read, so it gives no gap; any other value gives one. A symbolic link at either file or its folder gives one gap, and stay-safe reads nothing through it. | [Plugin hooks file], [Plugin manifest hooks], [Plugin manifest paths] |
| `apiKeyHelper` | Claude Code can use the command to obtain a credential for model requests and cache the result. During discovery, a project command overrides a user command. Both remain in the catalog with their commands withheld. Project helpers can run in `claude -p` or under inherited workspace trust. | [apiKeyHelper setting], [apiKeyHelper trust], [What runs before trust], [settings precedence] |
| `awsAuthRefresh`, `awsCredentialExport`, `gcpAuthRefresh`, `otelHeadersHelper` | For AWS, Claude Code runs `awsAuthRefresh` only if its credential check fails and `awsCredentialExport` at session start and on each credential reload. It runs `gcpAuthRefresh` when Google Cloud credentials expire or cannot be loaded, and `otelHeadersHelper` at startup and periodically for telemetry headers. Project helpers can run without a trust prompt in `claude -p` or when a parent folder's trust extends to this folder. Discovery marks a user command overridden when the project sets the same helper command. Explicit files are separate snapshots. Commands are withheld. Empty or non-text values are named gaps. | [AWS credential timing], [Local settings], [awsAuthRefresh setting], [awsCredentialExport setting], [gcpAuthRefresh setting], [otelHeadersHelper setting], [What runs before trust] |
| `processWrapper` | On macOS and Linux, Claude Code 2.1.210 or later can use `processWrapper` when it starts another Claude Code process, including a background session or a split-pane teammate. If you set `CLAUDE_CODE_PROCESS_WRAPPER`, Claude Code uses that launcher instead. Claude Code uses `processWrapper` only in user or managed settings. Project values are ignored. | [processWrapper setting], [Launcher coverage] |
| `sshHostCommands` | When you select a configured SSH connection to create a machine, Claude Desktop can run the connection’s `command` on your computer. Desktop connects to the host the command prints. Creating another machine for the same connection can run the command again. Claude Desktop reads `sshHostCommands` from your user settings or from a managed file or policy on your computer. Project values are ignored. Desktop requires a signed-in Claude account and version 3.6556.0 or later on macOS/Linux, or 4.16336.0 or later with OpenSSH on Windows. Stay-safe checks for duplicate IDs within the list and against `sshConfigs` in the same file. A malformed connection can affect whether other connections appear in Desktop’s environment selector. Desktop also checks command syntax and organization policy. | [sshHostCommands setting], [Desktop SSH limits] |
| `statusLine` | Claude Code can draw the status line by running a command after workspace trust. During discovery, the project command overrides the user command. When the files checked set `disableAllHooks` to `true`, discovery reports a gap. Project-local, command-line or managed settings can set it back to `false`. If it stays `true` through precedence outside managed settings, only a managed command can run. Explicit files are checked independently. | [statusLine setting], [Status line workspace trust], [Status line and file suggestion gates], [settings precedence] |
| `fileSuggestion` | Claude Code can suggest files when you type `@` by running a command after workspace trust. During discovery, the project command overrides the user command. When the files checked set `disableAllHooks` to `true`, discovery reports a gap. Project-local, command-line or managed settings can set it back to `false`. If it stays `true` through precedence outside managed settings, only a managed command can run. Explicit files are checked independently. | [fileSuggestion setting], [Status line and file suggestion gates], [settings precedence] |
| Other fields | The reader skips a fixed set of preferences, including model and appearance settings. Other unsupported settings produce inspection gaps. The reader withholds names outside its list of known fields. | [Settings index] |
| File format | Settings files are JSON. `NaN`, `Infinity` and `-Infinity`, which Python's JSON reader accepts, are invalid values. | [JSON settings] |

### Credentials in saved Bash approvals

stay-safe checks the words at the start of a saved Bash command for these forms. The values below are synthetic.

| Form | Example |
| --- | --- |
| Password attached to the MySQL short option | `mysql -papricot` |
| Password after the first colon in curl’s user option | `curl -u alice:apricot` |
| Bearer value in a curl header | `curl -H "Authorization: Bearer apricot"` |
| Leading uppercase shell assignment named `TOKEN` or `SECRET`, or ending in `_TOKEN` or `_SECRET` | `APP_TOKEN=apricot ./client` or `env _SECRET=apricot ./client` |

The check recognizes direct `mysql` and `curl` command names and simple quoted words. A final `:*` is removed before the check, as for the `permissions.allow` with `Bash` row above. It stops checking options at `--`. A bare MySQL `-p` prompts for a password. The same option on `ssh` selects a port. A value containing a variable reference, command substitution or wildcard is outside the literal check. Shell scripts, shell expansion and other credential forms remain unchecked. The warning describes text stored in the file, including when an ask or deny rule could take precedence.

[MySQL password option](https://github.com/mysql/mysql-server/blob/dc86e412f18b36ce271f791026714e8caa0ec919/client/include/multi_factor_passwordopt-longopts.h) · [curl user option](https://github.com/curl/curl/blob/7eb8c048470ed2cc14dca75be9c1cdae7ac8498b/docs/cmdline-opts/user.md) · [reported examples](https://github.com/anthropics/claude-code/issues/113150)

**Checking a project bypass request.** Before v2.1.257, Claude Code could take `bypassPermissions` from any settings file. On newer versions, check user settings, managed settings and any `--settings`, `--permission-mode` or `--dangerously-skip-permissions` flags used at startup. [Default mode]

**Sandbox approval by version.** With sandboxing enabled and `sandbox.autoAllowBashIfSandboxed` omitted, Claude Code automatically approved eligible sandboxed Bash commands before v2.1.324. From v2.1.324, it uses regular permission checks. [Sandbox Bash approval] · [Enable sandboxing alone]

## What changed

This comparison covers the Claude Code docs update from `161fdcb` to `cd01e4e`.

| Setting or event | What stay-safe reports today | What the new docs establish |
|---|---|---|
| `PreSkillShellCommand`, with or without `if` | It lists the hook and its `if` filter, notes that the event needs Claude Code v2.1.332 or later, and gives no undocumented-event gap. | From Claude Code v2.1.332, the event fires before a skill’s injected shell command. `PreToolUse` does not fire for that command. The new event’s matcher selects the shell tool and its `if` rule filters qualifying calls. Earlier versions run the injected command without calling this hook. [Event and version] · [if field] · [Reader fix #258](https://github.com/chalkbadger/stay-safe/issues/258) |
| Handler types for that event | It lists an unsupported handler with a note that Claude Code skips it, and reports no network access for an HTTP hook on `SessionStart`. For an enabled `prompt` or `agent` handler on this event it adds that Claude Code blocks each matching injected command. Under `disableAllHooks` it leaves that effect out. | `PreSkillShellCommand` supports `command`, `http` and `mcp_tool`. An enabled `prompt` or `agent` handler blocks each matching injected command because Claude Code cannot run that handler. Both snapshots list only `command` and `mcp_tool` as supported `SessionStart` hooks. The HTTP finding predates this update. [Event and version] · [Prompt hook events] · [Reader fix #262](https://github.com/chalkbadger/stay-safe/issues/262) |
| `SubagentStart` and `SubagentStop` for the built-in `web-fetch` agent | A command hook in user settings matched only to `web-fetch` gets a program finding on either event. | For this subagent Claude Code runs hooks on these events only from managed settings. [SubagentStart restriction] · [SubagentStop restriction] · [Reader fix #282](https://github.com/chalkbadger/stay-safe/issues/282) |
| A broken settings file in a `-p` run | A user file with a string-valued `cleanupPeriodDays` and a valid `PreToolUse` command hook gets a program finding with no gap. | The documented example shows this field error can cause the whole file to be skipped, including its hooks. An invalid permission-rule entry can be skipped individually. [Broken settings in a headless run] · [Reader fix #283](https://github.com/chalkbadger/stay-safe/issues/283) |

### Other changes affecting the interpretation of a report

- **Optional hook fields.** The new event uses the existing hook fields, listed for each hook type under [Common hook fields], [Command hook fields], [HTTP hooks], [MCP tool hook fields] and [Prompt and agent hook fields]. The reader reports a gap for a wrong-typed `matcher`, `timeout`, `async`, `asyncRewake` or `onFailure`, and for a `timeout` of 0 or less, naming the field and each hook position. The finding keeps the program or network risk, lists each hook in its own entry with a **Where to edit** line, and doesn't say a hook with an invalid field can approve tool calls. The pinned reference gives no range for `timeout` and doesn't say what Claude Code does with these values; the [settings guide](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L199) says Claude Code skips individual entries that fail and keeps the rest of the file. The gap's statement about Claude Code rests on [the 2.1.333 run below](#malformed-hook-fields-in-claude-code-21333), which covered command and HTTP hooks only; for MCP tool, prompt and agent hooks the reader says it can't tell whether Claude Code runs them. For `once`, `statusMessage`, `shell`, `headers`, `allowedEnvVars`, `input` and `model`, see [the 2.1.334 run below](#malformed-hook-fields-in-claude-code-21334). The reader doesn't check three things: the value of `continueOnBlock`, which only prompt hooks accept ([continueOnBlock field], [Agent hook fields]); a field on a hook type the reference doesn't give it to, other than `args`; and a field name the reference doesn't list. For the last two, see [the claim](../contracts/claims.md#hook_fields_follow_the_docs-when-i-add-an-unknown-field-or-one-meant-for-another-hook-type-i-see-the-same-hook-findings-and-inspection-gaps-except-for-args). [Command hook fields] · [Matcher by event] · [Reader fix #263](https://github.com/chalkbadger/stay-safe/issues/263) · [Field table #297](https://github.com/chalkbadger/stay-safe/issues/297)
- **Permission hooks.** In a `-p` run outside `dontAsk` with no permission-prompt tool or SDK callback, Claude Code denies a call that would prompt unless something approves it. The report already describes how a `PermissionRequest` hook can approve that call. [Headless permission requests] · [PermissionRequest decisions]
- **Permission rules and modes.** Claude Code combines rules across files and the command line. The report identifies competing rules in the files it reads and leaves matching unchecked. The new file-tool wildcard guidance applies to tools outside its Bash and WebFetch allow-rule checks. In an interactive terminal with bypass permissions available, Claude Code can edit a file or run a shell command during planning without prompting. It still prompts when an explicit ask rule matches or when it recognizes an `rm` or `rmdir` command as a critical-path removal. The report identifies the configured mode and leaves the session mode open. [Combined permission rules] · [File-tool allow rules] · [Planning with bypass available]
- **Desktop SSH.** Desktop can check host allowlists from both server and local managed policy. The finding describes the configured launcher and leaves the host policy unchecked. [Desktop SSH limits] · [Desktop host allowlists]
- **MCP skills.** The new `disableDirectMcpSkills` setting controls skills supplied by MCP servers. It falls under the existing inspection gap for fields outside reader coverage. [MCP skills setting]

### Malformed hook fields in Claude Code 2.1.333

Run on macOS with `claude -p "hi" --max-turns 1`, a temporary `CLAUDE_CONFIG_DIR`, no login, and the hook in the project's `.claude/settings.json`. A command hook on `SessionStart` touched a marker file; an HTTP hook on `UserPromptSubmit` posted to a local server. Both events fire before the login check.

| Hook and value | Claude Code 2.1.333 |
| --- | --- |
| command, `"timeout": -1` | Skipped: `Invalid command hook (timeout: Too small: expected number to be >0); entry ignored.` |
| command, `"timeout": 0` | Skipped |
| command, `"timeout": "abc"` | Skipped |
| command, `"timeout": true` | Skipped: `Invalid command hook (timeout: Invalid input: expected number, received boolean); entry ignored.` |
| command, `"async": "true"` | Skipped |
| command, `"asyncRewake": "yes"` | Skipped |
| command, `"onFailure": "stop"` | Skipped |
| HTTP, `"timeout": "abc"` | No request: `Invalid http hook (timeout: Invalid input: expected number, received string); entry ignored.` |
| HTTP, `"timeout": -1` | No request: `Invalid http hook (timeout: Too small: expected number to be >0); entry ignored.` |
| HTTP, `"onFailure": "stop"` | No request: `Invalid http hook (onFailure: Invalid option: expected one of "continue"\|"block"); entry ignored.` |
| command group, `"matcher": 5` beside a group without a matcher | Only the second group's hook ran: `Invalid hook matcher (matcher: Invalid input: expected string, received number); matcher ignored.` |
| command group, `"matcher": ["startup"]` | Skipped: `Invalid hook matcher (matcher: Invalid input: expected string, received array); matcher ignored.` |
| command, `"once": "yes"` | Skipped |
| command, `"shell": 5` | Skipped |
| command, `"statusMessage": 5` | Skipped |
| command, `"args": "x"` | Skipped |
| command, `"if": 5` | Skipped |
| command, `"timeout": 2.5` | Ran |
| command, `"onFailure": "block"` | Ran |
| command, unknown field `"asynk": true` | Ran |
| HTTP on `UserPromptSubmit`, `"async": "true"` | Sent its request |
| Controls: command `"async": true`, `"timeout": 5`, `"matcher": "startup"`; HTTP `"timeout": 5` | Ran, and the HTTP hook sent its request |

MCP tool, prompt and agent hooks, `PreToolUse` hooks and versions other than 2.1.333 were not run.

### Malformed hook fields in Claude Code 2.1.334

The [paired runs in #334](https://github.com/chalkbadger/stay-safe/issues/334) used `claude -p "hi" --max-turns 1`, a project `.claude/settings.json`, a temporary home and Claude configuration directory, and no other settings files. In each row Claude Code logged an invalid hook and ignored the entry. The corresponding valid control ran. For `shell`, the control changed only `"zsh"` to `"bash"`. The run record identifies the other controls as valid without giving their literal values.

| Handler | Invalid field and value | What Claude Code reported |
| --- | --- | --- |
| command | `"shell": "zsh"` | Expected `"bash"` or `"powershell"`. |
| command | `"once": "yes"` | Expected a boolean. |
| command | `"statusMessage": 5` | Expected a string. |
| http | `"headers": "X-Synthetic: v"` | Expected an object. No request was sent. |
| http | `"allowedEnvVars": "SYNTHETIC_VAR"` | Expected an array. No request was sent. |
| mcp_tool | `"input": "x"` | Expected an object. |
| prompt | `"model": 5` | Expected a string. |

The [pinned field tables](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L419-L608) list `once` and `statusMessage` for all five handler types and `model` for prompt and agent handlers. A valid boolean `once` has a one-shot effect only in skill frontmatter. HTTP headers map names to text values. The variable allowlist contains names written as text. MCP tool input is an object whose arguments may themselves contain structured values. The run record covers only the field and handler pairs listed above.

### Command hook failures before a tool call

For ordinary tool calls outside Code Mode, a synchronous `PreToolUse` command hook can stop the pending call when the program cannot start, fails, or times out. From v2.1.295, `onFailure: "block"` requests this behavior. With `"continue"`, the usual permission checks still apply. When the field is omitted Claude Code normally continues, but a failing shell-form hook on Windows without Git Bash can block. This describes the [documented failure behavior and Windows exception](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L940-L1000). The scanner does not launch the hook or determine the installed version.

### `PreToolUse` HTTP hook failures before a tool call

For ordinary tool calls outside Code Mode, a synchronous `PreToolUse` HTTP hook [fails](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L981-L990) when its connection fails, its response status isn't 2xx, its 2xx body can't be used, or it times out. From v2.1.295, `onFailure: "block"` blocks the pending call on any of these. With `"continue"` or the field omitted, [each is a non-blocking error](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1075-L1086) and the call goes on to the usual permission checks. The Windows exception above applies only to shell-form command hooks. The run below observed the timeout case. The scanner does not contact the address or determine the installed version.

### `PreToolUse` HTTP hook timeouts in Claude Code 2.1.336

For [#415](https://github.com/chalkbadger/stay-safe/issues/415), each run used `claude -p "Run exactly this one shell command with the Bash tool and nothing else: touch marker.txt" --model haiku --max-turns 3` in a new folder. The project `.claude/settings.json` had one `PreToolUse` HTTP hook with matcher `Bash`, `"timeout": 2` and the `onFailure` value below. It posted to a local server that answered `{}` after the delay shown. Where the table says so, `--allowedTools "Bash(touch:*)"` approved the command; otherwise no allow rule applied. Runs used `--output-format stream-json --verbose` to record each tool call and its result, and the server logged each hook request body. The marker file shows whether the tool call ran.

| `onFailure` | Server delay | Allow rule | Result |
| --- | --- | --- | --- |
| `"block"` | 10 s | yes | Each Bash call returned `PreToolUse:Bash hook error: [<url>]: timed out; blocking because onFailure is "block"`. Claude retried once and was blocked again. No marker. |
| `"continue"` | 10 s | yes | The command ran. Marker created. |
| `"continue"` | 10 s | no | The call went on to the permission check, which returned `touch in '<path>' needs approval` and listed the call under `permission_denials`. No marker. |
| `"block"` | 0 s | yes | The command ran (control). |
| `"continue"` | 0 s | yes | The command ran (control). |

The [pinned hooks reference](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L906-L910) says a timed-out `PreToolUse` hook doesn't block the call and leaves it to the normal permission flow, unless the [hook's failure blocks the action](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L940-L1000) with `"onFailure": "block"`, which needs v2.1.295 or later. stay-safe doesn't contact the address or report that a timeout occurred. This run covered timeouts only; for other failures and an omitted `onFailure`, see [HTTP hook failures before a tool call](#pretooluse-http-hook-failures-before-a-tool-call). Command and MCP tool hooks were not part of this run.

[Settings locations]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L21-L65
[account and credential files]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L556
[settings precedence]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L225-L245
[permission modes]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L1145-L1169
[Modes]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L70-L84
[starting mode]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permission-modes.md#L63-L87
[Default mode]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L1145-L1169
[mode exceptions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permission-modes.md#L32-L46
[Allow rule list]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L945-L953
[Rule form]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L92-L104
[MCP tool names]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L595-L607
[Tool-wide rules]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L95-L105
[Bash patterns]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L165-L193
[Colon wildcard]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L208-L210
[sandbox and permissions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L673-L705
[WebFetch rules]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L552-L575
[sandbox network isolation]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#network-isolation
[Rule order]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L52-L60
[sandbox exceptions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L772-L783
[Sandbox default]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L21-L27
[Plugin precedence]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/loading.md#L157-L168
[Plugin switch]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/overview.md#L47-L58
[Plugin install record]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/loading.md#L31-L33
[Plugin install fields]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/cli-reference.md#L324-L339
[Plugins loaded in place]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/loading.md#L243-L250
[Plugin origins]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/loading.md#L46-L59
[Marketplace sources]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/marketplace-reference.md#L384-L395
[Plugin hooks file]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/manifest-reference.md#L255-L266
[Plugin manifest hooks]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/components.md#L348
[Plugin manifest paths]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/manifest-reference.md#L390-L392
[Plugin cache folder]: https://github.com/pleaseai/claude-code-docs/blob/161fdcbca8a503b16dbdc4e326dba95c8a5325dd/docs/plugins/loading.md#L227-L231
[Enable sandboxing alone]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L1101-L1111
[Sandbox Bash approval]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L1360-L1372
[Settings index]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#settings-index
[JSON settings]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L132
[Project file location]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L94
[hooks setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3723-L3728
[live test of `.mcp.json`]: https://github.com/chalkbadger/stay-safe/issues/501#issuecomment-7503862771
[What runs before trust]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L832-L852
[disableAllHooks setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3645-L3666
[Disable hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L733-L739
[Hooks module]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/plugins/mods/reference.md#L22
[disableAllHooks and mods]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3667-L3670
[What a mod switch leaves]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/plugins/mods/overview.md#L110
[Hook handler types]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L401-L409
[HTTP hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L503-L514
[Limit HTTP hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L269-L274
[PreToolUse input]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1882-L1888
[PreToolUse decisions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L2085-L2093
[PermissionRequest decisions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L2282-L2296
[Hook events]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L31-L66
[if field]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L426
[Common hook fields]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L419-L429
[MCP tool hook fields]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L543-L552
[Prompt and agent hook fields]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L601-L608
[continueOnBlock field]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4160
[Agent hook fields]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4237
[Command hook fields]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L449-L460
[Matcher by event]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L292-L341
[Exec form]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L462-L468
[Background hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4261-L4267
[Prompt hook events]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4076-L4119
[Prompt hook decisions]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4162-L4192
[Agent hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4216-L4233
[allowedHttpHookUrls setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3595-L3601
[async field]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L457
[asyncRewake field]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L458
[Local settings]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L80-L94
[apiKeyHelper setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5254-L5277
[apiKeyHelper trust]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5277
[awsAuthRefresh setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5279-L5286
[awsCredentialExport setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5297-L5302
[gcpAuthRefresh setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5413-L5420
[otelHeadersHelper setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5431-L5436
[AWS credential timing]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/amazon-bedrock.md#L153-L157
[Launcher coverage]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/corporate-launcher.md#what-the-launcher-covers
[processWrapper setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L4741-L4756
[Desktop SSH limits]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/desktop.md#create-an-ssh-connection-from-a-command
[sshHostCommands setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L5180-L5188
[statusLine setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3163-L3168
[Status line and file suggestion gates]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3678-L3684
[Status line workspace trust]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/statusline.md#L1161-L1165
[fileSuggestion setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L2836-L2841
[Event and version]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1659-L1670
[SubagentStart restriction]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L2737-L2745
[SubagentStop restriction]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L2779-L2786
[Broken settings in a headless run]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L206-L220
[Headless permission requests]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L2238-L2243
[Combined permission rules]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L793-L799
[File-tool allow rules]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permissions.md#L109-L117
[Planning with bypass available]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/permission-modes.md#L682-L689
[Desktop host allowlists]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/desktop.md#which-ssh-host-allowlists-apply
[MCP skills setting]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#disabledirectmcpskills

[Hosted settings]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/cloud-environments.md#what-carries-over-from-your-setup
[Hosted hooks]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/cloud-environments.md#limitations-in-cloud-sessions
[Project threads]: https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/claude-projects.md#what-threads-pick-up-from-your-repositories
