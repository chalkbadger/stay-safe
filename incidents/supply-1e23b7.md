## supply-1e23b7. Poisoned LiteLLM release arrived through a Cursor MCP plugin
- Harness: Cursor with an MCP plugin that installed LiteLLM, a model router, as a dependency. Permission mode not given.
- What happened: On March 24 2026, attackers published LiteLLM 1.82.7 and 1.82.8 to PyPI with code that stole SSH keys, cloud logins and environment variables. FutureSearch found it when a Cursor plugin pulled it in and its machine crashed. LiteLLM says the versions were live for about 40 minutes.
- Enabling condition: The plugin installed LiteLLM as a dependency; no source says how it chose the version. LiteLLM believes a compromised Trivy scanner in its build system exposed its publishing access.
- Sources: [FutureSearch](https://futuresearch.ai/blog/litellm-pypi-supply-chain-attack/) · [LiteLLM](https://docs.litellm.ai/blog/security-update-march-2026)
