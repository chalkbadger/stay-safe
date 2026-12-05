# Dry run results, December 7, 2026

Internal. Not published. Three owners were contacted about their hooks; see [owner-issues.md](owner-issues.md). Rules are in [README.md](README.md). Each result applies only to the commit shown.

| Repository | Readable | No downloads, or pinned | Sends nothing out | Stays in the project |
|---|---|---|---|---|
| fleetdm/fleet | Pass | Pass | Pass | Pass |
| genex-games/genex-desktop | Pass | Pass | Pass | Pass |
| happier-dev/happier | Pass | Pass | Pass | Pass |
| adaline/gateway | Pass | Pass | Pass | Pass |
| actionhero/keryx | Pass | Pass | Pass | Pass |
| NVIDIA-NeMo/RL | Pass | Pass | Pass | Pass |
| NVIDIA-NeMo/Automodel | Pass | Pass | Pass | Pass |
| alpic-ai/skybridge | Pass | Fail | Fail | Can't tell |
| Cloud-CV/EvalAI | Pass | Fail | Can't tell | Fail |
| PrismorSec/prismor | Pass | Can't tell | Can't tell | Fail |

## fleetdm/fleet

Commit [`b80f7f138c`](https://github.com/fleetdm/fleet/blob/b80f7f138c5df1db28be99190b7bb59ad1507558/.claude/settings.json)

- **At startup:** Nothing.
- **What the hooks do:** Four scripts: a guard for dangerous commands, two formatters and a linter. Formatters deliberately avoid downloading. The linter step builds a tool from an exact version of golangci-lint and NilAway, plus two checks from the repository.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** Read: 4 hook scripts, the make target, the version script and both lint plugins' source (imports and file or network calls checked). The guard matches `rm -rf` but not `rm -fr`.

## genex-games/genex-desktop

Commit [`3d23f21304`](https://github.com/genex-games/genex-desktop/blob/3d23f2130447091fedd1acaeb648c18a1ed424ca/.claude/settings.json)

- **At startup:** Nothing.
- **What the hooks do:** After an edit, checks that browser code doesn't import desktop code. Reads source files only.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** Read: check-node.mjs, check-boundaries.ts, studio-dev/files.mjs.

## happier-dev/happier

Commit [`8ac55b5b5c`](https://github.com/happier-dev/happier/blob/8ac55b5b5cb4b8d1d260cd5d249208317f0c0ebd/.claude/settings.json)

- **At startup:** Nothing.
- **What the hooks do:** A guard meant to block destructive git commands.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** **The guard appears never to block.** It reads `tool` and `args.command`, but Claude Code sends `tool_name` and `tool_input.command`, so it exits 0 at the first check. It also uses exit code 1, which by default doesn't block. Based on reading; not run.

## adaline/gateway

Commit [`ce1b5afb1b`](https://github.com/adaline/gateway/blob/ce1b5afb1b496d64e9af82f01260227281138b18/.claude/settings.json)

- **At startup:** Nothing.
- **What the hooks do:** Formats edited files with Prettier, shows a desktop notification, and has a guard for `.env` and lockfiles.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** **The guard appears never to block.** The command has the shape `match && (exit 2) || exit 0`, which always ends in 0. The same shape in a stand-in command returned 0. Prettier is fixed at 3.3.3 in the lockfile, but `npx prettier` may download another version if dependencies aren't installed.

## actionhero/keryx

Commit [`2d2155b5e1`](https://github.com/actionhero/keryx/blob/2d2155b5e14411d5ca596503a9e31012716f72e6/.claude/settings.json)

- **At startup:** Nothing.
- **What the hooks do:** When a task completes, runs `bunx biome check --write .`.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** The lockfile fixes @biomejs/biome 2.6.9. **If dependencies aren't installed, `bunx biome` can fetch `biome`, an unrelated npm package** that manages environment variables.

## NVIDIA-NeMo/RL

Commit [`3164bea9a9`](https://github.com/NVIDIA-NeMo/RL/blob/3164bea9a95cb1f207413e3664273ae22f086219/.claude/settings.json)

- **At startup:** On every prompt, adds text telling Claude to invoke a relevant skill before answering.
- **What the hooks do:** One inline `printf`. No script.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** It changes how Claude behaves, which no badge covers.

## NVIDIA-NeMo/Automodel

Commit [`792072921b`](https://github.com/NVIDIA-NeMo/Automodel/blob/792072921be21513a581774df8695ea2cfe9171c/.claude/settings.json)

- **At startup:** At session start, adds text telling Claude to check the project's skills first.
- **What the hooks do:** One inline `printf`. No script.
- **Readable:** Pass
- **No downloads, or pinned:** Pass
- **Sends nothing out:** Pass
- **Stays in the project:** Pass
- **Notes:** Same as above, milder wording.

## alpic-ai/skybridge

Commit [`da8d88d2c4`](https://github.com/alpic-ai/skybridge/blob/da8d88d2c43a268a2132fdc9cf9d77509c174ad6/.claude/settings.json)

- **At startup:** In cloud sessions only, installs agent skills from another repository.
- **What the hooks do:** `npx --yes skills add obra/superpowers`, with no version for the installer or the skills.
- **Readable:** Pass
- **No downloads, or pinned:** Fail
- **Sends nothing out:** Fail
- **Stays in the project:** Can't tell
- **Notes:** The installer's README says it collects anonymous usage data by default. The installer's code was not read. On a contributor's own computer this hook does nothing.

## Cloud-CV/EvalAI

Commit [`5f709f48e7`](https://github.com/Cloud-CV/EvalAI/blob/5f709f48e7f3b39e0bfa570c1f6caf0c6dc0b335/.claude/settings.json)

- **At startup:** In cloud sessions only, installs and starts Docker, then builds and starts the development stack.
- **What the hooks do:** Uses `sudo` and apt, edits `/etc/docker/daemon.json`, and leaves Docker and the containers running. Some images and packages have no fixed version.
- **Readable:** Pass
- **No downloads, or pinned:** Fail
- **Sends nothing out:** Can't tell
- **Stays in the project:** Fail
- **Notes:** The application started in the containers was not read. On a contributor's own computer this hook does nothing.

## PrismorSec/prismor

Commit [`2a782e9295`](https://github.com/PrismorSec/prismor/blob/2a782e929597b66cd3a665d3f269b6b07e3e90e0/.claude/settings.json)

- **At startup:** On every session start, prompt and most tool calls, runs the project's own security product from the working tree. Setting `PRISMOR_DOGFOOD=0` turns it off.
- **What the hooks do:** Screens agent activity. Keeps state in `~/.prismor` and, on macOS and Linux, starts a background process meant to exit after 30 idle minutes.
- **Readable:** Pass
- **No downloads, or pinned:** Can't tell
- **Sends nothing out:** Can't tell
- **Stays in the project:** Fail
- **Notes:** The package has about 114,000 lines of Python, so only the launcher, the background server and selected network code were read. The telemetry code seen checks whether the device is enrolled with a control plane.
