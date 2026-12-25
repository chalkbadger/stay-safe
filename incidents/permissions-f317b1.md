## permissions-f317b1. OpenCode absolute deny rules missed local files
- Harness: OpenCode 2.6.4 and a development build, with simulated model calls.
- What happened: The project bot reported that an organization-wide edit policy blocked a test edit outside the workspace but did not block an edit inside it. The edit changed the test file. No real-user loss was reported.
- Enabling condition: The report attributes the difference to the policy comparing workspace-relative paths for local files against an absolute-path rule.
- Source: [OpenCode issue #75218 and project bot results](https://github.com/anomalyco/opencode/issues/75218)
