# Open Codex reporting cases

The [pairs](cases.py) record the full synthetic file as shared text followed by the probe or control text. Each pair gives the file name, selector, correct answers for both inputs and the specific wrong answer tracked for the probe. Before a scan, the runner compares the arguments and the file it wrote with the [input expected from each issue](inputs.py), including TOML value types. The scanner invocation for each side is `python -m stay_safe --agent codex SELECTOR FILE --format FORMAT`. See the [contributor command](../../CONTRIBUTING.md#checking-open-codex-cases) to run them.

For [#252](https://github.com/chalkbadger/stay-safe/issues/252), any change to the saved-approval explanation fails the check and points to the issue. The fix PR judges the new wording. The [recorded Markdown finding](252-explanation.txt) uses `{revision}` for the commit in incident links so a new commit alone does not change the result.

| Reporting requirement | What changes and why |
| --- | --- |
| [#182](https://github.com/chalkbadger/stay-safe/issues/182) | Calendar’s [reviewer field][reviewer] takes the [reviewer enum][enum]. The integer fails to deserialize. The string `"user"` selects a valid reviewer and retains the configured App findings. |
| [#183](https://github.com/chalkbadger/stay-safe/issues/183) | [Codex declares the exclusion as a boolean][tmp]. The string `"yes"` prevents the file from loading. The boolean `false` is valid and network access remains off. |
| [#186](https://github.com/chalkbadger/stay-safe/issues/186) | With an HTTP URL, [the HTTP branch rejects args][http] whenever [the field is supplied, even as an empty list][transport]. Omitting them leaves the HTTP server and its tool finding. |
| [#251](https://github.com/chalkbadger/stay-safe/issues/251) | With an empty AWS table on the [Bedrock override][override], [enabling WebSockets conflicts with AWS][aws]. Disabling WebSockets keeps its default and leaves a permitted override. No external credential program is configured. |
| [#252](https://github.com/chalkbadger/stay-safe/issues/252) | The explicit saved approval permits a [basename match at any absolute path][basename] when [enabled by the caller][resolve] and unrestricted by a host-executable declaration. Removing that single rule leaves the parser’s [initially empty rule set][empty]. Neither input runs a command. |
| [#301](https://github.com/chalkbadger/stay-safe/issues/301) | Omitting `decision` [defaults to allow][default]. The compact control spells out [the same decision][allow]. Each file therefore declares a saved approval. |

[reviewer]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/config/src/types.rs#L547-L550
[enum]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/protocol/src/config_types.rs#L177-L189
[tmp]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L1326-L1334
[transport]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/config/src/mcp_types.rs#L505-L511
[override]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L330-L345
[aws]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L365-L371
[basename]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/policy.rs#L454-L492
[resolve]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L401-L403
[empty]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/parser.rs#L94-L104
[default]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/parser.rs#L349-L361
[allow]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/decision.rs#L21-L28
[http]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/config/src/mcp_types.rs#L538-L542
