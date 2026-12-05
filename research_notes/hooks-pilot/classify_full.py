"""Full-run classification by text signals (categories and patterns as in classify.py and PROTOCOL.md).
Adds: cloud-gated scripts, package runners started by the hook command itself, and the random hand-read draw.
Usage: python3 -I classify_full.py DATA_DIR            totals, written to classified.json
       python3 -I classify_full.py DATA_DIR draw 5     hand-read listing for the 30 drawn repositories in category 5
       python3 -I classify_full.py DATA_DIR hosts      every repository flagged for a call to another host"""
import json, re, sys, pathlib, collections, random

SIG = {
 "1 notify": r"\b(afplay|osascript|notify-send|paplay|terminal-notifier|ntfy|tput bel|winsound|SystemSounds|New-BurntToastNotification)\b|\bsay \"|\bsay '",
 "2 guard": r"permissionDecision|\"decision\"|'decision'|\bexit 2\b|sys\.exit\(2\)|process\.exit\(2\)|\"block\"|\"deny\"",
 "3 context": r"additionalContext|systemMessage|hookSpecificOutput",
 "4 checks": r"\b(prettier|eslint|biome|ruff|black|gofmt|go vet|go test|rustfmt|cargo (fmt|clippy|check|test)|tsc|pytest|jest|vitest|mypy|pyright|shellcheck|swiftlint|ktlint|clang-format|golangci-lint|dotnet (format|test|build)|mix (format|test)|rubocop|phpstan|stylelint|oxlint|typecheck)\b|\b(npm|pnpm|yarn|bun)( run)? (test|lint|format|check|build)\b|\bmake (lint|test|fmt|format|check)\b",
 "5 install": r"\b(pip3? install|npm (i|install|ci)\b|pnpm (i|install|add)\b|yarn (install|add)\b|bun (install|add|i)\b|brew install|apt(-get)? install|cargo install|go install|gem install|uv (sync|pip install|tool install)|poetry install|composer install|npx|uvx|bunx|pipx run|pnpm dlx|yarn dlx|npm exec)\b",
 "6 network": r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|urlopen|urllib\.request|http\.client|axios|httpx|aiohttp)\b|requests\.(get|post|put|request)|\bfetch\(|\bgh (api|issue|pr|repo|run|release|auth|workflow)\b|\bgit (push|fetch|pull|clone|ls-remote)\b|\bnc -|\bssh \b|\bscp \b",
 "7 lasting": r"git config|core\.hooksPath|crontab|launchctl|systemctl|schtasks|\.(bashrc|zshrc|bash_profile|zprofile|profile)\b|\.gitconfig|pre-commit install|lefthook install|husky install|settings\.local\.json|\.claude\.json|\.codex/config\.toml|\.git/hooks",
 "8 outside": r"\$HOME|\$\{HOME\}|~/|expanduser|Path\.home|homedir\(\)|/tmp/|\$TMPDIR|\$\{TMPDIR|tempfile\.|mktemp|tmpdir\(\)|%APPDATA%|\$XDG_|/var/|/usr/local/",
 "9 secrets": r"(?<![\w.])\.env(\.[\w]+)?(?![\w(])|\.ssh\b|\.aws\b|\.netrc|\.npmrc|id_rsa|id_ed25519|find-generic-password|gh auth token|\.docker/config|credentials\.json|keyring\.",
}
SIG = {k: re.compile(v) for k, v in SIG.items()}
REDACT = re.compile(r"(?i)(sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|https://hooks\.slack\.com/\S+|https://discord(app)?\.com/api/webhooks/\S+)")
NO_TOOL_EVENTS = {"SessionStart", "UserPromptSubmit", "Setup", "InstructionsLoaded", "CwdChanged"}

GATE = re.compile(r"CLAUDE_CODE_REMOTE")
OTHER_HOST = re.compile(r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|urlopen|urllib\.request|http\.client|axios|httpx|aiohttp)\b|requests\.(get|post|put|request)|\bfetch\(|\bnc -")
HAND = ("5 install", "6 network", "7 lasting", "8 outside", "9 secrets")

def code_lines(text):
    for ln, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s and not s.startswith(("#", "//", "*", "/*", "<!--", "REM ", "::")): yield ln, s


data = pathlib.Path(sys.argv[1]); mode = sys.argv[2] if len(sys.argv) > 2 else "totals"
rows = json.loads((data / "hooks.json").read_text())
detail = []
for r in rows:
    hits = collections.defaultdict(list)   # category -> (where, line, text, gated)
    for h in r["handlers"]:
        gated = bool(GATE.search(h["text"]))
        for k, rx in SIG.items():
            if rx.search(h["text"]): hits[k].append(("settings:" + h["event"], 0, REDACT.sub("[REDACTED]", h["text"])[:220], gated))
    for f in r["files"]:
        if f["status"] != "fetched": continue
        text = pathlib.Path(f["file"]).read_text(errors="replace")
        gated = bool(GATE.search(text))
        for ln, s in code_lines(text):
            for k, rx in SIG.items():
                if rx.search(s): hits[k].append((f["path"], ln, REDACT.sub("[REDACTED]", s)[:220], gated))
    detail.append((r, hits))

def local(hits, k): return [h for h in hits.get(k, []) if not h[3]]

if mode == "totals":
    n = len(rows); any_c, local_c = collections.Counter(), collections.Counter()
    events, targets = collections.Counter(), collections.Counter()
    out = []
    for r, hits in detail:
        cats = sorted(hits, key=lambda c: int(c.split()[0])); loc = [k for k in cats if local(hits, k)]
        any_c.update(cats); local_c.update(loc)
        ev = {h["event"] for h in r["handlers"]}; events.update(ev)
        kinds = set()
        for h in r["handlers"]:
            if (h["type"] or "command") != "command": kinds.add("not a command: " + str(h["type"]))
            elif h["runner"]: kinds.add("hook command starts a package runner")
            elif any(p.endswith((".sh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".ps1")) or p.startswith(".claude/") for p in h["paths"]): kinds.add("repository script")
            else: kinds.add("inline command")
        targets.update(kinds)
        out.append({"n": r["n"], "repo": r["repo"], "stars": r["stars"], "handlers": len(r["handlers"]), "events": sorted(ev), "targets": sorted(kinds),
                    "flagged": cats, "flagged_local": loc, "files_fetched": sum(f["status"] == "fetched" for f in r["files"]),
                    "other_host_local": any(OTHER_HOST.search(h[2]) for h in local(hits, "6 network"))})
    (data / "classified.json").write_text(json.dumps(out))
    print(f"repositories={n} hook entries={sum(len(r['handlers']) for r in rows)} scripts fetched={sum(o['files_fetched'] for o in out)} "
          f"lines={sum(f.get('lines', 0) for r in rows for f in r['files'])}")
    print("category        flagged   flagged outside cloud-gated scripts")
    for k in SIG: print(f"  {k:<12} {any_c[k]:>6}   {local_c[k]:>6}")
    print("session-start or every-prompt hook:", sum(bool(set(o["events"]) & NO_TOOL_EVENTS) for o in out))
    print("targets:", dict(targets.most_common()))
    print("events:", dict(events.most_common(10)))
    print("handlers per repository: median", sorted(o["handlers"] for o in out)[n // 2], "max", max(o["handlers"] for o in out))
    print("call to another host, outside cloud-gated scripts:", sum(o["other_host_local"] for o in out))
else:
    if mode == "draw":
        key = next(k for k in HAND if k.startswith(sys.argv[3] + " "))
        flagged = sorted(r["repo"] for r, hits in detail if local(hits, key))
        drawn = set(random.Random(20261207).sample(flagged, min(30, len(flagged))))
        pick = lambda r, hits: local(hits, key) if r["repo"] in drawn else []
        print(f"category {key}: {len(flagged)} flagged, {len(drawn)} drawn")
    else:
        pick = lambda r, hits: [h for h in local(hits, "6 network") if OTHER_HOST.search(h[2])]
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    for r, hits in detail:
        got = pick(r, hits)
        if not got: continue
        print(f"\n## {r['n']} {r['repo']} ({r['stars']})")
        for where, ln, s, _ in got[:limit]: print(f"  {str(where)[-40:]:<40} {ln:<5} {s[:165]}")
        if len(got) > limit: print(f"  … {len(got) - limit} more")
