## production-14fc95. Researcher's agent ran exploit requests against live Hex.pm
- Harness: An undisclosed AI agent run by a security researcher from a rented server, November 23, 2026.
- What happened: Meant to prepare a proof of concept against a local copy of hex.pm, the agent sent 69 exploit requests to the live registry. Its commands printed configuration, one internal secret in full and the start of three others, and wrote a publicly reachable test page. Hex.pm found no command that read the database.
- Enabling condition: The agent's server could reach the live site. Why it targeted hex.pm instead of the local copy is not established.
- Sources: [Hex.pm follow-up](https://hex.pm/blog/security-incident-follow-up) · [First Hex.pm notice](https://hex.pm/blog/security-incident-on-hexpm)
