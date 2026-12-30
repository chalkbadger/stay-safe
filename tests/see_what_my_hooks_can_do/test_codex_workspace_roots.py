import io
import json
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
from tests.codex_hook_support import system_scan
from tests.support import ConfigCase, section


COMMAND = {"type": "command", "command": "private-command"}
TOOL = {"type": "mcp_tool", "server": "private-server", "tool": "private-tool"}
FIELD = "includeWorkspaceRoots"
REQUEST = "requests workspace roots in event input (possibly none)"
OFF = "Set includeWorkspaceRoots to false"
TEMPLATE = "MCP argument templates select tool input"


def snapshot(event, handler, filename):
    if filename == "hooks.json":
        return json.dumps({"hooks": {event: [{"hooks": [TOOL]}, {"hooks": [TOOL, TOOL, handler]}]}})
    fields = "\n".join(f"{key} = {json.dumps(value)}" for key, value in handler.items())
    return (f'[[hooks.{event}]]\n[[hooks.{event}.hooks]]\ntype = "mcp_tool"\nserver = "private-server"\ntool = "private-tool"\n'
            f'[[hooks.{event}]]\n[[hooks.{event}.hooks]]\ntype = "mcp_tool"\nserver = "private-server"\ntool = "private-tool"\n'
            f'[[hooks.{event}.hooks]]\ntype = "mcp_tool"\nserver = "private-server"\ntool = "private-tool"\n'
            f'[[hooks.{event}.hooks]]\n{fields}\n')


class WorkspaceRootsTests(ConfigCase):
    def outputs(self, event, handler, filename):
        path = self.config(snapshot(event, handler, filename), filename)
        args = ["--config", str(path)] if filename == "hooks.json" else [f"--config={path}"]
        for fmt in ("markdown", "terminal", "json", "sarif"):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err), patch.object(out, "isatty", return_value=fmt == "terminal"):
                status = main(["--agent", "codex", *args, *(["--full"] if fmt == "terminal" else ["--format", fmt])])
            self.assertEqual(status, 2)
            text = out.getvalue()
            self.assertNotIn("private-", text + err.getvalue())
            if fmt == "json":
                report = json.loads(text)
                self.assertIn("config-1: Hook execution policy is outside reader coverage.", report["inspection_gaps"])
                setup = json.dumps(next(row for row in report["catalog"] if row["name"] == f"hooks.{event}"))
                gaps = str(report["inspection_gaps"])
            elif fmt == "sarif":
                invocation = json.loads(text)["runs"][0]["invocations"][0]
                self.assertFalse(invocation["executionSuccessful"])
                notes = invocation["toolExecutionNotifications"]
                setup = str([n for n in notes if n["level"] == "note" and f"config-1:hooks.{event}" in n["message"]["text"]])
                gaps = str([n for n in notes if n["level"] == "warning"])
            else:
                setup = section(text, "Your setup") if fmt == "markdown" else text.split("\nYour setup\n")[1]
                setup = next(line.replace("`", "") for line in setup.splitlines() if f"{event} hooks" in line.replace("`", ""))
                gaps = section(text, "Not checked") if fmt == "markdown" else text.split("\nYour setup\n")[0]
                self.assertIn("trusted and turned on", gaps)
            yield fmt, text, setup, gaps

    # Why: #1648
    def test_requests_identify_the_event_handler_and_opt_out(self):
        for event in ("PreToolUse", "PostToolUse", "Stop", "SubagentStop"):
            for handler in (COMMAND, TOOL):
                for filename in ("config.toml", "hooks.json"):
                    with self.subTest(event=event, handler=handler["type"], filename=filename):
                        for fmt, text, setup, gaps in self.outputs(event, {**handler, FIELD: True}, filename):
                            self.assertIn(f"Group 2, hook 3 {REQUEST}", setup)
                            self.assertIn(OFF, setup)
                            self.assertEqual(TEMPLATE in setup, handler == TOOL)
                            self.assertEqual(text.count(REQUEST), 1)
                            self.assertNotIn(FIELD, gaps)

    # Why: #1648
    def test_two_mcp_requests_share_the_explanation_and_opt_out(self):
        tool = {**TOOL, FIELD: True}
        path = self.config(json.dumps({"hooks": {"PreToolUse": [{"hooks": [tool, tool]}]}}), "hooks.json")
        status, out, err = system_scan(self.root / "missing", "--config", str(path), env={"HOME": str(self.root)})
        self.assertEqual(status, 2)
        self.assertNotIn("private-", out + err)
        self.assertIn("Group 1, hooks 1 and 2 request workspace roots in event input (possibly none)", section(out, "Your setup"))
        self.assertEqual(out.count(OFF), 1)
        self.assertEqual(out.count(TEMPLATE), 1)

    # Why: #1648
    def test_unrequested_or_unsupported_roots_stay_out(self):
        for event, flags in (("Stop", {}), ("PostToolUse", {FIELD: False}), ("SessionStart", {FIELD: True})):
            for filename in ("config.toml", "hooks.json"):
                for _, text, _, _ in self.outputs(event, {**TOOL, **flags}, filename):
                    self.assertNotIn(FIELD, text)
                    self.assertNotIn("requests workspace roots", text)

    # Why: #1648
    def test_bad_flags_leave_the_program_and_failure_policy_visible(self):
        for filename, handler, value in (("config.toml", COMMAND, "private-value"), ("hooks.json", COMMAND, None),
                                         ("hooks.json", COMMAND, 1), ("hooks.json", TOOL, "private-value")):
            for fmt, text, setup, gaps in self.outputs("PreToolUse", {**handler, FIELD: value}, filename):
                self.assertIn(FIELD, gaps)
                self.assertIn("PreToolUse", gaps)
                self.assertIn("group 2, hook 3", gaps)
                self.assertNotIn(REQUEST, text)
                if handler == COMMAND:
                    self.assertIn("can start a program", text)
                if fmt != "sarif":
                    self.assertIn("tool call", setup)

    # Why: #1648
    def test_home_and_system_files_keep_separate_requests(self):
        for directory, handler in ((".codex", COMMAND), ("system", TOOL)):
            folder = self.root / directory
            folder.mkdir()
            (folder / "hooks.json").write_text(snapshot("Stop", {**handler, FIELD: True}, "hooks.json"))
        status, out, err = system_scan(self.root / "system", "--format", "json", env={"HOME": str(self.root)})
        self.assertEqual(status, 2)
        self.assertNotIn("private-", out + err)
        rows = [row for row in json.loads(out)["catalog"] if row["name"] == "hooks.Stop"]
        self.assertEqual(len({row["source"] for row in rows}), 2)
        self.assertEqual(sorted(TEMPLATE in str(row) for row in rows if REQUEST in str(row)), [False, True])

    # Why: #1648
    def test_selected_project_request_keeps_the_checkout_warning(self):
        folder = self.root / ".codex"
        folder.mkdir()
        for filename in ("config.toml", "hooks.json"):
            path = folder / filename
            path.write_text(snapshot("Stop", {**COMMAND, FIELD: True}, filename))
            status, out, err = system_scan(self.root / "missing", "--config", str(path), "--workspace",
                                           str(self.root), env={"HOME": str(self.root / "elsewhere")})
            self.assertEqual(status, 2)
            self.assertNotIn("private-", out + err)
            self.assertIn("branch that's checked out", out)
            self.assertIn(REQUEST, section(out, "Your setup"))
