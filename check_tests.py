from concurrent.futures import ThreadPoolExecutor
import argparse
from pathlib import Path
import os
import re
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
    modules = sorted((p for p in tests.rglob('test*.py') if p.is_file()), key=lambda p: -p.stat().st_size)

    def run(path):
        name = '.'.join(path.relative_to(root).with_suffix('').parts)
        return subprocess.run([sys.executable, '-m', 'unittest', '-v', name], cwd=root,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    failed = ran = 0
    with ThreadPoolExecutor(os.cpu_count() or 1) as pool:
        for result in pool.map(run, modules):
            print(result.stdout, end='', flush=True)
            count = re.search(r'^Ran (\d+) test', result.stdout, re.M)
            ran += int(count[1]) if count else 0
            failed += result.returncode != 0
    print(f'Ran {ran} tests in {len(modules)} modules; {failed} failed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
