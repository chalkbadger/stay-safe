---
name: check
description: Show the command to run a short or full Stay Safe report in a separate local terminal.
disable-model-invocation: true
---

Tell the user to run this for the short report in a separate local terminal from their project directory:

```sh
stay-safe --agent claude --fetch-data
```

If they installed the scanner into a Python environment instead, they run
`python3 -I -B -m stay_safe --agent claude --fetch-data` with that environment active.

For the full report instead, use `stay-safe --agent claude --fetch-data --full`
or `python3 -I -B -m stay_safe --agent claude --fetch-data --full`.

Each command makes one HTTPS GET for the public chalkbadger data and matches it
locally. The report stays in their terminal. Only give the user these instructions.
Do not run the command or ask the user to paste or attach the report here.
