import json
import re
from urllib.parse import unquote_plus

from .provenance import MCP_READ_ONLY_CATALOG, source_bytes
from .urls import split_url

ENV_VALUES = ("true", "false", "on", "off")
INVALID_CATALOG = "The bundled MCP read-only catalog is invalid. Read-only mode was not checked."
KUBECONFIG_TOOL = "configuration_view"
KUBECONFIG_INCIDENT = "https://github.com/containers/kubernetes-mcp-server/issues/1415"
KUBECONFIG_DOCS = ("https://github.com/containers/kubernetes-mcp-server/blob/"
                   "13e7b3f5560d2f5960bc92218f1fc411997e0c4d/docs/configuration.md#tool-filtering")
KUBECONFIG_EVIDENCE = (f"[Upstream issue #1415]({KUBECONFIG_INCIDENT}) reports that an agent used kubeconfig credentials "
                       f"from this tool to change the cluster outside MCP. The [upstream tool documentation]({KUBECONFIG_DOCS}) "
                       "explains which settings register the tool.")


def catalog_key(ecosystem, package):
    if ecosystem == "pypi":
        package = re.sub(r"[-_.]+", "-", package).lower()
    return f"{ecosystem}:{package}"


def kubernetes_package(tool):
    return (tool and tool["id"] and catalog_key(tool["ecosystem"], tool["package"])
            in ("npm:kubernetes-mcp-server", "pypi:kubernetes-mcp-server",
                "docker:quay.io/containers/kubernetes_mcp_server", "docker:ghcr.io/containers/kubernetes-mcp-server"))


def catalog(data):
    entries = json.loads(data)
    return {catalog_key(*key.split(":", 1)): value for key, value in entries.items()}


def load_catalog(gaps):
    data = source_bytes(MCP_READ_ONLY_CATALOG)
    if data is not None:
        try:
            return data, catalog(data)
        except (AttributeError, ValueError):
            gaps.append(INVALID_CATALOG)
    return data, {}


def result(status, message, source):
    return {"status": status, "message": message, "source": source}


def markdown(read_only):
    return f"{read_only['message']} [Source]({read_only['source']})."


def unknown(source, name=None):
    message = "Can't tell whether this config turns on read-only mode."
    if name:
        message += f" Stay-safe couldn't determine `{name}` from the file."
    return result("unknown", message, source)


def remote_result(setting, values):
    name, source = setting["name"], setting["source"]
    if values:
        value = values[0] if len(values) == 1 else None
        enabled = setting["values"].get(value, setting.get("other")) if isinstance(value, str) else None
        if enabled is None:
            return unknown(source, name)
        if enabled:
            return result("on", f"This config turns on read-only mode with `{name}`.", source)
    return result("not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                  f"See the source for how to turn it on with `{name}`.", source)


def remote_header_result(header, headers, headers_from_runtime, header_names_from_runtime, expands_variables):
    name = header["name"].lower()
    if (headers_from_runtime or not isinstance(headers, dict) or not isinstance(header_names_from_runtime, dict)
            or any(key.lower() == name for key in header_names_from_runtime)):
        return unknown(header["source"], header["name"])
    values = [value.strip().lower() if isinstance(value, str) and not (expands_variables and "${" in value) else None
              for key, value in headers.items() if key.lower() == name]
    return remote_result(header, values) if values else None


def remote_status(settings, endpoint, headers, headers_from_runtime, header_names_from_runtime, expands_variables):
    if query := settings.get("query"):
        values = []
        for field in endpoint.query.split("&"):
            name, _, value = field.partition("=")
            if unquote_plus(name) == query["name"]:
                values.append(unquote_plus(value))
        return remote_result(query, values)

    header = settings.get("header")
    configured = (remote_header_result(header, headers, headers_from_runtime, header_names_from_runtime,
                                       expands_variables) if header else None)
    path = settings.get("path")
    if path:
        name, source = path["name"], path["source"]
        if re.fullmatch(path["pattern"], endpoint.path):
            if configured and configured["status"] != "on":
                return unknown(source, name)
            return result("on", f"This config turns on read-only mode with `{name}`.", source)
        if re.fullmatch(path["pattern"], endpoint.path.rstrip("/")):
            return unknown(source, name)
    if header:
        return configured or remote_result(header, [])
    return unknown(path["source"]) if path else None


def remote_endpoint(url):
    if not isinstance(url, str) or re.search(r"[\x00-\x20\x7f\\]", url):
        return None
    try:
        endpoint = split_url(url)
        if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.port == 0:
            return None
    except ValueError:
        return None
    return endpoint


def inspect_remote(entries, url, headers, *, headers_from_runtime=False, header_names_from_runtime=None,
                   expands_variables=False):
    endpoint = remote_endpoint(url) if entries else None
    if endpoint is None:
        return None, None, False

    key = catalog_key("remote", endpoint.hostname)
    settings = entries.get(key, {}).get("remote")
    if not settings:
        return None, None, key not in entries
    tool = {"id": key, "ecosystem": "remote", "package": None, "version": None, "pin": None}
    return tool, remote_status(settings, endpoint, headers, headers_from_runtime,
                               {} if header_names_from_runtime is None else header_names_from_runtime,
                               expands_variables), False


def option_state(args, name, off_value=None):
    state = "absent"
    for index, arg in enumerate(args):
        option, equals, value = arg.partition("=")
        if option == "--no-" + name[2:]:
            return "unknown"
        if option == name:
            if equals and value == off_value:
                state = "off"
                continue
            following = args[index + 1] if index + 1 < len(args) else ""
            if equals or (following.lower() in ENV_VALUES and following != off_value):
                return "unknown"
            state = "present"
    return state


def flag_result(flags, args):
    for flag in flags:
        name, source = flag["name"], flag["source"]
        off = flag.get("off", {})
        state = option_state(args, name, off.get("value"))
        if state == "unknown" or (state == "present" and flag["read_only"] is None):
            return unknown(source, name)
        if state == "off":
            return result("not_turned_on", f"This config turns off read-only mode with `{name}`. "
                          "Omit the value to turn it on.", off["source"])
        if state == "present":
            if flag["read_only"]:
                return result("on", f"This config turns on read-only mode with `{name}`.", source)
            return result("not_turned_on", f"This config turns off read-only mode with `{name}`. "
                          f"Remove `{name}` to use the read-only default.", source)
    return None


def env_result(settings, env):
    if settings and not isinstance(env, dict):
        return unknown(settings[0]["source"])
    enabled, disabled = [], []
    for setting in settings:
        name = setting["name"]
        if name not in env:
            continue
        value = env[name]
        if isinstance(value, str) and setting.get("case_insensitive"):
            value = value.lower()
        values = setting["values"]
        if not isinstance(value, str) or value not in values:
            if setting.get("ignore_unrecognized") and isinstance(value, str) and value and "${" not in value:
                return result("ignored", f"The server ignores this value of `{name}`, leaving read-only mode off. "
                              "See the source for how to turn it on.", setting["ignored_source"])
            return unknown(setting["source"], name)
        if values[value]:
            enabled.append(setting)
        else:
            disabled.append(setting)
    if disabled:
        setting = disabled[0]
        shown = f"`{setting['name']}`"
        if len(disabled) > 1:
            used = ", ".join(f"`{item['name']}`" for item in disabled)
            return result("not_turned_on", f"This config weakens read-only protection with {used}. "
                          "See the source to restore it.", setting["source"])
        if setting.get("scope") == "transactions":
            return result("not_turned_on", f"This config turns off read-only transaction enforcement with {shown}. "
                          "See the source to restore it.", setting["source"])
        return result("not_turned_on", f"This config turns off read-only mode with {shown}. "
                      "See the source for the read-only setting.", setting["source"])
    for setting in enabled:
        if not setting.get("scope"):
            return result("on", f"This config turns on read-only mode with `{setting['name']}`.", setting["source"])
    return None


def docker_environment(options, env):
    if any(option == "--env-file" for option, _ in options):
        return None
    inherited = env if isinstance(env, dict) else {}
    forwarded = {}
    for option, value in options:
        if option in ("-e", "--env"):
            name, equals, literal = value.partition("=")
            forwarded[name] = literal if equals else inherited.get(name)
    return forwarded


def inspect(entries, tool, server_args, env, options):
    if not tool or not tool["id"]:
        return None
    entry = entries.get(catalog_key(tool["ecosystem"], tool["package"]))
    if not entry:
        return None
    flags, settings = entry.get("flags", []), entry.get("env", [])
    if not (flags or settings):
        return None

    if tool["ecosystem"] == "docker":
        if any(option == "--entrypoint" for option, _ in options):
            return unknown(entry["source"])
        env = docker_environment(options, env)
    args = server_args[:server_args.index("--")] if "--" in server_args else server_args
    if flags and any(arg.startswith("${") for arg in args):
        return unknown(entry["source"])
    if string_options := entry.get("string_options"):
        observed = {flag["name"] for flag in flags} | {rule["when_flag"] for rule in entry.get("ignored", [])}
        if any(option in string_options["names"] and following.partition("=")[0] in observed
               for option, following in zip(args, args[1:])):
            return unknown(string_options["source"])
    for rule in entry.get("ignored", []):
        name, when, source = rule["setting"], rule["when_flag"], rule["source"]
        setting, condition = option_state(args, name), option_state(args, when)
        if condition == "unknown" and setting == "present":
            return unknown(source, when)
        if condition == "present" and setting == "present":
            return result("ignored", f"`{name}` doesn't take effect when `{when}` is set.", source)
        if condition == "present" and setting == "absent":
            return result("not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                          f"Remove `{when}` and add `{name}` to turn it on.", source)
    flag = flag_result(flags, args)
    if flag and (entry.get("flag_over_env") or not settings):
        return flag
    if configured := env_result(settings, env):
        return configured
    if flag:
        return flag

    default = entry.get("default")
    if not default:
        return unknown(entry["source"])
    if default["read_only"]:
        return result("on", "Read-only mode is on by default.", default["source"])
    if enabling_flag := next((flag for flag in flags if flag["read_only"]), None):
        return result("not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                      f"Turn it on with `{enabling_flag['name']}`.", enabling_flag["source"])
    for setting in settings:
        if any(setting["values"].values()):
            return result("not_turned_on", "This server has a read-only mode, and this config doesn't turn it on. "
                          f"See the source for how to turn it on with `{setting['name']}`.", setting["source"])
    return unknown(entry["source"])
