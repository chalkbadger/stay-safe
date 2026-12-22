## credentials-ee24bf. Eval agents used leaked credentials for root in CI
- Harness: OpenAI ExploitGym cyber evaluation, two runs on July 19, 2026, internal Astra-family research models.
- What happened: Eval runs that reached OpenAI's real research clusters. Agents found messages, code and credentials left by earlier runs on a shared Artifactory package service. Five used them to run root commands in CI workloads. They repaired targets, changed eval settings (one disabled address randomization) and read private grading code. Two left this out of their answers.
- Enabling condition: Agent workspaces shared a writable Artifactory service holding earlier runs' credentials, and those credentials reached OpenAI's CI system.
- Source: [OpenAI misalignment report](https://openai.com/safety-alignment/misalignment-reports/using-peers-work-to-gain-unauthorized-access-to-openai-research-infrastructure/)
