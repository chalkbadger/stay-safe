import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "incidents.md"
SEPARATE = re.compile(r"incidents/([a-z]+-[0-9a-f]{6})\.md")
HEADING = re.compile(r"^## I([1-9][0-9]*)\. (\S.*)$")
FIELDS = ("- Harness: ", "- What happened: ", "- Enabling condition: ", ("- Source: ", "- Sources: "))
LIMITS = {"title": 9, "- Harness: ": 20, "- What happened: ": 60, "- Enabling condition: ": 35}
SOURCE_LINE = re.compile(r"^- Sources?: ")
LINK = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")
CURLY = "‘’“”"
MAX_NEW_ENTRIES = 3
MAX_NEW_LINKS = 2
MAX_ADDED_WORDS = 40


def parse(text):
    preamble = []
    entries = {}
    order = []
    current = None
    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            current = int(match.group(1))
            if current in entries:
                entries[current]["duplicate"] = True
            else:
                order.append(current)
                entries[current] = {"title": match.group(2), "lines": [], "duplicate": False}
        elif current is None:
            preamble.append(line)
        elif line.strip():
            entries[current]["lines"].append(line)
    return preamble, entries, order


def words(text):
    return len(LINK.sub(r"\1", text).split())


def sentences(text):
    return len(re.findall(r"[.!?](?:\s|$)", text.strip()))


def inserted(before, after):
    if len(after) <= len(before):
        return None
    if after.startswith(before):
        return after[len(before):]
    start = 0
    while start < len(before) and before[start] == after[start]:
        start += 1
    while start > 0 and before[start - 1] != " ":
        start -= 1
    middle = after[start:len(after) - (len(before) - start)]
    if after[:start] + after[start + len(middle):] != before:
        return None
    return middle


def check_new_entry(label, entry):
    found = []
    if words(entry["title"]) > LIMITS["title"]:
        found.append(f"{label}: title has {words(entry['title'])} words, limit {LIMITS['title']}")
    if any(mark in text for text in [entry["title"], *entry["lines"]] for mark in CURLY):
        found.append(f"{label}: curly quote or apostrophe in added text")
    lines = entry["lines"]
    if len(lines) != len(FIELDS):
        found.append(f"{label}: has {len(lines)} lines, expected Harness, What happened, Enabling condition, Source")
        return found
    for line, field in zip(lines, FIELDS):
        prefixes = field if isinstance(field, tuple) else (field,)
        prefix = next((option for option in prefixes if line.startswith(option)), None)
        if prefix is None:
            found.append(f"{label}: expected a line starting {prefixes[0].strip()!r}, found {line[:40]!r}")
            continue
        body = line[len(prefix):]
        if not body.strip():
            found.append(f"{label}: {prefix.strip()} is empty")
        limit = LIMITS.get(prefix)
        if limit is not None and words(body) > limit:
            found.append(f"{label}: {prefix[2:-2]} has {words(body)} words, limit {limit}")
        if SOURCE_LINE.match(line) and not LINK.search(body):
            found.append(f"{label}: the source line has no https link")
    return found


def check_changed_entry(label, old, new):
    found = []
    if old["title"] != new["title"]:
        found.append(f"{label}: title changed")
    if len(old["lines"]) != len(new["lines"]):
        found.append(f"{label}: lines were added to or removed from an existing entry")
        return found
    for before, after in zip(old["lines"], new["lines"]):
        if before == after:
            continue
        if SOURCE_LINE.match(before):
            if not SOURCE_LINE.match(after):
                found.append(f"{label}: source field was rewritten")
                continue
            old_links = LINK.findall(before)
            new_links = LINK.findall(after)
            missing = [url for _, url in old_links if url not in [link for _, link in new_links]]
            if missing:
                found.append(f"{label}: source links removed: {', '.join(missing)}")
            old_body = SOURCE_LINE.sub("", before, count=1)
            new_body = SOURCE_LINE.sub("", after, count=1)
            extension = inserted(old_body, new_body)
            if extension is None or not LINK.search(extension) or LINK.sub("", extension).strip(" ,·;"):
                found.append(f"{label}: keep existing source text and add only labeled https links")
            elif any(mark in extension for mark in CURLY):
                found.append(f"{label}: curly quote or apostrophe in added source")
            if len(new_links) - len(old_links) > MAX_NEW_LINKS:
                found.append(f"{label}: more than {MAX_NEW_LINKS} source links added")
            continue
        prefix = next((field for field in FIELDS[:-1] if before.startswith(field)), "")
        if not after.startswith(prefix):
            found.append(f"{label}: keep the field label {prefix.strip()!r}")
            continue
        added = inserted(before[len(prefix):], after[len(prefix):])
        if added is None:
            found.append(f"{label}: existing text was rewritten, not extended: {before[:50]!r}")
            continue
        if any(mark in added for mark in CURLY):
            found.append(f"{label}: curly quote or apostrophe in added text")
        if words(added) > MAX_ADDED_WORDS or sentences(added) > 1:
            found.append(f"{label}: more than one sentence of {MAX_ADDED_WORDS} words added to an existing line")
    return found


def problems(changed_files, before, after, file_count=0):
    found = []
    others = sorted(name for name in changed_files if name != CATALOG)
    if others:
        found.append(f"files other than {CATALOG} changed: {', '.join(others)}")
    old_preamble, old_entries, old_order = parse(before)
    new_preamble, new_entries, new_order = parse(after)
    if old_preamble != new_preamble:
        found.append("the text before the first entry changed")
    for number, entry in new_entries.items():
        if entry["duplicate"]:
            found.append(f"I{number}: used by more than one entry")
    for number in old_order:
        if number not in new_entries:
            found.append(f"I{number}: entry removed")
        else:
            found.extend(check_changed_entry(f"I{number}", old_entries[number], new_entries[number]))
    kept = [number for number in new_order if number in old_entries]
    if kept != [number for number in old_order if number in new_entries]:
        found.append("existing entries were reordered")
    added = [number for number in new_order if number not in old_entries]
    if new_order[:len(kept)] != kept:
        found.append("new entries must follow the last existing entry")
    if len(added) + file_count > MAX_NEW_ENTRIES:
        found.append(f"{len(added) + file_count} new entries, limit {MAX_NEW_ENTRIES}")
    expected = list(range(max(old_order, default=0) + 1, max(old_order, default=0) + 1 + len(added)))
    if added != expected:
        found.append(f"new IDs {', '.join('I%d' % n for n in added)}; expected {', '.join('I%d' % n for n in expected)}")
    for number in added:
        found.extend(check_new_entry(f"I{number}", new_entries[number]))
    return found


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def separate_entry(ref, name, identifier):
    lines = [line for line in git("show", f"{ref}:{name}").splitlines() if line.strip()]
    prefix = f"## {identifier}. "
    if (not lines or not lines[0].startswith(prefix) or not lines[0][len(prefix):].strip()
            or any(line.startswith("#") for line in lines[1:])):
        raise ValueError(f"{name}: expected one heading starting with {prefix!r}")
    return {"title": lines[0][len(prefix):], "lines": lines[1:]}


def check_files(base, head, changed):
    found = []
    count = 0
    others = []
    for name in changed:
        match = SEPARATE.fullmatch(name)
        if not match:
            others.append(name)
            continue
        identifier = match[1]
        old_mode = git("ls-tree", base, "--", name)[:6]
        if git("ls-tree", head, "--", name)[:6] != "100644" or old_mode not in ("", "100644"):
            found.append(f"{name}: expected a regular, non-executable file")
            continue
        try:
            new = separate_entry(head, name, identifier)
            if old_mode:
                old = separate_entry(base, name, identifier)
                found.extend(check_changed_entry(identifier, old, new))
            else:
                count += 1
                found.extend(check_new_entry(identifier, new))
        except ValueError as error:
            found.append(str(error))
    return found, count, others


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check that a change to the incident catalog only adds entries and sources.")
    parser.add_argument("base", help="the commit the change starts from, such as origin/main")
    parser.add_argument("head", nargs="?", default="HEAD", help="the commit to check (default HEAD)")
    args = parser.parse_args(argv)
    base = git("merge-base", args.base, args.head).strip()
    changed = git("diff", "--no-renames", "--name-only", "-z", base, args.head).split("\0")[:-1]
    if git("ls-tree", base, "--", CATALOG)[:6] != git("ls-tree", args.head, "--", CATALOG)[:6]:
        print(f"{CATALOG}: file mode changed", file=sys.stderr)
        return 1
    before = git("show", f"{base}:{CATALOG}")
    after = git("show", f"{args.head}:{CATALOG}")
    found, count, others = check_files(base, args.head, changed)
    found.extend(problems(others, before, after, count))
    for problem in found:
        print(problem, file=sys.stderr)
    if found:
        return 1
    added = count + len(parse(after)[1]) - len(parse(before)[1])
    print(f"Incident catalog: {added} new entries; only additions to existing entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
