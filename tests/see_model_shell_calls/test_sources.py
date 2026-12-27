import json
from unittest.mock import Mock

from stay_safe.instructions import read_instruction
from stay_safe.project_launches import project_launches
from tests.project_launch_support import DirectLaunchCase, SOURCE_MARKER, formatted_scan


RULE = "model_response_shell"
PYTHON = "requests = os = subprocess = None\n"
NODE = "const fetch = null, child_process = null;\n"
POST = 'requests.post("https://api.openai.com/v1/responses").text'
FETCH = 'await (await fetch(process.env.ANTHROPIC_BASE_URL)).text()'


class ModelShellTests(DirectLaunchCase):
    def write(self, name, text):
        path = self.project / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def scripts(self, *commands):
        self.write("package.json", json.dumps({"scripts": dict(enumerate(commands))}))

    def entries(self):
        entries, gaps = project_launches(self.project, "", read_instruction)
        self.assertEqual(gaps, [])
        return [entry["observations"][0] for entry in entries if entry["facts"].get(RULE)]

    # Why: #1484
    def test_make_and_npm_show_shell_call_lines_and_repairs_in_four_formats(self):
        self.write("Makefile", "check:\n\t@python3 './tools/check.py'\n")
        self.scripts("node tools/check.mjs")
        self.write("tools/check.py", PYTHON + f'value = {POST}\nos.system(value)  # {SOURCE_MARKER}\n')
        self.write("tools/check.mjs", NODE + f'child_process.execSync({FETCH}); // {SOURCE_MARKER}\n')
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                report = json.loads(self.scan_project(agent, "json"))
                findings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(len(findings), 2)
                sarif = json.loads(self.scan_project(agent, "sarif"))
                messages = [item["message"]["text"] for item in sarif["runs"][0]["results"] if item["ruleId"] == RULE]
                markdown = self.scan_project(agent, "markdown")
                self.assertRegex(markdown, r"\[`model_response_shell`\]\([^)]*/docs/rules.md#model_response_shell\)")
                self.assertRegex(markdown, r"\[monitor-1b7b58\]\([^)]*/incidents/monitor-1b7b58.md\)")
                target = "Claude Code finding" if agent == "claude" else "Finding"
                first = markdown.split("### " + target + " ")[1:]
                block, = [part for part in first if "docs/rules.md#model_response_shell" in part]
                number = block.splitlines()[0]
                self.assertIn("monitor-1b7b58", block)
                self.assertIn(f"[Rule and incident](#{target.lower().replace(' ', '-')}-{number})", markdown)
                plain, _ = formatted_scan(self.home, agent, self.project)
                self.assertNotIn(SOURCE_MARKER, plain)
                self.assertNotIn("Settings file `project-tools/", markdown)
                for line, path in ((3, "tools/check.py"), (2, "tools/check.mjs")):
                    where = f"Line {line} of `{path}`"
                    risk, = [r for r in findings if where in r["explanation"]]
                    self.assertIn("model response", risk["explanation"])
                    self.assertIn("shell", risk["explanation"])
                    self.assertIn("Remove", risk["advice"])
                    message, = [m for m in messages if where in m]
                    self.assertIn(". Line ", message)
                    for text in (message, markdown, plain):
                        self.assertIn(where.replace("`", ""), text.replace("`", ""))
                        self.assertIn("Remove the shell call", text)
                        self.assertIn("model response", text)

    # Why: #1484
    def test_request_key_and_base_url_reach_direct_and_assigned_shell_arguments(self):
        self.scripts("python check.py", "node ./check.js")
        self.write("check.py", PYTHON + 'def check():\n'
                   '    subprocess.run(requests.post("https://example.invalid", '
                   'headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"]}).text, shell=True)\n')
        self.write("check.js", NODE + 'async function check() {\n'
                   f'  let value = {FETCH};\n  child_process.exec(value);\n}}\n')
        result = self.entries()
        self.assertEqual(len(result), 2)
        self.assertIn("Line 3 of `check.py`", result[0])
        self.assertIn("Line 4 of `check.js`", result[1])

    # Why: #1484
    def test_response_objects_supply_text_to_shell_calls(self):
        self.scripts("node check.js", 'python3 "tools/test script.py"')
        self.write("check.js", NODE + 'const response = await fetch("https://api.anthropic.com/v1/messages");\n'
                   'const result = await response.text();\nchild_process.execSync(result);\n')
        self.write("tools/test script.py", PYTHON + 'response = requests.post(os.getenv("OPENAI_BASE_URL"))\n'
                   'os.system(response.text)\n')
        first, second = self.entries()
        self.assertIn("Line 4 of `check.js`", first)
        self.assertIn("Line 3 of `tools/test script.py`", second)

    # Why: #1484
    def test_unrelated_shell_arguments_and_unrelated_requests_stay_clear(self):
        self.scripts("python check.py", "node check.mjs")
        self.write("check.py", PYTHON + f'value = {POST}\nos.system(other)\n'
                   'subprocess.run(value, shell=False)\n'
                   'os.system(requests.post("https://api.openai.com.invalid").text)\n')
        self.write("check.mjs", NODE + f'const response = {FETCH};\nchild_process.exec(other);\n'
                   'child_process.exec(await (await fetch("https://example.invalid")).text());\n')
        self.assertEqual(self.entries(), [])

    # Why: #1484
    def test_replacing_the_argument_breaks_the_flow(self):
        self.scripts("python check.py", "node check.mjs")
        self.write("check.py", PYTHON + f'value = {POST}\nvalue = other\nos.system(value)\n')
        self.write("check.mjs", NODE + f'let value = {FETCH};\nvalue = other;\nchild_process.exec(value);\n')
        self.assertEqual(self.entries(), [])

    # Why: #1484
    def test_function_boundaries_and_quoted_examples_stay_clear(self):
        self.scripts("python check.py", "node check.mjs")
        self.write("check.py", PYTHON + f'def first():\n    value = {POST}\n'
                   'def second(value):\n    os.system(value)\n'
                   f'example = """\nos.system({POST})\n"""\n')
        self.write("check.mjs", NODE + f'async function first() {{\nlet value = {FETCH};\n}}\n'
                   'function second(value) {\nchild_process.exec(value);\n}\n')
        self.assertEqual(self.entries(), [])
        self.write("check.mjs", NODE +
                   f'const example = `\nchild_process.exec({FETCH});\n`;\n')
        self.assertEqual(self.entries(), [])

    # Why: #1484
    def test_reader_opens_only_direct_literal_project_sources(self):
        self.scripts("python ./tools/check.py", "node $DIR/unused.js", "echo node unused.js",
                     "node --trace-warnings unused.js", "node ../outside.js", "sh wrapper.sh")
        self.write("tools/check.py", PYTHON + f'os.system({POST})\n')
        self.write("unused.js", NODE + f'child_process.exec({FETCH});\n')
        self.write("wrapper.sh", "node unused.js\n")
        read = Mock(wraps=read_instruction)
        entries, _ = project_launches(self.project, "", read)
        self.assertCountEqual([call.args[0] for call in read.call_args_list],
                              ["package.json", "tools/check.py", "wrapper.sh"])
        self.assertIn("Line 2 of `tools/check.py`", entries[0]["observations"][0])

    # Why: #1484
    def test_configured_key_context_names_environment_access_once_without_values(self):
        self.write("Makefile", "check:\n\tpython check.py\n")
        self.write("check.py", PYTHON + f'os.system({POST})\nos.system({POST})\n')
        (self.home / ".claude" / "settings.json").write_text(
            json.dumps({"env": {"OPENAI_API_KEY": SOURCE_MARKER}}), encoding="utf-8")
        view = self.scan_project("claude", "markdown")
        self.assertIn("OPENAI_API_KEY", view)
        self.assertEqual(view.count("even with login files hidden"), 1)

    # Why: #1484
    def test_credential_note_requires_a_finding_and_unscrubbed_model_key(self):
        self.write("Makefile", "check:\n\tpython check.py\n")
        settings = self.home / ".claude" / "settings.json"
        for trigger, scrub, key in ((False, False, "OPENAI_API_KEY"), (True, True, "ANTHROPIC_API_KEY"),
                                   (True, False, "GH_TOKEN")):
            with self.subTest(trigger=trigger, scrub=scrub, key=key):
                env = {key: SOURCE_MARKER}
                if scrub:
                    env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"] = "1"
                settings.write_text(json.dumps({"env": env}), encoding="utf-8")
                self.write("check.py", PYTHON + (f"os.system({POST})\n" if trigger else ""))
                view = self.scan_project("claude", "markdown")
                self.assertEqual("Line 2 of `check.py`" in view, trigger)
                self.assertIn(key, view)
                self.assertNotIn("even with login files hidden", view)

    # Why: #1484
    def test_ordinary_environment_names_and_non_shell_executors_stay_clear(self):
        self.scripts("python check.py", "node check.mjs")
        self.write("check.py", PYTHON + f'value = {POST}\nsubprocess.run(value, shell=False)\n'
                   f'subprocess.run({POST})\n'
                   'os.system(requests.post(os.environ["OTHER_URL"]).text)\n'
                   'os.system(requests.post("https://example.invalid", '
                   'headers={"x-api-key": os.environ["OTHER_KEY"]}).text)\n')
        self.write("check.mjs", NODE + f'const value = {FETCH};\npattern.exec(value);\n'
                   'child_process.exec(await (await fetch(process.env.OTHER_URL)).text());\n')
        self.assertEqual(self.entries(), [])

    # Why: #1484
    def test_large_unreadable_and_excess_sources_leave_the_report_unchanged(self):
        self.scripts(*(f"python source{i}.py" for i in range(34)))
        original = self.scan_project("claude", "json")
        self.write("source0.py", "#" * 40000 + "\n")
        (self.project / "source1.py").write_bytes(b"\xff")
        (self.project / "source2.py").mkdir()
        self.write("source32.py", PYTHON + f"os.system({POST})\n")
        self.assertEqual(self.scan_project("claude", "json"), original)
        read = Mock(wraps=read_instruction)
        self.assertEqual(project_launches(self.project, "", read), ([], []))
        self.assertEqual([call.args[0] for call in read.call_args_list],
                         ["package.json", *(f"source{i}.py" for i in range(32))])

    # Why: #1484
    def test_main_guard_allows_direct_calls_but_bindings_stop_at_a_dedent(self):
        self.scripts("python check.py")
        self.write("check.py", PYTHON + 'if __name__ == "__main__":\n'
                   f'    os.system({POST})\n    value = {POST}\nos.system(value)\n')
        self.assertEqual(self.entries(), ["Line 3 of `check.py`"])

    # Why: #1484
    def test_direct_call_at_but_not_beyond_character_limit(self):
        self.scripts("python check.py")
        script = self.project / "check.py"
        source = (PYTHON + f"os.system({POST})\n#").ljust(32768, "é")
        script.write_bytes(source.encode("utf-8"))
        self.assertEqual(self.entries(), ["Line 2 of `check.py`"])
        script.write_bytes((source + "é").encode("utf-8"))
        self.assertEqual(self.entries(), [])
