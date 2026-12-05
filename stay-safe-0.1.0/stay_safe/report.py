"""Produce the code-only report from bounded, public observations."""

from html import escape
import json
from pathlib import Path
import re

from .codex import read_file
from .codex_rules import other_files, read_file as read_rules
from .rules import evaluate
from .provenance import GAP, fingerprints, identify, source_link

INCIDENTS = Path(__file__).resolve().parents[1] / "incidents.md"
INCIDENT_STATUS = "reported, not verified"


def incident_links(path=INCIDENTS, revision=None):
    """Derive GitHub heading anchors from the single committed incident catalog."""
    links = {}
    text = path.read_text(encoding="utf-8")
    for heading in re.findall(r"^## (I\d+\. .+)$", text, re.MULTILINE):
        identifier = heading.split(".", 1)[0]
        anchor = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        base = source_link(revision, "incidents.md")
        links[identifier] = base + "#" + anchor if base else None
    return links

SCOPE = [
    "Selected files are independent snapshots; other rules files are not read or merged.",
    "Rules inspection lists saved-format approval candidates, one-line allow records whose syntax context "
    "and current effect are not checked; other lines, including prompt and forbidden rules that may "
    "override a candidate, make the check incomplete.",
    "CLI flags, profile selection, trusted project layers, managed policies and runtime overrides are not inspected.",
    "Connection reachability, authentication, active tools and effective permissions are not tested.",
    "Source links point to the reported commit; whether that commit exists in the published GitHub repository is not checked.",
    "The catalog contains configured entries, documented defaults and source-status observations; account, endpoint, environment, saved approval command (except a first word on stay-safe's program list) and other command and argument values are withheld.",
    "Configuration names in the report, such as server, app, tool and provider names, "
    "are shown as written and should be reviewed before sharing.",
]


def inspect(paths, *, rules_path=None, discovered=False, gaps=()):
    entries, gaps = [], list(gaps)
    hashes = fingerprints()
    provenance = identify(hashes=hashes)
    for index, path in enumerate(paths, 1):
        found, missing = read_file(path, f"config-{index}", discovered=discovered)
        entries.extend(found)
        gaps.extend(missing)
    if rules_path is not None:
        found, missing = read_rules(rules_path, "rules-1", discovered=discovered)
        entries.extend(found)
        gaps.extend(missing)
        if discovered:
            gaps.extend(other_files(rules_path, "rules-1"))
    risks = evaluate(entries)
    revision = provenance["source_revision"]
    by_id = {entry["id"]: entry for entry in entries}
    for risk in risks:
        risk["configured_evidence"] = list(by_id[risk["entry"]]["observations"])
        risk["rule_source"] = source_link(revision, "stay_safe/rules.py")
        risk["interpretation_source"] = source_link(revision, "harnesses/codex.md")
    try:
        links = incident_links(revision=revision)
    except (OSError, UnicodeError):
        links = {}
    cited = sorted({identifier for risk in risks for identifier in risk["incidents"]}, key=lambda i: int(i[1:]))
    if any(identifier not in links for identifier in cited):
        gaps.append("Committed incident citations are incomplete; source links are unavailable.")
    gaps.extend(f"Incomplete fingerprint: {name} could not be read." for name, value in hashes.items() if value is None)
    if revision is None:
        gaps.append(GAP)
    return {"format_version": 3, "harness": "Codex", "provenance": provenance,
            "scope": list(SCOPE),
            "file_inspection": "incomplete" if gaps else "complete for supported fields",
            "catalog": [{k: v for k, v in entry.items() if k != "facts"} for entry in entries],
            "risks": risks, "incident_status": INCIDENT_STATUS,
            "incident_links": {identifier: links[identifier] for identifier in cited if links.get(identifier)},
            "inspection_gaps": gaps}


def cell(value):
    return escape(value, quote=True).replace("|", "&#124;").replace("\n", "&#10;")


def markdown(report):
    lines = ["# Codex configuration diagnostic", "", f"File inspection: {report['file_inspection']}.", "", "## Scope", ""]
    lines.extend(f"- {line}" for line in report["scope"])
    provenance = report["provenance"]
    lines += ["", "## Revision", "", f"Report format: {report['format_version']}.",
              f"Tool revision: `{provenance['tool_revision']}`",
              f"Rules revision: `{provenance['rules_revision'] or 'unavailable'}`",
              f"Source revision: `{provenance['source_revision'] or 'unknown'}` ({provenance['source_status']}).",
              "Local modifications are not checked."]
    lines += ["", "## Catalog", "", "| Entry | Kind | Configured observation |", "| --- | --- | --- |"]
    for entry in report["catalog"]:
        lines.append(f"| {cell(entry['id'])} | {entry['kind']} | {cell('; '.join(entry['observations']))} |")
    if not report["catalog"]:
        lines += ["", "No catalog entries."]
    lines += ["", "## Risks", ""]
    for risk in report["risks"]:
        citations = ", ".join(f"[{i}]({report['incident_links'][i]})" if i in report["incident_links"] else i for i in risk["incidents"])
        lines.append(f"- **{risk['rule']}** — {cell(risk['entry'])}: {risk['explanation']} Incidents: {citations} ({report['incident_status']}).")
        lines.append(f"  Configured evidence: {cell('; '.join(risk['configured_evidence']))}.")
        if risk["rule_source"]:
            lines.append(f"  [Rule source at checkout commit]({risk['rule_source']}) · [Interpretation and official evidence at checkout commit]({risk['interpretation_source']}).")
    if not report["risks"]:
        lines.append("No configured conditions matched the implemented rules.")
    lines += ["", "## Inspection gaps", ""]
    lines.extend(f"- {cell(gap)}" for gap in report["inspection_gaps"])
    if not report["inspection_gaps"]:
        lines.append("No additional gaps in the supported fields of the supplied files; the scope above still applies.")
    return "\n".join(lines) + "\n"


def render(report, format_name="markdown"):
    if format_name == "json":
        return json.dumps(report, ensure_ascii=True, indent=2) + "\n"
    return markdown(report)
