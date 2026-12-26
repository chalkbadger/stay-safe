import re
import subprocess

from tests.support import ROOT, hang_guard
from tests.split_parts_support import ENV_CHECK, WhatToDoCase


class WhatToDoTests(WhatToDoCase):
    # Why: #58
    def test_environment_warning_offers_the_private_check_in_the_selected_session(self):
        found = self.findings(*self.explicit())
        check = found[("environment_inheritance", "config-1:shell_environment_policy")].split("\n\n")[-1]
        self.assertIn(ENV_CHECK, check)
        self.assertNotIn("ENVIRON", check)

    # Why: #58
    def test_environment_check_lists_variable_names_without_values(self):
        guide = (ROOT / "docs/usage.md").read_text(encoding="utf-8")
        command = re.search(r"^```sh\n(awk [^\n]+)\n```", guide, re.M).group(1)
        env = {"PATH": "/usr/bin:/bin", "SAFE_NAME": "visible-value", "MULTI_LINE": "first-line\nsecret-line\nx=y"}
        run = subprocess.run(["/bin/sh", "-c", command], env=env, text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        lines = run.stdout.splitlines()
        self.assertLessEqual(set(env), set(lines))
        for line in lines:
            self.assertRegex(line, r"^[A-Za-z_][A-Za-z0-9_]*$")
        for value in ("visible-value", "first-line", "secret-line", "x=y", "y"):
            self.assertNotIn(value, lines)
