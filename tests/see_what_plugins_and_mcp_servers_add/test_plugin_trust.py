from tests.plugin_advice_support import HIDDEN, SHOWN, PluginSwitchCase

TRUST = " Claude Code can run this plugin's hooks in a `claude -p` run without asking you to trust the folder."


class PluginTrustTests(PluginSwitchCase):
    # Why: #545, #1345
    def test_only_a_plugin_the_project_file_turns_on_gets_the_trust_sentence(self):
        other = {"permissions": {"defaultMode": "default"}}
        cases = (("project", None, True), ("user", None, False), ("user", other, False))
        for plugin in (SHOWN, HIDDEN):
            for place, project, trusted in cases:
                with self.subTest(plugin=plugin, place=place, project=project):
                    name = f"{len(plugin)}-{place}-{project is not None}"
                    risk, markdown = self.run_case(name, plugin, place, project)
                    self.assertEqual(risk["explanation"].count(TRUST.strip()), int(trusted))
                    self.assertEqual(markdown.count(TRUST.strip()), int(trusted))
                    self.assertNotIn("parent folder", risk["explanation"] + markdown)
