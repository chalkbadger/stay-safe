import json
import os
import subprocess
import sys
from unittest import skipUnless

from tests.fix_support import FixCase
from tests.runs_without_a_coding_agent.test_package import build_wheel
from tests.support import ROOT, hang_guard


@skipUnless(sys.platform in ("linux", "darwin"), "terminal descriptors")
class EntryPoints(FixCase):
    # Why: #1839
    def test_wheel_command_and_module_require_a_fresh_yes_at_the_terminal(self):
        import pty
        import select
        wheel = build_wheel(self, self.root)
        environment = self.root / "venv"
        subprocess.run([sys.executable, "-m", "venv", str(environment)], check=True, timeout=hang_guard(60))
        subprocess.run([str(environment / "bin/python"), "-m", "pip", "install", "--no-index", str(wheel)],
                       check=True, timeout=hang_guard(60))
        for invocation in (["stay-safe"], ["python3", "-m", "stay_safe"]):
            self.write(self.settings, "Bash(python3 *)", "Bash(rm *)")
            env = {**os.environ, "PATH": str(environment / "bin") + os.pathsep + os.defpath,
                   "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": str(ROOT / "tests/fixture_site")}
            master, slave = pty.openpty()
            with subprocess.Popen([*invocation, "fix"], env=env, stdin=slave, stdout=slave, stderr=slave) as task:
                try:
                    text = b""
                    for index, answer in enumerate((b"yes\nyes\n", b"no\n"), 1):
                        while text.count(b"Type yes") < index:
                            self.assertTrue(select.select([master], [], [], hang_guard())[0], text)
                            text += os.read(master, 8192)
                        self.assertIn(f"{index} of 2".encode(), text)
                        os.write(master, answer)
                    self.assertIn(task.wait(timeout=hang_guard()), (0, 2))
                finally:
                    if task.poll() is None:
                        task.kill()
                    os.close(master)
                    os.close(slave)
            self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], ["Bash(python3 *)"])
            for extra in ([], ["--undo"]):
                before = self.settings.read_bytes()
                result = subprocess.run([*invocation, "fix", *extra], env=env, input="yes\n",
                                        text=True, capture_output=True, timeout=hang_guard())
                self.assertEqual(result.returncode, 1)
                self.assertIn("private terminal", result.stdout)
                self.assertEqual(self.settings.read_bytes(), before)
