import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = "contracts/claims.md"
CLAIM_HEADING = re.compile(r"^## \[")
ITEM = re.compile(r"^- (.*)$")
HIDDEN = re.compile(r"<!--(.*?)-->")
CODE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
ADDRESS = re.compile(r"\]\([^)]*\)")
WORDS = re.compile(r"\b(?:every|any|all|only|never)\b", re.IGNORECASE)
NAMES = "every, any, all, only or never"


def evidence(text):
    found = []
    inside = False
    for number, line in enumerate(text.splitlines(), 1):
        if CLAIM_HEADING.match(line):
            inside = True
        item = ITEM.match(line)
        if inside and item:
            comments = HIDDEN.findall(item.group(1))
            sentence = HIDDEN.sub("", item.group(1)).strip()
            found.append((number, sentence, comments[-1].strip() if comments else ""))
    return found


def quantified(sentence):
    return bool(WORDS.search(ADDRESS.sub("", CODE.sub("", sentence))))


def listed(head, base=None):
    seen = set() if base is None else {(sentence, reference) for _, sentence, reference in evidence(base)}
    return [line for line in evidence(head) if quantified(line[1]) and line[1:] not in seen]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def read_base(revision):
    try:
        point = git("merge-base", revision, "HEAD").strip()
        return git("show", f"{point}:{CLAIMS}")
    except (OSError, subprocess.CalledProcessError) as error:
        reason = (getattr(error, "stderr", None) or str(error)).strip()
        raise ValueError(f"Can't read {CLAIMS} at {revision}: {reason}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=f"List evidence lines in {CLAIMS} that use {NAMES}, so a reviewer can check their tests.")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("base", nargs="?",
                        help="list only lines that are new or changed since this revision, such as origin/main")
    choice.add_argument("--all", action="store_true", help="list every such line in the file")
    args = parser.parse_args(argv)
    try:
        head = (ROOT / CLAIMS).read_text(encoding="utf-8")
    except OSError as error:
        print(f"Can't read {CLAIMS}: {error}", file=sys.stderr)
        return 1
    try:
        base = None if args.all else read_base(args.base)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    lines = listed(head, base)
    for number, sentence, reference in lines:
        print(f"{CLAIMS}:{number}: {sentence} [{reference}]")
    label = "Evidence lines" if args.all else "New or changed evidence lines"
    print(f"{label} with {NAMES}: {len(lines)}")
    if lines:
        print("Check that each listed line's test covers the whole set.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
