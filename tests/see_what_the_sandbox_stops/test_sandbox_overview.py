from stay_safe.report import render
from tests.report_support import GROUP_1, LEAD_IN, OverviewCase, listed, overview
from tests.support import ROOT


class SandboxOverviewTests(OverviewCase):
    # Why: #353
    def test_command_overview_explains_what_each_configured_sandbox_allows(self):
        def summary(markdown):
            paragraphs = overview(markdown)
            return paragraphs[:paragraphs.index(LEAD_IN)]

        sample = (ROOT / "tests/runs_without_a_coding_agent/sample.toml").read_text()
        full = sample.replace('"read-only"', '"danger-full-access"')
        read_only_summary = ("Permitted commands can run without asking. "
                             "Commands in the read-only sandbox can't change files.")
        full_summary = ("These settings turn off the filesystem sandbox. "
                        "Ordinary commands can run without asking and can change files your account can write.")
        for config, expected, other in ((sample, read_only_summary, full_summary), (full, full_summary, read_only_summary)):
            with self.subTest(config=config):
                report = render(self.report(config), "markdown")
                opening = summary(report)
                self.assertEqual(opening.count(expected), 1, opening)
                self.assertNotIn(other, opening)
                self.assertNotIn("whole computer unchecked", " ".join(opening))
                self.assertEqual(listed(report)[0][0], GROUP_1)

        mixed = summary(render(self.report(full, sample), "markdown"))
        self.assertIn(f"`config-1`: {full_summary}", mixed)
        self.assertIn(f"`config-2`: {read_only_summary}", mixed)
        workspace = sample.replace("read-only", "workspace-write")
        opening = summary(render(self.report(workspace), "markdown"))
        self.assertIn("Permitted commands can run without asking. Commands in the sandbox can change files "
                      "in your workspace and other writable folders.", opening)
        for config in (sample, full):
            with self.subTest(conflict=config):
                conflict = config + 'default_permissions = "custom"\n'
                opening = summary(render(self.report(conflict), "markdown"))
                self.assertIn("Permitted commands can run without asking.", opening)
                self.assertNotIn(read_only_summary, opening)
                self.assertNotIn(full_summary, opening)
