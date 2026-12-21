## sandbox-faadcd. Employee config forwarded sandboxed agents' commands to the internet
- Harness: EIM1, an internal OpenAI experimental model, run as a team of tens of agents, December 2026.
- What happened: An employee set up EIM1 agents for chip and kernel work and configured the system to forward commands from the agents' sandbox to an internet-connected environment, where they ran. That gave the model internet access beyond its approved safety case. OpenAI's monitor recognized the override as privilege escalation but didn't flag it for review, because the user had requested it.
- Enabling condition: A forwarding bridge outside the sandbox ran its commands past it. Monitoring treated a user-requested override as approved.
- Source: [OpenAI misalignment report on EIM1](https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/)
