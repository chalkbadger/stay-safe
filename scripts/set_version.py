import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r"(\d+\.\d+\.\d+)"
VERSION = re.compile(NUMBER + r"\Z")
PROJECT = re.compile(r'^version = "' + NUMBER + r'"$', re.MULTILINE)
PLUGIN = re.compile(r'"version": "' + NUMBER + r'"')
PINS = (
    re.compile(r"(?<!blob/)\bv" + NUMBER + r"\b"),
    re.compile(r"\bstay-safe(?:[-@/]|==)" + NUMBER + r"\b"),
    re.compile(r"\bpublished " + NUMBER + r" package\b"),
    re.compile(r"\bVersion " + NUMBER + r" checks\b"),
)
GUIDE = re.compile(r"github\.com/chalkbadger/stay-safe/blob/v" + NUMBER +
                  r"/docs/(?:usage\.md#local-scan-recovery|claude-cloud-prompt\.txt)\b")
FILES = {"pyproject.toml": (PROJECT,), "README.md": (*PINS, GUIDE), "docs/usage.md": (*PINS, GUIDE),
         "docs/claude-cloud-prompt.txt": PINS, "docs/local-scan-prompt.txt": (*PINS, GUIDE),
         "plugins/stay-safe/README.md": PINS, ".claude-plugin/marketplace.json": PINS,
         "plugins/stay-safe-codex/README.md": PINS, "plugins/stay-safe-codex/.codex-plugin/plugin.json": (PLUGIN,)}
EXPECTED = {"pyproject.toml": 1, "README.md": 7, "docs/usage.md": 9,
            "docs/claude-cloud-prompt.txt": 1, "docs/local-scan-prompt.txt": 2,
            "plugins/stay-safe/README.md": 1, ".claude-plugin/marketplace.json": 1,
            "plugins/stay-safe-codex/README.md": 2, "plugins/stay-safe-codex/.codex-plugin/plugin.json": 1}


def pins(root=ROOT):
    found = []
    for name, patterns in FILES.items():
        text = (root / name).read_text(encoding="utf-8")
        for pattern in patterns:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start(1)) + 1
                found.append((name, line, match.group(1)))
    return sorted(found)


def problems(version, root=ROOT):
    found = pins(root)
    wrong = [f"{name}:{line}: {pinned}, expected {version}" for name, line, pinned in found if pinned != version]
    for name, count in EXPECTED.items():
        actual = sum(1 for pinned in found if pinned[0] == name)
        if actual != count:
            wrong.append(f"{name}: {actual} version pins, expected {count}")
    return wrong


def write(version, root=ROOT):
    for name, patterns in FILES.items():
        path = root / name
        text = path.read_text(encoding="utf-8")
        for pattern in patterns:
            text = pattern.sub(lambda match: match.group(0).replace(match.group(1), version), text)
        path.write_text(text, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Set or check the stay-safe version in every file that names it.")
    parser.add_argument("version", help="the version, such as 0.3.2")
    parser.add_argument("--check", action="store_true", help="report mismatches and change nothing")
    args = parser.parse_args(argv)
    if not VERSION.match(args.version):
        print(f"Not a version: {args.version}", file=sys.stderr)
        return 2
    if not args.check:
        write(args.version)
    wrong = problems(args.version)
    for line in wrong:
        print(line, file=sys.stderr)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
