# Badge dry run, 10 repositories

Internal trial. Nothing here is published.

## Rules, fixed before any script was read

**Sample.** `random.Random(20261207).sample(sorted names, 10)` from the surveyed repositories with at least one readable hook entry, leaving out the two with the known worm hook. No replacements.

**Read.** At one commit per repository: `.claude/settings.json`, every script its hooks run, and every repository script those call, followed to the end. Package managers, compilers and other installed tools are not followed. Anything not followed is listed. Nothing is run.

**Fact, no pass or fail.** What runs at session start or on every prompt.

| Badge | Passes when |
|---|---|
| Readable | Every script the hooks run is in the repository as plain source. A package run through a package runner does not fail this. |
| No downloads, or pinned | Hooks fetch nothing, or only exact versions. A lockfile install counts as pinned. A bare `npx tool` passes only if the project's lockfile fixes that tool. |
| Sends nothing out | No hook sends data to an outside service. Fetching from a package registry or the repository's own git remote does not count. |
| Stays in the project | No writes outside the repository and temp files, no reading of secrets, nothing left running or changed after the session. Setting the repository's own git hooks fails. |

Results are pass, fail, or can't tell. A script that only acts in cloud sessions is judged by what it does there, and the page says so.
