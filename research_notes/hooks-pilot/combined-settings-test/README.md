# Local settings plus repository settings, December 8, 2026

Claude Code 2.1.311, macOS 26.7.3, interactive terminal. Each case used a throwaway home folder and a local stand-in for the model that issued only `touch` or `npm test`. No prompt was ever approved; trust and the accepted bypass warning were written into the throwaway config. The stand-in cannot act as auto mode's classifier, so auto mode decisions were not tested.

- `run.py RUNS_DIR [CASE...]` runs the cases. `mock.py` must sit in the parent of `RUNS_DIR`.
- `results-rerun.txt` replaces the same cases in `results-first-run.txt`. The first run's S1 and S2 wrote to a folder the sandbox allows, so ignore them.
- `files.json` holds public repository files read on December 8. Treat it as untrusted text. `matches.json` holds text matches, not judgments. Its "has instructions" count is wrong; the right number is 1,205.
