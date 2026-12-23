import argparse
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "report_size_fixtures"
AGENTS = {"cc": "claude", "codex": "codex"}
METRICS = (
    "Characters", "Findings", "Not checked items", "Repeated sentences",
    "Near-duplicate sentence pairs",
)


def looks_alike(left, right):
    if abs(len(left) - len(right)) >= 0.30 * max(len(left), len(right)):
        return False
    match = SequenceMatcher(None, left, right)
    return match.quick_ratio() > 0.85 and match.ratio() > 0.85


def scan(checkout, fixture, output_format, env):
    agent = AGENTS[fixture.name.split("-", 1)[0]]
    result = subprocess.run(
        [sys.executable, "-m", "stay_safe", "--agent", agent, "--config",
         str(fixture), "--format", output_format],
        cwd=checkout, env=env, capture_output=True, encoding="utf-8",
    )
    if result.returncode < 0 or not result.stdout.strip():
        raise SystemExit(f"{fixture.name} ({output_format}): exit {result.returncode}\n{result.stderr}")
    return result.stdout


def measure(checkout, fixture):
    env = os.environ.copy()
    for name in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_REMOTE", "CLAUDE_CODE_PLUGIN_CACHE_DIR",
                 "CODEX_HOME", "PYTHONPATH"):
        env.pop(name, None)
    with TemporaryDirectory() as home:
        env.update(HOME=home, USERPROFILE=home, PYTHONIOENCODING="utf-8")
        markdown = scan(checkout, fixture, "markdown", env)
        report = json.loads(scan(checkout, fixture, "json", env))
    markdown = re.sub(r"blob/[0-9a-f]{7,40}/", "blob/", markdown)
    report.pop("provenance", None)
    masked = re.sub(r"`[^`]*`", "X", markdown)
    sentences = (part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", masked))
    counts = Counter(sentence for sentence in sentences if len(sentence) > 40)
    return (
        len(markdown), len(report["risks"]), len(report["inspection_gaps"]),
        sum(count - 1 for count in counts.values()),
        sum(looks_alike(left, right) for left, right in combinations(counts, 2)),
    )


def measure_all(checkout, fixtures):
    rows = {fixture.name: measure(checkout, fixture) for fixture in fixtures}
    rows["Total"] = tuple(sum(column) for column in zip(*rows.values()))
    return rows


def measure_base(ref, fixtures):
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"],
        cwd=ROOT, encoding="utf-8",
    ).strip()
    with TemporaryDirectory() as directory:
        checkout = Path(directory) / "base"
        subprocess.run(
            ["git", "worktree", "add", "--quiet", "--detach", str(checkout), revision],
            cwd=ROOT, check=True,
        )
        try:
            return measure_all(checkout, fixtures)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(checkout)],
                           cwd=ROOT, check=True)


def print_row(cells):
    print("| " + " | ".join(map(str, cells)) + " |")


def main():
    parser = argparse.ArgumentParser(description="Measure stay-safe reports on fixed fixtures.")
    parser.add_argument("--base", metavar="REF", help="compare the metrics with a Git revision")
    args = parser.parse_args()
    fixtures = sorted([*FIXTURES.glob("*.json"), *FIXTURES.glob("*.toml")])
    if not fixtures:
        parser.error(f"no report-size fixtures in {FIXTURES}")

    head = measure_all(ROOT, fixtures)
    base = measure_base(args.base, fixtures) if args.base else None
    headings = ["Fixture"]
    for metric in METRICS:
        headings.append(metric)
        if base is not None:
            headings.append(f"Change in {metric}")
    print_row(headings)
    print_row(["---", *["---:"] * (len(headings) - 1)])
    for fixture, metrics in head.items():
        cells = [fixture]
        for index, value in enumerate(metrics):
            cells.append(value)
            if base is not None:
                difference = value - base[fixture][index]
                cells.append(f"{difference:+d}" if difference else "0")
        print_row(cells)


if __name__ == "__main__":
    main()
