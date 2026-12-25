import os
import sys

from scripts.macos_main_issue import run_json


MAC_JOBS = (
    "test (macos-latest, 3.9)",
    "test (macos-latest, 3.10)",
    "test (macos-latest, 3.11)",
    "test (macos-latest, 3.x)",
    "Python 3.8 to 3.15 recovery",
    "arm64 Mac tests",
)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    endpoint = f"repos/{repository}/commits/{commit}/check-runs?filter=all&per_page=100"
    pages = run_json("gh", "api", "--paginate", "--slurp", endpoint)
    checks = [
        check for page in pages for check in page["check_runs"]
        if (check.get("app") or {}).get("slug") == "github-actions"
    ]

    success = True
    for name in MAC_JOBS:
        latest = max((check for check in checks if check["name"] == name),
                     key=lambda check: check["id"], default=None)
        if latest is None:
            result = "missing"
        else:
            result = latest["conclusion"] if latest["status"] == "completed" else latest["status"]
        print(f"{name}: {result}")
        success = success and result == "success"
    if not success:
        print("Delete this tag and run Checks and Daily arm64 Mac on main before tagging a commit whose Mac jobs passed.",
              file=sys.stderr)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
