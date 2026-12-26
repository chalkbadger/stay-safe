import re

from .mcp_read_only import catalog_key
from .mcp_warning_versions import parse_boundary
from .rules import MCP_READ_ONLY_WARNING

PYPI_RELEASE = re.compile(r"v?(?:([0-9]+)!)?([0-9]+(?:\.[0-9]+)*)(.*)\Z", re.I)
PYPI_POST = re.compile(r"[-_.]?(?:post|rev|r)(?![a-z])", re.I)
GIT_DOCKER_IMAGE = "docker.io/mcp/git"
GIT_DOCKER_ADVICE = "Remove this MCP server's entry from the configuration file to clear this warning."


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


def matches_affected_range(tool, expression):
    affected = parse_boundary(expression, affected=True)
    if affected is None:
        return False
    op, release = affected.groups()
    order = compare_with_release(tool["ecosystem"], tool["version"], release)
    return order in {"==": (0,), "<": (-1,), "<=": (-1, 0)}[op]


def configured_lower_bound(tool):
    if tool["pin"] != "range or tag" or tool["ecosystem"] not in ("pypi", "npm"):
        return None
    op = ">=" if tool["version"].startswith(">=") else ">"
    if not tool["version"].startswith(op) or (op == ">" and tool["ecosystem"] == "npm"):
        return None
    release = tool["version"][len(op):].lstrip(" ")
    if parse_boundary(release):
        return release, op == ">"
    return None


def lower_bound_excludes_warning(ecosystem, bound, fixed, affected):
    release, exclusive = bound
    if fixed and compare_with_release(ecosystem, fixed, release) in (-1, 0):
        return True
    if boundary := parse_boundary(affected, affected=True):
        op, affected_release = boundary.groups()
        order = compare_with_release(ecosystem, affected_release, release)
        return order == -1 or (order == 0 and (exclusive or op == "<"))
    return False


def applies(tool, warning, bound):
    if bound:
        return not lower_bound_excludes_warning(tool["ecosystem"], bound, warning["fixed"], warning["affected"])
    if tool["pin"] != "exact":
        return True
    if warning["fixed"]:
        fixed_order = compare_with_release(tool["ecosystem"], tool["version"], warning["fixed"])
        if fixed_order is not None and fixed_order >= 0:
            return False
    return matches_affected_range(tool, warning["affected"])


def configured_packages(entries):
    for entry in entries:
        facts = entry["facts"]
        if (facts.get("configured_program") and (tool := facts.get("mcp_tool"))
                and tool["id"] and tool["ecosystem"] in ("docker", "npm", "pypi")):
            yield entry, tool


def findings(entries, catalog):
    risks = []
    for entry, tool in configured_packages(entries):
        if tool["ecosystem"] == "docker":
            if tool["package"] in ("mcp/git", GIT_DOCKER_IMAGE) and (
                guidance := catalog.get(catalog_key("docker", GIT_DOCKER_IMAGE))
            ):
                subject = "the" if entry["facts"].get("mcp_named") else "The"
                explanation = (f"{subject} maintainers document that the `mcp/git` image treats every repository "
                               "you mount into it as trusted. " + guidance_link(guidance))
                risks.append(warning_finding(entry, explanation, GIT_DOCKER_ADVICE, ()))
            continue
        key = catalog_key(tool["ecosystem"], tool["package"])
        warnings = catalog.get(key, {}).get("warnings", [])
        bound = configured_lower_bound(tool)
        for warning in warnings:
            guidance = warning.get("guidance")
            if applies(tool, warning, bound):
                risks.append(finding(entry, tool, warning))
            elif guidance and (
                bound or compare_with_release(tool["ecosystem"], tool["version"], guidance["since"]) in (0, 1)
            ):
                explanation = (f"`{tool['package']}` `{tool['version']}` has upstream security guidance. "
                               "The maintainers expect the server to work with trusted repositories. "
                               + guidance_link(guidance))
                risks.append(warning_finding(entry, explanation, guidance["advice"], ()))
    return risks


def guidance_link(guidance):
    return f"[Upstream security model]({guidance['source']})."


def warning_finding(entry, explanation, advice, incidents):
    facts = entry["facts"]
    if facts.get("mcp_named"):
        explanation = f"For the `{facts['mcp_label']}` MCP server, {explanation}"
    return {"rule": MCP_READ_ONLY_WARNING.id, "entry": entry["id"], "incidents": list(incidents),
            "advice": advice, "explanation": explanation}


def finding(entry, tool, warning):
    package, version = tool["package"], tool["version"]
    guidance = warning.get("guidance")
    if tool["pin"] == "exact":
        title = f"`{package}` `{version}` has a public read-only report."
        selection = ""
    else:
        title = f"`{package}` has a public read-only report for some versions."
        selection = (f" Affected versions: `{warning['affected']}`. "
                     "The version that runs is the one the runner picks at start.")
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
    return warning_finding(entry, explanation, advice, () if guidance else MCP_READ_ONLY_WARNING.incidents)
