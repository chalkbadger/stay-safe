import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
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
SCREEN = "first screen"
OUTPUTS = ("markdown", "json", "sarif", SCREEN)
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
SOURCE = "https://github.com/chalkbadger/stay-safe/blob/"
REVISION = "MASKED-REVISION"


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
        if agent == "codex":
            command.append("--check-header-credentials")
    result = subprocess.run(
        [*command, "--agent", agent, *(() if output_format == SCREEN else ("--format", output_format))],
        cwd=cwd, env=env, capture_output=True, encoding="utf-8",
    )
    if result.returncode < 0 or not result.stdout.strip():
        raise SystemExit(f"{fixture.name} ({output_format}): exit {result.returncode}\n{result.stderr}")
    return result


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


def write_project(fixture, project):
    for name, lines in json.loads(fixture.read_text(encoding="utf-8")).items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes("".join(f"{line}\n" for line in lines).encode("utf-8"))
    return project


def measure(checkout, fixture, *, statuses=None):
    env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
    with TemporaryDirectory() as home:
        env.update(HOME=home, USERPROFILE=home, PYTHONIOENCODING="utf-8")
        if fixture.is_dir():
            project = Path(home) / fixture.name
            shutil.copytree(fixture, project)
            subprocess.run(["git", "init", "--quiet", "--template="], cwd=project, env=env, check=True)
            fixture = project
        elif fixture.suffix == ".project":
            fixture = write_project(fixture, Path(home) / fixture.stem)
            subprocess.run(["git", "init", "--quiet", "--template="], cwd=fixture, env=env, check=True)
        with ThreadPoolExecutor(len(OUTPUTS)) as pool:
            scans = dict(zip(OUTPUTS, pool.map(lambda name: scan(checkout, fixture, name, env), OUTPUTS)))
        if statuses is not None:
            statuses.update({name: result.returncode for name, result in scans.items()})
        if any(REVISION in result.stdout for result in scans.values()):
            raise SystemExit(f"{fixture.name}: the report contains {REVISION}, which the comparison uses as a marker")
        revision = json.loads(scans["json"].stdout).get("provenance", {}).get("source_revision")
        markdown, report, sarif = (scans[name].stdout.replace(f"{SOURCE}{revision}/", f"{SOURCE}{REVISION}/")
                                   for name in ("markdown", "json", "sarif"))
        report, sarif = json.loads(report), json.loads(sarif)
    provenance = report.get("provenance", {})
    for field in ("tool_revision", "rules_revision", "source_revision"):
        if isinstance(provenance.get(field), str):
            provenance[field] = re.sub(r"[0-9a-f]{64}|[0-9a-f]{40}", REVISION, provenance[field])
    measured = markdown.replace(f"{SOURCE}{REVISION}/", SOURCE)
    counts, _ = sentence_counts(measured)
    near_duplicate_counts, _ = sentence_counts(measured, prose_only=True)
    metrics = (
        len(measured), len(report["risks"]), len(report["inspection_gaps"]),
        sum(count - 1 for count in counts.values()),
        sum(looks_alike(left, right) for left, right in combinations(near_duplicate_counts, 2)),
    )
    markdown = re.sub(r"^Made by stay-safe `[0-9a-f]{7}`(?= · report format )",
                      f"Made by stay-safe `{REVISION}`", markdown, flags=re.MULTILINE)
    return metrics, (markdown, report, sarif, scans[SCREEN].stdout)


def measure_all(checkout, fixtures):
    rows, reports = {}, {}
    for fixture in fixtures:
        statuses = {}
        rows[fixture.name], report = measure(checkout, fixture, statuses=statuses)
        reports[fixture.name] = (*report, statuses)
    rows["Total"] = tuple(sum(column) for column in zip(*rows.values()))
    return rows, reports


NOTES = Path("release-notes/unreleased.md")


def bullets(checkout):
    path = checkout / NOTES
    if not path.is_file():
        return set()
    return {" ".join(line[2:].split()) for line in path.read_text(encoding="utf-8").splitlines()
            if line.startswith("- ") and line[2:].strip()}


def shared_rules(checkout):
    path = checkout / "stay_safe" / "rules.py"
    if not path.is_file():
        return []
    return [node.args[0].value for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Rule"]


def allowed_shared_rules(checkout):
    return set(shared_rules(checkout)) if (checkout / "stay_safe" / "claims").is_dir() else None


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
            return (*measure_all(checkout, fixtures), bullets(checkout), allowed_shared_rules(checkout))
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
        start = 0
        for rule_line in re.finditer(r"^\*Rule (?:\[)?`([^`]+)`(?:\]\([^\n]*?\))? · [^`\n]+`([^`]+)`[^\n]*$",
                                     block, re.MULTILINE):
            body = block[start:rule_line.end()].strip()
            results.setdefault(rule_line.groups(), Counter())[(titles.get(number), body)] += 1
            if rule_line[1] != "saved_approval":
                break
            start = rule_line.end()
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


def same(head, base):
    return json.dumps(head) == json.dumps(base)


def print_report_changes(base, head):
    print("\n**Exit statuses**\n")
    for fixture, (*_, statuses) in head.items():
        previous = base[fixture][-1]
        codes = [f"{name} exit status {old} to {statuses[name]}" if old != statuses[name]
                 else f"{name} exit status {old}" for name, old in previous.items()]
        print(f"- {fixture}: " + ", ".join(codes))
    if same(head, base):
        print("\nNo report text changed on the fixtures.")
        return
    for fixture, (markdown, report, sarif, screen, _) in head.items():
        base_markdown, base_report, base_sarif, base_screen, _ = base[fixture]
        changes = []
        if markdown != base_markdown:
            changes.extend(report_changes(base_markdown, markdown,
                                          base_risks=base_report["risks"], head_risks=report["risks"]))
            if not changes:
                changes.append("Report text changed.")
        if not same(report, base_report):
            changes.append("- JSON output changed.")
        if not same(sarif, base_sarif):
            changes.append("- SARIF output changed.")
        if screen != base_screen:
            changes.append("- First screen changed.")
        if changes:
            print(f"\n### {fixture}\n")
            print("\n".join(changes))


def main():
    parser = argparse.ArgumentParser(description="Measure stay-safe reports on fixed fixtures.")
    parser.add_argument("--base", metavar="REF", help="compare the metrics with a Git revision")
    parser.add_argument("--fail-on-repeat-increase", action="store_true",
                        help="fail when any fixture has more repeated sentences than at --base")
    parser.add_argument("--require-release-note", action="store_true",
                        help="require a new bullet in release-notes/unreleased.md for report or exit status changes")
    parser.add_argument("--require-same-reports", action="store_true",
                        help="fail when any report, first screen or exit status differs from --base, as for a change that only moves code")
    args = parser.parse_args()
    if args.require_same_reports and not args.base:
        parser.error("--require-same-reports requires --base")
    if args.require_release_note and not args.base:
        parser.error("--require-release-note requires --base")
    if args.fail_on_repeat_increase and not args.base:
        parser.error("--fail-on-repeat-increase requires --base")
    folders = (FIXTURES, FIXTURES.with_name("report_comparison_fixtures"))
    fixtures = sorted((path for folder in folders for path in (
        *folder.glob("*.json"), *folder.glob("*.toml"), *folder.glob("*.project"), *(path for path in folder.glob("cc-*") if path.is_dir()))),
        key=lambda path: path.name)
    if not fixtures:
        parser.error(f"no report-size fixtures in {FIXTURES}")
    if repeated := [name for name, count in Counter(path.name for path in fixtures).items() if count > 1]:
        parser.error(f"two fixtures share a name: {', '.join(repeated)}")

    head, head_reports = measure_all(ROOT, fixtures)
    base, base_reports, notes, allowed = measure_base(args.base, fixtures) if args.base else (None,) * 4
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
        failures = []
        if allowed is not None and (added := sorted(set(shared_rules(ROOT)) - allowed)):
            failures.append(f"Define new rules in their claim's module, not stay_safe/rules.py: {', '.join(added)}")
        if args.require_same_reports and not same(head_reports, base_reports):
            failures.append("Reports, first screens or exit statuses changed. See the changes above.")
        if args.require_release_note and not same(head_reports, base_reports) and not bullets(ROOT) - notes:
            failures.append("Reports or exit statuses changed. Add a new bullet to release-notes/unreleased.md.")
        if args.fail_on_repeat_increase:
            repeats = METRICS.index("Repeated sentences")
            if any(head[name][repeats] > base[name][repeats] for name in head_reports):
                failures.append("Repeated sentences increased. See the fixture table.")
        if failures:
            raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
