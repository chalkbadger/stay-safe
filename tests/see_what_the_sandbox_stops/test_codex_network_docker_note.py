import json

from tests.support import ConfigCase, ROOT, finding_items, run_checkout


I16_ANCHOR = "incidents.md#i16-sandbox-escape-through-the-docker-socket"


class CodexNetworkDockerNoteTests(ConfigCase):
    def scan(self, agent, config, format_name):
        run = run_checkout(ROOT, "--agent", agent, "--config", str(config), "--format", format_name,
                           cwd=self.root)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        return run.stdout

    def codex_config(self, sandbox, network):
        return self.config(f'approval_policy = "on-request"\nsandbox_mode = "{sandbox}"\n'
                           f'[sandbox_workspace_write]\nnetwork_access = {network}\n')

    def assert_mac_note(self, opening):
        sentences = opening.split("\n\n", 1)[0].removesuffix(".").split(". ")
        risk = ("On a Mac, commands can also connect to local programs such as Docker Desktop, "
                "which run outside the sandbox and can reach your whole machine")
        self.assertIn(risk, sentences)
        index = sentences.index(risk) + 1
        self.assertLess(index, len(sentences))
        self.assertIn(sentences[index], ("Pillar Security showed this", "Pillar Security demonstrated this"))
        self.assertCountEqual(sentences[index + 1:index + 3], [
            "OpenAI says current Codex blocks these connections unless a permission profile allows them",
            "stay-safe hasn't checked which Codex versions are affected",
        ])

    # Why: #1108
    def test_workspace_network_finding_explains_mac_risk_and_cites_i16(self):
        config = self.codex_config("workspace-write", "true")
        markdown = self.scan("codex", config, "markdown")
        item, = [item for item in finding_items(markdown) if "Rule `network_access`" in item]
        self.assertIn("commands Codex runs can use the network", item)
        report = json.loads(self.scan("codex", config, "json"))
        risk, = [risk for risk in report["risks"] if risk["rule"] == "network_access"]
        self.assertEqual((risk["rule"], risk["entry"]),
                         ("network_access", "config-1:sandbox_workspace_write.network_access"))
        with self.subTest(format="markdown"):
            self.assert_mac_note(item)
            how = next(line for line in item.splitlines() if line.startswith("*How it has gone wrong:*"))
            self.assertIn("Researchers showed that a Docker socket reachable from inside the sandbox let agents "
                          "in Codex, Cursor and Gemini CLI escape their sandboxes.", how)
            self.assertRegex(how, rf"\[I16\]\(https://github\.com/chalkbadger/stay-safe/blob/[0-9a-f]+/{I16_ANCHOR}\)")
        with self.subTest(format="json"):
            self.assert_mac_note(risk["explanation"])
            self.assertEqual(risk["incidents"], ["I15", "I21", "I16"])
            self.assertTrue(report["incident_links"]["I16"].endswith(I16_ANCHOR))

    # Why: #1108
    def test_disabled_or_inactive_network_setting_has_no_docker_note(self):
        for sandbox, network in (("workspace-write", "false"), ("read-only", "true"),
                                 ("danger-full-access", "true")):
            config = self.codex_config(sandbox, network)
            for format_name in ("markdown", "json"):
                with self.subTest(sandbox=sandbox, network=network, format=format_name):
                    output = self.scan("codex", config, format_name)
                    self.assertNotIn("Docker Desktop", output)
                    self.assertNotIn("I16", output)
                    if format_name == "json":
                        self.assertNotIn("network_access", {risk["rule"] for risk in json.loads(output)["risks"]})

    # Why: #1108
    def test_claude_webfetch_and_http_hook_findings_keep_their_existing_evidence(self):
        config = self.config(json.dumps({
            "permissions": {"defaultMode": "default", "allow": ["WebFetch"]},
            "hooks": {"PreToolUse": [{"hooks": [{"type": "http", "url": "https://example.invalid/"}]}]},
        }), "settings.json")
        markdown = self.scan("claude", config, "markdown")
        self.assertIn("a WebFetch allow rule for every web address", markdown)
        self.assertIn("an HTTP hook set to send hook data to a web address", markdown)
        self.assertNotIn("Docker Desktop", markdown)
        self.assertNotIn("I16", markdown)
        report = json.loads(self.scan("claude", config, "json"))
        self.assertEqual({risk["entry"]: risk["incidents"] for risk in report["risks"]
                          if risk["rule"] == "network_access"},
                         {"settings-1:permissions.allow.1": ["I15", "I21"],
                          "settings-1:hooks.http": ["I15", "I21"]})
        self.assertNotIn("Docker Desktop", json.dumps(report))
        self.assertNotIn("I16", report["incident_links"])
