# Using stay-safe

Start in the project where you use your agent. The [README](../README.md#run-it-yourself) gives the Python command and a [prompt for either agent](../README.md#ask-codex-or-claude-code).

## Choose what to scan

From the project where you use your agent, run the quickstart with no flags to check the agents stay-safe finds. Codex discovery looks in its user folder. Claude Code discovery looks for `settings.json` under `$CLAUDE_CONFIG_DIR` or `~/.claude`, and for `.claude/settings.json` in the current directory. A project settings file alone is enough for a Claude Code report.

Append `--agent codex` or `--agent claude` to choose one agent. Append `--agent codex --agent claude` to request both. A requested agent with an unavailable settings folder gets an inspection gap alongside the other agent’s report. With neither agent detected and no flags, stay-safe assesses Codex defaults. A nonempty, decodable `CODEX_HOME` or a nonempty `CLAUDE_CONFIG_DIR` selects that folder even when it cannot be inspected.

To check inline headers before sharing a Codex settings file, add `--check-header-credentials` to the same command.

To scan a particular Claude file, append `--agent claude --config /path/to/settings.json`. Bare `--config` selects Codex. Each selected file is an independent snapshot. Only Codex accepts `--rules`. Both file options skip `.claude.json` and `.credentials.json` and report a gap.

Claude Code command hooks appear as programs and HTTP hooks as network access. Commands and addresses are withheld. Account data, managed settings and plugin contents are outside discovery. The 0.3.1 release skips `.claude/settings.local.json`. Starting with the [project-local discovery change](https://github.com/chalkbadger/stay-safe/commit/a807b2b60223c22d1aae6852f32663b1d0c830bb), a project containing that file gets a Claude Code report naming it as unchecked and exit status 2. Local discovery on macOS and Linux also checks for an unread local file at the repository root, or at the main checkout for a linked worktree. An older copy can still exist in the starting folder. [Claude Code’s local settings locations](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L83-L95). See the [Claude Code meanings table](../harnesses/claude-code.md) for supported settings and sources.

For each local settings file it finds in a supported Git checkout, stay-safe reports whether Git already tracks it or an ordinary `git add .` from the repository root would pick it up. A tracked file stays tracked after you ignore it. For untracked files, the check considers global, repository and per-folder [Git ignore rules](https://git-scm.com/docs/gitignore). The result describes this checkout today. It cannot tell whether anyone received a copy.

stay-safe reads Git metadata without running Git, opening local settings or printing ignore rules. It supports ordinary indexes and common ignore patterns, including negation and ignored parent folders. If a setup needs other Git configuration, a split or sparse index, or rules it cannot interpret, the report gives a read-only Git command for that copy. The contents remain unchecked in every case.

With `--format json`, a single report is an object with a `harness` field. For two agents the outer object contains a `reports` array, with Codex first and Claude Code second.

## Check which credential names a command receives

From this checkout, run `python3 -m stay_safe --check-env` in an interactive terminal. With an installed version that supports the check, run `stay-safe --check-env`. Use the same launcher that produced the warning, with only `--check-env`. A run in a separate terminal describes the command in that terminal.

To check a command inside Codex, ask it:

> Run the same stay-safe launcher with only `--check-env` in an interactive terminal in this Codex session. Show me the recipient notice and wait for my reply. Only type “Show matching names” if I choose it here. If you cannot pause for my reply, stop.

Anyone who can read that terminal can see a reveal. In Codex, the names enter the conversation when you choose **Show matching names**. Press Enter to finish with the names withheld. The ordinary report, including saved HTML and exports, never starts this check.

| Service | Exact names checked |
| --- | --- |
| [GitHub CLI](https://cli.github.com/manual/gh_help_environment) | `GH_TOKEN`, `GITHUB_TOKEN` |
| [OpenAI API](https://developers.openai.com/api/docs/quickstart) | `OPENAI_API_KEY` |
| [Anthropic API](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python) | `ANTHROPIC_API_KEY` |

An empty variable still counts as present. A match tells you which variable to remove from the environment you use to start Codex. The check reads only names. Credentials stored under other names go undetected.

To see which of the names above your command receives, rerun stay-safe with only `--check-env` in the same Codex session or local terminal. When the prompt tells you who will see the result, choose **Show matching names**.

If you also need to inspect names outside that list, run the following Unix command in your own terminal. It prints every variable name that command receives. The names can identify private projects.

```sh
awk 'BEGIN { for (name in ENVIRON) print name }'
```

## Claude Code Cloud

1. In Claude Desktop, start a new Code session outside Projects and choose an Anthropic-hosted environment under **Cloud**. You can also start at [claude.ai/code](https://claude.ai/code).
2. Connect just the repository you want to check, choose its branch, and paste this message:

```text
Use these stay-safe instructions to check my repository’s Claude Code settings.
Show me the report. If you can’t open the instructions, stop and tell me.
https://github.com/chalkbadger/stay-safe/blob/e76a306f0040d2b74249f52479167827d2c976e8/docs/claude-cloud-prompt.txt
```

Claude uses a preview of stay-safe to read the settings. If you change a setting, paste the same message again to see what changed.

## Python setup

This checkout and the Git and ZIP preview below run on Python 3.9 or newer. The published 0.3.1 release needs Python 3.11 or newer. In a terminal, check the Python you will use:

```sh
python3 --version
```

If it reports 3.9 or newer, continue with the Git or ZIP instructions below. If the command
is missing or the version is older, use a supported Python already installed, or
install one yourself:

- **macOS:** follow [Python's official macOS installation guide](https://docs.python.org/3/using/mac.html).
  Choose a currently supported release from [python.org](https://www.python.org/downloads/macos/).
- **Linux:** follow [Python's official Unix guidance](https://docs.python.org/3/using/unix.html#getting-and-installing-the-latest-version-of-python)
  and your distribution's instructions for installing a supported Python alongside
  its system Python.

Keep the operating system's Python. After installation, open a new terminal and
verify the command for the version you installed. For example, if you installed
Python 3.15:

```sh
python3.15 --version
```

Replace `python3.15` with your installed version's command, or its
quoted absolute executable path. Use that same interpreter wherever these
instructions say `python3`. Installing a newer version does not necessarily change
what `python3` launches. No pip install or uv is needed for the clone/ZIP flow.

The older-Python error may suggest an recognized command on your PATH. If another
supported version is installed, verify and use its command as above. Releases
before this guidance may say to install Python and run `python3.11`; use the version
you actually installed instead.

## Other ways to run

Keep your terminal in the project you want to scan. Append `--agent codex` or `--agent claude` to select one agent. From the official stay-safe checkout, use `python3 -I -B ./stay_safe` directly. If you have uv installed, you can run the published release from any project:

```sh
uvx --python 3.11 stay-safe@0.3.1
```

### Source preview

These Git and ZIP commands use a pinned revision with Python 3.9 support.

#### With Git

```sh
scanner_dir=$(mktemp -d) &&
  git -C "$scanner_dir" init --quiet &&
  git -C "$scanner_dir" fetch --quiet --depth=1 https://github.com/chalkbadger/stay-safe.git 27a67af786dbe2875514f5d6fb2ae09054fad78a &&
  git -C "$scanner_dir" checkout --quiet --detach FETCH_HEAD &&
  python3 -I -B "$scanner_dir/stay_safe"
```

#### Without Git

[Download the preview ZIP](https://github.com/chalkbadger/stay-safe/archive/27a67af786dbe2875514f5d6fb2ae09054fad78a.zip) and extract it in your Downloads folder. From your project, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-27a67af786dbe2875514f5d6fb2ae09054fad78a/stay_safe"
```

If you extracted the ZIP elsewhere, use the absolute path to its `stay_safe` folder.

### Tagged release

The 0.3.1 release requires Python 3.11 or newer.

#### With Git

```sh
scanner_dir=$(mktemp -d) &&
  git clone --quiet --branch v0.3.1 https://github.com/chalkbadger/stay-safe.git "$scanner_dir/stay-safe" &&
  python3 -I -B "$scanner_dir/stay-safe/stay_safe"
```

#### Without Git

[Download the v0.3.1 ZIP](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.1.zip) and extract it in your Downloads folder. From your project, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-0.3.1/stay_safe"
```

If you extracted the ZIP elsewhere, use the absolute path to its `stay_safe` folder.

## Options

Python 3.9 and 3.10 use the bundled Tomli parser. No separate installation is needed. From this checkout:

```sh
python3 -m stay_safe
python3 -m stay_safe --config /path/to/config.toml
python3 -m stay_safe --config /path/to/user.toml --config /path/to/project.toml
python3 -m stay_safe --config /path/to/config.toml --format json
python3 -m stay_safe --rules /path/to/default.rules
python3 -m stay_safe --config /path/to/config.toml --rules /path/to/default.rules
python3 -m stay_safe --save
```

Explicit `--config` and `--rules` options inspect only the selected files as
independent snapshots. Select at most one rules file. The report goes to standard
output and nothing is written. Redirect it to a new file to share it; never redirect onto an input file.

To check whether a Codex settings file explicitly grants sandboxed commands write access to a
project’s `.codex` directory, name the project you use with Codex:

```sh
python3 -m stay_safe --workspace /path/to/project --config /path/to/config.toml
```

You can also use `--workspace DIR` with the usual Codex settings discovery. The option supplies a
directory for comparison. It does not select any additional configuration files. Use a direct
path to the project. stay-safe compares each file's absolute and home-relative roots after applying
Codex's path normalization. A home-relative root needs an absolute `HOME`. If it is missing or
relative, the report names those unchecked entries and still reports any independent direct grant.
Other relative roots, unresolved aliases and the wider effects of the
folders remain under “Not checked.”
See the [Codex meanings](../harnesses/codex.md) for the configured boundary.

## How files are found

For a Codex report with no file arguments, the reader opens `config.toml` and `rules/default.rules`
under `$CODEX_HOME`. If the variable is unset or empty, the reader falls back to `~/.codex`.
It uses the same fallback for invalid UTF-8 on Unix or an unpaired UTF-16 surrogate on Windows, as
Codex does. Other `.rules` files in that `rules/` directory are not read; their
presence, or a `rules/` directory that cannot be listed, is an [inspection gap](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified).
So are a `hooks.json` file, plugins in `plugins/cache`, user skills and an
`environments.toml` file, which are not read, an `environments.toml` that is not a
file, and a failure to check the last three. The default scan looks for visible user
skills under `$CODEX_HOME/skills` and `~/.agents/skills`. It skips hidden folders, including the bundled
`.system` folder. A
`CODEX_HOME` that is missing or not a directory, or a home directory that cannot
be determined, is an inspection gap and no defaults are assessed.

When automatic discovery finds no default configuration file, the report identifies
its absence and assesses documented defaults (shell environment, the ChatGPT Apps connection). Approval and sandbox
settings remain unknown, so this assessment still exits `2`. See the
[inspection contract](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified) for the behavior and checks.

## Export findings as SARIF

```sh
python3 -m stay_safe --format sarif > stay-safe.sarif
```

Open the file in a SARIF 2.1.0 viewer. Each agent has a run containing findings
as results and inspection gaps as warnings in its invocation. A logical location
identifies the setting. Review visible configuration names before sharing.
A complete inspection with no findings produces no results or warnings and exits 0.
An incomplete inspection still writes the document and exits 2. For example, if
your selected rules file is missing, its run contains a warning about the file.

### Show a setting in GitHub Code Scanning

Run from the checkout of the commit you will upload. Select a committed config
and request repository locations. This repository's synthetic sample defines
`approval_policy` on line 2.

```sh
python3 -m stay_safe --config tests/runs_without_a_coding_agent/sample.toml \
  --format sarif --sarif-repo-locations > stay-safe.sarif
```

The exporter checks the selected path in `HEAD` and the Git index, then checks
the bytes it inspected against the Git blob at that path. A newly staged file,
a staged edit, or an unstaged edit keeps its findings and logical IDs. Commit the
file in the checkout to get verified lines. Unrelated staged changes do not
affect an otherwise matching file.

Pass the SARIF to GitHub's [`upload-sarif` action](https://github.com/github/codeql-action/tree/v4/upload-sarif)
using `contents: read` and `security-events: write`. Use the same workflow and
file path on repeat uploads. Review the relative filenames before sharing.

Automatic discovery, `--rules`, untracked files, symlink paths and paths outside
the checkout keep their logical IDs. A relative path can use `..` within the
checkout. Sparse checkouts can supply locations for individual regular files
present in the index. Directories represented only by a tree entry, split
indexes, indexes with an omitted checksum (`index.skipHash`, also enabled by
`feature.manyFiles`), and explicit
`GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR` or `GIT_INDEX_FILE` overrides
keep their paths private.

stay-safe reads local Git metadata directly, including loose objects and packs
with version 2 indexes. If it cannot verify the commit or a required tree, the
affected findings keep their logical IDs. This can happen on an unborn branch
or when a required object exists only in a remote or alternate object store.

Each opt-in run with missing locations includes a SARIF invocation warning.
`partial-repository-locations` gives the missing count when some findings have
verified lines. `no-repository-locations` covers a run where all are missing.
Both list the affected rule IDs and logical entry IDs in
`properties.unlocatedFindings`. A fully located run or a run with no findings
has no location warning. The diagnostic exit status still reflects inspection gaps.
The default SARIF export keeps input paths private.

## Save the report as a page: `--save`

`--save` also writes the report as a self-contained page, `stay-safe-report.html`, in
the current directory for an installed package, or the stay-safe folder for a clone
or ZIP, replacing the one from the previous run. It prints the same report,
then one last line with a command that opens the page: `open '<path>'` on macOS,
`xdg-open '<path>'` elsewhere, with the path quoted for the shell. Paste that command to
read the formatted report in your browser; stay-safe doesn't run it. Attach the file to
share it; the last line names the saved location, so leave it out when you share the
printed report. The page has the same content as the Markdown
report, and no scripts or network requests: it uses only document structure, text and link
elements ([HTML element index](https://html.spec.whatwg.org/multipage/indices.html#elements-3)), and its headings
carry the [anchors GitHub gives them](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#section-links), so the report's own links work on the page. It is the only file stay-safe's code writes,
and only with `--save`; without `-B`, Python itself may write bytecode to its cache. If the page can't be written, for example in a read-only sandbox,
stay-safe says so in one line and prints the report. `--save` can't be combined
with `--format json` or `--format sarif`.

## Symlinks

A symlinked configuration or rules file is refused and reported as an inspection gap. stay-safe opens each file
with `O_NOFOLLOW`, which [fails when the last part of the path is a link](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html).

## Platforms

stay-safe runs only on Unix. CI runs the test suite on Linux and macOS with
Python 3.9, 3.10, 3.11, and the latest stable 3.x; Windows is untested.

## Exit status

Exit status `0` means the supported fields in the selected files were inspected;
it is not a safety score. Status `2` means the report names inspection gaps (listed under Not checked), or the arguments were invalid and no report was produced.
See [the inspection-limits contract](../contracts/claims.md#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking)
for what accompanies a report with gaps.

## Local scan recovery

Use this route only if the chat can read the public repository and save files to a local temporary folder. No private repository or settings file needs to go through GitHub.

1. Read the Git tree of `chalkbadger/stay-safe` at the exact commit in the ZIP URL from the copied request. Copy the tracked files under `stay_safe/`, plus `harnesses/codex.md`, `harnesses/claude-code.md`, and `incidents.md`, into a new temporary folder outside the project. Preserve their paths and bytes.
2. Check each file against its blob ID in that tree before executing any code. Git hashes the bytes of `blob `, the decimal file size, a NUL byte, and the file content with SHA-1. Then replace the literal `$Format:%H$` line in `stay_safe/release.txt` with that full commit ID, as Git does when creating the ZIP. Keep the final newline.
3. From the original working directory, run the Python command in the [local chat request](../README.md#ask-codex-or-claude-code) with the path to the temporary copy and the selected agent flag. If any file is unavailable or fails verification, discard the temporary copy.

If you have no GitHub connection, [download the pinned ZIP](#without-git) in your browser. If chat can’t read Downloads, attach the ZIP or give the agent a local path it can read.

## If the agent cannot download

[Download the v0.3.1 ZIP](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.1.zip) on the computer where you use the agent. The ZIP supplies the scanner. The session also needs access to the project and home settings you want to inspect.

For Python 3.9 or 3.10, use the [source preview](#source-preview) instead.

In your local project session, replace `ARCHIVE_PATH` with the ZIP’s full path and paste this prompt:

```text
First identify where your tools run and confirm you can see my intended project,
environment, and the ZIP at "ARCHIVE_PATH". If any is unavailable, stop and explain.
Extract the ZIP into a new temporary folder outside my project. From my project's
working directory, run python3 -I -B "/absolute/path/to/extracted/stay_safe",
substituting the actual path to the stay_safe package folder. Use Python 3.11 or
newer. If Python is missing or too old, point me to https://github.com/chalkbadger/stay-safe/blob/main/docs/usage.md#python-setup
and let me install it. Show the report exactly as printed and its exit status,
then your notes under "Agent's own report". Don't open auth files, run configured
commands, or change files outside the temporary folder.
```

The report marks its commit “(release archive)”. See [release provenance](report.md#the-commit-and-release-archives).
