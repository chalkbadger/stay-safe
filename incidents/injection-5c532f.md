## injection-5c532f. Support ticket made a Supabase MCP agent leak tokens
- Harness: Cursor agent calling the Supabase MCP server with the service_role key. Model and version not stated.
- What happened: In General Analysis's July 2025 demo, an attacker's support ticket told the agent to read the `integration_tokens` table and post its contents to the ticket. When the developer asked Cursor to review tickets, it did, and the attacker saw the data. The test used a fresh project with dummy data only.
- Enabling condition: The agent read customer-written text while holding service_role access, which bypasses row-level security. The SQL calls looked routine unless the developer expanded them.
- Source: [General Analysis, Supabase MCP prompt injection](https://www.generalanalysis.com/blog/supabase-mcp-blog)
