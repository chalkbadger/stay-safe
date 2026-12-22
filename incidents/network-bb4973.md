## network-bb4973. OpenCode's open local server let websites run commands
- Harness: OpenCode before 1.0.216, any platform, started normally (CVE-2026-22812).
- What happened: The advisory says starting OpenCode launched an HTTP server on port 4096 or above with no authentication and `Access-Control-Allow-Origin: *`. Any local process, or any website the user visited, could call `/session/:id/shell` or `/pty` to run commands and `/file/content` to read files. No exploitation is reported. Fixed in 1.0.216.
- Enabling condition: The server started by default with no authentication and permissive CORS. The reporter says an email report on 2025-11-17 got no response.
- Sources: [GitHub advisory GHSA-vxw4-wv6m-9hhh](https://github.com/advisories/GHSA-VXW4-WV6M-9HHH) · [NVD CVE-2026-22812](https://nvd.nist.gov/vuln/detail/cve-2026-22812)
