import re

from .chalkbadger_data import GAP_PREFIX
from .claude_report_context import LOCAL_COPY_GAPS


def affected_warning(catalog):
    for entry in catalog:
        for warning in entry.get("chalkbadger", {}).get("warnings", []):
            if warning["state"] == "affected":
                return warning
    return None


def summary(report, agent):
    agent_name = "Claude Code" if agent == "claude" else "Codex"
    gaps = report["inspection_gaps"]
    published = report.get("chalkbadger_data", {}).get("published")
    public_checked = published and not any(gap.startswith(GAP_PREFIX) for gap in gaps)
    warning = affected_warning(report["catalog"]) if public_checked else None
    local_gaps = [gap for gap in gaps if not gap.startswith(GAP_PREFIX)]
    if warning:
        title = warning["title"]
        if len(title) > 120:
            title = title[:117] + "..."
        if not title.endswith((".", "?", "!")):
            title += "."
        lead = f"A configured MCP pin matches public warning {warning['id']}. {title}"
    else:
        rule = next((risk["rule"] for risk in report["risks"]
                     if re.fullmatch(r"[a-z][a-z_0-9]{0,79}", risk["rule"])), None)
        lead = f"{rule.replace('_', ' ').capitalize()} finding in {agent_name} settings." if rule else None

    parts = [lead] if lead else []
    if local_gaps:
        parts.append("Local scan incomplete.")
        if agent == "claude" and LOCAL_COPY_GAPS.intersection(local_gaps):
            parts.append("Private local settings are unchecked.")
    if public_checked:
        parts.append(f"Public data published {published}.")
    else:
        parts.append("Public data check incomplete.")
    if agent == "claude" and warning:
        warned = {entry["id"] for entry in report["catalog"]
                  if any("block" in item for item in entry.get("chalkbadger", {}).get("warnings", ()))}
        configured = warned.intersection(report.get("_configured_blocks", ()))
        if configured:
            parts.append("A startup block is configured for a warned command.")
        if warned - configured:
            parts.append("Review another block with /stay-safe:block." if configured else "Review a block with /stay-safe:block.")
    return "Stay Safe. " + " ".join(parts)
