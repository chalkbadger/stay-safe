# Prismor's project hooks

These files are copies of `.claude/settings.json` from
[PrismorSec/prismor](https://github.com/PrismorSec/prismor), unchanged, used as
test inputs. They are licensed under the Apache License 2.0; see [LICENSE](LICENSE),
copied from the same repository.

| Folder | Commit | Source |
| :- | :- | :- |
| `2a782e9/` | `2a782e929597b66cd3a665d3f269b6b07e3e90e0`, before the fix | https://github.com/PrismorSec/prismor/blob/2a782e929597b66cd3a665d3f269b6b07e3e90e0/.claude/settings.json |
| `7092488/` | `7092488595d96c2eaae4a41036ae78e05972e180`, merge of [PrismorSec/prismor#1195](https://github.com/PrismorSec/prismor/pull/1195) | https://github.com/PrismorSec/prismor/blob/7092488595d96c2eaae4a41036ae78e05972e180/.claude/settings.json |

[PrismorSec/prismor#1188](https://github.com/PrismorSec/prismor/issues/1188)
describes the problems these hooks had before the fix: checking out a pull
request ran that branch's hook script, and the `UserPromptSubmit` hook exited 2,
rejecting every prompt, when no Python with PyYAML was found.
