from html import unescape
import re
import subprocess
import sys

from tests.support import ConfigCase, agent_home, copy_checkout, fixture_pythonpath, hang_guard


class LoadCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude="{}", codex='approval_policy="never"\nsandbox_mode="danger-full-access"')
        self.user = self.home / ".claude/settings.json"
        self.project = self.root / "sample"
        self.shared = self.project / ".claude/settings.json"
        self.shared.parent.mkdir(parents=True)

    def scan(self, *args, combined=False, status=2):
        save = "--save" in args
        checkout = copy_checkout(self.root / "scanner") if save else None
        run = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *([] if combined else ["--agent", "claude"]), *args],
                             cwd=self.project, env={"HOME": str(self.home), "STAY_SAFE_TEST_NO_NETWORK": "1",
                                                    "PYTHONPATH": fixture_pythonpath(checkout) if save else fixture_pythonpath()},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(run.returncode, status, run.stderr)
        if save:
            return unescape(re.sub("<[^>]+>", "", (checkout / "stay-safe-report.html").read_text(encoding="utf-8")))
        return run.stdout
