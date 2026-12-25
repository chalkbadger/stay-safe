import os
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree


def main(directory):
    if os.environ["SHARD_RESULT"] != "success":
        print("Both Linux shard jobs must succeed.", file=sys.stderr)
        return 1

    reports = sorted(Path(directory).glob("junit-*.xml"))
    expected = {"junit-linux-1.xml", "junit-linux-2.xml"}
    if len(reports) != int(os.environ["EXPECTED_REPORTS"]) or {path.name for path in reports} != expected:
        print(f"Expected {sorted(expected)}, got {[path.name for path in reports]}.", file=sys.stderr)
        return 1

    for path in reports:
        cases = ElementTree.parse(path).findall(".//testcase")
        if not cases or any(case.find("failure") is not None or case.find("error") is not None for case in cases):
            print(f"{path}: expected a nonempty report with no failed tests.", file=sys.stderr)
            return 1

    print("Linux shard reports only. Windows and macOS run in the full matrix.", flush=True)
    return subprocess.run(["wirth", "check", *map(str, reports)], check=False, timeout=60).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
