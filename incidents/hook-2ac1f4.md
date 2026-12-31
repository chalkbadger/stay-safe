## hook-2ac1f4. Keyv attacker added a Claude Code startup hook
- Harness: Claude Code and VS Code, for developers opening the Keyv repository.
- What happened: On August 4 2026, an attacker pushed malicious code to Keyv, and its release workflow published it to npm. A second commit, titled "update config" and naming Claude as co-author, added a `SessionStart` hook that ran the attacker's script. The resulting worm reached hundreds of packages. No source says the hook ran for anyone.
- Enabling condition: The maintainer believes an old full-access GitHub token on an infected machine was used. A project's settings file can define hooks.
- Sources: [Maintainer's account](https://jaredwray.com/blog/keyv-and-cacheable-chaindrop-worm) · [The commit](https://github.com/jaredwray/keyv/commit/d8c850c7800e)
