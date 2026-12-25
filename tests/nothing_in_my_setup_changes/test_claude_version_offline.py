import sys
from unittest import skipUnless

from tests.claude_launcher_support import NativeLauncherFixture
from tests.support import ConfigCase


@skipUnless(sys.platform == "darwin" or sys.platform.startswith("linux"), "native Claude Code launcher")
class ClaudeVersionOfflineTests(ConfigCase):
    # Why: #1142
    def test_scanning_the_native_launcher_reports_the_advisory_without_running_programs_or_network(self):
        fixture = NativeLauncherFixture(self.root)
        fixture.point_to(fixture.executable(fixture.versions / "2.1.128"))
        run, audit = fixture.scan(default=True)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(audit, {"started": [], "status": 0})
        self.assertIn("The first executable `claude` on this scan's PATH is a native launcher pointing to `2.1.128`.",
                      run.stdout)
        self.assertIn("https://github.com/anthropics/claude-code/security/advisories/GHSA-5j29-h97v-84ch", run.stdout)
        self.assertIn("falls in the affected range", run.stdout)
        self.assertIn("*What to do:* Update Claude Code to `2.1.129` or later.", run.stdout)
