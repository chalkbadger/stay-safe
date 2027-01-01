import base64
from datetime import date
from hashlib import sha256
from html import escape
import http.client
import json
import os
from pathlib import Path
import re
import stat

from .claude import NPM_EXACT, PYPI_EXACT
from .mcp_read_only import catalog_key
from .mcp_read_only_warnings import (
    compare_with_release, configured_lower_bound, lower_bound_excludes_warning, matches_affected_range,
)
from .mcp_warning_versions import RELEASE, parse_boundary

FILENAME = "stay-safe-v1.json"
HOST = "chalkbadger.com"
SIGNED_FILENAME = FILENAME + ".signed"
ROUTE = "/data/" + SIGNED_FILENAME
URL = "https://" + HOST + ROUTE
WARNING_URL = f"https://{HOST}/#warnings/"
LIMIT = 1_000_000
SIGNATURE_PREFIX = b"stay-safe-rsa-v1 "
SIGNATURE_SIZE = 384
SIGNATURE_END = len(SIGNATURE_PREFIX) + 512
HEADER_SIZE = SIGNATURE_END + 1
SIGNED_LIMIT = LIMIT + HEADER_SIZE
SHA256_DIGEST_INFO = bytes.fromhex("3031300d060960864801650304020105000420")
RSA_MODULUS = int(
    "c3ce0d2eb3b1968d6c0a38abaac2ef57b1add8622ddb6c8b1cfcc667df50002508a9b111"
    "527831f033c2d4dceef6de35987fc51c71a3d971ccd5b68ed3afc4041527a2f92773b0ad"
    "3809ec6f4a9d898363a94c57ab17df887864b46a357ed85be0c2ce042d90d8b8f61acccf"
    "a210cc28321c3feaaaa3046f4af00e28cdc7fde9f9ab7ddab1525ffce99dc25af9a47449"
    "c5e762d90a885bbe8189591e82811989ab09036d52e03929cc92ffc0b4f93d011d733ebe"
    "c39ea36d8c953656ebfdc06ab83d8369a1a6acfa256930f550fc740f2dd020ab8758b10a"
    "0fdca25193db066cec5852da3a9ec96bbc13c84921646f4c6d2f24a9d308225738605a4d"
    "72adbcc0deb01767a26b04b3182b8b7c956d2d1e14a2809ae36d7b39808c1b15f0090706"
    "deef75d49d4ed4a02f72ca06959a4a0db7300b6449e5a26c6836d7c605e8181a48cbd59f"
    "235ecd41974e249c012542028541110020c0b9394d78c18e7ccff157da27f414c43eb484"
    "c0066dd22e5bd9eba0abc33d6ab12928de227044738df9e3", 16,
)
KIND = {"boundary": "Enforced", "pattern": "Guarded"}
GAP_PREFIX = "Chalkbadger data: "


class DataError(ValueError):
    pass


def fetch():
    connection = http.client.HTTPSConnection(HOST, timeout=5)
    try:
        connection.request("GET", ROUTE)
        with connection.getresponse() as response:
            if response.status != 200:
                raise DataError(f"download returned HTTP {response.status}")
            return verified_payload(response.read(SIGNED_LIMIT + 1))
    except (OSError, http.client.HTTPException) as error:
        raise DataError("could not download the file") from error
    finally:
        connection.close()


def read(path, limit=LIMIT):
    try:
        if os.name == "nt":
            fd = os.open(path, os.O_RDONLY | os.O_BINARY)
        else:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise DataError("could not read the file")
            return stream.read(limit + 1)
    except FileNotFoundError as error:
        raise DataError("file is missing") from error
    except (OSError, ValueError) as error:
        raise DataError("could not read the file") from error


def verified_payload(raw):
    if not raw.startswith(SIGNATURE_PREFIX):
        raise DataError("missing signature")
    if raw[SIGNATURE_END:HEADER_SIZE] != b"\n":
        raise DataError("invalid signature header")
    try:
        signature = base64.b64decode(raw[len(SIGNATURE_PREFIX):SIGNATURE_END], validate=True)
    except ValueError as error:
        raise DataError("invalid signature header") from error
    if len(signature) != SIGNATURE_SIZE:
        raise DataError("invalid signature header")
    payload = raw[HEADER_SIZE:]
    if len(payload) > LIMIT:
        raise DataError("file exceeds 1 MB")
    representative = int.from_bytes(signature, "big")
    if not 0 < representative < RSA_MODULUS:
        raise DataError("signature verification failed")
    encoded = pow(representative, 65537, RSA_MODULUS).to_bytes(SIGNATURE_SIZE, "big")
    digest_info = SHA256_DIGEST_INFO + sha256(payload).digest()
    padding = b"\xff" * (SIGNATURE_SIZE - 3 - len(digest_info))
    if encoded != b"\x00\x01" + padding + b"\x00" + digest_info:
        raise DataError("signature verification failed")
    return payload


def text(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def records(value, fields):
    return isinstance(value, list) and all(
        isinstance(row, dict) and all(text(row.get(key)) for key in fields.split()) for row in value)


def string_list(value):
    return isinstance(value, list) and all(text(item) for item in value)


def package_key(identifier):
    return catalog_key(*identifier.split(":", 1))


def parse(raw):
    if len(raw) > LIMIT:
        raise DataError("file exceeds 1 MB")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as error:
        raise DataError("invalid JSON") from error
    if not isinstance(data, dict) or "format_version" not in data:
        raise DataError("invalid structure")
    if type(data["format_version"]) is not int or data["format_version"] != 1:
        raise DataError("unsupported format version")
    try:
        published = date.fromisoformat(data["published"])
        if published.isoformat() != data["published"]:
            raise ValueError
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", data["revision"]):
            raise ValueError
        packages = validate_records(data)
    except (KeyError, TypeError, ValueError) as error:
        raise DataError("invalid structure") from error
    return data, published, packages


def validate_records(data):
    tools, warnings, badges, incidents = (data[key] for key in ("tools", "warnings", "assays", "incidents"))
    if not isinstance(tools, dict) or not isinstance(incidents, dict):
        raise ValueError
    packages = {}
    for tool, row in tools.items():
        if not isinstance(row, dict) or not string_list(row.get("packages")):
            raise ValueError
        for package in row["packages"]:
            if not re.fullmatch(r"(?:pypi|npm|docker):[a-z0-9@][a-z0-9_.@/:-]*", package):
                raise ValueError
            key = package_key(package)
            if key in packages:
                raise ValueError
            packages[key] = tool
    if not records(list(incidents.values()), "title url") or any(
            not re.fullmatch(r"https://chalkbadger\.com/#questions/[a-z0-9-]+", row["url"])
            for row in incidents.values()):
        raise ValueError
    if not records(warnings, "package id title scope status action url") or not records(
            badges, "tool id tested kind message status url"):
        raise ValueError
    for warning in warnings:
        versions, fixed, complete, links = (warning[key] for key in ("versions", "fixed", "complete", "incidents"))
        if (package_key(warning["package"]) not in packages
                or not re.fullmatch(r"CBW-\d{4}-\d{4}", warning["id"])
                or warning["url"] != WARNING_URL + warning["id"]
                or not string_list(versions) or not versions or (fixed is not None and not text(fixed))
                or ("affected" in warning and parse_boundary(warning["affected"], affected=True) is None)
                or type(complete) is not bool or not string_list(links) or any(link not in incidents for link in links)):
            raise ValueError
    for badge in badges:
        if (badge["tool"] not in tools or badge["kind"] not in KIND
                or not re.fullmatch(r"ASSAY-\d{4}-\d{4}", badge["id"])
                or badge["url"] != f"https://assay.chalkbadger.com/assays/{badge['id']}/"):
            raise ValueError
    validate_finding_warnings(data.get("finding_warnings", []), incidents)
    return packages


def validate_finding_warnings(warnings, incidents):
    if not records(warnings, "id"):
        raise ValueError
    seen = set()
    for warning in warnings:
        identifier = warning["id"]
        rules, links = warning["rule_ids"], warning["incidents"]
        if (not re.fullmatch(r"CBW-[0-9]{4}-[0-9]{4}", identifier) or identifier in seen
                or not string_list(rules) or not rules
                or any(not re.fullmatch(r"[a-z][a-z0-9_]*", rule) for rule in rules)
                or not string_list(links)
                or any(link not in incidents or not re.fullmatch(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", link)
                       for link in links)):
            raise ValueError
        seen.add(identifier)


def finding_warnings_by_rule(data):
    by_rule = {}
    for warning in data.get("finding_warnings", ()):
        links = tuple((identifier, data["incidents"][identifier]["url"]) for identifier in warning["incidents"])
        record = (warning["id"], links)
        for rule in dict.fromkeys(warning["rule_ids"]):
            by_rule.setdefault(rule, []).append(record)
    return by_rule


def match_findings(report, by_rule):
    matched = False
    for risk in report["risks"]:
        if warnings := by_rule.get(risk["rule"]):
            risk["_finding_warnings"] = warnings
            matched = True
    return matched


def finding_warning_lines(risk, *, markdown=True, group=None):
    def link(label, url):
        return f"[{label}]({url})" if markdown else f"{label} ({url})"

    warnings = risk.get("_finding_warnings")
    if group:
        warnings = dict.fromkeys(warning for member in group for warning in member.get("_finding_warnings", ()))
    if not warnings:
        return []
    cited = set(risk["incidents"])
    lines = []
    for identifier, incidents in warnings:
        line = f"chalkbadger warning {link(identifier, WARNING_URL + identifier)}."
        new_links = []
        for incident, url in incidents:
            if incident not in cited:
                new_links.append(link(incident, url))
                cited.add(incident)
        if new_links:
            label = "Incident" if len(new_links) == 1 else "Incidents"
            line += f" {label} {', '.join(new_links)}."
        lines.append(line)
    return lines


def package_servers(report):
    return [entry for entry in report["catalog"]
            if entry["kind"] == "MCP server" and not entry["source"].startswith("plugin-")
            and (entry.get("tool") or {}).get("id")]


def prismor_hooks(report):
    hooks = report.get("_hooks", {})
    return [entry for entry in report["catalog"]
            if any(record.get("prismor_installer") for record in hooks.get(entry["id"], {}).get("handlers", ()))]


def version_key(ecosystem, version):
    if ecosystem == "pypi":
        version = version.lower().removeprefix("v").removeprefix("0!")
        if RELEASE.fullmatch(version):
            parts = version.split(".")
            while len(parts) > 1 and not parts[-1].strip("0"):
                parts.pop()
            return tuple(part.lstrip("0") or "0" for part in parts)
    if ecosystem == "npm":
        return version.removeprefix("=").removeprefix("v")
    return version


def listed_release(warning, tool):
    ecosystem = tool["ecosystem"]
    found = version_key(ecosystem, tool["version"])
    return any(found == version_key(ecosystem, version) for version in warning["versions"])


def lower_bound_warning_state(warning, ecosystem, bound):
    release, exclusive = bound
    fixed, versions = warning["fixed"], warning["versions"]
    pattern = PYPI_EXACT
    if ecosystem == "npm":
        pattern = NPM_EXACT
        fixed = version_key(ecosystem, fixed) if fixed else None
        versions = [version_key(ecosystem, version) for version in versions]
    if fixed and not pattern.fullmatch(fixed):
        fixed = None
    excluded_orders = (-1, 0) if exclusive else (-1,)
    for version in versions:
        if not pattern.fullmatch(version) or compare_with_release(ecosystem, version, release) not in excluded_orders:
            return "unknown"
    affected = warning.get("affected") if warning["complete"] else None
    if lower_bound_excludes_warning(ecosystem, bound, fixed, affected):
        return "not affected"
    return "unknown"


def warning_state(warning, tool):
    if bound := configured_lower_bound(tool):
        return lower_bound_warning_state(warning, tool["ecosystem"], bound)
    if tool["pin"] != "exact" or not tool["version"]:
        return "unknown"
    if listed_release(warning, tool):
        return "affected"
    fixed = warning["fixed"]
    if fixed:
        ecosystem, version = tool["ecosystem"], tool["version"]
        if (version_key(ecosystem, version) == version_key(ecosystem, fixed)
                or compare_with_release(ecosystem, version, fixed) in (0, 1)):
            return "not affected"
    if matches_affected_range(tool, warning.get("affected")):
        return "affected"
    if warning["complete"]:
        return "not affected"
    return "unknown"


def match(entry, data, packages):
    tool = entry["tool"]
    package = catalog_key(tool["ecosystem"], tool["package"])
    tool_id = packages.get(package)
    if tool_id is None:
        return
    warnings = [
        {**{key: warning[key] for key in ("id", "title", "scope", "status", "action", "url", "versions", "fixed", "affected")
            if key in warning},
         "state": warning_state(warning, tool),
         "incidents": [{"id": incident, "title": data["incidents"][incident]["title"],
                        "url": data["incidents"][incident]["url"]} for incident in warning["incidents"]]}
        for warning in data["warnings"] if package_key(warning["package"]) == package
    ]
    badges = assay_badges(data, tool_id)
    if warnings or badges:
        entry["chalkbadger"] = {"warnings": warnings, "assays": badges}


def assay_badges(data, tool_id):
    return [
        {**{key: badge[key] for key in ("id", "tested", "message", "status", "url")}, "kind": KIND[badge["kind"]]}
        for badge in data["assays"] if badge["tool"] == tool_id
    ]


BLOCK = ('In user settings.json, add `{"serverCommand": ["COMMAND", "ARG", "..."]}` to `deniedMcpServers`. '
         "Copy this server’s `command` followed by every `args` item in order. "
         "The block starts next session across projects. It cannot undo code that already ran. "
         "A changed command or argument gets past it.")


def block_warning(entry):
    return next((warning for warning in entry.get("chalkbadger", {}).get("warnings", ())
                 if warning["status"] == "Open" and warning["state"] == "affected"), None)


def check(runs, *, selected=None, download=False):
    targets, findings_only = [], []
    for report, _ in runs:
        entries = package_servers(report)
        hooks = prismor_hooks(report)
        if entries or hooks or selected is not None or download:
            targets.append((report, entries, hooks))
        elif report["risks"]:
            findings_only.append(report)
    if not targets and not findings_only:
        return
    bundled = Path(__file__).parent / FILENAME
    path = Path(selected) if selected is not None else bundled
    metadata = {
        "source": "download" if download else "file" if selected is not None else "bundled",
        "location": URL if download else "".join(
            character if character.isprintable() else ascii(character)[1:-1] for character in path.name),
    }
    for report, _, _ in targets:
        report["chalkbadger_data"] = metadata
    try:
        if download:
            raw = fetch()
        elif selected is not None:
            raw = verified_payload(read(path, SIGNED_LIMIT))
        else:
            raw = read(bundled)
        data, published, packages = parse(raw)
        metadata.update(published=published.isoformat(), revision=data["revision"])
        if selected is not None or download:
            try:
                _, bundled_date, _ = parse(read(bundled))
            except DataError as error:
                raise DataError(f"could not check the bundled copy's publication date ({error})") from error
            if published < bundled_date:
                raise DataError(f"published {published.isoformat()}, before the bundled copy ({bundled_date.isoformat()})")
    except DataError as error:
        gap = f"{GAP_PREFIX}{metadata['location']}: {error}. Package matches were not checked."
        for report, _, _ in targets:
            report["inspection_gaps"].append(gap)
        return
    by_rule = finding_warnings_by_rule(data)
    if by_rule:
        for report, _, _ in targets:
            match_findings(report, by_rule)
        for report in findings_only:
            if match_findings(report, by_rule):
                report["chalkbadger_data"] = metadata
    for report, entries, hooks in targets:
        eligible = set(report.get("_blockable", ()))
        offers = {}
        affected = {}
        for entry in entries:
            match(entry, data, packages)
            for item in entry.get("chalkbadger", {}).get("warnings", ()):
                if item["state"] == "affected":
                    affected.setdefault(entry["id"], []).append(item)
            if entry["id"] in eligible and (warning := block_warning(entry)):
                warning["block"] = BLOCK
                offers[entry["id"]] = warning["id"]
        if uncertain := report.get("_uncertain_mcp_disables"):
            report["_possible_warnings"] = [item for key in uncertain if key not in report["_configured_blocks"]
                                            for item in affected.get(key, ()) if item["status"] == "Open"]
        for risk in report["risks"]:
            if risk["rule"] != "configured_program":
                continue
            if risk["entry"] in affected:
                risk["_server_warnings"] = affected[risk["entry"]]
            if risk["entry"] in offers:
                risk["_block"] = f'{offers[risk["entry"]]}: {BLOCK}'
        if hooks and (badges := assay_badges(data, "prismor")):
            for entry in hooks:
                entry["chalkbadger"] = {"assays": badges}


def markdown_text(value):
    return escape(value, quote=False).replace("[", "&#91;").replace("]", "&#93;").replace(
        "`", "&#96;").replace("*", "&#42;")


def server_lines(entry):
    details = entry.get("chalkbadger")
    if details is None:
        return []
    lines = []
    for warning in details.get("warnings", ()):
        state = warning["state"]
        if state == "affected":
            if "affected" in warning and not listed_release(warning, entry["tool"]):
                state = f"Affected: `{warning['affected']}`"
            else:
                state = "Affected: " + markdown_text(", ".join(warning["versions"]))
        elif state == "not affected":
            state = "Not affected"
        elif entry["tool"]["pin"] != "exact":
            state = "Can't tell because the version isn't pinned"
        else:
            state = "Can't tell from the listed releases"
        fixed = f" First fixed release: {warning['fixed']}." if warning["fixed"] else ""
        lines.append(f"  - chalkbadger warning [{warning['id']}]({warning['url']}): "
                     f"{markdown_text(warning['title'])}. {state}.{markdown_text(fixed)} "
                     f"Scope: {markdown_text(warning['scope'])}. {markdown_text(warning['action'])}")
        if "block" in warning:
            lines.append("    - " + warning["block"])
        for incident in warning["incidents"]:
            lines.append(f"  - Incident [{markdown_text(incident['id'])}]({incident['url']}): "
                         f"{markdown_text(incident['title'])}")
    for badge in details["assays"]:
        lines.append(f"  - Assay badge [{badge['id']}]({badge['url']}): {badge['kind']}, "
                     f"tested on {markdown_text(badge['tested'])} ({markdown_text(badge['status'])}). "
                     f"{markdown_text(badge['message'])}")
    return lines


def provenance_lines(report):
    metadata = report.get("chalkbadger_data")
    if not metadata or "published" not in metadata or any(
            gap.startswith(GAP_PREFIX) for gap in report["inspection_gaps"]):
        return []
    if metadata["source"] == "bundled":
        source = "bundled with this release"
    elif metadata["source"] == "download":
        source = f"downloaded from [{SIGNED_FILENAME}]({URL}) for this run"
    else:
        source = f"from {markdown_text(metadata['location'])}"
    return [f"Matched against chalkbadger data published {metadata['published']}, {source}.", ""]
