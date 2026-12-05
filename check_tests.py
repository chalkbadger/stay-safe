import argparse
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--open-cases', action='store_true', help='check the open Codex probes and controls')
    if parser.parse_args().open_cases:
        return subprocess.run([sys.executable, '-m', 'scripts.open_cases.check'], cwd=root).returncode
    tests = root / 'tests'
    missing = set()
    for test in tests.rglob('test*.py'):
        if not test.is_file():
            continue
        folder = test.parent
        while folder != tests:
            if not (folder / '__init__.py').is_file():
                missing.add((folder / '__init__.py').relative_to(root).as_posix())
            folder = folder.parent
    if missing:
        for marker in sorted(missing):
            print(f'Missing package marker: {marker}', file=sys.stderr)
        return 1
    return subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                          cwd=root).returncode


if __name__ == '__main__':
    sys.exit(main())
