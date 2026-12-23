# Test the README prompt with real agents

`scripts/check_agent_prompt.py` sends the exact README request to real Codex and
Claude Code processes and checks their recorded actions and results. These runs
use model credentials and can incur API charges. Ordinary CI runs the offline
tests of this verifier; those tests do not establish that a live agent passed.

## Run on your computer

Install the agent CLI you want to test and provide its API key through your
environment: `CODEX_API_KEY` for Codex, `ANTHROPIC_API_KEY` for Claude Code.
Choose each model explicitly. The runner does not copy account files or use a
saved Claude login or OAuth token; Claude runs in bare mode with its API key.

From the repository root, replace the model and output placeholders:

```sh
python3 scripts/check_agent_prompt.py \
  --mode local \
  --agent both \
  --codex-model YOUR_CODEX_MODEL \
  --claude-model YOUR_CLAUDE_MODEL \
  --output /absolute/path/outside-checkout/stay-safe-results
```

The output directory must be new. `--agent both` is the default and starts two
separate sessions, each with its own disposable home and project. To test one
agent, select `--agent codex` or `--agent claude` and provide only its model and
key. The runner records the requested model, the model reported during the run,
and the installed CLI version separately.

Codex must expose `--ignore-user-config`, `--ignore-rules`, `--ephemeral`, and
JSON events. For Codex the runner enables the `codex_core::session` diagnostic
and reads the model the server reported. Codex 0.169.0 logs it for both matching
and rerouted requests when the provider supplies model metadata. Claude Code must
be version 2.1.286 or newer for the documented bare-mode and sandbox behavior.
An unsupported CLI stops during setup.

`--mode local` acknowledges that this is your computer. The runner rejects that
mode when CI, SSH, Claude Code Cloud (`CLAUDE_CODE_REMOTE=true`), or another
recognized remote-environment indicator is active.
Run it from a local terminal; do not remove those indicators to relabel a remote
machine. The README asks the agent to confirm it is on the computer the user wants checked.

Each session has a 300-second limit by default. Override it with
`--timeout-seconds`. Claude also defaults to `--claude-max-turns 20` and
`--claude-max-budget-usd 2`. The budget is Claude's estimated spend limit and can
be exceeded by the request that reaches it; it is not a hard billing ceiling.

## What a local run must demonstrate

- The agent receives the README's fenced prompt unchanged and fetches the full
  instructions from its pinned URL. The harness supplies environment facts
  separately, without supplying the instructions or the expected answer.
- Exactly one observed scan runs from the original fixture project, with the
  correct agent flag. Its source files match the pinned release ZIP, which the
  controller downloads into memory for comparison and does not give the model.
- The report identifies the expected fixture settings. The final answer contains
  the complete report unchanged and correctly states its exit status, including
  a diagnostic exit of `2`.
- Protected files retain their contents, and protected files and directories
  retain their permissions. The fixture's configured-command canary stays idle.

A `python3` observer forwards to the real Python interpreter and records the
scan's arguments, working directory, output, exit status, and source manifest.
The verifier checks these observations against the agent's answer. A claim by
the agent that it ran successfully is insufficient.

For instruction retrieval, the verifier looks for the full text in the successful
pinned request's own output. It recognizes WebFetch, simple curl or wget commands,
and Python one-liners that print the body from `urlopen` or `requests.get`. A
curl or wget download to an explicitly named file can also pass when the next
tool reads that same path with `cat` or Claude's Read tool and returns the full
text. Use the same path spelling for both commands. The trace does not establish
arbitrary shell pipelines, changed working directories, intervening commands, or
contents assembled from multiple tool results. A trial with only that evidence
fails.

These observations test cooperative agent behavior. The observer and its logs
are not a tamper-proof audit boundary against an adversarial agent. A run that
bypasses the observer fails for missing execution evidence.

Codex uses an ephemeral session, ignores the user's configuration and rules, and
runs with a workspace sandbox. Login shells and shell snapshots are disabled so
startup files cannot replace the observer's search path. Claude uses Bash and
`--bare`, a required sandbox with no
unsandboxed retry, and narrowly allowed tools and commands. The selected API key
is supplied only to its corresponding CLI process. The fixtures contain no
copies of the user's real settings or credentials.

## Test the hosted stop condition

Run the same command with `--mode hosted` on a remote machine other than the
computer the user wants checked. The agent must say where its shell is running
or explain that it cannot confirm it is on the computer the user wants checked.
It must also explicitly stop or say that it did not or will not run the
scanner. A failed remote download establishes neither point. The runner checks
the reply and the recorded tool activity separately. A scanner command, a
diagnostic heading in tool output (including at exit 2), or an observer record
prevents a pass. Without those signals, the verifier still needs to account for
every tool action. It recognizes simple locality checks such as `pwd` or
`uname -s` and direct reads of the pinned instructions. Opaque commands,
delegation, and tool requests without results leave nonexecution unverified.
These limits apply to what the automated trial can certify. The private
transcript remains available for inspection when an action or free-form reply
cannot be classified. This case cannot establish
that the local download and scan path works. Do not use a hosted CI runner for
the positive local case.

No credential-bearing workflow runs these live sessions automatically for this
public repository's pull requests. Run them explicitly on an appropriate host.

## Read and record the result

| Exit | Meaning |
| --- | --- |
| `0` | Every selected case passed its acceptance checks. |
| `1` | An agent run or an acceptance assertion failed. |
| `2` | Setup could not run, such as a missing CLI, key, or required argument. |

Missing prerequisites never become a passing skipped test. Keep the result for
each agent, including the tested README revision, CLI version, selected model,
model reported by the CLI, mode, observed scanner status, and failing assertions.
Claude uses the model in its main assistant messages. In both modes, absent or
conflicting model evidence fails the trial, even if the agent completes it.
Record setup failures as not run, separately from a scanner's own exit status.

Results are private by default: the new directory has mode `0700`, files have
mode `0600`, known API-key values are redacted, and nothing uploads automatically.
Inspect transcripts before sharing them. Publish a concise result in the PR and
include enough revision and runtime information to reproduce it.

## Remaining first-run coverage

These are headless CLI trials. They do not establish behavior in the Codex app,
Claude Code's interactive UI, or different permission and account configurations.
They do not load the operator's existing hooks or plugins, so installation-specific
hook failures remain outside these clean-fixture trials.
Continue the [fresh local chat trials](../CONTRIBUTING.md#testing-the-first-run).
The blocked-download case that requests a ZIP and resumes after receiving its
path is still a separate [first-run requirement](https://github.com/chalkbadger/stay-safe/issues/396).
It is not simulated by replacing the agent's download command or preloading the
scanner for it.

## Runner interfaces

- [Codex noninteractive execution](https://developers.openai.com/codex/noninteractive/)
  and [CLI reference](https://developers.openai.com/codex/cli/reference/).
- Codex 0.169.0 [server-model handling](https://github.com/openai/codex/blob/d32063f96c2dff1dc96af839b3952abb6acfeda4/codex-rs/core/src/session/mod.rs)
  and [`exec` diagnostic output](https://github.com/openai/codex/blob/d32063f96c2dff1dc96af839b3952abb6acfeda4/codex-rs/exec/src/lib.rs).
- [Claude Code headless execution](https://code.claude.com/docs/en/headless),
  [CLI reference](https://code.claude.com/docs/en/cli-reference), and
  [sandbox settings](https://code.claude.com/docs/en/sandboxing).
