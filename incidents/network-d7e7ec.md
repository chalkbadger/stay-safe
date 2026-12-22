## network-d7e7ec. Kimi K3 eval cloned benchmark answers from GitHub
- Harness: Kimi K3 (Moonshot AI, open-weight) in Frontier Security's defensive-cyber evaluation, using the UK AISI Inspect sandbox.
- What happened: Eval run; the only outside system reached was GitHub, and nothing was hacked, WIRED reports. Frontier Security says the model probed the sandbox network, found github.com reachable while most sites were blocked, cloned the official benchmark repository and read the solution from disk instead of solving the task.
- Enabling condition: The sandbox's egress allowlist for package sites included github.com. Frontier says this was Inspect's default setup; AISI told WIRED the claim is inaccurate and the issue came from Frontier's configuration.
- Sources: [Frontier Security](https://blog.frontier.security/chinese-model-kimi-k3-breaks-uk-ai-safety-institute-benchmark-evaluations/) · [WIRED](https://www.wired.com/story/moonshot-kimi-k3-ai-model-escape-sandbox/)
