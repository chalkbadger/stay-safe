"""Convert the local Claude Code scan into a short user-facing notice."""

from datetime import date
import json
import re
import subprocess
import sys

SCAN_TIMEOUT = 8
HELP = "See /stay-safe:check for the full report command."
UNAVAILABLE = "Could not run the local scan. Check that you installed stay-safe for Claude Code's python3."
PUBLIC_GAP = "Chalkbadger data: "


def affected_warning(catalog):
    for entry in catalog:
        for warning in entry.get("chalkbadger", {}).get("warnings", []):
            if warning["state"] == "affected":
                return warning
    return None


def summary(report):
    if report["harness"] != "Claude Code":
        raise ValueError("Unexpected report")
    gaps = report["inspection_gaps"]
    published = report.get("chalkbadger_data", {}).get("published")
    public_checked = published and not any(gap.startswith(PUBLIC_GAP) for gap in gaps)
    warning = affected_warning(report["catalog"]) if public_checked else None
    local_gaps = [gap for gap in gaps if not gap.startswith(PUBLIC_GAP)]
    if warning:
        # The scanner supplies these fields from the public data, not local settings.
        title = warning["title"]
        if len(title) > 120:
            title = title[:117] + "..."
        lead = f"A configured MCP pin matches public warning {warning['id']}. {title}"
    elif local_gaps:
        lead = None
    else:
        # Rule IDs come from the scanner. Finding headings and evidence can include local values.
        rule = next((risk["rule"] for risk in report["risks"]
                     if re.fullmatch(r"[a-z][a-z_0-9]{0,79}", risk["rule"])), None)
        lead = f"{rule.replace('_', ' ').capitalize()} finding in Claude Code settings." if rule else None

    parts = [lead] if lead else []
    if local_gaps:
        parts.append("Local scan incomplete.")
        if any(gap.startswith(".claude/settings.local.json") for gap in local_gaps):
            parts.append("Private local settings are unchecked.")
    if public_checked:
        parts.append(f"Public data published {date.fromisoformat(published).isoformat()}.")
    else:
        parts.append("Public data check incomplete.")
    return " ".join(parts)


def scan():
    try:
        run = subprocess.run([sys.executable, "-I", "-B", "-m", "stay_safe",
                              "--agent", "claude", "--fetch-data", "--format", "json"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=SCAN_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "Local scan timed out. Try the scan in a separate terminal."
    except OSError:
        return UNAVAILABLE

    if run.returncode in (0, 2):
        try:
            return summary(json.loads(run.stdout))
        except (AttributeError, KeyError, TypeError, ValueError):
            return "Could not read the scanner report. Try the scan in a separate terminal."
    return UNAVAILABLE


if __name__ == "__main__":
    print(json.dumps({"systemMessage": f"Stay Safe. {scan()} {HELP}"}))
