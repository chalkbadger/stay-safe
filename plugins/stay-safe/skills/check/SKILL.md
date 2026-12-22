---
name: check
description: Show the command to run a full Stay Safe report in a separate local terminal.
disable-model-invocation: true
---

Tell the user to run this in a separate local terminal from their project directory,
with the same Python environment they used to launch Claude Code:

```sh
python3 -I -B -m stay_safe --agent claude --fetch-data
```

The command makes one HTTPS GET for the public chalkbadger data and matches it
locally. The report stays in their terminal. Only give the user these instructions.
Do not run the command or ask the user to paste or attach the report here.
