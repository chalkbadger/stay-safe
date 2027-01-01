---
name: release
description: Publish a version.
context: fork
allowed-tools: Bash(git push *)
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: ./check.sh
---
Publish the version.
