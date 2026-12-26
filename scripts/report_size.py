import argparse
from collections import Counter
from difflib import SequenceMatcher
from itertools import combinations
import json
import os
from pathlib import Path
import re
import shutil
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
FINDING_METADATA_PREFIXES = (
    "*Rule ", "**Where to edit:** ", "Covers [finding ", "Covers findings [",
)
LINK = r"\[((?:`[^`]*`|[^\[\]`\n])*)\]\((?:[^()\n]|\([^()\n]*\))*\)"
LIST_MARKER = re.compile(r"^(?:\d+\.|[-+*])\s+")
LEADING_LINK = re.compile(LINK + r"(?=$| — )")
EMPHASIS = re.compile(r"^(\*{1,3}|_{1,3})(.+?)\1(?![\*_])(?=\s|$)")
SOURCE_REVISION = re.compile(r"(https://github\.com/chalkbadger/stay-safe/blob/)[0-9a-f]{7,40}/")


def looks_alike(left, right):
    if abs(len(left) - len(right)) >= 0.30 * max(len(left), len(right)):
        return False
    match = SequenceMatcher(None, left, right)
    return match.quick_ratio() > 0.85 and match.ratio() > 0.85


def scan(checkout, fixture, output_format, env):
    agent = AGENTS[fixture.name.split("-", 1)[0]]
    if fixture.is_dir():
        command = [sys.executable, str(checkout / "stay_safe" / "__main__.py")]
        cwd = fixture
    else:
        command = [sys.executable, "-m", "stay_safe", "--config", str(fixture)]
        cwd = checkout
    result = subprocess.run(
        [*command, "--agent", agent, "--format", output_format],
        cwd=cwd, env=env, capture_output=True, encoding="utf-8",
    )
    if result.returncode < 0 or not result.stdout.strip():
        raise SystemExit(f"{fixture.name} ({output_format}): exit {result.returncode}\n{result.stderr}")
    return result.stdout


def sentences(text):
    start = 0
    for part in re.finditer(r"`[^`]*`|(?<=[.!?])\s+|\n+", text):
        if not part[0].startswith("`"):
            yield text[start:part.start()].strip()
            start = part.end()
    yield text[start:].strip()


def without_link_targets(markdown):
    return re.sub(
        r"`[^`]*`|" + LINK,
        lambda match: match[1] if match[1] is not None else match[0],
        markdown,
    )


def sentence_counts(text, *, prose_only=False):
    counts, examples = Counter(), {}
    for line in text.splitlines():
        if prose_only and line.startswith(FINDING_METADATA_PREFIXES):
            continue
        line = LIST_MARKER.sub("", line.strip())
        if link := LEADING_LINK.match(line):
            line = link[1] + line[link.end():].replace(" — ", "\n", 1)
        if not prose_only:
            line = without_link_targets(line)
        line = EMPHASIS.sub(r"\2", line)
        for sentence in sentences(line):
            if prose_only and sentence.startswith(FINDING_METADATA_PREFIXES):
                continue
            masked = re.sub(r"`[^`]*`", "X", sentence)
            key = masked.removesuffix(".")
            if len(key) > 40:
                counts[key] += 1
                examples.setdefault(key, sentence)
    return counts, examples


def measure(checkout, fixture):
    env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
    with TemporaryDirectory() as home:
        env.update(HOME=home, USERPROFILE=home, PYTHONIOENCODING="utf-8")
        if fixture.is_dir():
            project = Path(home) / fixture.name
            shutil.copytree(fixture, project)
            subprocess.run(["git", "init", "--quiet", "--template="], cwd=project, env=env, check=True)
            fixture = project
        markdown = scan(checkout, fixture, "markdown", env)
        report = json.loads(SOURCE_REVISION.sub(r"\1", scan(checkout, fixture, "json", env)))
        sarif = json.loads(SOURCE_REVISION.sub(r"\1", scan(checkout, fixture, "sarif", env)))
    markdown = re.sub(r"blob/[0-9a-f]{7,40}/", "blob/", markdown)
    report.pop("provenance", None)
    counts, _ = sentence_counts(markdown)
    near_duplicate_counts, _ = sentence_counts(markdown, prose_only=True)
    metrics = (
        len(markdown), len(report["risks"]), len(report["inspection_gaps"]),
        sum(count - 1 for count in counts.values()),
        sum(looks_alike(left, right) for left, right in combinations(near_duplicate_counts, 2)),
    )
    markdown = re.sub(r"^Made by stay-safe `[0-9a-f]{7}`(?= · report format )",
                      "Made by stay-safe", markdown, flags=re.MULTILINE)
    return metrics, (markdown, report, sarif)


def measure_all(checkout, fixtures):
    rows, reports = {}, {}
    for fixture in fixtures:
        rows[fixture.name], reports[fixture.name] = measure(checkout, fixture)
    rows["Total"] = tuple(sum(column) for column in zip(*rows.values()))
    return rows, reports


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


def findings(markdown):
    titles = {number: title + suffix for title, number, suffix in re.findall(
        r"^\d+\. \[(.*?)\]\(#(?:claude-code-)?finding-(\d+)\)([^\n]*)$", markdown, re.MULTILINE,
    )}
    results = {}
    for number, block in re.findall(
        r"^### (?:Claude Code finding|Finding) (\d+)\n(.*?)(?=^#{1,3} |\Z)",
        markdown, re.MULTILINE | re.DOTALL,
    ):
        rule_line = re.search(r"^\*Rule (?:\[)?`([^`]+)`(?:\]\([^\n]*?\))? · [^`\n]+`([^`]+)`[^\n]*$",
                              block, re.MULTILINE)
        if rule_line:
            results.setdefault(rule_line.groups(), Counter())[(titles.get(number), block[:rule_line.end()].strip())] += 1
    return results


def report_changes(base, head, *, base_risks=(), head_risks=()):
    previous, _ = sentence_counts(base)
    counts, examples = sentence_counts(head)
    for sentence, count in counts.items():
        if count > max(1, previous[sentence]):
            example = " ".join(examples[sentence].splitlines())
            yield f"- Repeated {count} times: {example}"
    base_findings, head_findings = findings(base), findings(head)
    base_keys = base_findings.keys() | {(risk["rule"], risk["entry"]) for risk in base_risks}
    head_keys = head_findings.keys() | {(risk["rule"], risk["entry"]) for risk in head_risks}
    for status, keys in (
        ("Added", head_keys - base_keys),
        ("Removed", base_keys - head_keys),
        ("Changed", {key for key in head_keys & base_keys if base_findings.get(key) != head_findings.get(key)}),
    ):
        for rule, entry in sorted(keys):
            yield f"- {status} `{rule}` · `{entry}`"


def print_report_changes(base, head):
    if head == base:
        print("\nNo report text changed on the fixtures.")
        return
    for fixture, (markdown, report, sarif) in head.items():
        base_markdown, base_report, base_sarif = base[fixture]
        changes = []
        if markdown != base_markdown:
            changes.extend(report_changes(base_markdown, markdown,
                                          base_risks=base_report["risks"], head_risks=report["risks"]))
            if not changes:
                changes.append("Report text changed.")
        if report != base_report:
            changes.append("- JSON output changed.")
        if sarif != base_sarif:
            changes.append("- SARIF output changed.")
        if changes:
            print(f"\n### {fixture}\n")
            print("\n".join(changes))


def main():
    parser = argparse.ArgumentParser(description="Measure stay-safe reports on fixed fixtures.")
    parser.add_argument("--base", metavar="REF", help="compare the metrics with a Git revision")
    parser.add_argument("--fail-on-repeat-increase", action="store_true",
                        help="fail when any fixture has more repeated sentences than at --base")
    args = parser.parse_args()
    if args.fail_on_repeat_increase and not args.base:
        parser.error("--fail-on-repeat-increase requires --base")
    fixtures = sorted([*FIXTURES.glob("*.json"), *FIXTURES.glob("*.toml"),
                       *(path for path in FIXTURES.glob("cc-*") if path.is_dir())])
    if not fixtures:
        parser.error(f"no report-size fixtures in {FIXTURES}")

    head, head_reports = measure_all(ROOT, fixtures)
    base, base_reports = measure_base(args.base, fixtures) if args.base else (None, None)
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
    if base_reports is not None:
        print_report_changes(base_reports, head_reports)
        if args.fail_on_repeat_increase:
            repeats = METRICS.index("Repeated sentences")
            if any(head[name][repeats] > base[name][repeats] for name in head_reports):
                raise SystemExit("Repeated sentences increased. See the fixture table.")


if __name__ == "__main__":
    main()
