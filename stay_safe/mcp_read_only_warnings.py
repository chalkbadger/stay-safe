import re

from .mcp_read_only import catalog_key
from .mcp_warning_versions import parse_boundary
from .rules import MCP_READ_ONLY_WARNING

PYPI_RELEASE = re.compile(r"v?(?:([0-9]+)!)?([0-9]+(?:\.[0-9]+)*)(.*)\Z", re.I)
PYPI_POST = re.compile(r"[-_.]?(?:post|rev|r)(?![a-z])", re.I)


def numeric_key(digits):
    digits = digits.lstrip("0")
    return len(digits), digits


def release_key(components):
    parts = components.split(".")
    while parts and not parts[-1].strip("0"):
        parts.pop()
    return tuple(map(numeric_key, parts))


def compare_with_release(ecosystem, version, release):
    public_version = version.partition("+")[0]
    epoch = "0"
    if ecosystem == "pypi":
        version_match = PYPI_RELEASE.fullmatch(public_version)
        if version_match is None:
            return None
        epoch, components, suffix = version_match.groups(default="0")
        stage = 1 if PYPI_POST.match(suffix) else -1 if suffix else 0
    else:
        components, prerelease, _ = public_version.removeprefix("=").removeprefix("v").partition("-")
        stage = -1 if prerelease else 0
    if parse_boundary(components) is None or parse_boundary(release) is None:
        return None
    actual = (numeric_key(epoch), release_key(components), stage)
    boundary = (numeric_key("0"), release_key(release), 0)
    return (actual > boundary) - (actual < boundary)


def applies(tool, warning):
    if tool["pin"] != "exact":
        return True
    affected = parse_boundary(warning["affected"], affected=True)
    if affected is None:
        return False
    op, release = affected.groups()
    order = compare_with_release(tool["ecosystem"], tool["version"], release)
    if warning["fixed"]:
        fixed_order = compare_with_release(tool["ecosystem"], tool["version"], warning["fixed"])
        if fixed_order is not None and fixed_order >= 0:
            return False
    return order in {"==": (0,), "<": (-1,), "<=": (-1, 0)}[op]


def findings(entries, catalog):
    servers = [(entry["id"], tool) for entry in entries if entry["facts"].get("configured_program")
               and (tool := entry["facts"].get("mcp_tool"))
               and tool["id"] and tool["ecosystem"] in ("npm", "pypi")]
    risks = []
    for entry_id, tool in servers:
        key = catalog_key(tool["ecosystem"], tool["package"])
        warnings = catalog.get(key, {}).get("warnings", [])
        for warning in warnings:
            guidance = warning.get("guidance")
            if applies(tool, warning):
                risks.append(finding(entry_id, tool, warning))
            elif guidance and compare_with_release(tool["ecosystem"], tool["version"], guidance["since"]) in (0, 1):
                explanation = (f"`{tool['package']}` `{tool['version']}` has upstream security guidance. "
                               "The maintainers expect the server to work with trusted repositories. "
                               + guidance_link(guidance))
                risks.append(warning_finding(entry_id, explanation, guidance["advice"], ()))
    return risks


def guidance_link(guidance):
    return f"[Upstream security model]({guidance['source']})."


def warning_finding(entry_id, explanation, advice, incidents):
    return {"rule": MCP_READ_ONLY_WARNING.id, "entry": entry_id, "incidents": list(incidents),
            "advice": advice, "explanation": explanation}


def finding(entry_id, tool, warning):
    package, version = tool["package"], tool["version"]
    guidance = warning.get("guidance")
    if tool["pin"] == "exact":
        title = f"`{package}` `{version}` has a public read-only report."
        selection = ""
    else:
        title = f"`{package}` has a public read-only report for some versions."
        selection = f" Affected versions: `{warning['affected']}`. "
        selection += ("This setting doesn't pin an exact version. The runner chooses which version starts."
                      if guidance else "The version that runs is the one the runner picks at start.")
    if fixed := warning["fixed"]:
        status = f"Fixed in `{fixed}`."
        advice = f"Pin `{fixed}` or later in the server's configuration."
    else:
        status = "No fixed release yet."
        advice = "Review the public report for workarounds before relying on the server's read-only mode."
    evidence = f"[{warning.get('id', 'Public report')}]({warning['source']}) (checked `{warning['checked']}`)."
    if guidance:
        status = f"First patched release for this advisory: `{fixed}`."
        advice = guidance["advice"]
        evidence += " " + guidance_link(guidance)
    explanation = f"{title} {warning['summary']}{selection} {status} {evidence}"
    return warning_finding(entry_id, explanation, advice, () if guidance else MCP_READ_ONLY_WARNING.incidents)
