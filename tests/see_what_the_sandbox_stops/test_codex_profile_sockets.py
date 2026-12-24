import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items

RULE = "sandbox_docker_socket"
PATH = "/var/run/docker.sock"
SELECTED = 'default_permissions = "selected"\n'
NETWORK = "[permissions.selected.network]\n"
SOCKETS = NETWORK + f'unix_sockets = {{ "{PATH}" = "allow" }}\n'
DOCKER = ("On macOS, when Codex's network proxy is on, your selected permission profile lets sandboxed commands "
          "connect to a Docker socket, so they can control the Docker daemon and, through it, reach your whole machine.")
ALL = ("When Codex's network proxy is on, your selected permission profile lets sandboxed commands connect to "
       "every Unix socket, including the Docker socket when Docker runs, so they can control the Docker daemon "
       "and, through it, reach your whole machine.")


class CodexProfileSocketTests(ConfigCase):
    def check_warning(self, report, sentence, advice):
        markdown = render(report, "markdown")
        shown = json.loads(render(report, "json"))
        if sentence is None:
            self.assert_no_finding(shown, RULE)
            self.assertNotIn(RULE, markdown)
            return
        self.assertEqual(len(self.findings_for_rule(shown, RULE)), 1)
        finding = self.assert_finding(shown, RULE, "config-1:permissions", incidents=["I16"])
        item, = [item for item in finding_items(markdown) if f"Rule `{RULE}`" in item]
        self.assertIn("setting `config-1:permissions`", item)
        self.assertIn("I16", item)
        self.assertIn(sentence, item)
        self.assertIn(sentence, " ".join(finding.get(key, "") for key in ("title", "explanation")))
        self.assertIn(advice, finding["advice"])
        self.assertIn(advice, item)

    # Why: #1153
    def test_selected_docker_grant_warns_without_showing_the_socket_path(self):
        for path in (PATH, PATH + "/"):
            with self.subTest(path=path):
                report = inspect([self.config(SELECTED + SOCKETS.replace(PATH, path))])
                self.check_warning(report, DOCKER, "`network.unix_sockets`")
                for fmt in ("markdown", "json", "plain", "html", "sarif"):
                    self.assertNotIn(PATH, render(report, fmt))

    # Why: #1153
    def test_all_sockets_warns_once_even_with_a_docker_entry(self):
        for network in (NETWORK, SOCKETS):
            with self.subTest(network=network):
                report = inspect([self.config(SELECTED + network + "dangerously_allow_all_unix_sockets = true\n")])
                self.check_warning(report, ALL, "`dangerously_allow_all_unix_sockets`")

    # Why: #1153
    def test_an_inherited_docker_grant_warns_until_the_child_denies_it(self):
        parent = SOCKETS.replace("permissions.selected", "permissions.parent")
        selected = SELECTED + '[permissions.selected]\nextends = "parent"\n' + parent
        for child, sentence in (("", DOCKER), (SOCKETS.replace('"allow"', '"deny"'), None)):
            with self.subTest(child=child):
                self.check_warning(inspect([self.config(selected + child)]), sentence, "`network.unix_sockets`")

    # Why: #1153
    def test_unselected_denied_and_unresolved_grants_stay_out(self):
        candidates = (
            (SELECTED, SOCKETS.replace('"allow"', '"deny"')),
            (SELECTED, SOCKETS.replace(PATH, "/var/run/another.sock")),
            (SELECTED, SOCKETS.replace(PATH, "/var/run/not-docker.sock")),
            (SELECTED, NETWORK + "enabled = true\n"),
            (SELECTED, "[permissions.selected]\n" + SOCKETS.replace("permissions.selected", "permissions.other")),
            (SELECTED + 'sandbox_mode = "workspace-write"\n', SOCKETS),
            (SELECTED + 'profile = "other"\n', SOCKETS),
            (SELECTED, '[permissions.selected]\nextends = "missing"\n' + SOCKETS),
            (SELECTED, '[permissions.selected]\nextends = "selected"\n' + SOCKETS),
        )
        for selectors, profile in candidates:
            with self.subTest(selectors=selectors, profile=profile):
                self.check_warning(inspect([self.config(selectors + profile)]), None, None)

    # Why: #1153
    def test_a_parent_directory_grant_remains_under_not_checked(self):
        profile = SELECTED + SOCKETS.replace(PATH, "/Users/me/.docker/run")
        report = inspect([self.config(profile)])
        self.check_warning(report, None, None)
        limits = "Unix socket entries other than Docker socket paths"
        self.assertIn(limits, render(report, "markdown"))
        self.assertTrue(any(limits in gap for gap in json.loads(render(report, "json"))["inspection_gaps"]))

    # Why: #1153
    def test_selected_snapshot_cannot_inherit_a_profile_from_another_file(self):
        selected = SELECTED + '[permissions.selected]\nextends = "parent"\n'
        parent = SOCKETS.replace("permissions.selected", "permissions.parent")
        self.check_warning(inspect([self.config(selected), self.config(parent, "parent.toml")]), None, None)
