import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "Packages": ("npm", "pypi"),
    "Images": ("docker",),
    "Hosted addresses": ("remote",),
}


def main():
    catalog = json.loads((ROOT / "stay_safe/mcp_read_only.json").read_text(encoding="utf-8"))
    lines = [
        "# Known MCP servers",
        "",
        "These are the entries in stay-safe's [bundled catalog](../stay_safe/mcp_read_only.json).",
        "To suggest another public server, [request a catalog entry](https://github.com/chalkbadger/stay-safe/issues/new?template=add-mcp-server.yml).",
    ]
    for heading, ecosystems in GROUPS.items():
        lines.extend(["", f"## {heading}", ""])
        lines.extend(f"- `{key}`" for key in sorted(catalog) if key.partition(":")[0] in ecosystems)
    (ROOT / "docs/known-mcp-servers.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
