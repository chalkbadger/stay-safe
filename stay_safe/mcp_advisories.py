import json
from pathlib import Path
import re

from . import chalkbadger_data
from .claude import NPM_EXACT, NPM_NAME, PYPI_NAME
from .mcp_read_only import catalog_key
from .mcp_read_only_warnings import applies, compare_with_release, configured_lower_bound, configured_packages
from .mcp_warning_versions import parse_boundary
from .rules import MCP_PACKAGE_ADVISORY

REQUIRED_FIELDS = {"id", "summary", "source", "checked"}
OPTIONAL_SOURCES = {"version_source", "fix_source", "release_source"}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
HOST_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
SOURCE = re.compile(rf"https://(?:{HOST_LABEL}\.)+{HOST_LABEL}/[A-Za-z0-9._~/%+:-]+"
                    r"(?:#[A-Za-z0-9._~/%+:-]+)?")
PACKAGE_NAMES = {"npm": NPM_NAME, "pypi": PYPI_NAME}
INTERPRETATION = "docs/usage.md#check-local-mcp-package-advisories"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def valid_warning(row, ecosystem):
    if not (
        isinstance(row, dict) and REQUIRED_FIELDS <= row.keys()
        and all(chalkbadger_data.text(value) for value in row.values())
        and IDENTIFIER.fullmatch(row["id"])
        and SOURCE.fullmatch(row["source"])
        and all(SOURCE.fullmatch(row[key]) for key in OPTIONAL_SOURCES & row.keys())
        and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row["checked"])
    ):
        return False
    fields = row.keys() - REQUIRED_FIELDS - OPTIONAL_SOURCES
    if fields == {"mitigation"}:
        return True
    if not (fields == {"affected", "fixed"}
            and (affected := parse_boundary(row["affected"], affected=True))
            and parse_boundary(row["fixed"])
            and (ecosystem != "npm" or NPM_EXACT.fullmatch(row["fixed"]))):
        return False
    operator, boundary = affected.groups()
    order = compare_with_release(ecosystem, row["fixed"], boundary)
    return order == 1 or (operator == "<" and order == 0)


def parse(raw):
    if len(raw) > chalkbadger_data.LIMIT:
        raise chalkbadger_data.DataError("file exceeds 1 MB")
    try:
        data = json.loads(raw, object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as error:
        raise chalkbadger_data.DataError("invalid JSON or duplicate keys") from error
    if not isinstance(data, dict):
        raise chalkbadger_data.DataError("unsupported advisory format")
    entries = {}
    for identifier, entry in data.items():
        ecosystem, _, package = identifier.partition(":")
        pattern = PACKAGE_NAMES.get(ecosystem)
        if not (pattern and pattern.fullmatch(package) and len(package) <= 214
                and isinstance(entry, dict) and entry.keys() == {"warnings"}
                and isinstance(entry["warnings"], list)
                and all(valid_warning(row, ecosystem) for row in entry["warnings"])):
            raise chalkbadger_data.DataError("unsupported advisory format")
        key = catalog_key(ecosystem, package)
        if key in entries:
            raise chalkbadger_data.DataError("duplicate package")
        entries[key] = entry["warnings"]
    return entries


def load(selected, sources=None):
    if selected is None:
        return {}, ()
    try:
        path = Path(selected)
        if str(path).startswith("\\") and not re.fullmatch(r"\\\\\?\\[A-Za-z]:\\", path.anchor):
            raise chalkbadger_data.DataError("select a local file")
        data = parse(chalkbadger_data.read(path))
        if sources:
            sources.add("Local MCP advisories")
        return data, ()
    except chalkbadger_data.DataError as error:
        if sources and not isinstance(error.__cause__, FileNotFoundError):
            sources.skipped("Local MCP advisories", str(error))
        return {}, (f"Local MCP advisories: {error}. The local advisory check was incomplete.",)


def literal_text(summary):
    return re.sub(r"(?<![0-9])\.(?=\S)|\.(?=[^0-9\s])|[^\w\s.,!?'-]|_", lambda match: f"&#{ord(match[0])};", summary)


def findings(entries, advisories):
    if not advisories:
        return []
    risks = []
    for entry, tool in configured_packages(entries):
        key = catalog_key(tool["ecosystem"], tool["package"])
        bound = configured_lower_bound(tool)
        for row in advisories.get(key, ()):
            if "mitigation" in row or applies(tool, row, bound):
                risks.append(finding(entry, tool, row))
    return risks


def finding(entry, tool, row):
    subject = f"The `{entry['facts']['mcp_label']}` MCP server"
    package = f"`{tool['package']}`"
    exact = tool["pin"] == "exact"
    selection = "" if exact else " The running version is unknown."
    if "mitigation" in row:
        title = f"No fixed release for {package} on `{entry['facts']['mcp_label']}`."
        advice = literal_text(row["mitigation"])
    else:
        if exact:
            title = f"{subject} pins {package} `{tool['version']}`, which is affected."
        else:
            title = f"{subject} can select an affected release of {package}."
            selection += f" The advisory covers `{row['affected']}`."
        pin = tool["package"] + ("@" if tool["ecosystem"] == "npm" else "==") + row["fixed"]
        advice = f"Pin `{pin}` in the server's configuration."
    evidence = f"[{row['id']}]({row['source']}) (checked `{row['checked']}`)"
    explanation = f"{evidence}. {literal_text(row['summary'])}{selection}"
    return {"rule": MCP_PACKAGE_ADVISORY.id, "entry": entry["id"], "title": title, "incidents": [],
            "_local_mitigation": "mitigation" in row,
            "advice": advice, "explanation": explanation}
