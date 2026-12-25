import os
import sys

from tests.nothing_in_my_setup_changes.process_support import trapped_run
from tests.support import ROOT, agent_home


NATIVE_PLATFORM = sys.platform == "darwin" or sys.platform.startswith("linux")


class NativeLauncherFixture:
    def __init__(self, root, home=None):
        self.root = root
        self.home = home if home is not None else agent_home(root, claude='{"permissions":{"defaultMode":"default"}}')
        self.launcher = self.home / ".local/bin/claude"
        self.launcher.parent.mkdir(parents=True)
        self.versions = self.home / ".local/share/claude/versions"
        self.versions.mkdir(parents=True)
        self.path = [self.launcher.parent]

    def executable(self, path):
        path.write_bytes(b"")
        path.chmod(0o700)
        return path

    def point_to(self, path):
        self.launcher.unlink(missing_ok=True)
        self.launcher.symlink_to(path)

    def scan(self, *args, default=False):
        agents = [] if default else ["--agent", "claude"]
        return trapped_run(ROOT, self.home, self.root, self.root / "launcher-audit.json", *agents, *args,
                           env={"PATH": os.pathsep.join(map(str, self.path))}, forbid_network=True)
