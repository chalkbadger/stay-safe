"""Classify sampled hooks by text signals in the hook command and in the repository files it names.
Text matching only: a match shows what a file mentions, not what runs. Categories follow PROTOCOL.md.
Usage: python3 -I classify.py DATA_DIR [show=5,6,7,8,9] [repo-number]"""
import json, re, sys, pathlib, collections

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

def code_lines(text):
    for ln, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s and not s.startswith(("#", "//", "*", "/*", "<!--", "REM ", "::")): yield ln, s

data = pathlib.Path(sys.argv[1])
show = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set()
only = sys.argv[3] if len(sys.argv) > 3 else None
rows = json.loads((data / "hooks.json").read_text())
repo_cats, events, types, targets = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
missing_repos = no_tool_repos = truncated = 0
handler_total = script_total = line_total = 0
detail = []
for r in rows:
    hits = collections.defaultdict(list)
    for h in r["handlers"]:
        for k, rx in SIG.items():
            if rx.search(h["text"]): hits[k].append(("settings", h["event"], REDACT.sub("[REDACTED]", h["text"])[:200]))
    for f in r["files"]:
        if f["status"] != "fetched": continue
        script_total += 1; line_total += f["lines"]
        text = pathlib.Path(f["file"]).read_text(errors="replace")
        for ln, s in code_lines(text):
            for k, rx in SIG.items():
                if rx.search(s): hits[k].append((f["path"], ln, REDACT.sub("[REDACTED]", s)[:200]))
    cats = set(hits)
    if any(f["status"] == "missing" and f["scriptlike"] for f in r["files"]): cats.add("10 missing")
    r["categories"] = sorted(cats, key=lambda c: int(c.split()[0]))
    repo_cats.update(cats)
    handler_total += len(r["handlers"])
    ev = {h["event"] for h in r["handlers"]}
    events.update(ev)
    no_tool_repos += bool(ev & NO_TOOL_EVENTS)
    types.update({h["type"] or "command" for h in r["handlers"]})
    kinds = set()
    for h in r["handlers"]:
        if (h["type"] or "command") != "command": kinds.add("not a command")
        elif h["runner"]: kinds.add("package runner")
        elif any(p.endswith((".sh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".ps1")) or p.startswith(".claude/") for p in h["paths"]): kinds.add("repository script")
        else: kinds.add("inline command")
    targets.update(kinds)
    detail.append((r, hits))
(data / "classified.json").write_text(json.dumps([{k: v for k, v in r.items() if k not in ("handlers", "files")} |
    {"handlers": len(r["handlers"]), "files_fetched": sum(f["status"] == "fetched" for f in r["files"])} for r, _ in detail], indent=1))
if not show:
    print(f"repositories={len(rows)} hook entries={handler_total} scripts fetched={script_total} lines={line_total}")
    print("repositories by category (text signal):")
    for k, v in sorted(repo_cats.items(), key=lambda kv: int(kv[0].split()[0])): print(f"  {k:<12} {v}")
    print("repositories with a hook on an event that needs no tool call:", no_tool_repos)
    print("repositories by hook target:", dict(targets.most_common()))
    print("repositories by hook type:", dict(types.most_common()))
    print("repositories by event:", dict(events.most_common(12)))
else:
    for r, hits in detail:
        if only and r["n"] != only: continue
        picked = {k: v for k, v in hits.items() if k.split()[0] in show}
        if not picked: continue
        print(f"\n## {r['n']} {r['repo']} ({r['stars']})")
        for k in sorted(picked, key=lambda c: int(c.split()[0])):
            for where, ln, s in picked[k][:4]: print(f"  {k:<10} {str(where)[-38:]:<38} {str(ln):<5} {s[:150]}")
            if len(picked[k]) > 4: print(f"  {k:<10} … {len(picked[k]) - 4} more")
