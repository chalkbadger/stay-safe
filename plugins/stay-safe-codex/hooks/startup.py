import importlib.util
import json
import shutil
import subprocess
import sys

SCAN_TIMEOUT = 8
HELP = "Find the Stay Safe check skill in /skills for the full report command."
UNAVAILABLE = ("Could not run the local scan. Install or update the scanner with pipx install --force stay-safe, "
               "then start Codex again.")
NOTICE_PREFIX = "Stay Safe. "


def scanner():
    if importlib.util.find_spec("stay_safe") is None:
        command = shutil.which("stay-safe")
        if command:
            return [command]
    return [sys.executable, "-I", "-B", "-m", "stay_safe"]


def scan():
    try:
        run = subprocess.run(scanner() + ["--agent", "codex", "--fetch-data", "--startup-summary"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=SCAN_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "Local scan timed out. Try the scan in a separate terminal."
    except OSError:
        return UNAVAILABLE

    if run.returncode not in (0, 2):
        return UNAVAILABLE
    try:
        notice = run.stdout.decode("utf-8").strip()
    except UnicodeDecodeError:
        notice = ""
    if len(notice) <= 1024 and notice.startswith(NOTICE_PREFIX) and len(notice.splitlines()) == 1:
        lines = notice[len(NOTICE_PREFIX):].split("\t")
        if len(lines) == 1:
            return lines[0]
        if len(lines) <= 24 and all(line.isprintable() and len(line) <= 80 for line in lines[1:]):
            return "\n".join([*lines, "Use a separate terminal for edits or --full."])
    return "Could not read the scanner report. Try the scan in a separate terminal."


if __name__ == "__main__":
    print(json.dumps({"systemMessage": f"{NOTICE_PREFIX}{scan()} {HELP}"}))
