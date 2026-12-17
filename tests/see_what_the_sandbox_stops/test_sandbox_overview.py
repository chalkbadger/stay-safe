import io
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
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

    def test_a_profile_that_can_replace_the_sandbox_leaves_out_the_read_only_summary(self):
        read_only = "Commands in the read-only sandbox can't change files."
        base = 'approval_policy = "never"\nsandbox_mode = "read-only"\n'
        full = 'sandbox_mode = "danger-full-access"\n'

        def summary(markdown):
            paragraphs = overview(markdown)
            return " ".join(paragraphs[:paragraphs.index(LEAD_IN)])

        for name, text in (("profile table", base + "[profiles.work]\n" + full),
                           ("profile key", 'profile = "work"\n' + base)):
            with self.subTest(name=name):
                opening = summary(render(self.report(text), "markdown"))
                self.assertIn("Permitted commands can run without asking.", opening)
                self.assertNotIn(read_only, opening)
        home = self.root / "home" / ".codex"
        home.mkdir(parents=True)
        (home / "config.toml").write_text(base)
        for name, profile_file, shown in (("profile file", True, False), ("no profile file", False, True)):
            with self.subTest(name=name):
                if profile_file:
                    (home / "work.config.toml").write_text(full)
                environment = {"HOME": str(home.parent), "CODEX_HOME": str(home)}
                with patch.dict(os.environ, environment, clear=True), redirect_stdout(io.StringIO()) as out, \
                        redirect_stderr(io.StringIO()):
                    main(["--agent", "codex"])
                opening = summary(out.getvalue())
                self.assertIn("Permitted commands can run without asking.", opening)
                self.assertEqual(read_only in opening, shown, opening)
                if profile_file:
                    (home / "work.config.toml").unlink()
        opening = summary(render(self.report(base), "markdown"))
        self.assertIn("Permitted commands can run without asking. " + read_only, opening)
