import ast
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stay_safe import codex, report
from tests.codex_requirements import RequirementsCase
from tests.support import section


class CodexGapGuidanceTests(unittest.TestCase):
    # Why: #1331, #1335, #1349, #958, #1645, #1646, #1648, #1851
    def test_codex_reader_gaps_get_guidance(self):
        calls = set()
        emitted = set()
        original_gap = codex.Reader.gap

        def capture(reader, message, *settings):
            calls.add(sys._getframe(1).f_lineno)
            emitted.add(message)
            original_gap(reader, message, *settings)

        with TemporaryDirectory() as temp, patch.object(codex.Reader, "gap", capture):
            root = Path(temp).resolve()
            demo_url = "https://example.invalid"
            mcp = {
                "malformed": {"enabled": "false", "command": "example", "url": demo_url},
                "private name": {"enabled": "true"},
                "stdio": {"command": "example", **dict.fromkeys((*codex.MCP_HTTP_AUTH_FIELDS, "http_headers_helper"), "x")},
                "http": {"url": demo_url, **dict.fromkeys(codex.MCP_STDIO_FIELDS, "x")},
                "bearer": {"url": demo_url, "bearer_token": "sample"},
                "bad_map": {"url": demo_url, "http_headers": {"accept": False}},
                "headers": {"url": demo_url, "http_headers": {"accept": "text/plain"}},
                "bad_helper": {"url": demo_url, "http_headers_helper": False},
                "missing_helper": {"url": demo_url, "http_headers_helper_env_vars": ["EXAMPLE"]},
                "bad_names": {"url": demo_url, "http_headers_helper": str(root / "helper"),
                              "http_headers_helper_env_vars": [""]},
                "codex_apps": {"command": "example"},
                "env": {"command": "example", "env": {"EXAMPLE": "sample"}, "environment_id": "other"},
                "tools": {"url": demo_url, "enabled_tools": ["bad name"], "disabled_tools": False,
                          "default_tools_approval_mode": False, "tools": {"demo": {"approval_mode": False}}},
            }
            for data in (
                {},
                {"default_permissions": ":workspace"},
                {"approval_policy": "untrusted", "shell_environment_policy": False, "profiles": {}},
                {"approval_policy": False, "approvals_reviewer": False, "default_permissions": "example",
                 "sandbox_mode": False, "sandbox_workspace_write": {"writable_roots": False, "exclude_slash_tmp": "false"},
                 "windows": {"sandbox": "elevated"}, "permissions": {"example": {"filesystem": {"example": "deny"}}},
                 "shell_environment_policy": {"inherit": False, "ignore_default_excludes": "", "include_only": []},
                 "projects": {"one": {"trust_level": "untrusted"}, "two": False}, "profiles": {"demo": {}, "bad": False},
                 "model_provider": False, "openai_base_url": False, "notify": False, "web_search": False, "features": {"apps": "true"},
                 "hooks": {"SessionStart": False, "SessionEnd": [False]}, "apps": {"_default": False},
                 "plugins": {}, "unrecognized": False, "otel": {"headers_helper": "example"},
                 "mcp_servers": {"invalid": False}},
                {"sandbox_workspace_write": {"network_access": "yes"},
                 "apps": {"demo": {"enabled": "yes", "zzz": 1}}},
                {"profile": "old", "profiles": False, "sandbox_mode": "danger-full-access", "web_search": "cached"},
                {"model_providers": {"relay": {"gateway_oauth": {"openai_delivery": {}}}}},
                {"profile": False, "model_provider": "demo",
                 "model_providers": {
                     "demo": {"base_url": False, "usage_url": False, "auth": {}, "env_key": "EXAMPLE", "requires_openai_auth": "false",
                              "aws": {"credential_export": "example", "auth_refresh": "example"},
                              "gateway_oauth": {"credential_export": "example"}},
                     "amazon-bedrock": {"auth": {}, "aws": {"credential_export": "example", "profile": "demo"},
                                        "supports_websockets": True},
                     "private provider": {"requires_openai_auth": "false"},
                 },
                 "apps": {"_default": {"default_tools_approval_mode": False},
                          "demo": {"links": {"demo": {}}, "approvals_reviewer": "auto_review", "open_world_enabled": "true",
                                   "tools": {"demo": {"approvals_reviewer": "guardian_subagent", "enabled": "true"}}},
                          "invalid": {"approvals_reviewer": False}}},
            ):
                codex.Reader("config-1").read(data)

            codex.Reader("config-1").mcp({"mcp_servers": mcp})
            project = codex.Reader("config-1")
            project.project_only_config = True
            project.read({"notify": ["example"]})
            project.mcp({"mcp_servers": {"demo": mcp["missing_helper"]}})
            codex.Reader("config-1", check_header_credentials=True).mcp({"mcp_servers": {"headers": mcp["headers"]}})
            matcher = ("url", {"match": "regex", "expression": "sample.*"})
            codex.Reader("config-1", mcp_allowlist={"demo": matcher}).mcp({"mcp_servers": {"demo": {"url": demo_url}}})

            for background in (False, True):
                reader = codex.Reader("config-1")
                reader.project_config = codex.UNKNOWN
                reader.hooks({"hooks": {"PreToolUse": [{"hooks": [
                    {"type": "command", "command": "example", "async": background, "onFailure": "invalid"}
                ]}]}})
            codex.Reader("config-1").read_hooks_file({"hooks": [], "description": []})
            codex.Reader("config-1").read_hooks_file({"hooks": {"Stop": [{"hooks": [
                {"type": "command", "command": "example", "includeWorkspaceRoots": "invalid"}
            ]}]}})

            target = root / ".codex"
            codex.Reader("config-1").writable_roots([str(target)], False)
            reader = codex.Reader("config-1", root)
            reader.writable_roots([str(target)], True)
            reader.writable_roots([str(root.parent)], False)
            reader.project_config = codex.UNKNOWN
            reader.writable_roots([str(target)], True)
            with patch.object(codex, "directory_identity", return_value=codex.UNKNOWN), patch.dict(codex.os.environ, {"HOME": ""}):
                reader.writable_roots(["~/demo"], False)
            with patch.object(codex, "codex_home_override", return_value=target):
                reader.writable_roots([str(target), str(target)], False)
            with patch.object(codex, "codex_home_override", return_value=root / "missing"), patch.object(
                    codex, "directory_identity", side_effect=[(1, 2), codex.UNKNOWN]):
                reader.writable_roots([str(target)], False)

            config, hooks = root / "config.toml", root / "hooks.json"
            codex.read_file(config, "config-1")
            codex.read_file(hooks, "config-1", discovered=True)
            for path, contents, discovered in (
                (config, b"x" * (codex.MAX_BYTES + 1), False), (config, b"\xff", False),
                (config, b"[", False), (config, b"\xff", True),
                (config, b"goals.max_goal_token_budget = 0\ngoals.extra = true\n", False),
                (hooks, b"{", False), (hooks, b"{", True),
            ):
                path.write_bytes(contents)
                codex.read_file(path, "config-1", discovered=discovered)
            for error in (OSError(codex.errno.ELOOP, "sample"), PermissionError("sample")):
                with patch.object(codex, "open_input", side_effect=error):
                    for discovered in (False, True):
                        codex.read_file(config, "config-1", discovered=discovered)
            with patch.object(codex.stat, "S_ISREG", return_value=False):
                codex.read_file(config, "config-1")

        tree = ast.parse(Path(codex.__file__).read_text(encoding="utf-8"))
        gap_sites = [node for node in ast.walk(tree)
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "gap"]
        unexercised = [node.lineno for node in gap_sites if calls.isdisjoint(range(node.lineno, node.end_lineno + 1))]
        self.assertEqual(unexercised, [], "Unexercised codex.py gap emitters")
        missing = set()
        for message in emitted:
            problems, unchecked = report.report_problems([f"config-1: {message}"])
            if unchecked:
                rendered, = unchecked
                if "Review this part of your setup yourself." in report.gap(rendered, set(), {}):
                    missing.add(message)
            elif report.cell(message) in problems["config-1"]:
                missing.add(message)
        self.assertEqual(missing, set())


class CodexRegexMatcherGuidanceTests(RequirementsCase):
    # Why: #1335
    def test_regex_matcher_gap_names_the_server_and_gives_a_next_step(self):
        with self.settings.open("a", encoding="utf-8") as settings:
            settings.write('[mcp_servers.demo]\nurl = "https://example.invalid"\n')
        self.requirements.write_text(
            '[mcp_servers.demo]\nidentity = { url = { match = "regex", expression = "sample.*" } }\n',
            encoding="utf-8",
        )
        unchecked = section(self.scan("markdown", expected_status=2), "Not checked")
        self.assertIn("**Not checked: whether `/etc/codex/requirements.toml` allows the `demo` MCP server.**", unchecked)
        self.assertIn("*What to do:* Check with your administrator whether the regex allows this server's command or URL, "
                      "then rerun stay-safe.", unchecked)
        self.assertNotIn("Review this part of your setup yourself.", unchecked)
